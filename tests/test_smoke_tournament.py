"""
Smoke Test: COSM tournament mode minimal run (no LLM).

Goal: finish in seconds and validate:
- bracket building
- 1v1 debate COSM creation + execution
- tournament orchestration returns a final_winner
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


async def smoke_test_tournament_minimal() -> None:
    from cosm.applications.agent_factory import create_cosm_agents
    from cosm.applications.debate_tournament import build_bracket_structure, run_tournament_cosm

    agents = create_cosm_agents(
        config={
            "agents": {
                "num_agents": 2,
                "agent_configs": [
                    {"name": "TournamentAgent1", "personality": "The Pragmatist"},
                    {"name": "TournamentAgent2", "personality": "The Visionary"},
                ],
            }
        },
        initialize_network=False,
        initialize_relationships=False,
    )

    bracket = build_bracket_structure(agents)
    assert bracket and bracket[0] and len(bracket[0]) == 1

    results = await run_tournament_cosm(
        agents=agents,
        problem="Smoke test tournament problem.",
        bracket=bracket,
        max_rounds_per_debate=1,
        socketio_instance=None,
        stop_flag=None,
    )

    assert isinstance(results, dict)
    assert results.get("final_winner") is not None
    assert results.get("rounds"), "tournament should have at least one round result"


def main() -> int:
    asyncio.run(smoke_test_tournament_minimal())
    print("PASS: smoke_test_tournament_minimal")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())


