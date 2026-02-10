"""
AgentAction: Complete specification of agent decision.

Represents both environment-directed actions and agent-to-agent communications.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional


@dataclass
class AgentMessage:
    """Message between agents."""
    sender_id: str
    receiver_id: str
    content: str
    message_type: str = "communication"  # "communication", "knowledge_share", "resource_transfer"
    size: int = 1  # Message size for bandwidth calculations
    metadata: Dict = field(default_factory=dict)
    
    def to_dict(self) -> Dict:
        """Serialize message to dictionary."""
        return {
            'sender_id': self.sender_id,
            'receiver_id': self.receiver_id,
            'content': self.content,
            'message_type': self.message_type,
            'size': self.size,
            'metadata': self.metadata
        }


@dataclass
class AgentAction:
    """
    Complete specification of agent decision.
    
    Combines environment interactions (game actions) with agent communications
    and resource transfers.
    """
    agent_id: str
    action_type: str  # "argue", "probe", "support", "defend", "undermine", "synthesize", etc.
    action_parameters: Dict  # Action-specific parameters
    
    # Resource commitment
    lifepoints_investment: float = 0.0  # Resources committed to this action
    
    # Agent communications
    messages: List[AgentMessage] = field(default_factory=list)  # Outgoing communications
    target_agents: List[str] = field(default_factory=list)  # Message recipients
    
    # Resource transfers
    resource_transfers: Dict[str, float] = field(default_factory=dict)  # {agent_id: lifepoints}
    
    # Metadata
    reasoning_trace: Optional[str] = None  # How agent decided on this action
    expected_outcome: Optional[Dict] = None  # Agent's prediction of results
    
    def __post_init__(self):
        """Validate action structure."""
        if not self.agent_id:
            raise ValueError("agent_id is required")
        if not self.action_type:
            raise ValueError("action_type is required")
        
        # Ensure target_agents matches message receivers
        message_receivers = {msg.receiver_id for msg in self.messages}
        if self.target_agents and set(self.target_agents) != message_receivers:
            # Auto-sync if possible
            if not self.target_agents:
                self.target_agents = list(message_receivers)
    
    def get_total_resource_commitment(self) -> float:
        """Calculate total resources committed (investment + transfers)."""
        return self.lifepoints_investment + sum(self.resource_transfers.values())
    
    def to_dict(self) -> Dict:
        """Serialize action to dictionary."""
        return {
            'agent_id': self.agent_id,
            'action_type': self.action_type,
            'action_parameters': self.action_parameters,
            'lifepoints_investment': self.lifepoints_investment,
            'messages': [
                {
                    'sender_id': msg.sender_id,
                    'receiver_id': msg.receiver_id,
                    'content': msg.content,
                    'message_type': msg.message_type,
                    'size': msg.size,
                    'metadata': msg.metadata
                }
                for msg in self.messages
            ],
            'target_agents': self.target_agents,
            'resource_transfers': self.resource_transfers,
            'reasoning_trace': self.reasoning_trace,
            'expected_outcome': self.expected_outcome
        }

