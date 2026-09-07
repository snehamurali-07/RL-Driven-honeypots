"""Unit tests for Static Baseline, Q-Learning, and DQN Agents."""

import os
import tempfile
import numpy as np
import pytest
import torch

from rl.agent import StaticBaselineAgent, QLearningAgent, DQNAgent
from rl.state import STATE_DIM
from rl.actions import NUM_ACTIONS


def test_static_agent():
    agent = StaticBaselineAgent(action=0)
    assert agent.select_action([0.1] * STATE_DIM) == 0


def test_q_learning_agent_update_and_save():
    agent = QLearningAgent(num_states=20, num_actions=NUM_ACTIONS)
    s = 2
    a = 1
    r = 5.0
    s_next = 3
    done = False

    td_error = agent.update(s, a, r, s_next, done)
    assert agent.q_table[s, a] > 0.0

    # Save and reload
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp_file = os.path.join(tmpdir, "q_table.pkl")
        agent.save(tmp_file)
        assert os.path.exists(tmp_file)

        new_agent = QLearningAgent(num_states=20, num_actions=NUM_ACTIONS)
        new_agent.load(tmp_file)
        assert np.allclose(agent.q_table, new_agent.q_table)


def test_dqn_agent_step_and_train():
    agent = DQNAgent(state_dim=STATE_DIM, action_dim=NUM_ACTIONS, batch_size=4)
    dummy_state = np.random.rand(STATE_DIM).astype(np.float32)

    action = agent.select_action(dummy_state, explore=False)
    assert 0 <= action < NUM_ACTIONS

    # Feed transitions
    for _ in range(10):
        s1 = np.random.rand(STATE_DIM).astype(np.float32)
        s2 = np.random.rand(STATE_DIM).astype(np.float32)
        agent.store_transition(s1, 0, 1.0, s2, False)

    loss = agent.update()
    assert loss is not None
    assert loss >= 0.0

    with tempfile.TemporaryDirectory() as tmpdir:
        tmp_file = os.path.join(tmpdir, "dqn.pt")
        agent.save(tmp_file)
        assert os.path.exists(tmp_file)

        new_agent = DQNAgent(state_dim=STATE_DIM, action_dim=NUM_ACTIONS)
        new_agent.load(tmp_file)
        assert new_agent.step_count == agent.step_count
