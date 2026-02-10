"""
COSMAgent: Wrapper to use COSM as an atomic agent.

Phase 15: Enables fractal composability by allowing COSMs to be used as agents
in larger COSM structures. This enables hierarchical COSM compositions.
"""

from typing import Dict, List, Optional, Any, TYPE_CHECKING, Callable
from dataclasses import dataclass, field

from cosm.core.agent import Agent
from cosm.core.agent_action import AgentAction, AgentMessage
from cosm.core.agent_conditions import AgentConditions
from cosm.core.cosm import COSM, COSMResult

if TYPE_CHECKING:
    from cosm.core.environment import AgentStimulus


@dataclass
class ActionMapping:
    """Configuration for mapping COSM output to parent actions."""
    cosm_output_type: str  # Type of COSM output (e.g., 'solution', 'decision')
    parent_action_type: str  # Parent action type to use
    parameter_mapping: Dict[str, str] = field(default_factory=dict)  # COSM param -> parent param
    resource_mapping: Optional[str] = None  # How to map resources


@dataclass
class StateMapping:
    """Configuration for mapping parent observations to COSM state."""
    parent_observation_key: str  # Key in parent observation
    cosm_state_key: str  # Key in COSM state
    transformation: Optional[Callable] = None  # Optional transformation function


class COSMAgent(Agent):
    """
    Wrapper to use a COSM instance as an atomic agent.
    
    Phase 15: Enables hierarchical COSM compositions by allowing COSMs to
    participate as single agents in parent COSM environments.
    
    The COSMAgent:
    - Wraps a COSM instance
    - Implements the Agent interface
    - Translates COSM output to parent actions
    - Maps parent observations to COSM state
    - Propagates survival mechanisms
    """
    
    def __init__(
        self,
        agent_id: str,
        cosm_instance: COSM,
        personality: Optional[Dict] = None,
        initial_conditions: Optional[Dict] = None,
        action_mapping: Optional[Dict[str, ActionMapping]] = None,
        state_mapping: Optional[List[StateMapping]] = None,
        resource_distribution_strategy: str = "equal"  # "equal", "weighted", "pooled"
    ):
        """
        Initialize COSM agent wrapper.
        
        Phase 15.1: Basic COSM-as-agent interface.
        
        Args:
            agent_id: Unique identifier for this agent
            cosm_instance: COSM instance to wrap
            personality: Agent personality (derived from COSM if None)
            initial_conditions: Initial conditions for parent agent
            action_mapping: Mapping from COSM output types to parent action types
            state_mapping: Mapping from parent observations to COSM state
            resource_distribution_strategy: How to distribute parent resources to COSM agents
        """
        # Initialize parent Agent class with minimal config
        # We'll override most methods to delegate to COSM
        if personality is None:
            personality = {
                'name': f'COSM Agent {agent_id}',
                'type': 'cosm_agent',
                'cosm_id': agent_id
            }
        
        if initial_conditions is None:
            initial_conditions = {}
        
        super().__init__(
            agent_id=agent_id,
            personality=personality,
            initial_conditions=initial_conditions,
            allowed_actions=['cosm_action'],  # COSM produces its own action types
            observation_permissions={}  # Will be set based on parent
        )
        
        # Store COSM instance
        self.cosm = cosm_instance
        self.cosm_id = agent_id
        
        # Phase 15.2: Action mapping configuration
        self.action_mapping = action_mapping or self._default_action_mapping()
        
        # Phase 15.3: State mapping configuration
        self.state_mapping = state_mapping or self._default_state_mapping()
        
        # Phase 15.4: Resource distribution
        self.resource_distribution_strategy = resource_distribution_strategy
        
        # Internal state
        self.cosm_output_cache: Optional[Dict] = None
        self.last_cosm_timestep: int = 0
        self.parent_context: Dict = {}
        
        # Override agent conditions to track parent lifepoints
        self.parent_lifepoints = initial_conditions.get('lifepoints', 1000.0)
        self.conditions = AgentConditions(
            lifepoints=self.parent_lifepoints,
            game_properties=initial_conditions.get('game_properties', {}),
            visibility_rules=initial_conditions.get('visibility_rules', {})
        )
    
    def _default_action_mapping(self) -> Dict[str, ActionMapping]:
        """Default action mapping from COSM output to parent actions."""
        return {
            'solution': ActionMapping(
                cosm_output_type='solution',
                parent_action_type='synthesize',
                parameter_mapping={'solution': 'current_solution_view'}
            ),
            'decision': ActionMapping(
                cosm_output_type='decision',
                parent_action_type='argue',
                parameter_mapping={'decision': 'reasoning'}
            ),
            'consensus': ActionMapping(
                cosm_output_type='consensus',
                parent_action_type='support',
                parameter_mapping={'consensus': 'reasoning'}
            )
        }
    
    def _default_state_mapping(self) -> List[StateMapping]:
        """Default state mapping from parent observations to COSM state."""
        return [
            StateMapping('problem', 'problem'),
            StateMapping('context', 'context'),
            StateMapping('round', 'round'),
            StateMapping('timestep', 'timestep')
        ]
    
    def receive_stimulus(self, stimulus: 'AgentStimulus') -> None:
        """
        Process environmental feedback and update COSM state.
        
        Phase 15.3: Maps parent observations to COSM state.
        
        Args:
            stimulus: Stimulus from parent environment
        """
        # Update parent context
        self.parent_context = {
            'observable_state': stimulus.observable_state,
            'messages': stimulus.messages,
            'action_results': stimulus.action_results
        }
        
        # Phase 15.3: Map parent observations to COSM state
        self._update_cosm_state_from_parent(stimulus.observable_state)
        
        # Update parent lifepoints from conditions
        self.parent_lifepoints = self.conditions.lifepoints
        
        # Phase 15.4: Propagate parent lifepoints to COSM agents
        self._propagate_lifepoints_to_cosm()
    
    def _update_cosm_state_from_parent(self, parent_observable_state: Dict) -> None:
        """
        Update COSM environment state from parent observations.
        
        Phase 15.3: State interpretation and mapping.
        """
        # Apply state mappings
        cosm_state_updates = {}
        
        for mapping in self.state_mapping:
            parent_key = mapping.parent_observation_key
            cosm_key = mapping.cosm_state_key
            
            if parent_key in parent_observable_state:
                value = parent_observable_state[parent_key]
                
                # Apply transformation if provided
                if mapping.transformation:
                    value = mapping.transformation(value)
                
                cosm_state_updates[cosm_key] = value
        
        # Update COSM environment state
        if cosm_state_updates:
            # Merge with existing state
            current_state = self.cosm.environment.state
            current_state.update(cosm_state_updates)
            self.cosm.environment.state = current_state
    
    def _propagate_lifepoints_to_cosm(self) -> None:
        """
        Propagate parent lifepoints to COSM agents.
        
        Phase 15.4: Survival mechanism propagation.
        """
        if not self.cosm.agents:
            return
        
        parent_lp = self.parent_lifepoints
        
        if self.resource_distribution_strategy == "equal":
            # Distribute equally
            lp_per_agent = parent_lp / len(self.cosm.agents)
            for agent in self.cosm.agents:
                agent.conditions.lifepoints = lp_per_agent
        
        elif self.resource_distribution_strategy == "weighted":
            # Distribute based on agent intelligence/performance
            total_weight = sum(
                getattr(agent, 'intelligence_rating', 5.0) for agent in self.cosm.agents
            )
            if total_weight > 0:
                for agent in self.cosm.agents:
                    weight = getattr(agent, 'intelligence_rating', 5.0)
                    agent.conditions.lifepoints = (weight / total_weight) * parent_lp
        
        elif self.resource_distribution_strategy == "pooled":
            # Keep as pool, agents share
            # For now, distribute equally but could implement pooling logic
            lp_per_agent = parent_lp / len(self.cosm.agents)
            for agent in self.cosm.agents:
                agent.conditions.lifepoints = lp_per_agent
    
    async def decide_actions(self) -> List[AgentAction]:
        """
        Determine next actions based on COSM output.
        
        Phase 15.1 & 15.2: Run COSM internally and translate output to parent actions.
        
        Returns:
            List of AgentAction for parent environment
        """
        # Run COSM until it produces output or reaches completion
        await self._run_cosm_to_output()
        
        # Phase 15.2: Translate COSM output to parent actions
        if self.cosm_output_cache:
            return self._translate_cosm_output_to_actions(self.cosm_output_cache)
        
        # No output yet, return empty action list
        return []
    
    async def _run_cosm_to_output(self) -> None:
        """
        Run COSM internally until it produces output or completes.
        
        Phase 15.1: COSM lifecycle management.
        """
        # Check if COSM has already produced output
        if self.cosm_output_cache:
            return
        
        # Run COSM for a limited number of timesteps
        max_internal_timesteps = 10  # Configurable
        
        for _ in range(max_internal_timesteps):
            # Check if COSM has completed
            agent_states = [
                {
                    'agent_id': agent.agent_id,
                    'model_of_reality': agent.model_of_reality,
                    'conditions': {
                        'lifepoints': agent.conditions.lifepoints
                    },
                    'intelligence_rating': getattr(agent, 'intelligence_rating', 5.0)
                }
                for agent in self.cosm.agents
            ]
            
            env_state = self.cosm.environment.state
            
            # Check completion
            if self.cosm.output_spec.check_completion(
                agent_states=agent_states,
                environment_state=env_state,
                cosm_state=None,  # Could pass COSMState if needed
                convergence_analyzer=getattr(self.cosm.global_monitor, 'convergence_analyzer', None)
            ):
                # COSM completed, retrieve output
                output_result = await self.cosm.output_retriever.retrieve_output(
                    agent_states=agent_states,
                    environment_state=env_state
                )
                
                if output_result:
                    self.cosm_output_cache = output_result.value
                    return
            
            # Run one timestep
            await self.cosm.execution_engine.process_timestep(
                self.cosm.environment,
                self.cosm.agents,
                self.cosm.network
            )
            
            self.last_cosm_timestep += 1
        
        # If no output after max timesteps, use current state
        if not self.cosm_output_cache:
            # Extract current best solution or state
            agent_states = [
                {
                    'agent_id': agent.agent_id,
                    'model_of_reality': agent.model_of_reality,
                    'conditions': {'lifepoints': agent.conditions.lifepoints}
                }
                for agent in self.cosm.agents
            ]
            
            # Try to get any solution
            for agent_state in agent_states:
                solution = agent_state.get('model_of_reality', {}).get('solution')
                if solution:
                    self.cosm_output_cache = {
                        'type': 'solution',
                        'solution': solution,
                        'agent_id': agent_state['agent_id']
                    }
                    break
    
    def _translate_cosm_output_to_actions(
        self,
        cosm_output: Dict
    ) -> List[AgentAction]:
        """
        Translate COSM output to parent environment actions.
        
        Phase 15.2: Action translation.
        
        Args:
            cosm_output: Output from COSM
            
        Returns:
            List of AgentAction for parent environment
        """
        output_type = cosm_output.get('type', 'solution')
        
        # Find appropriate mapping
        mapping = self.action_mapping.get(output_type)
        if not mapping:
            # Default mapping
            mapping = ActionMapping(
                cosm_output_type=output_type,
                parent_action_type='synthesize',
                parameter_mapping={}
            )
        
        # Extract solution/decision from output
        solution = cosm_output.get('solution') or cosm_output.get('value', {}).get('solution')
        if not solution:
            solution = str(cosm_output)
        
        # Map parameters
        action_parameters = {}
        for cosm_param, parent_param in mapping.parameter_mapping.items():
            if cosm_param in cosm_output:
                action_parameters[parent_param] = cosm_output[cosm_param]
        
        # Default parameters
        if 'current_solution_view' not in action_parameters:
            action_parameters['current_solution_view'] = solution
        if 'reasoning' not in action_parameters:
            action_parameters['reasoning'] = f"COSM {self.agent_id} output: {solution[:200]}"
        
        # Calculate resource commitment
        # Use parent lifepoints as base
        lifepoints_investment = min(self.parent_lifepoints * 0.1, 100.0)
        
        # Create action
        action = AgentAction(
            agent_id=self.agent_id,
            action_type=mapping.parent_action_type,
            action_parameters=action_parameters,
            lifepoints_investment=lifepoints_investment,
            reasoning_trace=f"COSM {self.agent_id} produced {output_type} output",
            expected_outcome={'output_type': output_type, 'solution': solution[:100]}
        )
        
        # Phase 15.2: Handle resource transfers if needed
        if mapping.resource_mapping:
            # Could implement resource transfer logic here
            pass
        
        # Phase 15.2: Handle message translation if needed
        # Messages from COSM agents could be translated to parent messages
        # For now, skip message translation
        
        return [action]
    
    def update_model(self, stimulus: 'AgentStimulus') -> None:
        """
        Update internal model from stimulus (alias for receive_stimulus).
        
        Phase 15.1: Agent interface compatibility.
        """
        self.receive_stimulus(stimulus)
    
    def is_alive(self) -> bool:
        """Check if COSM agent is alive (has lifepoints)."""
        return self.conditions.lifepoints > 0
    
    def get_cosm_state(self) -> Dict:
        """Get current COSM state for inspection."""
        return {
            'cosm_id': self.cosm_id,
            'parent_lifepoints': self.parent_lifepoints,
            'cosm_timestep': self.last_cosm_timestep,
            'cosm_output': self.cosm_output_cache,
            'cosm_agents_count': len(self.cosm.agents),
            'cosm_state': self.cosm.environment.state.copy()
        }

