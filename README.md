# RL-Driven Adaptive Honeypot for Cyber Threat Intelligence

[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Framework: Gymnasium](https://img.shields.io/badge/RL-Gymnasium%201.3-orange)](https://gymnasium.farama.org/)
[![PyTorch](https://img.shields.io/badge/PyTorch-2.14%2B-red)](https://pytorch.org/)
[![Dashboard: Streamlit](https://img.shields.io/badge/Dashboard-Streamlit-FF4B4B)](https://streamlit.io/)
[![Framework: MITRE ATT&CK](https://img.shields.io/badge/CTI-MITRE%20ATT%26CK-brightgreen)](https://attack.mitre.org/)

---

## 📌 Executive Summary

Traditional honeypots (such as standard low-interaction emulators) rely on static, canned configurations and predictable response patterns. Experienced human adversaries and automated fingerprinting tools easily detect these anomalies, aborting sessions before revealing their true Tactics, Techniques, and Procedures (TTPs).

This project presents an **RL-Driven Adaptive Honeypot for Cyber Threat Intelligence (CTI)**. By formalizing attacker interactions as a **Markov Decision Process (MDP)**, our adaptive deception engine observes real-time attacker session context (attack phase, command diversity, suspicion level, payload attempts) and dynamically selects deception strategies:
1. **Traffic Shaping & Delay Tarpitting**: Mimics server latency under load to frustrate rapid scanners.
2. **Dynamic Decoy Injection**: Seeds high-value credentials (`.aws/credentials`, `.env`, SSH keys) directly into the attacker's active path.
3. **Privilege Elevation Mocking**: Simulates realistic `sudo` misconfigurations to bait privilege escalation attempts.
4. **Breadcrumb Baiting**: Plants historical clues in `.bash_history` and `/etc/hosts` pointing to internal decoy resources.
5. **Realistic OS Edge-Case Noise**: Injects authentic kernel/system warnings that defeat honeypot detection heuristics.
6. **Deceptive Service Emulation**: Synthesizes realistic background services (`redis`, `postgresql`, `docker`) in process and port lists.

The system captures and classifies attacker activity directly against the **MITRE ATT&CK Enterprise Matrix**, stores structured telemetry in Cowrie-compatible JSON and SQLite databases, and provides an interactive Streamlit Cyber Threat Intelligence dashboard.

---

## 🏗️ System Architecture

```
                         ┌─────────────────────────────────┐
                         │       Adversary / Attacker      │
                         └────────────────┬────────────────┘
                                          │ SSH Keystrokes & Commands
                                          ▼
                         ┌─────────────────────────────────┐
                         │   Adaptive Honeypot Server      │
                         │   (Paramiko SSH / Emulated VFS) │
                         └────────────────┬────────────────┘
                                          │ Command Stream & Timing
                                          ▼
                         ┌─────────────────────────────────┐
                         │         RL Environment          │
                         │       (Farama Gymnasium)        │
                         │ State Tracker (7-dim MDP Space) │
                         └────────────────┬────────────────┘
                                          │ Observation Vector
                                          ▼
                         ┌─────────────────────────────────┐
                         │          RL Agent               │
                         │   • Deep Q-Network (DQN)        │
                         │   • Tabular Q-Learning          │
                         │   • Static Baseline (Control)   │
                         └────────────────┬────────────────┘
                                          │ Deception Action (0..6)
                                          ▼
                         ┌─────────────────────────────────┐
                         │        Response Manager         │
                         │  • Delay Tarpitting             │
                         │  • Dynamic Decoy Injection      │
                         │  • Sudo Elevation Mocking       │
                         │  • Realistic OS Noise           │
                         └────────────────┬────────────────┘
                                          │
                  ┌───────────────────────┴───────────────────────┐
                  ▼                                               ▼
     ┌────────────────────────┐                      ┌────────────────────────┐
     │   SQLite & Cowrie      │                      │  MITRE ATT&CK Engine   │
     │   JSON Interaction Log │                      │  & Threat Intelligence │
     └────────────┬───────────┘                      └────────────┬───────────┘
                  │                                               │
                  └───────────────────────┬───────────────────────┘
                                          ▼
                         ┌─────────────────────────────────┐
                         │    Interactive CTI Dashboard    │
                         │      (Streamlit Web UI)         │
                         └─────────────────────────────────┘
```

---

## 🧠 Reinforcement Learning Formulation (MDP)

### 1. State Space ($\mathcal{S} \in \mathbb{R}^7$)
The attacker's behavior is extracted at each turn into a continuous normalized feature vector $\mathbf{s} \in [0, 1]^7$:
1. $s_1$ (`attack_phase`): Cyber Kill Chain stage ($0=\text{Recon}$, $1=\text{Access}$, $2=\text{Discovery}$, $3=\text{PrivEsc}$, $4=\text{Evasion}$, $5=\text{Exfil}$).
2. $s_2$ (`session_length`): Normalized command count $\min(N/50, 1.0)$.
3. $s_3$ (`sophistication`): Heuristic measuring command complexity (pipes, redirects, script execution).
4. $s_4$ (`command_diversity`): Ratio of distinct commands to total issued commands.
5. $s_5$ (`suspicion_level`): Probability that adversary suspects a honeypot (detects fingerprint probes).
6. $s_6$ (`payload_attempted`): Binary indicator ($1.0$ if ingress file transfer attempted via `wget`, `curl`, `base64`).
7. $s_7$ (`privilege_level`): Current shell privilege context ($1.0=\text{root}$, $0.0=\text{unprivileged}$).

### 2. Action Space ($\mathcal{A}$)
The agent selects from $7$ discrete deception actions:
- `0 (STATIC_DEFAULT)`: Standard canned responses without adaptation (replicates traditional honeypots).
- `1 (DELAY_TARPIT)`: Injects $0.35\text{s} - 1.10\text{s}$ latency jitter to mimic congested enterprise hardware.
- `2 (DECOY_INJECTION)`: Dynamically writes realistic honey-tokens (AWS API keys, DB credentials) into the working path.
- `3 (ELEVATION_MOCK)`: Emulates exploitable `sudo` permissions (`(ALL) NOPASSWD: /usr/bin/python3`).
- `4 (BREADCRUMB_BAITING)`: Injects decoy maintenance notes into `.bash_history` and `/etc/hosts`.
- `5 (REALISTIC_ERROR)`: Injects authentic Linux kernel/daemon warnings to defeat binary fingerprinting.
- `6 (DECEPTIVE_SERVICE)`: Emulates background services (`redis-server`, `postgresql`, internal APIs) in `ps` and `netstat`.

### 3. Reward Function ($\mathcal{R}$)
The mathematical objective encourages prolonged engagement, diversity of captured TTPs, and payload drops while heavily penalizing fingerprint detection and early exits:
$$
R = w_{\text{eng}} \cdot \Delta_{\text{engagement}} + w_{\text{ttp}} \cdot R_{\text{new\_ttp}} + w_{\text{payload}} \cdot R_{\text{payload}} + B_{\text{synergy}} - w_{\text{fp}} \cdot \Delta_{\text{suspicion}} - P_{\text{exit}} - P_{\text{stale}}
$$

Where:
- $w_{\text{eng}} = +1.0$: Reward for each sustained interaction turn.
- $w_{\text{ttp}} = +5.0$: Bonus for each newly discovered MITRE ATT&CK technique.
- $w_{\text{payload}} = +10.0$: High reward for capturing malware payloads or download URLs.
- $B_{\text{synergy}} \in [+2.0, +3.0]$: Contextual reward when a countermeasure directly neutralizes an adversary move.
- $w_{\text{fp}} = -8.0$: Penalty for increased adversary suspicion.
- $P_{\text{exit}} = -10.0$: Severe penalty if adversary aborts session prematurely ($N < 4$).
- $P_{\text{stale}} = -0.5$: Penalty for repetitive, unproductive command loops.

---

## 📊 Empirical Evaluation & Benchmark Results

We conducted empirical trials pitting identical attacker workloads (Automated Scanner Bots, Script-Kiddies, Advanced Recon Red-Teamers, and Stealth Infiltrators) across $50$ evaluation sessions per architecture:

| Architecture | Avg Session Steps | Avg Unique TTPs | Fingerprint Evasion (%) | Avg Cumulative Reward |
| :--- | :---: | :---: | :---: | :---: |
| **Traditional Static Honeypot** | 12.50 | 4.80 | 80.0% | 38.38 |
| **Adaptive (Tabular Q-Learning)** | 7.40 | 4.58 | 76.0% | 34.26 |
| **Adaptive (Deep Q-Network DQN)** | **16.08** | **5.36** | **100.0%** | **46.24** |

### Key Experimental Findings
1. **Superior Evasion Rate:** The DQN agent achieved a **100.0% evasion rate**, successfully suppressing honeypot fingerprint detection by advanced adversaries who terminated static sessions early.
2. **Prolonged Interaction Depth:** Adversary engagement increased by **+28.6%** in the DQN adaptive environment ($16.08$ commands vs $12.50$ commands in static).
3. **Richer Intelligence Collection:** The adaptive environment collected a higher diversity of MITRE ATT&CK techniques per session ($5.36$ vs $4.80$).

Generated publication-grade figures are stored in `data/processed/`:
- `data/processed/static_vs_adaptive.png`: Head-to-head comparison bar charts.
- `data/processed/rl_learning_curves.png`: Rolling mean reward and step progression across training episodes.
- `data/processed/ttp_distribution.png`: Frequency distribution of observed MITRE ATT&CK techniques.
- `data/processed/kill_chain_funnel.png`: Attacker progression across the Cyber Kill Chain.

---

## 🛠️ Project Structure

```
adaptive-honeypot/
├── honeypot/
│   ├── config/
│   │   ├── honeypot_config.yaml      # Honeypot server settings & decoy configs
│   │   └── host_rsa.key              # Generated SSH host key
│   ├── services/
│   │   ├── vfs.py                    # POSIX Virtual Filesystem with dynamic decoy injection
│   │   ├── response_manager.py       # Command dispatcher & RL deception executor
│   │   └── ssh_server.py             # Paramiko-based interactive SSH honeypot
│   └── logs/
│       └── cowrie.json               # Cowrie-compatible JSON event telemetry
├── rl/
│   ├── state.py                      # 7-dim state extraction & discretization
│   ├── actions.py                    # Deception action definitions (0..6)
│   ├── rewards.py                    # Multi-objective reward calculation
│   ├── environment.py                # Gymnasium HoneypotEnv
│   ├── agent.py                      # Static Baseline, Tabular Q-Learning, and PyTorch DQN
│   ├── train.py                      # Training pipeline for Q-Learning and DQN
│   └── models/
│       ├── q_table.pkl               # Serialized Q-table weights
│       └── dqn_agent.pt              # PyTorch trained Deep Q-Network weights
├── analysis/
│   ├── ttp_analysis.py               # MITRE ATT&CK classifier & CTI aggregator
│   ├── log_parser.py                 # Telemetry parser for JSON logs & SQLite DB
│   └── visualization.py              # Publication-quality plotting routines
├── simulation/
│   ├── attacker_profiles.py          # Adversary agents (Bot, Script-Kiddie, Advanced, Stealth)
│   └── run_benchmark.py              # Head-to-head comparative evaluation harness
├── dashboard/
│   └── app.py                        # Interactive Streamlit CTI Dashboard
├── notebooks/
│   └── experimentation_and_analysis.ipynb # Research & experimentation notebook
├── tests/
│   ├── test_rl_environment.py        # Gymnasium lifecycle & state tests
│   ├── test_agents.py                # Agent learning & persistence tests
│   ├── test_ttp_analysis.py          # MITRE ATT&CK classification tests
│   └── test_honeypot.py              # VFS & ResponseManager tests
├── data/
│   ├── honeypot.db                   # SQLite database storing sessions and commands
│   └── processed/                    # Benchmark JSONs and generated plots
├── Dockerfile                        # Container specification
├── docker-compose.yml                # Multi-service container orchestration
├── requirements.txt                  # Python dependencies
└── README.md                         # Project documentation
```

---

## 🚀 Quick Start Guide

### 1. Installation
Clone repository and install dependencies:
```bash
# Clone the repository
git clone https://github.com/<your-username>/adaptive-honeypot.git
cd adaptive-honeypot

# Create and activate virtual environment
python -m venv venv
# On Linux/macOS:
source venv/bin/activate
# On Windows:
.\venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### 2. Run Automated Unit & Integration Tests
Verify system integrity using `pytest`:
```bash
python -m pytest tests/ -v
```
*(All 10 tests should pass cleanly).*

### 3. Train the Reinforcement Learning Agents
Train both Tabular Q-Learning and PyTorch Deep Q-Network (DQN) models:
```bash
python -m rl.train --episodes 400 --algorithm both
```
Trained weights will be saved to `rl/models/q_table.pkl` and `rl/models/dqn_agent.pt`.

### 4. Run the Comparative Benchmark
Execute the automated head-to-head empirical benchmark:
```bash
python -m simulation.run_benchmark --sessions 40
```
This prints the comparison table and updates `data/processed/` with charts and JSON data.

### 5. Launch the Interactive CTI Web Dashboard
Start the Streamlit dashboard:
```bash
streamlit run dashboard/app.py
```
Open your browser to `http://localhost:8501` to access:
- **Comparative Benchmark View**: Live KPI metrics and publication-ready charts.
- **MITRE ATT&CK Matrix View**: Heatmap and tactic distribution.
- **RL Policy Inspector**: Q-table and continuous state inspection.
- **Session Replay**: Chronological terminal replay of recorded adversary attacks.
- **Interactive Deception Playground**: Live terminal to test RL adaptations against your own commands!

### 6. Run the Standalone SSH Honeypot
To launch the interactive SSH daemon on port 2222:
```bash
python -m honeypot.services.ssh_server
```
In another terminal, connect as an adversary:
```bash
ssh root@localhost -p 2222
# Password: any password (e.g. password123)
```
Interact with the honeypot (`ls -la`, `whoami`, `cat /proc/cpuinfo`, `sudo -l`, `exit`) and observe real-time dynamic deception adaptations in the logs!

---

## 🐳 Docker Deployment

To run the complete honeypot and dashboard in an isolated Docker container:
```bash
# Build and start the container
docker compose up -d

# Inspect running logs
docker compose logs -f
```
The SSH honeypot will listen on port `2222` and the CTI Dashboard will be accessible at `http://localhost:8501`.

---

## 🔒 Safety, Ethics & Responsible Disclosure

This project was developed strictly for authorized academic research and defensive threat intelligence education:
- **Sandbox Isolation:** The honeypot operates within an in-memory virtual filesystem (VFS) and does not grant execution on the host operating system.
- **Zero Real Credentials:** All credentials, keys, and tokens injected by the deception engine are synthetic honey-tokens.
- **Safe Payload Ingress:** Downloaded payloads are intercepted and neutralized in memory without execution privileges.

---

## 👩‍💻 Authors & Academic Attribution
- **Project Title:** RL-Driven Adaptive Honeypot for Cyber Threat Intelligence
- **Domain:** Cybersecurity / Deception Technology / Reinforcement Learning
- **Frameworks:** Farama Gymnasium, PyTorch, Paramiko, MITRE ATT&CK, Streamlit.
