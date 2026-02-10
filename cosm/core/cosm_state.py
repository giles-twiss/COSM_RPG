"""
COSMState: Container for complete COSM system state.
"""

from typing import Dict, List
from dataclasses import dataclass

from cosm.core.agent import Agent


@dataclass
class COSMState:
    """Complete state of a COSM at a point in time."""
    timestep: int
    environment_state: Dict
    agent_states: Dict[str, Dict]  # agent_id -> agent state
    network_metrics: Dict
    resource_distribution: Dict[str, float]  # agent_id -> lifepoints
    
    @classmethod
    def from_cosm(cls, cosm: 'COSM') -> 'COSMState':
        """Create state from COSM instance."""
        return cls(
            timestep=cosm.execution_engine.current_timestep,
            environment_state=cosm.environment.get_state(),
            agent_states={
                agent.agent_id: agent._get_state()
                for agent in cosm.agents
            },
            network_metrics=cosm.network.get_metrics().__dict__,
            resource_distribution={
                agent.agent_id: agent.conditions.lifepoints
                for agent in cosm.agents
            }
        )

