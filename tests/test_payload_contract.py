"""
Payload Contract Smoke Test (no LLM).

Validates that visualization payload generation is import-safe and produces the
shape expected by the legacy frontend: {round, nodes, links, battle_log}.
"""

import os
import sys

# Add repo root + COSM_RPG for imports
repo_root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, repo_root)

cosm_rpg_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, cosm_rpg_dir)


def test_build_round_payload_shape() -> None:
    from cosm.applications.agent_factory import create_cosm_agents
    from utils.viz_payload import build_round_payload

    agents = create_cosm_agents(
        config={
            "agents": {
                "num_agents": 3,
                "agent_configs": [
                    {"name": "PayloadAgent1", "personality": "The Pragmatist"},
                    {"name": "PayloadAgent2", "personality": "The Visionary"},
                    {"name": "PayloadAgent3", "personality": "The Analyst"},
                ],
            }
        },
        initialize_network=False,
        initialize_relationships=False,
    )

    payload = build_round_payload(
        round_num=1,
        agents=agents,
        combat_log=[],
        llm_scoring=False,
        llm_coloring=False,
    )

    assert isinstance(payload, dict)
    assert payload.get("round") == 1
    assert isinstance(payload.get("nodes"), list)
    assert isinstance(payload.get("links"), list)
    assert isinstance(payload.get("battle_log"), list)
    assert len(payload["nodes"]) == 3


def main() -> int:
    test_build_round_payload_shape()
    print("PASS: test_build_round_payload_shape")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())


