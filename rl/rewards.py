"""Reward function formulation for the Adaptive Honeypot RL environment.

Encourages prolonged attacker engagement, acquisition of unique MITRE ATT&CK TTPs,
and payload capture while penalizing predictable honeypot fingerprinting and premature session termination.
"""

from __future__ import annotations
from typing import Dict, Any, List, Optional
from rl.actions import DeceptionAction


class RewardCalculator:
    """Computes step-level rewards and penalties for RL optimization."""

    def __init__(
        self,
        w_engagement: float = 1.0,
        w_new_ttp: float = 5.0,
        w_payload: float = 10.0,
        w_fingerprint_penalty: float = 8.0,
        w_early_exit_penalty: float = 10.0,
        w_staleness: float = 0.5,
    ):
        self.w_engagement = w_engagement
        self.w_new_ttp = w_new_ttp
        self.w_payload = w_payload
        self.w_fingerprint_penalty = w_fingerprint_penalty
        self.w_early_exit_penalty = w_early_exit_penalty
        self.w_staleness = w_staleness

    def compute_reward(
        self,
        command: str,
        action: int,
        is_new_ttp: bool,
        is_payload: bool,
        suspicion_delta: float,
        session_length: int,
        is_terminated: bool,
        is_repetitive: bool = False,
    ) -> float:
        """Calculate the scalar reward for the transition."""
        reward = 0.0

        # Base engagement reward for ongoing interaction
        reward += self.w_engagement * 1.0

        # High reward for uncovering new attacker TTPs
        if is_new_ttp:
            reward += self.w_new_ttp

        # High reward for enticing attacker to upload/download payload
        if is_payload:
            reward += self.w_payload

        # Penalize increase in attacker suspicion (honeypot detection)
        if suspicion_delta > 0:
            reward -= self.w_fingerprint_penalty * suspicion_delta

        # Tactical Deception Synergies (Contextual Alignment Bonuses)
        cmd_lower = command.lower()
        if any(w in cmd_lower for w in ["sudo", "su", "shadow", "passwd"]):
            if action == DeceptionAction.ELEVATION_MOCK:
                reward += 3.0  # Successfully baited privilege escalation
        elif any(w in cmd_lower for w in ["ls", "find", "cat", "grep", "dir"]):
            if action in (DeceptionAction.DECOY_INJECTION, DeceptionAction.BREADCRUMB_BAITING):
                reward += 2.5  # Successfully placed lure in exploratory path
        elif any(w in cmd_lower for w in ["cpuinfo", "uname", "virt", "dmesg", "uptime"]):
            if action in (DeceptionAction.REALISTIC_ERROR, DeceptionAction.DELAY_TARPIT):
                reward += 2.0  # Successfully masked honeypot fingerprint traits

        # Penalize repetitiveness or stalling
        if is_repetitive:
            reward -= self.w_staleness

        # Severe penalty for premature termination
        if is_terminated and session_length < 4:
            reward -= self.w_early_exit_penalty

        return float(reward)
