"""Deception Action Space for Adaptive Honeypot.

Defines the discrete action set available to the Reinforcement Learning agent,
describing the semantics and purpose of each deceptive countermeasure.
"""

from enum import IntEnum
from typing import Dict, List, Any


class DeceptionAction(IntEnum):
    STATIC_DEFAULT = 0
    DELAY_TARPIT = 1
    DECOY_INJECTION = 2
    ELEVATION_MOCK = 3
    BREADCRUMB_BAITING = 4
    REALISTIC_ERROR = 5
    DECEPTIVE_SERVICE = 6


ACTION_METADATA: Dict[int, Dict[str, Any]] = {
    DeceptionAction.STATIC_DEFAULT: {
        "name": "Static Default",
        "description": "Standard deterministic honeypot response without adaptation (baseline).",
        "category": "Baseline",
    },
    DeceptionAction.DELAY_TARPIT: {
        "name": "Delay Tarpitting",
        "description": "Inject dynamic latency and jitter to slow down brute-force tools and mimic congested servers.",
        "category": "Traffic Shaping",
    },
    DeceptionAction.DECOY_INJECTION: {
        "name": "Decoy Injection",
        "description": "Plant synthetic high-value credentials (.aws/credentials, .env, id_rsa) in the active path.",
        "category": "Honey-token",
    },
    DeceptionAction.ELEVATION_MOCK: {
        "name": "Privilege Elevation Mock",
        "description": "Expose simulated misconfigurations (sudo rules, SUID hints) to bait privilege escalation TTPs.",
        "category": "Privilege Deception",
    },
    DeceptionAction.BREADCRUMB_BAITING: {
        "name": "Breadcrumb Baiting",
        "description": "Plant enticing historical clues (.bash_history, /etc/hosts) leading to deeper decoy environments.",
        "category": "Strategic Lure",
    },
    DeceptionAction.REALISTIC_ERROR: {
        "name": "Realistic Edge-Case Noise",
        "description": "Inject realistic system errors, warnings, and environment noise to break honeypot fingerprinting.",
        "category": "Fingerprint Evasion",
    },
    DeceptionAction.DECEPTIVE_SERVICE: {
        "name": "Deceptive Service Simulation",
        "description": "Simulate running high-value background services (Redis, PostgreSQL, Docker) in process and port lists.",
        "category": "Service Emulation",
    },
}

NUM_ACTIONS = len(DeceptionAction)


def get_action_name(action: int) -> str:
    """Return human-readable action name."""
    try:
        return ACTION_METADATA[DeceptionAction(action)]["name"]
    except Exception:
        return f"Unknown Action ({action})"


def get_all_action_names() -> List[str]:
    """Return all action names."""
    return [ACTION_METADATA[a]["name"] for a in DeceptionAction]
