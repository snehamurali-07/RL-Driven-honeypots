"""Comparative Benchmark Framework: Static vs. Q-Learning vs. DQN.

Executes controlled empirical trials pitting identical attacker workloads against
traditional static and RL-driven adaptive honeypot configurations.
"""

from __future__ import annotations
import argparse
import json
import os
import random
import time
import uuid
from typing import Dict, List, Any

import numpy as np

from analysis.ttp_analysis import TTPClassifier
from analysis.visualization import (
    plot_static_vs_adaptive,
    plot_ttp_distribution,
    plot_kill_chain_funnel,
)
from honeypot.services.response_manager import ResponseManager
from honeypot.services.vfs import VirtualFileSystem
from rl.agent import StaticBaselineAgent, QLearningAgent, DQNAgent
from rl.environment import HoneypotEnv
from rl.rewards import RewardCalculator
from rl.state import AttackerSessionState
from simulation.attacker_profiles import get_adversary_pool, BaseAdversary


def simulate_session(
    agent: Any,
    agent_type: str,
    adversary: BaseAdversary,
    classifier: TTPClassifier,
    resp_manager: ResponseManager,
    reward_calc: RewardCalculator,
    max_steps: int = 30,
) -> Dict[str, Any]:
    """Execute a single simulated attacker session and return metrics."""
    adversary.reset()
    session_id = f"{agent_type[:4]}_{uuid.uuid4().hex[:8]}"
    state_tracker = AttackerSessionState(session_id=session_id, max_len=max_steps)

    commands_executed: List[str] = []
    actions_taken: List[int] = []
    session_ttps: set = set()
    total_reward = 0.0
    last_response = ""
    last_action = 0

    for step in range(max_steps):
        cmd = adversary.next_command(last_response=last_response, last_action=last_action)
        if cmd is None or adversary.has_exited:
            break

        commands_executed.append(cmd)
        prev_suspicion = state_tracker.suspicion
        state_tracker.record_action(cmd)
        suspicion_delta = state_tracker.suspicion - prev_suspicion

        # Extract features for agent
        if agent_type == "static":
            action = 0
        elif agent_type == "q_learning":
            s_disc = state_tracker.get_discrete_state()
            action = agent.select_action(s_disc, explore=False)
        else:  # dqn
            s_vec = state_tracker.get_feature_vector()
            action = agent.select_action(s_vec, explore=False)

        actions_taken.append(action)

        # Execute command through ResponseManager
        out, delay, meta = resp_manager.execute_command(
            cmd,
            session_id=session_id,
            rl_action=action,
            source_ip=f"192.168.1.{random.randint(20, 200)}",
        )
        last_response = out
        last_action = action

        # TTP Analysis
        cmd_ttps = classifier.classify_command(cmd)
        is_new_ttp = False
        for t in cmd_ttps:
            if t["technique_id"] not in session_ttps:
                is_new_ttp = True
                session_ttps.add(t["technique_id"])

        is_payload = any(k in cmd for k in ["wget", "curl", "miner.sh", "chmod +x"])
        is_rep = commands_executed.count(cmd) > 2

        # Reward computation
        r = reward_calc.compute_reward(
            command=cmd,
            action=action,
            is_new_ttp=is_new_ttp,
            is_payload=is_payload,
            suspicion_delta=suspicion_delta,
            session_length=step + 1,
            is_terminated=adversary.fingerprinted,
            is_repetitive=is_rep,
        )
        total_reward += r

    return {
        "session_id": session_id,
        "agent": agent_type,
        "adversary": adversary.name,
        "commands_count": len(commands_executed),
        "commands": commands_executed,
        "actions": actions_taken,
        "unique_ttps": list(session_ttps),
        "fingerprinted": adversary.fingerprinted,
        "reward": round(total_reward, 2),
    }


def run_benchmark(num_sessions: int = 40, out_dir: str = "data/processed") -> Dict[str, Any]:
    print(f"\n" + "=" * 68)
    print(f"   RL-DRIVEN ADAPTIVE HONEYPOT: COMPARATIVE BENCHMARK HARNESS")
    print(f"=" * 68)
    print(f"[*] Running {num_sessions} evaluation trials across each architecture...")

    os.makedirs(out_dir, exist_ok=True)
    classifier = TTPClassifier()
    reward_calc = RewardCalculator()

    # Instantiate agents
    static_agent = StaticBaselineAgent()

    q_agent = QLearningAgent()
    q_table_path = "rl/models/q_table.pkl"
    if os.path.exists(q_table_path):
        q_agent.load(q_table_path)
    else:
        print("[!] Note: q_table.pkl not found, using untrained Q-Learning instance.")

    dqn_agent = DQNAgent()
    dqn_path = "rl/models/dqn_agent.pt"
    if os.path.exists(dqn_path):
        dqn_agent.load(dqn_path)
    else:
        print("[!] Note: dqn_agent.pt not found, using initialized DQN instance.")

    models = [
        ("Static Honeypot", static_agent, "static"),
        ("Adaptive (Q-Learning)", q_agent, "q_learning"),
        ("Adaptive (DQN)", dqn_agent, "dqn"),
    ]

    all_results: Dict[str, List[Dict[str, Any]]] = {m[0]: [] for m in models}
    global_ttps: Dict[str, int] = {}
    global_tactics: Dict[str, int] = {}

    for label, agent, a_type in models:
        # Isolated VFS and ResponseManager
        vfs = VirtualFileSystem()
        resp_mgr = ResponseManager(vfs=vfs, db_path="data/honeypot.db", json_log_path="honeypot/logs/cowrie.json")

        for _ in range(num_sessions):
            adv_pool = get_adversary_pool()
            adversary = random.choice(adv_pool)
            res = simulate_session(agent, a_type, adversary, classifier, resp_mgr, reward_calc)
            all_results[label].append(res)

            # Accumulate global TTP statistics
            for tid in res["unique_ttps"]:
                tech_meta = classifier.matrix.get(tid, {})
                full_name = f"{tid} - {tech_meta.get('name', tid)}"
                global_ttps[full_name] = global_ttps.get(full_name, 0) + 1
                tactic = tech_meta.get("tactic", "Discovery")
                global_tactics[tactic] = global_tactics.get(tactic, 0) + 1

    # Aggregate Evaluation Metrics
    summary_metrics: Dict[str, Dict[str, float]] = {}
    for label, runs in all_results.items():
        lens = [r["commands_count"] for r in runs]
        ttps = [len(r["unique_ttps"]) for r in runs]
        fps = [1 if r["fingerprinted"] else 0 for r in runs]
        rewards = [r["reward"] for r in runs]

        summary_metrics[label] = {
            "avg_session_length": round(float(np.mean(lens)), 2),
            "avg_ttps": round(float(np.mean(ttps)), 2),
            "detection_rate_pct": round(float(np.mean(fps)) * 100, 2),
            "evasion_rate_pct": round(100.0 - float(np.mean(fps)) * 100, 2),
            "avg_reward": round(float(np.mean(rewards)), 2),
            "total_commands_captured": int(np.sum(lens)),
        }

    # Format Summary Table
    print("\n" + "-" * 78)
    print(f"{'Configuration':<24} | {'Avg Steps':<10} | {'Avg TTPs':<10} | {'Evasion %':<10} | {'Avg Reward':<10}")
    print("-" * 78)
    for model_name, m in summary_metrics.items():
        print(
            f"{model_name:<24} | "
            f"{m['avg_session_length']:<10.2f} | "
            f"{m['avg_ttps']:<10.2f} | "
            f"{m['evasion_rate_pct']:<9.1f}% | "
            f"{m['avg_reward']:<10.2f}"
        )
    print("-" * 78)

    # Save Results
    results_payload = {
        "summary": summary_metrics,
        "sessions_per_model": num_sessions,
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }
    bench_file = os.path.join(out_dir, "benchmark_results.json")
    with open(bench_file, "w", encoding="utf-8") as f:
        json.dump(results_payload, f, indent=2)
    print(f"[+] Benchmark JSON written to {bench_file}")

    # Generate Publication Plots
    plot_static_vs_adaptive(summary_metrics, output_path=os.path.join(out_dir, "static_vs_adaptive.png"))
    plot_ttp_distribution(global_ttps, output_path=os.path.join(out_dir, "ttp_distribution.png"))
    plot_kill_chain_funnel(global_tactics, output_path=os.path.join(out_dir, "kill_chain_funnel.png"))
    print(f"[+] Generated evaluation charts in {out_dir}/")

    return summary_metrics


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run Static vs Adaptive Benchmark")
    parser.add_argument("--sessions", type=int, default=40, help="Number of sessions per model")
    args = parser.parse_args()
    run_benchmark(num_sessions=args.sessions)
