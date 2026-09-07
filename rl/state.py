"""State representation and feature extraction for the Adaptive Honeypot RL environment.

Formulates attacker interactions into continuous observation vectors and
discretized states suitable for both Deep RL (DQN) and Tabular Q-Learning.
"""

from __future__ import annotations
import math
import re
import time
from typing import List, Tuple, Dict, Any
import numpy as np


STATE_DIM = 7

# Feature index constants
IDX_ATTACK_PHASE = 0
IDX_SESSION_LENGTH = 1
IDX_SOPHISTICATION = 2
IDX_COMMAND_DIVERSITY = 3
IDX_SUSPICION_LEVEL = 4
IDX_PAYLOAD_ATTEMPTED = 5
IDX_PRIVILEGE_LEVEL = 6


FINGERPRINTING_PATTERNS = [
    re.compile(r"cat\s+/proc/cpuinfo", re.IGNORECASE),
    re.compile(r"systemd-detect-virt", re.IGNORECASE),
    re.compile(r"dmesg", re.IGNORECASE),
    re.compile(r"lspci", re.IGNORECASE),
    re.compile(r"dmidecode", re.IGNORECASE),
    re.compile(r"/proc/vz", re.IGNORECASE),
    re.compile(r"/sys/class/dmi", re.IGNORECASE),
    re.compile(r"uname\s+-a", re.IGNORECASE),
]

PAYLOAD_PATTERNS = [
    re.compile(r"(curl|wget|fetch|tftp|nc|netcat)\s+", re.IGNORECASE),
    re.compile(r"base64\s+-d", re.IGNORECASE),
    re.compile(r"chmod\s+(\+x|755|777)", re.IGNORECASE),
    re.compile(r"\.(sh|elf|bin|py|pl)\b", re.IGNORECASE),
]

PRIV_ESC_PATTERNS = [
    re.compile(r"sudo\s+", re.IGNORECASE),
    re.compile(r"su\s+", re.IGNORECASE),
    re.compile(r"/etc/shadow", re.IGNORECASE),
    re.compile(r"find\s+.*-perm\s+", re.IGNORECASE),
    re.compile(r"pkexec", re.IGNORECASE),
    re.compile(r"crontab\s+", re.IGNORECASE),
]

DISCOVERY_PATTERNS = [
    re.compile(r"(ls|dir|find)\b", re.IGNORECASE),
    re.compile(r"(ps|top|htop)\b", re.IGNORECASE),
    re.compile(r"(netstat|ss|lsof|arp|route|ip\s+a)\b", re.IGNORECASE),
    re.compile(r"(cat|more|less|head|tail)\s+", re.IGNORECASE),
    re.compile(r"env\b", re.IGNORECASE),
]


class AttackerSessionState:
    """Tracks state and extracts multi-dimensional feature vectors across a session."""

    def __init__(self, session_id: str = "sess-01", max_len: int = 50):
        self.session_id = session_id
        self.max_len = max_len
        self.commands: List[str] = []
        self.timestamps: List[float] = []
        self.ttp_history: List[str] = []
        self.attack_phase: int = 0  # 0 to 5
        self.sophistication: float = 0.2
        self.suspicion: float = 0.0
        self.payload_attempted: bool = False
        self.is_root: bool = True
        self.fingerprint_probes: int = 0

    def record_action(self, command: str, timestamp: Optional[float] = None) -> None:
        """Update session tracker with newly observed attacker command."""
        t = timestamp if timestamp is not None else time.time()
        self.commands.append(command)
        self.timestamps.append(t)

        cmd_lower = command.strip().lower()

        # Check Fingerprinting Heuristics
        for pat in FINGERPRINTING_PATTERNS:
            if pat.search(cmd_lower):
                self.fingerprint_probes += 1
                self.suspicion = min(1.0, self.suspicion + 0.25)
                break

        # Check Ingress / Payload
        for pat in PAYLOAD_PATTERNS:
            if pat.search(cmd_lower):
                self.payload_attempted = True
                self.attack_phase = max(self.attack_phase, 5)
                break

        # Check Privilege Escalation
        for pat in PRIV_ESC_PATTERNS:
            if pat.search(cmd_lower):
                self.attack_phase = max(self.attack_phase, 3)
                break

        # Check Discovery
        for pat in DISCOVERY_PATTERNS:
            if pat.search(cmd_lower):
                self.attack_phase = max(self.attack_phase, 2)
                break

        # Check Attacker Sophistication Heuristic
        # Complex commands with pipes, flags, redirects indicate human/advanced actor
        complexity_score = 0.1
        if "|" in command:
            complexity_score += 0.25
        if ">" in command:
            complexity_score += 0.15
        if len(command.split()) > 3:
            complexity_score += 0.2
        if any(f in command for f in ["-", "--", "$", ";"]):
            complexity_score += 0.15

        # Update running sophistication (exponential moving average)
        self.sophistication = 0.8 * self.sophistication + 0.2 * min(1.0, complexity_score)

        # Decay suspicion slightly if they continue ordinary discovery
        if not any(pat.search(cmd_lower) for pat in FINGERPRINTING_PATTERNS):
            self.suspicion = max(0.0, self.suspicion - 0.02)

    def get_feature_vector(self) -> np.ndarray:
        """Returns continuous state vector of size 7 normalized in [0.0, 1.0]."""
        phase_norm = float(self.attack_phase) / 5.0
        length_norm = min(1.0, float(len(self.commands)) / float(self.max_len))

        unique_cmds = len(set(self.commands))
        diversity = float(unique_cmds) / max(1.0, float(len(self.commands)))

        features = np.array([
            phase_norm,
            length_norm,
            self.sophistication,
            diversity,
            self.suspicion,
            1.0 if self.payload_attempted else 0.0,
            1.0 if self.is_root else 0.0,
        ], dtype=np.float32)

        return features

    def get_discrete_state(self, bins: int = 4) -> int:
        """Discretizes continuous state into a single integer index for Tabular Q-learning.

        Uses:
        - attack_phase (6 values: 0..5)
        - session_length bucket (3 values: short, medium, long)
        - suspicion bucket (3 values: low, med, high)
        Total states = 6 * 3 * 3 = 54 discrete state states.
        """
        phase = min(5, max(0, self.attack_phase))

        cmd_count = len(self.commands)
        if cmd_count < 5:
            len_bucket = 0
        elif cmd_count < 20:
            len_bucket = 1
        else:
            len_bucket = 2

        if self.suspicion < 0.25:
            susp_bucket = 0
        elif self.suspicion < 0.65:
            susp_bucket = 1
        else:
            susp_bucket = 2

        state_idx = phase * 9 + len_bucket * 3 + susp_bucket
        return int(state_idx)
