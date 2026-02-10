"""
TimeStepResult: Result from processing a single timestep.
"""

from dataclasses import dataclass
from typing import Dict, List

from cosm.core.agent_action import AgentMessage
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from cosm.core.environment import AgentStimulus
    from cosm.core.agent_conditions import AgentConditions


@dataclass
class TimeStepResult:
    """Result from processing one timestep."""
    timestep: int
    environment_state: Dict
    agent_stimuli: Dict[str, 'AgentStimulus']  # agent_id -> stimulus
    routed_messages: Dict[str, List[AgentMessage]]  # agent_id -> messages
    agent_conditions: Dict[str, 'AgentConditions']  # agent_id -> conditions
    
    def to_dict(self) -> Dict:
        """Serialize to dictionary."""
        return {
            'timestep': self.timestep,
            'environment_state': self.environment_state,
            'agent_stimuli': {
                agent_id: {
                    'observable_state': stimulus.observable_state,
                    'message_count': len(stimulus.messages)
                }
                for agent_id, stimulus in self.agent_stimuli.items()
            },
            'routed_messages': {
                agent_id: len(messages)
                for agent_id, messages in self.routed_messages.items()
            },
            'agent_conditions': {
                agent_id: conditions.to_dict()
                for agent_id, conditions in self.agent_conditions.items()
            }
        }

