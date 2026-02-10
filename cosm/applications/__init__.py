"""
COSM Applications: Domain-specific implementations.

This package contains application-specific implementations that use the COSM framework,
including agent factories, reality functions, and game mode implementations.
"""

from cosm.applications.agent_factory import (
    create_cosm_agents,
    create_network_for_agents
)
from cosm.applications.debate_consensus import (
    create_consensus_cosm,
    run_consensus_cosm
)
from cosm.applications.debate_tournament import (
    run_tournament_cosm
)
from cosm.applications.intelligence_assessment import (
    assess_cosm_agent_on_problem_async,
    run_intelligence_test_for_cosm_agent
)
from cosm.applications.experiment_round_robin import (
    run_round_robin_experiment_cosm
)
from cosm.applications.experiment_collaboration import (
    run_collaboration_experiment_cosm
)
from cosm.applications.experiment_tournament import (
    run_tournament_experiment_cosm
)
from cosm.applications.backend_integration import (
    get_experiment_function,
    run_experiment_in_thread
)

__all__ = [
    'create_cosm_agents',
    'create_network_for_agents',
    'create_consensus_cosm',
    'run_consensus_cosm',
    'run_tournament_cosm',
    'assess_cosm_agent_on_problem_async',
    'run_intelligence_test_for_cosm_agent',
    'run_round_robin_experiment_cosm',
    'run_collaboration_experiment_cosm',
    'run_tournament_experiment_cosm',
    'get_experiment_function',
    'run_experiment_in_thread'
]
