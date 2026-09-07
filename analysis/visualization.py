"""Visualization and Plotting Utilities for Cyber Threat Intelligence and RL Evaluation.

Generates publication-quality charts for academic project reports, defense slides,
and comparative benchmarks.
"""

from __future__ import annotations
import json
import os
from typing import Dict, Any, List, Optional
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


# Set aesthetic style
plt.style.use("seaborn-v0_8-whitegrid" if "seaborn-v0_8-whitegrid" in plt.style.available else "default")
plt.rcParams["font.sans-serif"] = "DejaVu Sans"
plt.rcParams["font.size"] = 10


def plot_static_vs_adaptive(
    benchmark_metrics: Dict[str, Dict[str, float]],
    output_path: str = "data/processed/static_vs_adaptive.png",
) -> str:
    """Plot bar chart comparing Static vs Q-Learning vs DQN agents across evaluation metrics."""
    os.makedirs(os.path.dirname(output_path), exist_ok=True)

    models = list(benchmark_metrics.keys())
    metrics = ["avg_session_length", "avg_ttps", "evasion_rate_pct", "avg_reward"]
    labels = ["Session Length (Cmds)", "Unique TTPs Yield", "Fingerprint Evasion (%)", "Avg Cumulative Reward"]

    fig, axs = plt.subplots(2, 2, figsize=(11, 8))
    fig.suptitle("Comparative Evaluation: Traditional Static vs. RL-Driven Adaptive Honeypot", fontsize=14, fontweight="bold")
    colors = ["#7f7f7f", "#1f77b4", "#2ca02c"]

    for i, (metric, label) in enumerate(zip(metrics, labels)):
        ax = axs[i // 2, i % 2]
        values = [benchmark_metrics[m].get(metric, 0.0) for m in models]
        bars = ax.bar(models, values, color=colors[:len(models)], width=0.55, edgecolor="black", linewidth=0.8)
        ax.set_title(label, fontsize=11, fontweight="semibold")
        ax.grid(axis="y", linestyle="--", alpha=0.7)

        # Annotate bar values
        for bar in bars:
            height = bar.get_height()
            ax.annotate(
                f"{height:.1f}" if "%" not in label else f"{height:.1f}%",
                xy=(bar.get_x() + bar.get_width() / 2, height),
                xytext=(0, 3),
                textcoords="offset points",
                ha="center",
                va="bottom",
                fontweight="bold",
                fontsize=9,
            )

    plt.tight_layout()
    plt.savefig(output_path, dpi=300)
    plt.close()
    return output_path


def plot_ttp_distribution(
    techniques_data: Dict[str, int],
    output_path: str = "data/processed/ttp_distribution.png",
) -> str:
    """Plot horizontal bar chart of captured MITRE ATT&CK techniques."""
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    if not techniques_data:
        return output_path

    # Sort descending
    items = sorted(techniques_data.items(), key=lambda x: x[1], reverse=True)[:10]
    names = [x[0] for x in items]
    counts = [x[1] for x in items]

    fig, ax = plt.subplots(figsize=(10, 5.5))
    y_pos = np.arange(len(names))
    bars = ax.barh(y_pos, counts, align="center", color="#d62728", edgecolor="black", alpha=0.85)
    ax.set_yticks(y_pos)
    ax.set_yticklabels(names, fontsize=9)
    ax.invert_yaxis()
    ax.set_xlabel("Frequency of Technique Observations", fontweight="bold")
    ax.set_title("MITRE ATT&CK Technique Frequency in Captured Intelligence", fontsize=13, fontweight="bold")
    ax.grid(axis="x", linestyle="--", alpha=0.7)

    for bar in bars:
        width = bar.get_width()
        ax.annotate(
            f"{int(width)}",
            xy=(width, bar.get_y() + bar.get_height() / 2),
            xytext=(4, 0),
            textcoords="offset points",
            ha="left",
            va="center",
            fontweight="bold",
        )

    plt.tight_layout()
    plt.savefig(output_path, dpi=300)
    plt.close()
    return output_path


def plot_training_curves(
    history_file: str = "data/processed/training_history.json",
    output_path: str = "data/processed/rl_learning_curves.png",
) -> Optional[str]:
    """Plot training reward and episode length progression curves."""
    if not os.path.exists(history_file):
        return None

    with open(history_file, "r", encoding="utf-8") as f:
        history = json.load(f)

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 5))
    fig.suptitle("RL Policy Optimization Curves across Training Episodes", fontsize=13, fontweight="bold")

    window = 25
    for alg, data in history.items():
        rewards = data.get("episode_rewards", [])
        lengths = data.get("episode_lengths", [])

        if rewards:
            r_series = pd.Series(rewards)
            r_smooth = r_series.rolling(window, min_periods=1).mean()
            ax1.plot(r_smooth, label=f"{alg.upper()} (Rolling Mean)")

        if lengths:
            l_series = pd.Series(lengths)
            l_smooth = l_series.rolling(window, min_periods=1).mean()
            ax2.plot(l_smooth, label=f"{alg.upper()} (Rolling Mean)")

    ax1.set_title("Cumulative Episode Reward", fontweight="semibold")
    ax1.set_xlabel("Episode")
    ax1.set_ylabel("Reward")
    ax1.grid(True, linestyle="--", alpha=0.6)
    ax1.legend()

    ax2.set_title("Attacker Engagement (Session Steps)", fontweight="semibold")
    ax2.set_xlabel("Episode")
    ax2.set_ylabel("Steps until Exit")
    ax2.grid(True, linestyle="--", alpha=0.6)
    ax2.legend()

    plt.tight_layout()
    plt.savefig(output_path, dpi=300)
    plt.close()
    return output_path


def plot_kill_chain_funnel(
    tactics: Dict[str, int],
    output_path: str = "data/processed/kill_chain_funnel.png",
) -> str:
    """Plot Cyber Kill Chain / ATT&CK tactics progression."""
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    order = [
        "Initial Access",
        "Execution",
        "Discovery",
        "Privilege Escalation",
        "Credential Access",
        "Command and Control",
        "Collection",
        "Defense Evasion",
    ]
    labels = [t for t in order if t in tactics]
    values = [tactics[t] for t in labels]

    if not values:
        return output_path

    fig, ax = plt.subplots(figsize=(9, 5))
    bars = ax.bar(labels, values, color="#3498db", edgecolor="#2980b9", width=0.6)
    plt.xticks(rotation=30, ha="right")
    ax.set_ylabel("Count of Captured Actions", fontweight="bold")
    ax.set_title("Cyber Kill Chain Progression of Captured Attacker Actions", fontsize=12, fontweight="bold")
    ax.grid(axis="y", linestyle="--", alpha=0.7)

    for bar in bars:
        h = bar.get_height()
        ax.annotate(
            f"{int(h)}",
            xy=(bar.get_x() + bar.get_width() / 2, h),
            xytext=(0, 3),
            textcoords="offset points",
            ha="center",
            va="bottom",
            fontweight="bold",
        )

    plt.tight_layout()
    plt.savefig(output_path, dpi=300)
    plt.close()
    return output_path
