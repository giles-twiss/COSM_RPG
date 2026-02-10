"""
AgentConditions: External agent state managed by environment.

Represents survival metrics and game-specific properties that evolve
deterministically through environment processing.
"""

from dataclasses import dataclass, field
from typing import Dict, Optional


@dataclass
class AgentConditions:
    """
    External agent state managed by environment.
    
    This is the "objective" state that the environment controls,
    separate from the agent's internal model of reality.
    """
    lifepoints: float = 1000.0  # Primary survival metric
    game_properties: Dict = field(default_factory=dict)  # Game-specific attributes
    visibility_rules: Dict = field(default_factory=dict)  # What agent can observe
    
    def __post_init__(self):
        """Initialize default game properties if needed."""
        if not self.game_properties:
            # Default RPG-style properties (for backward compatibility)
            self.game_properties = {
                'hp': self.lifepoints,  # Alias for backward compatibility
                'max_hp': self.lifepoints,
                'ep': 3.0,  # Energy points
                'max_ep': 3.0,
                'level': 1,
                'xp': 0.0,
            }
        else:
            # Sync lifepoints with hp if hp exists
            if 'hp' in self.game_properties:
                self.lifepoints = self.game_properties['hp']
    
    def update(self, action_results: Dict, resource_transfers: Dict) -> None:
        """
        Process condition changes from interactions.
        
        Args:
            action_results: Results from environment processing action
            resource_transfers: Direct lifepoint transfers from other agents
        """
        # Update lifepoints from action results
        lifepoint_change = action_results.get('lifepoint_change', 0.0)
        self.lifepoints += lifepoint_change
        
        # Add resource transfers
        self.lifepoints += sum(resource_transfers.values())
        
        # Ensure lifepoints don't go negative (agent dies at 0)
        if self.lifepoints < 0:
            self.lifepoints = 0
        
        # Update game-specific properties
        for property_key, change in action_results.items():
            if property_key in self.game_properties:
                if isinstance(self.game_properties[property_key], (int, float)):
                    self.game_properties[property_key] += change
                else:
                    self.game_properties[property_key] = change
        
        # Sync hp with lifepoints
        if 'hp' in self.game_properties:
            self.game_properties['hp'] = self.lifepoints
        if 'max_hp' in self.game_properties:
            if self.lifepoints > self.game_properties['max_hp']:
                self.game_properties['max_hp'] = self.lifepoints
    
    def get_visible_state(self) -> Dict:
        """
        Return filtered view of conditions based on visibility rules.
        
        Agents may not have full visibility into their own state,
        creating information asymmetry.
        """
        visible = {}
        
        # Always visible
        visible['lifepoints'] = self.lifepoints
        
        # Filter game properties by visibility rules
        for key, value in self.game_properties.items():
            if self.visibility_rules.get(key, True):  # Default: visible
                visible[key] = value
        
        return visible
    
    def is_alive(self) -> bool:
        """Check if agent is still alive (has lifepoints)."""
        return self.lifepoints > 0
    
    def get_survival_ratio(self) -> float:
        """Get ratio of current lifepoints to maximum (0.0 to 1.0)."""
        max_lp = self.game_properties.get('max_hp', self.lifepoints)
        if max_lp <= 0:
            return 0.0
        return min(1.0, self.lifepoints / max_lp)
    
    def to_dict(self) -> Dict:
        """Serialize conditions to dictionary."""
        return {
            'lifepoints': self.lifepoints,
            'game_properties': self.game_properties,
            'visibility_rules': self.visibility_rules,
            'is_alive': self.is_alive(),
            'survival_ratio': self.get_survival_ratio()
        }

