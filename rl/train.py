"""Training script for Adaptive Honeypot RL Agents.

Trains Tabular Q-Learning and Deep Q-Network (DQN) on HoneypotEnv,
saves trained weights, and outputs performance logs.
"""

from __future__ import annotations
import argparse
import json
import os
import time
from typing import Dict, Any, List

import numpy as np

from rl.agent import QLearningAgent, DQNAgent
from rl.environment import HoneypotEnv


def train_q_learning(episodes: int = 500, save_path: str = "rl/models/q_table.pkl") -> Dict[str, Any]:
    print(f"\n[+] Starting Tabular Q-Learning Training for {episodes} episodes...")
    env = HoneypotEnv(max_steps=35, attacker_profile="mixed")
    agent = QLearningAgent(num_states=60, epsilon_decay=0.992)

    history: Dict[str, List[float]] = {
        "episode_rewards": [],
        "episode_lengths": [],
        "ttps_collected": [],
    }

    t0 = time.time()
    for ep in range(1, episodes + 1):
        obs, info = env.reset()
        state = info["discrete_state"]
        total_reward = 0.0
        steps = 0
        done = False

        while not done:
            action = agent.select_action(state, explore=True)
            next_obs, reward, terminated, truncated, step_info = env.step(action)
            next_state = step_info["discrete_state"]
            done = terminated or truncated

            agent.update(state, action, reward, next_state, done)
            state = next_state
            total_reward += reward
            steps += 1

        history["episode_rewards"].append(round(total_reward, 2))
        history["episode_lengths"].append(steps)
        history["ttps_collected"].append(len(env.observed_ttps))

        if ep % 100 == 0 or ep == episodes:
            avg_r = np.mean(history["episode_rewards"][-100:])
            avg_l = np.mean(history["episode_lengths"][-100:])
            avg_ttp = np.mean(history["ttps_collected"][-100:])
            print(f"  Episode {ep}/{episodes} | Avg Reward: {avg_r:.2f} | Avg Steps: {avg_l:.1f} | Avg TTPs: {avg_ttp:.1f} | Eps: {agent.epsilon:.3f}")

    agent.save(save_path)
    print(f"[+] Q-Learning model saved to {save_path} in {time.time() - t0:.2f}s")
    return history


def train_dqn(episodes: int = 500, save_path: str = "rl/models/dqn_agent.pt") -> Dict[str, Any]:
    print(f"\n[+] Starting Deep Q-Network (DQN) Training for {episodes} episodes...")
    env = HoneypotEnv(max_steps=35, attacker_profile="mixed")
    agent = DQNAgent(epsilon_decay=0.992, batch_size=32)

    history: Dict[str, List[float]] = {
        "episode_rewards": [],
        "episode_lengths": [],
        "ttps_collected": [],
    }

    t0 = time.time()
    for ep in range(1, episodes + 1):
        state, info = env.reset()
        total_reward = 0.0
        steps = 0
        done = False

        while not done:
            action = agent.select_action(state, explore=True)
            next_state, reward, terminated, truncated, step_info = env.step(action)
            done = terminated or truncated

            agent.store_transition(state, action, reward, next_state, done)
            agent.update()

            state = next_state
            total_reward += reward
            steps += 1

        history["episode_rewards"].append(round(total_reward, 2))
        history["episode_lengths"].append(steps)
        history["ttps_collected"].append(len(env.observed_ttps))

        if ep % 100 == 0 or ep == episodes:
            avg_r = np.mean(history["episode_rewards"][-100:])
            avg_l = np.mean(history["episode_lengths"][-100:])
            avg_ttp = np.mean(history["ttps_collected"][-100:])
            print(f"  Episode {ep}/{episodes} | Avg Reward: {avg_r:.2f} | Avg Steps: {avg_l:.1f} | Avg TTPs: {avg_ttp:.1f} | Eps: {agent.epsilon:.3f}")

    agent.save(save_path)
    print(f"[+] DQN model saved to {save_path} in {time.time() - t0:.2f}s")
    return history


def main():
    parser = argparse.ArgumentParser(description="Train Adaptive Honeypot RL Agents")
    parser.add_argument("--episodes", type=int, default=500, help="Number of training episodes")
    parser.add_argument("--algorithm", type=str, default="both", choices=["q_learning", "dqn", "both"], help="Algorithm to train")
    parser.add_argument("--out-dir", type=str, default="data/processed", help="Output directory for training stats")
    args = parser.parse_args()

    os.makedirs(args.out_dir, exist_ok=True)
    os.makedirs("rl/models", exist_ok=True)
    all_history = {}

    if args.algorithm in ("q_learning", "both"):
        ql_hist = train_q_learning(episodes=args.episodes)
        all_history["q_learning"] = ql_hist

    if args.algorithm in ("dqn", "both"):
        dqn_hist = train_dqn(episodes=args.episodes)
        all_history["dqn"] = dqn_hist

    history_file = os.path.join(args.out_dir, "training_history.json")
    with open(history_file, "w", encoding="utf-8") as f:
        json.dump(all_history, f, indent=2)
    print(f"[+] Training metrics saved to {history_file}\n")


if __name__ == "__main__":
    main()
