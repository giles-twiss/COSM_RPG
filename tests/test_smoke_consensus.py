"""
Smoke Test: COSM consensus mode minimal run.

Goal: finish in seconds and validate core wiring:
- agent creation
- stimulus generation
- async decide_actions() produces AgentAction list
- reality function processes one timestep without crashing
- global monitor processes one timestep without crashing

This intentionally avoids any OpenAI consensus checking by setting
`consensus_check_start_round` higher than `max_rounds`.
"""

import asyncio
import os
import sys

# Add COSM_RPG directory to path for imports
cosm_rpg_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, cosm_rpg_dir)

# Also add parent directory for legacy imports used by adapters
parent_dir = os.path.abspath(os.path.join(cosm_rpg_dir, ".."))
sys.path.insert(0, parent_dir)

from cosm.applications.debate_consensus import create_consensus_cosm
from cosm.core.agent_action import AgentAction


async def smoke_test_consensus_one_timestep() -> None:
    config = {
        "simulation": {
            "problem": "Smoke test problem: validate consensus mode plumbing.",
            # Keep runtime tiny
            "max_rounds": 1,
            # Ensure we never call _check_consensus() (OpenAI) during smoke test
            "consensus_check_start_round": 9999,
            "consensus_threshold": 0.99,
        },
        "agents": {
            "num_agents": 3,
            "agent_configs": [
                {"name": "SmokeAgent1", "personality": "The Pragmatist"},
                {"name": "SmokeAgent2", "personality": "The Visionary"},
                {"name": "SmokeAgent3", "personality": "The Analyst"},
            ],
        },
        "network_topology": "fully_connected",
        "network_params": {},
    }

    cosm = await create_consensus_cosm(config=config, socketio_instance=None, stop_flag=None)

    # One timestep via execution engine
    timestep_result = await cosm.execution_engine.process_timestep(
        cosm.environment, cosm.agents, cosm.network
    )
    assert timestep_result is not None

    # Verify stimuli were delivered and actions look sane
    for agent in cosm.agents:
        assert agent.current_stimulus is not None, "agent should receive stimulus"
        actions = getattr(agent, "last_actions", None)
        if actions is None:
            # execution engine may not persist them; fall back to direct decision check
            actions = await agent.decide_actions()
        assert isinstance(actions, list), "decide_actions should return a list"
        if actions:
            assert all(isinstance(a, AgentAction) for a in actions)

    # Monitor should not crash
    from cosm.core.cosm_state import COSMState

    report = cosm.global_monitor.process_timestep(COSMState.from_cosm(cosm))
    # GlobalMonitor returns a MonitoringReport dataclass
    assert hasattr(report, "population_metrics")


def main() -> int:
    asyncio.run(smoke_test_consensus_one_timestep())
    print("PASS: smoke_test_consensus_one_timestep")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())


