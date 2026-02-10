"""
Environment: Maintains authoritative state and processes agent interactions.

The environment maintains authoritative state and processes agent interactions
through a user-defined reality function. It generates asymmetric/filtered
observations for each agent based on their capabilities, creating natural
information asymmetry.
"""

from typing import Dict, List, Callable, Optional
from dataclasses import dataclass, field

from cosm.core.agent import Agent
from cosm.core.agent_action import AgentAction, AgentMessage


@dataclass
class AgentStimulus:
    """Stimulus from environment to agent."""
    agent_id: str
    observable_state: Dict  # Filtered view of environment state
    messages: List[AgentMessage] = field(default_factory=list)  # Incoming messages
    action_results: Dict = field(default_factory=dict)  # Results from agent's previous actions


RealityFunction = Callable[[Dict, List[AgentAction]], Dict]


@dataclass
class EnvironmentState:
    """Snapshot of environment state at a point in time."""
    timestep: int
    state: Dict
    processed_actions: List[AgentAction]
    resource_transfers: Dict[str, float]  # {agent_id: net_change}


class Environment:
    """
    Maintains authoritative state and processes agent interactions.
    
    The environment:
    - Maintains authoritative state
    - Processes agent actions through reality function
    - Generates filtered observations for each agent
    - Tracks resource flows and causality
    """
    
    def __init__(
        self,
        reality_function: RealityFunction,
        initial_state: Dict,
        agent_observation_rules: Dict[str, Dict]
    ):
        """
        Initialize environment.
        
        Args:
            reality_function: Function that processes actions and returns new state
            initial_state: Initial environment state
            agent_observation_rules: Per-agent rules for what they can observe
        """
        self.state = initial_state.copy()
        self.reality_function = reality_function
        self.agent_observation_rules = agent_observation_rules
        
        # State history
        self.state_history: List[EnvironmentState] = []
        
        # Tracking
        self.interaction_ledger: List[Dict] = []  # All processed interactions
        self.resource_transfer_ledger: List[Dict] = []  # All lifepoint movements
        self.timestep = 0
    
    def process_interactions(
        self,
        agent_actions: List[AgentAction]
    ) -> Dict[str, AgentStimulus]:
        """
        Process agent decisions and generate personalized stimuli.
        
        Args:
            agent_actions: List of actions from all agents
            
        Returns:
            Dictionary mapping agent_id to their personalized stimulus
        """
        # Apply reality function to get new state
        new_state = self.reality_function(
            current_state=self.state,
            interactions=agent_actions
        )
        
        # Record state change
        previous_state = self.state
        self.state = new_state
        self.timestep += 1
        
        self.state_history.append(EnvironmentState(
            timestep=self.timestep,
            state=new_state.copy(),
            processed_actions=agent_actions.copy(),
            resource_transfers={}
        ))
        
        # Process each action to get results
        action_results = {}
        for action in agent_actions:
            results = self._process_action(action, previous_state, new_state)
            action_results[action.agent_id] = results
            
            # Record in ledger
            self.interaction_ledger.append({
                'timestep': self.timestep,
                'agent_id': action.agent_id,
                'action_type': action.action_type,
                'results': results
            })
        
        # Generate agent-specific stimuli
        stimuli = {}
        for agent_id, rules in self.agent_observation_rules.items():
            stimuli[agent_id] = self._generate_stimulus(
                agent_id=agent_id,
                new_state=new_state,
                observation_rules=rules,
                action_results=action_results.get(agent_id, {}),
                messages=[]  # Messages will be added by network routing
            )
        
        return stimuli
    
    def generate_stimuli(self, agents: List[Agent]) -> Dict[str, AgentStimulus]:
        """
        Generate initial stimuli for agents (before they decide actions).
        
        Phase 5: Enhanced to include problem, other agents, round, objective_progress.
        
        Args:
            agents: List of agents
            
        Returns:
            Dictionary mapping agent_id to stimulus
        """
        stimuli = {}
        env_state = self.state
        
        # Build agent lookup for other agents info
        agent_lookup = {agent.agent_id: agent for agent in agents}
        
        for agent in agents:
            rules = self.agent_observation_rules.get(agent.agent_id, {})
            
            # Build observable state based on rules
            observable_state = {}
            
            # Problem (if allowed)
            if rules.get('problem', False):
                observable_state['problem'] = env_state.get('problem', '')
            
            # Round (if allowed)
            if rules.get('round', False):
                observable_state['round'] = env_state.get('round', 0)
            
            # Objective progress (if allowed)
            if rules.get('objective_progress', False):
                observable_state['objective_progress'] = env_state.get('objective_progress', 0.0)
            
            # Other agents (if allowed)
            if rules.get('agents', False):
                other_agents_list = []
                for other_agent in agents:
                    if other_agent.agent_id != agent.agent_id:
                        other_agent_data = {
                            'name': other_agent.name,
                            'agent_id': other_agent.agent_id,
                            'hp': other_agent.conditions.game_properties.get('hp', 0),
                            'max_hp': other_agent.conditions.game_properties.get('max_hp', 100),
                            'ep': other_agent.conditions.game_properties.get('ep', 0),
                            'max_ep': other_agent.conditions.game_properties.get('max_ep', 3),
                            'status_effects': other_agent.conditions.game_properties.get('status_effects', []),
                            'influence': other_agent.conditions.game_properties.get('influence', 20.0)
                        }
                        other_agents_list.append(other_agent_data)
                observable_state['other_agents'] = other_agents_list
            
            # Solutions (if allowed)
            if rules.get('solutions', False):
                observable_state['solutions'] = env_state.get('solutions', {})
            
            # Combat log (if allowed)
            if rules.get('combat_log', False):
                # Include recent combat log entries (last 10)
                combat_log = env_state.get('combat_log', [])
                observable_state['combat_log'] = combat_log[-10:] if len(combat_log) > 10 else combat_log
            
            # Store agents in observable state for agent access
            if '_agents' in env_state:
                observable_state['_agents'] = env_state['_agents']
            
            stimuli[agent.agent_id] = AgentStimulus(
                agent_id=agent.agent_id,
                observable_state=observable_state,
                action_results={},
                messages=[]
            )
        
        return stimuli
    
    def _process_action(
        self,
        action: AgentAction,
        previous_state: Dict,
        new_state: Dict
    ) -> Dict:
        """
        Process individual action and return results.
        
        This is a helper that extracts action-specific results.
        The actual state transformation is done by reality_function.
        """
        # Extract action results from state change
        # This will be enhanced when we integrate game mechanics
        results = {
            'action_type': action.action_type,
            'lifepoint_change': 0.0,  # Will be calculated by reality function
            'new_information': {},
            'status_effects': [],
            'success': True
        }
        
        # Reality function should populate these in new_state
        if 'action_results' in new_state:
            action_specific = new_state['action_results'].get(action.agent_id, {})
            results.update(action_specific)
        
        return results
    
    def _generate_stimulus(
        self,
        agent_id: str,
        new_state: Dict,
        observation_rules: Dict,
        action_results: Dict,
        messages: List[AgentMessage]
    ) -> AgentStimulus:
        """
        Generate personalized stimulus for an agent.
        
        Filters state based on observation rules to create information asymmetry.
        """
        # Filter state based on observation rules
        observable_state = {}
        
        # Default: agent can see everything unless restricted
        if not observation_rules:
            observable_state = new_state.copy()
        else:
            # Apply filters
            for key, value in new_state.items():
                # Skip internal tracking
                if key in ['action_results', 'internal_tracking']:
                    continue
                
                # Check if agent can observe this
                if observation_rules.get(key, True):  # Default: visible
                    observable_state[key] = value
        
        return AgentStimulus(
            agent_id=agent_id,
            observable_state=observable_state,
            messages=messages,
            action_results=action_results
        )
    
    def get_action_results(self, action: AgentAction) -> Dict:
        """Get results for a specific action (for updating agent conditions)."""
        # Find in interaction ledger
        for entry in reversed(self.interaction_ledger):
            if (entry['agent_id'] == action.agent_id and 
                entry['action_type'] == action.action_type):
                return entry.get('results', {})
        return {}
    
    def get_state(self) -> Dict:
        """Get current environment state."""
        return self.state.copy()
    
    def get_state_history(self) -> List[EnvironmentState]:
        """Get complete state history."""
        return self.state_history.copy()

