"""Unit tests for the Gymnasium HoneypotEnv and State Extractor."""

import numpy as np
import pytest

from rl.environment import HoneypotEnv
from rl.state import AttackerSessionState, STATE_DIM
from rl.actions import NUM_ACTIONS


def test_session_state_features():
    tracker = AttackerSessionState(session_id="test-01", max_len=30)
    tracker.record_action("uname -a")
    tracker.record_action("whoami")
    tracker.record_action("sudo -l")

    vec = tracker.get_feature_vector()
    assert isinstance(vec, np.ndarray)
    assert vec.shape == (STATE_DIM,)
    assert (vec >= 0.0).all() and (vec <= 1.0).all()

    disc = tracker.get_discrete_state()
    assert isinstance(disc, int)
    assert 0 <= disc < 60


def test_fingerprint_detection_in_state():
    tracker = AttackerSessionState()
    initial_suspicion = tracker.suspicion
    tracker.record_action("cat /proc/cpuinfo")
    assert tracker.suspicion > initial_suspicion
    assert tracker.fingerprint_probes >= 1


def test_gym_environment_lifecycle():
    env = HoneypotEnv(max_steps=10)
    obs, info = env.reset()

    assert obs.shape == (STATE_DIM,)
    assert "attacker_profile" in info
    assert "discrete_state" in info

    for _ in range(5):
        action = env.action_space.sample()
        obs, reward, terminated, truncated, step_info = env.step(action)
        assert obs.shape == (STATE_DIM,)
        assert isinstance(reward, float)
        assert isinstance(terminated, bool)
        assert isinstance(truncated, bool)
        assert "last_command" in step_info
        if terminated or truncated:
            break
