"""Streamlit Interactive Cyber Threat Intelligence and RL Deception Dashboard.

Provides interactive evaluation analytics, MITRE ATT&CK matrix visualization,
RL policy inspection, session replay, and a live deception test playground.
"""

from __future__ import annotations
import json
import os
import sys
from pathlib import Path
import sqlite3
import streamlit as st
import pandas as pd
import numpy as np

# Ensure project root is in sys.path and is the working directory
ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))
try:
    os.chdir(ROOT_DIR)
except Exception:
    pass

from analysis.ttp_analysis import TTPClassifier, MITRE_MATRIX
from analysis.log_parser import HoneypotLogParser
from honeypot.services.response_manager import ResponseManager
from honeypot.services.vfs import VirtualFileSystem
from rl.actions import get_all_action_names, get_action_name, DeceptionAction
from rl.agent import DQNAgent, QLearningAgent, StaticBaselineAgent
from rl.state import AttackerSessionState


st.set_page_config(
    page_title="RL-Driven Adaptive Honeypot CTI Dashboard",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown("""
<style>
    .metric-card {
        background-color: #f8f9fa;
        border-left: 5px solid #1f77b4;
        padding: 15px;
        border-radius: 6px;
        box-shadow: 0 1px 3px rgba(0,0,0,0.1);
    }
    .terminal-box {
        background-color: #1e1e1e;
        color: #d4d4d4;
        font-family: 'Consolas', 'Courier New', monospace;
        padding: 15px;
        border-radius: 6px;
        line-height: 1.4;
    }
</style>
""", unsafe_allow_html=True)


@st.cache_resource
def load_agents():
    q_agent = QLearningAgent()
    if os.path.exists("rl/models/q_table.pkl"):
        q_agent.load("rl/models/q_table.pkl")
    dqn_agent = DQNAgent()
    if os.path.exists("rl/models/dqn_agent.pt"):
        dqn_agent.load("rl/models/dqn_agent.pt")
    static_agent = StaticBaselineAgent()
    return {"static": static_agent, "q_learning": q_agent, "dqn": dqn_agent}


@st.cache_data
def load_benchmark_data():
    path = "data/processed/benchmark_results.json"
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    return None


@st.cache_data
def load_sessions():
    parser = HoneypotLogParser()
    return parser.get_session_summary_from_db()


# ---------------- SIDEBAR NAVIGATION ----------------
st.sidebar.title("🛡️ Adaptive Honeypot CTI")
st.sidebar.caption("RL-Driven Cyber Threat Intelligence System")

nav_choice = st.sidebar.radio(
    "Navigation Menu",
    [
        "📊 Comparative Benchmark",
        "🎯 MITRE ATT&CK Matrix",
        "🧠 RL Policy Inspection",
        "🖥️ Session Replay",
        "🧪 Live Deception Playground",
    ],
)

st.sidebar.markdown("---")
st.sidebar.subheader("System Status")
st.sidebar.success("● Honeypot Core: Active")
st.sidebar.info("● RL Engine: Online (Gymnasium)")
st.sidebar.info("● Database: Connected (SQLite)")


# ---------------- TAB 1: COMPARATIVE BENCHMARK ----------------
if nav_choice == "📊 Comparative Benchmark":
    st.title("📊 Empirical Performance: Static vs. RL-Driven Adaptive Honeypot")
    st.markdown(
        "Demonstrates the effectiveness of dynamic Reinforcement Learning policies "
        "in outperforming static honeypots by **delaying attacker departure**, "
        "**evading fingerprint detection**, and **maximizing unique TTP discovery**."
    )

    bench_data = load_benchmark_data()
    if bench_data and "summary" in bench_data:
        summary = bench_data["summary"]

        col1, col2, col3, col4 = st.columns(4)
        static_s = summary.get("Static Honeypot", {})
        dqn_s = summary.get("Adaptive (DQN)", {})

        with col1:
            st.metric(
                "Engagement (Steps)",
                f"{dqn_s.get('avg_session_length', 0):.1f}",
                delta=f"+{dqn_s.get('avg_session_length', 0) - static_s.get('avg_session_length', 0):.1f} vs Static",
            )
        with col2:
            st.metric(
                "Unique TTPs Yield",
                f"{dqn_s.get('avg_ttps', 0):.1f}",
                delta=f"+{dqn_s.get('avg_ttps', 0) - static_s.get('avg_ttps', 0):.1f} vs Static",
            )
        with col3:
            st.metric(
                "Fingerprint Evasion Rate",
                f"{dqn_s.get('evasion_rate_pct', 0):.1f}%",
                delta=f"+{dqn_s.get('evasion_rate_pct', 0) - static_s.get('evasion_rate_pct', 0):.1f}% vs Static",
            )
        with col4:
            st.metric(
                "Cumulative Reward",
                f"{dqn_s.get('avg_reward', 0):.1f}",
                delta=f"+{dqn_s.get('avg_reward', 0) - static_s.get('avg_reward', 0):.1f}",
            )

        st.markdown("### 📈 Head-to-Head Comparison Table")
        df_bench = pd.DataFrame.from_dict(summary, orient="index")
        df_bench = df_bench.rename(columns={
            "avg_session_length": "Avg Commands per Session",
            "avg_ttps": "Avg TTPs Discovered",
            "evasion_rate_pct": "Fingerprint Evasion (%)",
            "detection_rate_pct": "Detection Rate (%)",
            "avg_reward": "Avg Cumulative RL Reward",
            "total_commands_captured": "Total Commands Logged",
        })
        st.dataframe(df_bench, use_container_width=True)

        st.markdown("### 🖼️ Publication Evaluation Charts")
        col_img1, col_img2 = st.columns(2)
        with col_img1:
            if os.path.exists("data/processed/static_vs_adaptive.png"):
                st.image("data/processed/static_vs_adaptive.png", caption="Static vs Adaptive Honeypot Metric Comparison")
        with col_img2:
            if os.path.exists("data/processed/rl_learning_curves.png"):
                st.image("data/processed/rl_learning_curves.png", caption="RL Training Curves (Reward & Steps Progression)")

    else:
        st.warning("Benchmark data not found yet. Please run `python -m simulation.run_benchmark` to populate benchmark results.")


# ---------------- TAB 2: MITRE ATT&CK MATRIX ----------------
elif nav_choice == "🎯 MITRE ATT&CK Matrix":
    st.title("🎯 MITRE ATT&CK Matrix & Threat Intelligence")
    st.markdown("Extracted Tactics, Techniques, and Procedures (TTPs) categorized according to MITRE ATT&CK Enterprise Matrix.")

    classifier = TTPClassifier()
    db_report = classifier.analyze_database("data/honeypot.db")

    if "top_techniques" in db_report and db_report["top_techniques"]:
        col_t1, col_t2 = st.columns([1, 1])

        with col_t1:
            st.subheader("Top Captured Techniques")
            df_tech = pd.DataFrame(
                list(db_report["top_techniques"].items()),
                columns=["Technique", "Observations"],
            )
            st.dataframe(df_tech, use_container_width=True)

        with col_t2:
            st.subheader("Tactics Distribution (Kill Chain)")
            df_tactics = pd.DataFrame(
                list(db_report["tactics_distribution"].items()),
                columns=["Tactic", "Count"],
            )
            st.bar_chart(df_tactics.set_index("Tactic"))

        st.markdown("### 🖼️ Cyber Kill Chain Progression")
        col_f1, col_f2 = st.columns(2)
        with col_f1:
            if os.path.exists("data/processed/kill_chain_funnel.png"):
                st.image("data/processed/kill_chain_funnel.png", caption="Cyber Kill Chain Coverage")
        with col_f2:
            if os.path.exists("data/processed/ttp_distribution.png"):
                st.image("data/processed/ttp_distribution.png", caption="Technique Observation Frequencies")

    else:
        st.info("No TTP intelligence records found yet. Run benchmark simulation or interactive sessions to generate data.")


# ---------------- TAB 3: RL POLICY INSPECTION ----------------
elif nav_choice == "🧠 RL Policy Inspection":
    st.title("🧠 RL Environment, State Representation & Policy")
    st.markdown("Detailed breakdown of the Markov Decision Process (MDP) states, action definitions, and trained Q-values.")

    st.subheader("Action Space & Deception Semantics")
    action_names = get_all_action_names()
    actions_info = [
        {"Action ID": 0, "Name": "Static Default", "Category": "Baseline", "Description": "Standard deterministic shell response without adaptation."},
        {"Action ID": 1, "Name": "Delay Tarpitting", "Category": "Traffic Shaping", "Description": "Injects dynamic latency to frustrate rapid automated scanners."},
        {"Action ID": 2, "Name": "Decoy Injection", "Category": "Honey-token", "Description": "Plants high-value honey credentials (.aws, .env, id_rsa) in directory."},
        {"Action ID": 3, "Name": "Privilege Elevation Mock", "Category": "Privilege Deception", "Description": "Simulates exploitable sudo rules to bait elevation TTPs."},
        {"Action ID": 4, "Name": "Breadcrumb Baiting", "Category": "Strategic Lure", "Description": "Injects hints into .bash_history and /etc/hosts to direct exploration."},
        {"Action ID": 5, "Name": "Realistic Edge-Case Noise", "Category": "Fingerprint Evasion", "Description": "Injects plausible OS edge-case warnings to break fingerprinting."},
        {"Action ID": 6, "Name": "Deceptive Service Simulation", "Category": "Service Emulation", "Description": "Simulates running internal services (Redis, PostgreSQL, Docker) in ps and netstat."},
    ]
    st.dataframe(pd.DataFrame(actions_info), use_container_width=True)

    st.subheader("Tabular Q-Table Visualization")
    q_table_path = "rl/models/q_table.pkl"
    if os.path.exists(q_table_path):
        import pickle
        with open(q_table_path, "rb") as f:
            data = pickle.load(f)
        q_table = data["q_table"]
        df_q = pd.DataFrame(q_table, columns=[get_action_name(i) for i in range(7)])
        st.dataframe(df_q.head(20), use_container_width=True)
    else:
        st.info("Train Q-Learning model using `python -m rl.train` to inspect the learned Q-Table.")


# ---------------- TAB 4: SESSION REPLAY ----------------
elif nav_choice == "🖥️ Session Replay":
    st.title("🖥️ Honeypot Session Explorer & Terminal Replay")
    st.markdown("Chronological replay of recorded attacker sessions, keystrokes, and honeypot deception responses.")

    df_sessions = load_sessions()
    if not df_sessions.empty:
        selected_session = st.selectbox("Select Session ID to Replay", df_sessions["session_id"].tolist())

        parser = HoneypotLogParser()
        df_cmds = parser.get_commands_from_db(selected_session)

        st.markdown(f"**Session Metadata:** Total Commands: `{len(df_cmds)}` | Source IP: `{df_sessions[df_sessions['session_id'] == selected_session]['source_ip'].iloc[0]}`")

        for _, row in df_cmds.iterrows():
            with st.expander(f"Step: `{row['command']}` | RL Action: `{get_action_name(row['rl_action'])}`"):
                st.write(f"**Timestamp:** {row['timestamp']}")
                st.write(f"**Latency Applied:** {row['delay_applied']:.3f}s")
                st.code(f"$ {row['command']}", language="bash")
    else:
        st.info("No recorded sessions found in database. Run the benchmark to populate session logs.")


# ---------------- TAB 5: LIVE DECEPTION PLAYGROUND ----------------
elif nav_choice == "🧪 Live Deception Playground":
    st.title("🧪 Interactive Deception Playground")
    st.markdown("Type commands into the simulated adaptive honeypot live to test RL policy adaptation in real time!")

    agents = load_agents()
    policy_mode = st.selectbox("Select Active RL Policy", ["Adaptive (DQN)", "Adaptive (Q-Learning)", "Static Honeypot Baseline"])

    if "playground_vfs" not in st.session_state:
        st.session_state.playground_vfs = VirtualFileSystem()
        st.session_state.playground_resp = ResponseManager(vfs=st.session_state.playground_vfs)
        st.session_state.playground_state = AttackerSessionState()
        st.session_state.playground_history = []

    user_cmd = st.text_input("Enter Shell Command (e.g. 'whoami', 'uname -a', 'sudo -l', 'ls -la', 'ps aux', 'cat /etc/passwd')", key="cmd_input")

    col_btn1, col_btn2 = st.columns([1, 5])
    with col_btn1:
        execute_btn = st.button("Run Command", type="primary")
    with col_btn2:
        if st.button("Reset Session"):
            st.session_state.playground_vfs = VirtualFileSystem()
            st.session_state.playground_resp = ResponseManager(vfs=st.session_state.playground_vfs)
            st.session_state.playground_state = AttackerSessionState()
            st.session_state.playground_history = []
            st.rerun()

    if execute_btn and user_cmd:
        state_tracker = st.session_state.playground_state
        state_tracker.record_action(user_cmd)

        if "DQN" in policy_mode:
            action = agents["dqn"].select_action(state_tracker.get_feature_vector(), explore=False)
        elif "Q-Learning" in policy_mode:
            action = agents["q_learning"].select_action(state_tracker.get_discrete_state(), explore=False)
        else:
            action = 0

        out, delay, meta = st.session_state.playground_resp.execute_command(
            user_cmd,
            session_id="playground-sess",
            rl_action=action,
        )

        st.session_state.playground_history.append({
            "command": user_cmd,
            "action": action,
            "action_name": get_action_name(action),
            "output": out,
            "delay": delay,
            "meta": meta,
        })

    # Display History
    if st.session_state.playground_history:
        st.markdown("### Interactive Terminal Output")
        for item in reversed(st.session_state.playground_history):
            st.markdown(f"**Command:** `{item['command']}` | **RL Deception Action Selected:** `{item['action_name']}` (Delay: `{item['delay']:.2f}s`)")
            if item["meta"]["applied"]:
                st.caption(f"🔧 Strategy Applied: {', '.join(item['meta']['applied'])}")
            st.code(item["output"] if item["output"] else "[No output returned]", language="bash")
