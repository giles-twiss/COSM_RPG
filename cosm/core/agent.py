"""
Agent: Atomic unit of intelligence in COSM.

Each agent maintains its own model of reality, updated through interactions
and observations. This self-constructed model serves as the basis for all
decision-making and strategy development.
"""

from typing import Dict, List, Optional, Any, TYPE_CHECKING
from dataclasses import dataclass
import sys
import os

from cosm.core.agent_action import AgentAction, AgentMessage
from cosm.core.agent_conditions import AgentConditions
from cosm.adapters.legacy_agent import create_legacy_agent_adapter

if TYPE_CHECKING:
    from cosm.core.environment import AgentStimulus




class Agent:
    """
    COSM atomic unit of intelligence.
    
    Each agent:
    - Maintains internal model of reality
    - Processes environmental stimuli
    - Makes decisions based on current understanding
    - Updates model through interactions
    """
    
    def __init__(
        self,
        agent_id: str,
        personality: Dict,
        initial_conditions: Optional[Dict] = None,
        allowed_actions: Optional[List[str]] = None,
        observation_permissions: Optional[Dict] = None
    ):
        """
        Initialize agent.
        
        Args:
            agent_id: Unique identifier
            personality: Agent personality traits and characteristics
            initial_conditions: Initial lifepoints and game properties
            allowed_actions: Valid action types for this agent
            observation_permissions: What agent can observe
        """
        self.agent_id = agent_id
        self.personality = personality
        
        # Internal state (agent's model of reality)
        self.model_of_reality = {}  # Current understanding of environment
        self.social_model = {}  # View of other agents
        self.interaction_history = []  # Past actions and results
        self.message_history = []  # Communication records
        
        # External conditions (managed by environment)
        if initial_conditions is None:
            initial_conditions = {}
        
        self.conditions = AgentConditions(
            lifepoints=initial_conditions.get('lifepoints', 1000.0),
            game_properties=initial_conditions.get('game_properties', {}),
            visibility_rules=initial_conditions.get('visibility_rules', {})
        )
        
        # Capabilities
        self.allowed_actions = allowed_actions or [
            'argue', 'probe', 'support', 'defend', 'undermine', 'synthesize'
        ]
        self.observation_permissions = observation_permissions or {}
        
        # Internal systems - Memory (Phase 1: Integrated from existing codebase)
        # Using hybrid approach: memory feeds into model_of_reality
        try:
            from agents.memory.episodic import EpisodicMemoryStore
            from agents.memory.semantic import SemanticMemoryStore
            from agents.memory.retrieval import MemoryRetriever
            from agents.memory.consolidation import MemoryConsolidator
            from agents.memory.config import default_memory_config
            
            # default_memory_config might be an object or a function
            if callable(default_memory_config):
                memory_config = default_memory_config()
            else:
                memory_config = default_memory_config
            self.memory_episodic = EpisodicMemoryStore(config=memory_config)
            self.memory_semantic = SemanticMemoryStore(config=memory_config)
            self.memory_retriever = MemoryRetriever(
                self.memory_episodic,
                self.memory_semantic,
                config=memory_config
            )
            self.memory_consolidator = MemoryConsolidator(config=memory_config)
            self.memory_initialized = True
        except ImportError:
            # Fallback if memory system not available
            self.memory_episodic = None
            self.memory_semantic = None
            self.memory_retriever = None
            self.memory_consolidator = None
            self.memory_initialized = False
        
        # Internal systems - Reasoning (Phase 1: To be integrated)
        self.reasoning_engine = None  # Will be initialized when needed
        self.intelligence_rating = initial_conditions.get('intelligence_rating', 0.5)
        
        # Agent name (for backward compatibility)
        self.name = personality.get('name', agent_id)
        
        # Personality Position System (Phase 3: Integrated from existing)
        # Semantic relationship system - agents exist in personality space
        self.personality_position: Dict[str, float] = {}
        self.current_position: Dict[str, float] = {}
        self._initialize_personality_position(personality)
        
        # Conviction Spectrums (Phase 4: Integrated from existing)
        # Track agent convictions on multiple spectrums
        self.conviction_spectrums: Dict[str, Any] = {}
        # Will be initialized by agent_factory after agent creation
    
    def receive_stimulus(self, stimulus: 'AgentStimulus') -> 'Agent':
        """
        Process environmental feedback and update internal model.
        
        Args:
            stimulus: Environmental stimulus with observable state and messages
            
        Returns:
            Self for method chaining
        """
        # Update reality model from observable state
        self._update_reality_model(stimulus.observable_state)

        # Persist the most recent stimulus for downstream decision-making
        # (decide_actions() optionally reads from self.current_stimulus)
        self.current_stimulus = stimulus
        
        # Process incoming messages
        if stimulus.messages:
            self._process_messages(stimulus.messages)
        
        # Update from action results
        if stimulus.action_results:
            self._update_from_action_results(stimulus.action_results)
        
        return self
    
    async def decide_actions(self) -> List[AgentAction]:
        """
        Determine next actions based on current understanding.
        
        Phase 5: Calls legacy choose_action() method and converts to AgentAction.
        
        Returns:
            List of actions agent wants to take
        """
        # Get context from model_of_reality and current_stimulus
        problem = self.model_of_reality.get('problem', '')
        if not problem and hasattr(self, 'current_stimulus') and self.current_stimulus:
            problem = self.current_stimulus.observable_state.get('problem', '')
        
        round_num = self.model_of_reality.get('round', 0)
        if round_num == 0 and hasattr(self, 'current_stimulus') and self.current_stimulus:
            round_num = self.current_stimulus.observable_state.get('round', 0)
        
        objective_progress = self.model_of_reality.get('objective_progress', 0.0)
        if objective_progress == 0.0 and hasattr(self, 'current_stimulus') and self.current_stimulus:
            objective_progress = self.current_stimulus.observable_state.get('objective_progress', 0.0)
        
        # Get other agents from model_of_reality or stimulus
        other_agents = self.model_of_reality.get('other_agents_list', [])
        if not other_agents and hasattr(self, 'current_stimulus') and self.current_stimulus:
            # Try to get from stimulus
            other_agents_data = self.current_stimulus.observable_state.get('other_agents', [])
            # Convert to Agent objects if they're stored in state
            if '_agents' in self.model_of_reality:
                agents_dict = self.model_of_reality['_agents']
                other_agents = [
                    agents_dict.get(agent_data.get('name', ''))
                    for agent_data in other_agents_data
                    if agent_data.get('name') in agents_dict
                ]
                other_agents = [a for a in other_agents if a is not None]
        
        # If still no other agents, try to get from state directly
        if not other_agents and '_agents' in self.model_of_reality:
            agents_dict = self.model_of_reality['_agents']
            other_agents = [
                agent for agent_id, agent in agents_dict.items()
                if agent_id != self.agent_id
            ]
        
        # Call legacy choose_action() via adapter
        try:
            action_dict = await self._choose_action_legacy(
                problem=problem,
                agents=other_agents,
                objective_progress=objective_progress,
                iteration=round_num
            )
            
            if not action_dict:
                return []
            
            # Convert dict to AgentAction
            return [self._convert_action_dict_to_agent_action(action_dict)]
            
        except Exception as e:
            # Fallback: return empty if action selection fails
            print(f"[Agent] [{self.name}] Error in decide_actions: {e}")
            import traceback
            traceback.print_exc()
            return []

    def update_conviction_from_interaction(self, *args, **kwargs) -> Dict:
        """
        Legacy-compatibility hook used by network / relationship systems.

        Some legacy components expect agents to expose an
        `update_conviction_from_interaction` method. In COSM, convictions are
        represented by `self.conviction_spectrums` and are typically updated by
        environment/network mechanics. For now, provide a safe no-op to avoid
        hard failures during integration tests.
        """
        return {}

    def get_conviction_value(self, spectrum_id: str) -> float:
        """
        Legacy-compatibility hook used by conviction/relationship subsystems.

        Returns the agent's current value for a given conviction spectrum.
        If the spectrum isn't present, falls back to a generic "conviction" stat.
        """
        try:
            spectrum = self.conviction_spectrums.get(spectrum_id)
            if spectrum is not None and hasattr(spectrum, "current_value"):
                return float(spectrum.current_value)
        except Exception:
            pass

        # Fallback: generic conviction stat (RPG-derived)
        return float(self.conditions.game_properties.get("conviction", 0.0))
    
    def _initialize_reasoning_engine(self):
        """Initialize reasoning engine from existing codebase."""
        try:
            from agents.reasoning import UnifiedReasoningEngine
            from agents.reasoning_config import (
                get_reasoning_config_from_dict,
                get_performance_config_from_dict
            )
            
            reasoning_config = get_reasoning_config_from_dict()
            performance_config = get_performance_config_from_dict()
            
            # Note: UnifiedReasoningEngine expects legacy Agent type
            # We'll need to create an adapter or refactor this
            # For now, set to None and handle in _reason_with_engine
            self.reasoning_engine = None  # Will be properly integrated in next step
        except ImportError:
            self.reasoning_engine = None
    
    async def _choose_action_legacy(
        self,
        problem: str,
        agents: List,
        objective_progress: float,
        iteration: int
    ) -> Optional[Dict]:
        """
        Call legacy choose_action() method via adapter.
        
        Phase 5: Creates temporary adapter to bridge COSM Agent with legacy Agent interface.
        
        Args:
            problem: Problem statement
            agents: List of other agents (all agents in simulation)
            objective_progress: Current objective progress
            iteration: Round number
            
        Returns:
            Dict with action choice (legacy format)
        """
        # Create adapter that makes COSM Agent look like legacy Agent
        legacy_agent = self._create_legacy_adapter()
        
        if not legacy_agent:
            return None
        
        # Build full agents list (self + others)
        all_agents = [legacy_agent] + [self._create_legacy_adapter_for_agent(a) for a in agents if a]
        
        # Call legacy choose_action()
        try:
            action_dict = await legacy_agent.choose_action(
                problem=problem,
                agents=all_agents,
                objective_progress=objective_progress,
                iteration=iteration,
                use_unified_reasoning=True  # Use reasoning engine if available
            )
            return action_dict
        except Exception as e:
            print(f"[Agent] [{self.name}] Error calling legacy choose_action: {e}")
            import traceback
            traceback.print_exc()
            return None
    
    def _create_legacy_adapter(self):
        """
        Create adapter that makes COSM Agent look like legacy Agent.
        
        Deep-cleanup: delegates to dedicated adapter module to keep legacy
        compatibility code isolated from COSM Agent core.
        """
        try:
            from agents.base import Agent as LegacyAgent
            adapter = create_legacy_agent_adapter(self)

            # Bind legacy choose_action method to adapter
            original_choose_action = LegacyAgent.choose_action

            async def choose_action_wrapper(
                self_adapter,
                problem,
                agents,
                objective_progress,
                iteration,
                use_unified_reasoning=True,
            ):
                return await original_choose_action(
                    self_adapter,
                    problem=problem,
                    agents=agents,
                    objective_progress=objective_progress,
                    iteration=iteration,
                    use_unified_reasoning=use_unified_reasoning,
                )

            import types
            adapter.choose_action = types.MethodType(choose_action_wrapper, adapter)
            return adapter
        except ImportError:
            print(f"[Agent] [{self.name}] Legacy Agent class not available")
            return None
        except Exception as e:
            print(f"[Agent] [{self.name}] Error creating legacy adapter: {e}")
            import traceback
            traceback.print_exc()
            return None
    
    def _create_legacy_adapter_for_agent(self, agent):
        """Create legacy adapter for another agent."""
        if hasattr(agent, '_create_legacy_adapter'):
            return agent._create_legacy_adapter()
        # If it's already a legacy agent, return as-is
        return agent
    
    def _convert_action_dict_to_agent_action(self, action_dict: Dict) -> AgentAction:
        """
        Convert legacy action dict to COSM AgentAction.
        
        Phase 5: Converts choose_action() output to AgentAction format.
        
        Args:
            action_dict: Legacy action choice dict
            
        Returns:
            AgentAction object
        """
        action_type = action_dict.get('action', 'probe')
        
        # Handle silenced action
        if action_type == 'silenced':
            return AgentAction(
                agent_id=self.agent_id,
                action_type='silenced',
                action_parameters={
                    'reasoning': action_dict.get('reasoning', 'Agent is silenced')
                },
                lifepoints_investment=0.0,
                reasoning_trace=action_dict.get('thoughts', '')
            )
        
        # Get target
        target = action_dict.get('target')
        
        # Phase 12: Extract solution details more comprehensively
        solution_content = action_dict.get('current_solution_view', '')
        # Also check model_of_reality for solution if not in action
        if not solution_content:
            solution_content = self.model_of_reality.get('current_understanding', {}).get('solution', '')
            if not solution_content:
                solution_content = self.model_of_reality.get('solution', '')
        
        # Extract reasoning chain
        reasoning = action_dict.get('reasoning', '')
        reasoning_steps = action_dict.get('reasoning_steps', [])
        if not reasoning and reasoning_steps:
            reasoning = ' | '.join(reasoning_steps)
        
        # Create AgentAction
        action = AgentAction(
            agent_id=self.agent_id,
            action_type=action_type,
            action_parameters={
                'target': target,
                'reasoning': reasoning,
                'thoughts': action_dict.get('thoughts', ''),
                'current_solution_view': solution_content,
                'expected_outcome': action_dict.get('expected_outcome', ''),
                'reasoning_steps': reasoning_steps,  # Phase 12: Include reasoning steps
                'solution_confidence': action_dict.get('solution_confidence'),  # Phase 12: Solution confidence if available
            },
            lifepoints_investment=self._calculate_action_cost(action_type),
            reasoning_trace=reasoning,
            expected_outcome={
                'description': action_dict.get('expected_outcome', ''),
                'reasoning_steps': reasoning_steps
            } if action_dict.get('expected_outcome') else None
        )
        
        # Add target to target_agents if specified
        if target:
            action.target_agents.append(target)
        
        # Add message if action includes one
        if action_dict.get('message'):
            action.messages.append(
                AgentMessage(
                    sender_id=self.agent_id,
                    receiver_id=target or '',
                    content=action_dict.get('message', ''),
                    message_type='communication'
                )
            )
        
        return action
    
    def _calculate_action_cost(self, action_type: str) -> float:
        """
        Calculate lifepoint cost for action.
        
        Phase 1: Uses lifepoints, not EP (refactored from RPG system).
        """
        # Map action types to lifepoint costs
        # This replaces the EP system
        cost_map = {
            'argue': 20.0,
            'probe': 15.0,
            'support': 10.0,
            'defend': 8.0,
            'undermine': 18.0,
            'synthesize': 25.0
        }
        
        base_cost = cost_map.get(action_type, 10.0)
        
        # Scale by agent capabilities (intelligence, stats)
        # Use game_properties for stats
        intelligence = self.intelligence_rating if isinstance(self.intelligence_rating, (int, float)) else 0.5
        capability_multiplier = 1.0 - (intelligence * 0.1)  # Smarter = cheaper
        
        return base_cost * capability_multiplier
    
    def receive_messages(self, messages: List[AgentMessage]) -> None:
        """Receive and process messages from network."""
        self.message_history.extend(messages)
        self._process_messages(messages)
    
    def _update_reality_model(self, observable_state: Dict) -> None:
        """
        Update agent's model of reality from observations.
        
        Phase 1: Hybrid approach - memory retrieval populates model_of_reality.
        This combines COSM architecture with existing memory sophistication.
        """
        # Retrieve relevant memories if memory system is initialized
        memories = {}
        if self.memory_initialized and self.memory_retriever:
            try:
                memories = self.memory_retriever.retrieve_for_decision({
                    'problem': observable_state.get('problem', ''),
                    'problem_type': observable_state.get('problem_type'),
                    'round_num': observable_state.get('round', 0),
                    'other_agents': list(observable_state.get('agents', {}).keys()) if isinstance(observable_state.get('agents'), dict) else [],
                    'agent_name': self.name
                })
            except Exception as e:
                print(f"[Agent] [{self.name}] Error retrieving memories: {e}")
                memories = {}
        
        # Update model with observations + memories (HYBRID)
        self.model_of_reality.update({
            # Current observations (COSM)
            'current_observations': observable_state,
            'problem': observable_state.get('problem'),
            'round': observable_state.get('round', 0),
            'other_agents': observable_state.get('agents', {}),
            'solution_perspectives': observable_state.get('solutions', {}),
            
            # Retrieved memories (Existing system - preserved for research)
            'relevant_episodes': [
                {
                    'what': ep.what,
                    'when': ep.round_num,
                    'outcome': ep.outcome,
                    'strength': ep.strength
                }
                for ep in memories.get('episodes', [])
            ] if memories else [],
            'relevant_knowledge': [
                {
                    'content': k.content,
                    'confidence': k.confidence,
                    'type': k.knowledge_type
                }
                for k in memories.get('knowledge', [])
            ] if memories else [],
            
            # Derived understanding
            'current_understanding': self._synthesize_understanding(
                observable_state,
                memories
            )
        })
        
        # Record in interaction history
        self.interaction_history.append({
            'type': 'observation',
            'state': observable_state,
            'memories_retrieved': memories.get('retrieved_count', 0) if memories else 0,
            'timestamp': len(self.interaction_history)
        })
    
    def _synthesize_understanding(self, observations: Dict, memories: Dict) -> Dict:
        """
        Synthesize current understanding from observations and memories.
        
        This is where the agent's "model of reality" is constructed.
        """
        # Combine observations with retrieved memories
        # This is the agent's current understanding
        return {
            'problem_context': observations.get('problem', ''),
            'current_situation': observations.get('state', {}),
            'learned_strategies': [k.get('content', '') for k in memories.get('knowledge', [])] if memories else [],
            'similar_past_experiences': len(memories.get('episodes', [])) if memories else 0,
            'confidence': self._calculate_confidence(memories) if memories else 0.5
        }
    
    def _calculate_confidence(self, memories: Dict) -> float:
        """Calculate agent's confidence based on retrieved memories."""
        if not memories or not memories.get('knowledge'):
            return 0.5  # Default confidence
        
        # Average confidence of retrieved knowledge
        confidences = [k.get('confidence', 0.5) for k in memories.get('knowledge', [])]
        return sum(confidences) / len(confidences) if confidences else 0.5
    
    def _process_messages(self, messages: List[AgentMessage]) -> None:
        """Process incoming messages and update social model."""
        for message in messages:
            # Update social model based on message
            sender_id = message.sender_id
            if sender_id not in self.social_model:
                self.social_model[sender_id] = {
                    'trust': 0.5,
                    'interaction_count': 0,
                    'last_message': None
                }
            
            self.social_model[sender_id]['interaction_count'] += 1
            self.social_model[sender_id]['last_message'] = message.content
            
            # Update trust based on message (simplified - will be enhanced)
            # TODO: Integrate relationship_manager logic
    
    def _update_from_action_results(self, action_results: Dict) -> None:
        """Update internal state from action results."""
        # Record action results in history
        self.interaction_history.append({
            'type': 'action_result',
            'results': action_results,
            'timestamp': len(self.interaction_history)
        })
        
        # Update model based on results
        if 'new_information' in action_results:
            self.model_of_reality.update(action_results['new_information'])
    
    def _initialize_personality_position(self, personality: Dict) -> None:
        """
        Initialize personality position from personality.
        
        Phase 3: Personality positions affect network trust and relationships.
        """
        try:
            from agents.personality_embeddings import create_agent_position
            import hashlib
            
            # Create unique position based on personality type
            # Use agent name as seed for reproducibility
            seed = int(hashlib.md5(self.name.encode()).hexdigest()[:8], 16) % (2**31)
            
            personality_type = personality.get('type', '')
            self.personality_position = create_agent_position(
                personality_type,
                variation_range=0.1,
                random_seed=seed
            )
            
            # Initialize current position as copy of personality position
            self.current_position = self.personality_position.copy()
        except ImportError:
            # Fallback: empty position
            self.personality_position = {}
            self.current_position = {}
        except Exception as e:
            print(f"[Agent] Error initializing personality position: {e}")
            self.personality_position = {}
            self.current_position = {}
    
    def update_position_from_experience(
        self,
        other_agent: 'Agent',
        interaction_type: str,
        outcome: str,
        learning_rate: float = 0.05
    ) -> None:
        """
        Update current position based on interaction experience.
        
        Phase 3: Position updates affect network trust weights.
        
        Args:
            other_agent: Agent interacted with
            interaction_type: Type of interaction
            outcome: Outcome of interaction
            learning_rate: How much to shift position
        """
        if not self.current_position or not other_agent.current_position:
            return
        
        # Get dimensions (union of both positions)
        dimensions = set(self.current_position.keys()) | set(other_agent.current_position.keys())
        
        if not dimensions:
            return
        
        # Calculate shift based on outcome
        # Positive outcomes (success, win, helpful) → move toward other agent
        # Negative outcomes (failure, loss, unhelpful) → move away from other agent
        if outcome in ['success', 'win', 'helpful']:
            direction = 1.0  # Move toward
        elif outcome in ['failure', 'loss', 'unhelpful']:
            direction = -1.0  # Move away
        else:
            direction = 0.0  # Neutral, no shift
        
        # Update current position
        for dim in dimensions:
            other_value = other_agent.current_position.get(dim, 0.0)
            current_value = self.current_position.get(dim, 0.0)
            
            # Shift toward or away from other agent
            shift = direction * learning_rate * (other_value - current_value)
            self.current_position[dim] = current_value + shift
            
            # Clamp to reasonable range (0.0 to 1.0)
            self.current_position[dim] = max(0.0, min(1.0, self.current_position[dim]))
    
    def _get_state(self) -> Dict:
        """Get current agent state for monitoring/output."""
        return {
            'agent_id': self.agent_id,
            'name': self.name,
            'conditions': self.conditions.to_dict(),
            'model_of_reality': self.model_of_reality,
            'social_model': self.social_model,
            'intelligence_rating': self.intelligence_rating,
            'interaction_count': len(self.interaction_history)
        }
    
    def can_afford_action(self, action: AgentAction) -> bool:
        """Check if agent can afford the resource cost of an action."""
        total_cost = action.get_total_resource_commitment()
        return self.conditions.lifepoints >= total_cost
    
    def is_alive(self) -> bool:
        """Check if agent is still alive."""
        return self.conditions.is_alive()
    
    def __repr__(self) -> str:
        return f"Agent(id={self.agent_id}, name={self.name}, lp={self.conditions.lifepoints:.1f})"

