"""
State Serialization: Complete COSM state persistence.

Phase 9: Implements complete state serialization and restoration for snapshots,
rollback, and forking capabilities.
"""

import json
import pickle
import hashlib
from typing import Dict, List, Optional, Any
from datetime import datetime
from dataclasses import dataclass, asdict

from cosm.utils.logging_utils import get_logger

logger = get_logger("cosm.core.state_serialization")

# State format version for compatibility
STATE_FORMAT_VERSION = "1.0"

# Migration registry: (from_version, to_version) -> migration function
# Each migration function must accept and return a *state_dict* (not SerializedState).
STATE_MIGRATIONS: Dict[tuple, Any] = {}


def _normalize_state_dict_for_v1(state_dict: Dict) -> Dict:
    """
    Normalize a state_dict into v1.0 shape.

    This is used both for migrations and for robustness when loading older/partial snapshots.
    """
    normalized = state_dict.copy() if isinstance(state_dict, dict) else {}

    # Ensure required top-level keys exist
    normalized.setdefault('version', STATE_FORMAT_VERSION)
    normalized.setdefault('timestamp', datetime.utcnow().isoformat() + "Z")
    normalized.setdefault('checksum', normalized.get('checksum', ""))
    normalized.setdefault('cosm_config', {})
    normalized.setdefault('environment_state', {})
    normalized.setdefault('agent_states', {})
    normalized.setdefault('network_state', {})
    normalized.setdefault('execution_state', {})

    # Phase 18.5+ fields
    normalized.setdefault('global_monitor_state', {})
    normalized.setdefault('local_monitor_state', {})
    normalized.setdefault('output_spec_state', {})
    normalized.setdefault('provenance_tracker_state', {})
    normalized.setdefault('metadata', {})

    return normalized


def migrate_state_dict(state_dict: Dict, target_version: str = STATE_FORMAT_VERSION) -> Dict:
    """
    Migrate a state_dict to the target version.

    Current behavior:
    - If a direct migration exists in STATE_MIGRATIONS, apply it
    - Otherwise, best-effort normalize to v1.0 shape (backwards compatible)

    Args:
        state_dict: Parsed dict (typically from JSON)
        target_version: Target version (defaults to STATE_FORMAT_VERSION)

    Returns:
        Migrated dict in target_version shape.
    """
    if not isinstance(state_dict, dict):
        raise TypeError("state_dict must be a dict")

    from_version = state_dict.get('version', '0.0')
    if from_version == target_version:
        return _normalize_state_dict_for_v1(state_dict)

    migration_fn = STATE_MIGRATIONS.get((from_version, target_version))
    if migration_fn:
        migrated = migration_fn(state_dict)
        migrated['version'] = target_version
        return _normalize_state_dict_for_v1(migrated)

    # Best-effort normalization for unknown older versions
    logger.warning("No migration registered for %s -> %s; applying best-effort normalization",
                   from_version, target_version)
    normalized = _normalize_state_dict_for_v1(state_dict)
    normalized['version'] = target_version
    return normalized


@dataclass
class SerializedState:
    """Complete serialized COSM state."""
    version: str
    timestamp: str
    checksum: str
    cosm_config: Dict
    environment_state: Dict
    agent_states: Dict[str, Dict]
    network_state: Dict
    execution_state: Dict
    global_monitor_state: Dict = None
    local_monitor_state: Dict = None
    output_spec_state: Dict = None
    provenance_tracker_state: Dict = None
    metadata: Dict = None
    
    def __post_init__(self):
        """Initialize optional fields if None."""
        if self.global_monitor_state is None:
            self.global_monitor_state = {}
        if self.local_monitor_state is None:
            self.local_monitor_state = {}
        if self.output_spec_state is None:
            self.output_spec_state = {}
        if self.provenance_tracker_state is None:
            self.provenance_tracker_state = {}
        if self.metadata is None:
            self.metadata = {}


class StateSerializer:
    """
    Serializes complete COSM state for persistence.
    
    Phase 9: Handles serialization of all COSM components including
    environment, agents (with memory), network, and execution engine.
    """
    
    def __init__(self, format: str = "json"):
        """
        Initialize serializer.
        
        Args:
            format: Serialization format ("json" or "pickle")
        """
        self.format = format
        if format not in ["json", "pickle"]:
            raise ValueError(f"Unsupported format: {format}. Use 'json' or 'pickle'")
    
    def serialize_cosm(self, cosm: 'COSM') -> SerializedState:
        """
        Serialize complete COSM state.
        
        Args:
            cosm: COSM instance to serialize
            
        Returns:
            SerializedState object
        """
        logger.info("Serializing COSM state (format: %s)", self.format)
        
        # Serialize environment
        # Serialize agents (Phase 18: Use configurable limits)
        # Get limits from config or use defaults
        max_history = cosm.config.get('serialization', {}).get('max_history_items', 1000)
        max_memory = cosm.config.get('serialization', {}).get('max_memory_items', 100)
        
        environment_state = self._serialize_environment(cosm.environment, max_history_items=max_history)
        agent_states = self._serialize_agents(cosm.agents, max_history_items=max_history, max_memory_items=max_memory)
        
        # Serialize network (Phase 18.3: Use configurable limits)
        network_state = self._serialize_network(cosm.network, max_history_items=max_history)
        
        # Serialize execution engine (Phase 18.4: Use configurable limits)
        execution_state = self._serialize_execution_engine(cosm.execution_engine, max_history_items=max_history)
        
        # Phase 18.5: Serialize additional COSM components
        global_monitor_state = self._serialize_global_monitor(cosm.global_monitor, max_history_items=max_history)
        local_monitor_state = self._serialize_local_monitor(cosm.local_monitor, max_history_items=max_history)
        output_spec_state = self._serialize_output_specification(cosm.output_spec)
        provenance_tracker_state = self._serialize_provenance_tracker(cosm.provenance_tracker)
        
        # Create serialized state
        serialized = SerializedState(
            version=STATE_FORMAT_VERSION,
            timestamp=datetime.utcnow().isoformat() + "Z",
            checksum="",  # Will calculate after serialization
            cosm_config=cosm.config.copy(),
            environment_state=environment_state,
            agent_states=agent_states,
            network_state=network_state,
            execution_state=execution_state,
            global_monitor_state=global_monitor_state,
            local_monitor_state=local_monitor_state,
            output_spec_state=output_spec_state,
            provenance_tracker_state=provenance_tracker_state,
            metadata={
                'num_agents': len(cosm.agents),
                'timestep': cosm.execution_engine.current_timestep,
                'topology_type': cosm.network.topology_type
            }
        )
        
        # Calculate checksum
        serialized.checksum = self._calculate_checksum(serialized)
        
        return serialized
    
    def _serialize_environment(self, environment, max_history_items: int = 1000) -> Dict:
        """
        Serialize environment state.
        
        Phase 18.2: Enhanced to serialize complete state history and ledgers.
        
        Args:
            environment: Environment instance to serialize
            max_history_items: Maximum number of history items to serialize (default 1000)
            
        Returns:
            Dictionary containing complete environment state
        """
        # Serialize state history (with configurable limit)
        state_history_serialized = []
        history_to_serialize = environment.state_history[-max_history_items:] if len(environment.state_history) > max_history_items else environment.state_history
        
        for env_state in history_to_serialize:
            state_history_serialized.append({
                'timestep': env_state.timestep,
                'state': self._deep_copy_dict(env_state.state),
                'processed_actions': [
                    {
                        'agent_id': action.agent_id,
                        'action_type': action.action_type,
                        'action_parameters': self._deep_copy_dict(action.action_parameters) if hasattr(action, 'action_parameters') else {},
                        'lifepoints_investment': getattr(action, 'lifepoints_investment', 0.0),
                        'target_agents': getattr(action, 'target_agents', []).copy() if hasattr(action, 'target_agents') else [],
                        'messages': [
                            msg.to_dict() if hasattr(msg, 'to_dict') else str(msg)
                            for msg in getattr(action, 'messages', [])
                        ]
                    }
                    for action in env_state.processed_actions
                ],
                'resource_transfers': env_state.resource_transfers.copy() if env_state.resource_transfers else {}
            })
        
        # Serialize interaction ledger (with configurable limit)
        interaction_ledger_serialized = []
        ledger_to_serialize = environment.interaction_ledger[-max_history_items:] if len(environment.interaction_ledger) > max_history_items else environment.interaction_ledger
        
        for entry in ledger_to_serialize:
            interaction_ledger_serialized.append(self._deep_copy_dict(entry))
        
        # Serialize resource transfer ledger (with configurable limit)
        resource_transfer_ledger_serialized = []
        resource_ledger_to_serialize = environment.resource_transfer_ledger[-max_history_items:] if len(environment.resource_transfer_ledger) > max_history_items else environment.resource_transfer_ledger
        
        for entry in resource_ledger_to_serialize:
            resource_transfer_ledger_serialized.append(self._deep_copy_dict(entry))
        
        state = {
            'current_state': self._deep_copy_dict(environment.get_state()),
            'timestep': environment.timestep,
            'observation_rules': self._deep_copy_dict(environment.agent_observation_rules),
            'state_history': state_history_serialized,
            'state_history_total_count': len(environment.state_history),
            'state_history_serialized_count': len(state_history_serialized),
            'state_history_truncated': len(environment.state_history) > max_history_items,
            'interaction_ledger': interaction_ledger_serialized,
            'interaction_ledger_total_count': len(environment.interaction_ledger),
            'interaction_ledger_serialized_count': len(interaction_ledger_serialized),
            'interaction_ledger_truncated': len(environment.interaction_ledger) > max_history_items,
            'resource_transfer_ledger': resource_transfer_ledger_serialized,
            'resource_transfer_ledger_total_count': len(environment.resource_transfer_ledger),
            'resource_transfer_ledger_serialized_count': len(resource_transfer_ledger_serialized),
            'resource_transfer_ledger_truncated': len(environment.resource_transfer_ledger) > max_history_items,
            # Note: reality_function is not serialized (must be provided during restoration)
            'reality_function_note': 'Reality function must be provided during COSM restoration'
        }
        return state
    
    def _serialize_agents(self, agents: List, max_history_items: int = 1000, max_memory_items: int = 100) -> Dict[str, Dict]:
        """
        Serialize all agent states.
        
        Phase 18: Enhanced with configurable limits.
        
        Args:
            agents: List of agent instances
            max_history_items: Maximum history items per agent (default 1000)
            max_memory_items: Maximum memory items per agent (default 100)
            
        Returns:
            Dictionary mapping agent_id to serialized state
        """
        agent_states = {}
        
        for agent in agents:
            agent_state = self._serialize_agent(agent, max_history_items=max_history_items, max_memory_items=max_memory_items)
            agent_states[agent.agent_id] = agent_state
        
        return agent_states
    
    def _serialize_agent(self, agent, max_history_items: int = 1000, max_memory_items: int = 100) -> Dict:
        """
        Serialize single agent state.
        
        Phase 18: Enhanced to serialize all agent state completely.
        
        Args:
            agent: Agent instance to serialize
            max_history_items: Maximum number of history items to serialize (default 1000)
            max_memory_items: Maximum number of recent memories to serialize (default 100)
            
        Returns:
            Dictionary containing complete agent state
        """
        # Handle circular references in social_model
        social_model_serialized = self._serialize_social_model(agent.social_model)
        
        state = {
            'agent_id': agent.agent_id,
            'name': getattr(agent, 'name', agent.agent_id),
            'personality': agent.personality.copy() if isinstance(agent.personality, dict) else agent.personality,
            
            # Internal state (Phase 18: Full serialization)
            'model_of_reality': self._serialize_model_of_reality(agent.model_of_reality),
            'social_model': social_model_serialized,  # Handles circular references
            'interaction_history': agent.interaction_history[-max_history_items:].copy() if agent.interaction_history else [],
            'message_history': [
                msg.to_dict() if hasattr(msg, 'to_dict') else str(msg)
                for msg in agent.message_history[-max_history_items:]
            ] if agent.message_history else [],
            
            # External conditions
            'conditions': agent.conditions.to_dict(),
            
            # Capabilities
            'allowed_actions': agent.allowed_actions.copy() if agent.allowed_actions else [],
            'observation_permissions': agent.observation_permissions.copy() if agent.observation_permissions else {},
            
            # Intelligence and positioning
            'intelligence_rating': getattr(agent, 'intelligence_rating', 0.5),
            'personality_position': getattr(agent, 'personality_position', {}).copy() if getattr(agent, 'personality_position', {}) else {},
            'current_position': getattr(agent, 'current_position', {}).copy() if getattr(agent, 'current_position', {}) else {},
            
            # Conviction spectrums
            'conviction_spectrums': self._serialize_conviction_spectrums(
                getattr(agent, 'conviction_spectrums', {})
            ),
            
            # Current stimulus (if any)
            'current_stimulus': self._serialize_stimulus(
                getattr(agent, 'current_stimulus', None)
            ),
            
            # Memory (Phase 18: Enhanced serialization)
            'memory_state': self._serialize_memory(agent, max_memory_items=max_memory_items),
            
            # Reasoning engine (Phase 18: New)
            'reasoning_engine_state': self._serialize_reasoning_engine(agent)
        }
        
        return state
    
    def _deep_copy_dict(self, d: Dict) -> Dict:
        """Deep copy dictionary, handling nested structures."""
        import copy
        try:
            return copy.deepcopy(d)
        except Exception as e:
            logger.warning("Error deep copying dict, using shallow copy: %s", e)
            return d.copy() if isinstance(d, dict) else d
    
    def _serialize_model_of_reality(self, model_of_reality: Dict) -> Dict:
        """
        Serialize model_of_reality, handling Agent objects.
        
        Phase 18: Replaces Agent objects with references.
        
        Args:
            model_of_reality: Model of reality dictionary
            
        Returns:
            Serialized model with Agent objects replaced with references
        """
        serialized = {}
        
        for key, value in model_of_reality.items():
            if isinstance(value, dict):
                # Recursively handle nested dicts
                serialized[key] = self._serialize_model_of_reality(value)
            elif isinstance(value, list):
                # Handle lists that might contain Agent objects
                serialized[key] = [
                    f"<agent_ref:{item.agent_id}>" if hasattr(item, 'agent_id') else item
                    for item in value
                ]
            elif hasattr(value, 'agent_id'):
                # Agent object - replace with reference
                serialized[key] = f"<agent_ref:{value.agent_id}>"
            else:
                # Regular value
                serialized[key] = value
        
        return serialized
    
    def _serialize_social_model(self, social_model: Dict) -> Dict:
        """
        Serialize social model, handling circular references.
        
        Phase 18: Replaces agent object references with agent_id strings.
        
        Args:
            social_model: Social model dictionary
            
        Returns:
            Serialized social model with references converted to IDs
        """
        serialized = {}
        
        for agent_id, relationship_data in social_model.items():
            if isinstance(relationship_data, dict):
                # Deep copy the relationship data
                serialized_relationship = {}
                for key, value in relationship_data.items():
                    # Check if value is an agent object (has agent_id attribute)
                    if hasattr(value, 'agent_id'):
                        # Replace with agent_id string
                        serialized_relationship[key] = f"<agent_ref:{value.agent_id}>"
                    elif isinstance(value, (list, tuple)):
                        # Handle lists/tuples that might contain agent objects
                        serialized_relationship[key] = [
                            f"<agent_ref:{item.agent_id}>" if hasattr(item, 'agent_id') else item
                            for item in value
                        ]
                    else:
                        serialized_relationship[key] = value
                serialized[agent_id] = serialized_relationship
            else:
                # If not a dict, just copy as-is
                serialized[agent_id] = relationship_data
        
        return serialized
    
    def _serialize_reasoning_engine(self, agent) -> Optional[Dict]:
        """
        Serialize reasoning engine state if initialized.
        
        Phase 18: New method to serialize reasoning engine.
        
        Args:
            agent: Agent instance
            
        Returns:
            Dictionary with reasoning engine state, or None if not initialized
        """
        reasoning_engine = getattr(agent, 'reasoning_engine', None)
        
        if reasoning_engine is None:
            return None
        
        try:
            # Try to get state from reasoning engine
            if hasattr(reasoning_engine, 'get_state'):
                return reasoning_engine.get_state()
            elif hasattr(reasoning_engine, '__dict__'):
                # Serialize engine's internal state
                return {
                    'type': type(reasoning_engine).__name__,
                    'state': {
                        k: str(v) if not isinstance(v, (str, int, float, bool, dict, list, type(None))) else v
                        for k, v in reasoning_engine.__dict__.items()
                    }
                }
            else:
                return {'type': type(reasoning_engine).__name__, 'state': 'unknown'}
        except Exception as e:
            logger.warning("Error serializing reasoning engine for agent %s: %s", agent.agent_id, e)
            return {'error': str(e)}
    
    def _serialize_conviction_spectrums(self, spectrums: Dict) -> Dict:
        """Serialize conviction spectrums."""
        serialized = {}
        for name, spectrum in spectrums.items():
            if isinstance(spectrum, dict):
                # Already a dictionary, keep as-is
                serialized[name] = spectrum.copy()
            elif hasattr(spectrum, 'to_dict'):
                serialized[name] = spectrum.to_dict()
            elif hasattr(spectrum, '__dict__'):
                serialized[name] = {
                    'current_value': getattr(spectrum, 'current_value', 0.0),
                    'initial_value': getattr(spectrum, 'initial_value', 0.0),
                    'spectrum_name': getattr(spectrum, 'spectrum_name', name)
                }
            else:
                serialized[name] = str(spectrum)
        return serialized
    
    def _serialize_stimulus(self, stimulus) -> Optional[Dict]:
        """Serialize agent stimulus."""
        if stimulus is None:
            return None
        
        if hasattr(stimulus, '__dict__'):
            return {
                'agent_id': getattr(stimulus, 'agent_id', ''),
                'observable_state': getattr(stimulus, 'observable_state', {}),
                'messages': [
                    msg.to_dict() if hasattr(msg, 'to_dict') else str(msg)
                    for msg in getattr(stimulus, 'messages', [])
                ],
                'action_results': getattr(stimulus, 'action_results', {})
            }
        return None
    
    def _serialize_memory(self, agent, max_memory_items: int = 100) -> Dict:
        """
        Serialize agent memory state with hybrid approach.
        
        Phase 18: Enhanced to serialize recent memories + summary.
        Serializes recent memories (last N items) and metadata for older memories.
        
        Args:
            agent: Agent instance
            max_memory_items: Maximum number of recent memories to serialize (default 100)
            
        Returns:
            Dictionary containing memory state
        """
        memory_state = {
            'initialized': getattr(agent, 'memory_initialized', False),
            'episodic_count': 0,
            'semantic_count': 0,
            'recent_episodes': [],
            'recent_knowledge': [],
            'memory_config': None
        }
        
        if not memory_state['initialized']:
            return memory_state
        
        try:
            # Serialize memory configuration
            if hasattr(agent, 'memory_episodic') and hasattr(agent.memory_episodic, 'config'):
                config = agent.memory_episodic.config
                if hasattr(config, '__dict__'):
                    memory_state['memory_config'] = {
                        k: v for k, v in config.__dict__.items()
                        if isinstance(v, (str, int, float, bool, dict, list, type(None)))
                    }
            
            # Serialize episodic memory (Phase 18: Hybrid approach)
            if hasattr(agent, 'memory_episodic'):
                episodic = agent.memory_episodic
                if hasattr(episodic, 'get_all_memories'):
                    memories = episodic.get_all_memories()
                    memory_state['episodic_count'] = len(memories) if memories else 0
                    
                    # Serialize recent memories (last N)
                    recent_memories = memories[-max_memory_items:] if memories else []
                    memory_state['recent_episodes'] = [
                        self._serialize_episodic_memory(m) for m in recent_memories
                    ]
                    
                    # Store summary for older memories
                    if len(memories) > max_memory_items:
                        memory_state['episodic_summary'] = {
                            'total_count': len(memories),
                            'recent_count': len(recent_memories),
                            'older_count': len(memories) - len(recent_memories),
                            'note': f'Only last {max_memory_items} episodes serialized'
                        }
            
            # Serialize semantic memory (Phase 18: Hybrid approach)
            if hasattr(agent, 'memory_semantic'):
                semantic = agent.memory_semantic
                if hasattr(semantic, 'get_all_knowledge'):
                    knowledge = semantic.get_all_knowledge()
                    memory_state['semantic_count'] = len(knowledge) if knowledge else 0
                    
                    # Serialize recent knowledge (last N)
                    recent_knowledge = knowledge[-max_memory_items:] if knowledge else []
                    memory_state['recent_knowledge'] = [
                        self._serialize_semantic_memory(k) for k in recent_knowledge
                    ]
                    
                    # Store summary for older knowledge
                    if len(knowledge) > max_memory_items:
                        memory_state['semantic_summary'] = {
                            'total_count': len(knowledge),
                            'recent_count': len(recent_knowledge),
                            'older_count': len(knowledge) - len(recent_knowledge),
                            'note': f'Only last {max_memory_items} knowledge items serialized'
                        }
        except Exception as e:
            logger.warning("Error serializing memory for agent %s: %s", agent.agent_id, e)
            memory_state['serialization_error'] = str(e)
        
        return memory_state
    
    def _serialize_episodic_memory(self, memory) -> Dict:
        """Serialize a single episodic memory."""
        try:
            return {
                'memory_id': getattr(memory, 'memory_id', ''),
                'timestamp': getattr(memory, 'timestamp', None).isoformat() if hasattr(getattr(memory, 'timestamp', None), 'isoformat') else str(getattr(memory, 'timestamp', None)),
                'round_num': getattr(memory, 'round_num', 0),
                'episode_type': getattr(memory, 'episode_type', ''),
                'what': getattr(memory, 'what', ''),
                'when': getattr(memory, 'when', {}),
                'where': getattr(memory, 'where', {}),
                'who': getattr(memory, 'who', []),
                'why': getattr(memory, 'why', ''),
                'problem': getattr(memory, 'problem', ''),
                'problem_type': getattr(memory, 'problem_type', ''),
                'agent_state': getattr(memory, 'agent_state', {}),
                'other_agents_state': getattr(memory, 'other_agents_state', []),
                'outcome': getattr(memory, 'outcome', {}),
                'strength': getattr(memory, 'strength', 1.0),
                'access_count': getattr(memory, 'access_count', 0),
                'last_accessed': getattr(memory, 'last_accessed', None).isoformat() if hasattr(getattr(memory, 'last_accessed', None), 'isoformat') else str(getattr(memory, 'last_accessed', None)),
                'consolidated': getattr(memory, 'consolidated', False),
                'semantic_extractions': getattr(memory, 'semantic_extractions', [])
                # Note: embedding not serialized (can be regenerated)
            }
        except Exception as e:
            logger.warning("Error serializing episodic memory: %s", e)
            return {'error': str(e), 'memory_id': getattr(memory, 'memory_id', 'unknown')}
    
    def _serialize_semantic_memory(self, knowledge) -> Dict:
        """Serialize a single semantic memory."""
        try:
            return {
                'knowledge_id': getattr(knowledge, 'knowledge_id', ''),
                'knowledge_type': getattr(knowledge, 'knowledge_type', ''),
                'content': getattr(knowledge, 'content', ''),
                'confidence': getattr(knowledge, 'confidence', 0.5),
                'source_episodes': getattr(knowledge, 'source_episodes', []),
                'extraction_round': getattr(knowledge, 'extraction_round', 0),
                'last_updated': getattr(knowledge, 'last_updated', None).isoformat() if hasattr(getattr(knowledge, 'last_updated', None), 'isoformat') else str(getattr(knowledge, 'last_updated', None)),
                'applicable_problem_types': getattr(knowledge, 'applicable_problem_types', []),
                'applicable_actions': getattr(knowledge, 'applicable_actions', []),
                'validation_count': getattr(knowledge, 'validation_count', 0),
                'invalidation_count': getattr(knowledge, 'invalidation_count', 0),
                'last_validated': getattr(knowledge, 'last_validated', None).isoformat() if hasattr(getattr(knowledge, 'last_validated', None), 'isoformat') else str(getattr(knowledge, 'last_validated', None)),
                'learned_from': getattr(knowledge, 'learned_from', None),
                'is_tradeable': getattr(knowledge, 'is_tradeable', True),
                'original_owner': getattr(knowledge, 'original_owner', None),
                'knowledge_value': getattr(knowledge, 'knowledge_value', 1.0),
                'trade_history': getattr(knowledge, 'trade_history', []),
                'knowledge_topic': getattr(knowledge, 'knowledge_topic', None)
                # Note: embedding not serialized (can be regenerated)
            }
        except Exception as e:
            logger.warning("Error serializing semantic memory: %s", e)
            return {'error': str(e), 'knowledge_id': getattr(knowledge, 'knowledge_id', 'unknown')}
    
    def _serialize_network(self, network, max_history_items: int = 1000) -> Dict:
        """
        Serialize network state.
        
        Phase 18.3: Enhanced to serialize complete message_history and trust_history.
        
        Args:
            network: AgentNetwork instance to serialize
            max_history_items: Maximum number of history items to serialize (default 1000)
            
        Returns:
            Dictionary containing complete network state
        """
        from cosm.core.agent_action import AgentMessage
        
        metrics = network.get_metrics()
        
        # Serialize message_history (with configurable limit)
        message_history_serialized = []
        messages_to_serialize = network.message_history[-max_history_items:] if len(network.message_history) > max_history_items else network.message_history
        
        for message in messages_to_serialize:
            if hasattr(message, 'to_dict'):
                message_history_serialized.append(message.to_dict())
            else:
                # Fallback for non-AgentMessage objects
                message_history_serialized.append({
                    'sender_id': getattr(message, 'sender_id', ''),
                    'receiver_id': getattr(message, 'receiver_id', ''),
                    'content': str(message)
                })
        
        # Serialize trust_history (with configurable limit)
        # Use "::" as delimiter to avoid issues with agent IDs containing underscores
        trust_history_serialized = {}
        for key, trust_values in network.trust_history.items():
            # Serialize recent trust values
            values_to_serialize = trust_values[-max_history_items:] if len(trust_values) > max_history_items else trust_values
            trust_history_serialized[f"{key[0]}::{key[1]}"] = values_to_serialize.copy()
        
        # Serialize message_queue if it exists
        message_queue_serialized = []
        if hasattr(network, 'message_queue') and network.message_queue:
            queue_to_serialize = network.message_queue[-max_history_items:] if len(network.message_queue) > max_history_items else network.message_queue
            for message in queue_to_serialize:
                if hasattr(message, 'to_dict'):
                    message_queue_serialized.append(message.to_dict())
                else:
                    message_queue_serialized.append(str(message))
        
        state = {
            'topology_type': network.topology_type,
            'network_params': getattr(network, 'network_params', {}).copy() if hasattr(network, 'network_params') else {},
            'adjacency_matrix': {
                f"{k[0]}::{k[1]}": v for k, v in network.adjacency_matrix.items()
            },
            'connection_weights': {
                f"{k[0]}::{k[1]}": v for k, v in network.connection_weights.items()
            },
            'connection_costs': {
                f"{k[0]}::{k[1]}": v for k, v in network.connection_costs.items()
            },
            'message_capacity': {
                f"{k[0]}::{k[1]}": v for k, v in network.message_capacity.items()
            },
            'metrics': {
                'density': metrics.density,
                'average_trust': metrics.average_trust,
                'message_volume': metrics.message_volume,
                'communities': metrics.communities
            },
            'trust_evolution_rate': network.trust_evolution_rate,
            'connection_decay': network.connection_decay,
            'initial_trust': network.initial_trust,
            'message_history': message_history_serialized,
            'message_history_total_count': len(network.message_history),
            'message_history_serialized_count': len(message_history_serialized),
            'message_history_truncated': len(network.message_history) > max_history_items,
            'trust_history': trust_history_serialized,
            'trust_history_total_count': sum(len(v) for v in network.trust_history.values()),
            'trust_history_serialized_count': sum(len(v) for v in trust_history_serialized.values()),
            'trust_history_truncated': any(len(v) > max_history_items for v in network.trust_history.values()),
            'message_queue': message_queue_serialized,
            'message_queue_total_count': len(network.message_queue) if hasattr(network, 'message_queue') else 0,
            'message_queue_serialized_count': len(message_queue_serialized),
            'message_queue_truncated': hasattr(network, 'message_queue') and len(network.message_queue) > max_history_items
        }
        
        return state
    
    def _serialize_execution_engine(self, execution_engine, max_history_items: int = 1000) -> Dict:
        """
        Serialize execution engine state.
        
        Phase 18.4: Enhanced to serialize complete state_log and queue states.
        
        Args:
            execution_engine: COSMExecutionEngine instance to serialize
            max_history_items: Maximum number of history items to serialize (default 1000)
            
        Returns:
            Dictionary containing complete execution engine state
        """
        # Serialize state_log
        state_log_serialized = []
        if hasattr(execution_engine, 'state_log') and execution_engine.state_log:
            log_entries = execution_engine.state_log.log
            log_to_serialize = log_entries[-max_history_items:] if len(log_entries) > max_history_items else log_entries
            
            for entry in log_to_serialize:
                state_log_serialized.append({
                    'timestep': entry.get('timestep', 0),
                    'state': self._deep_copy_dict(entry.get('state', {}))
                })
        
        # Serialize action_queue (if async mode)
        action_queue_serialized = []
        if hasattr(execution_engine, 'action_queue') and execution_engine.action_queue:
            # Convert Queue to list (drain the queue)
            action_queue_list = []
            while not execution_engine.action_queue.empty():
                try:
                    action_queue_list.append(execution_engine.action_queue.get_nowait())
                except:
                    break
            
            # Serialize actions
            queue_to_serialize = action_queue_list[-max_history_items:] if len(action_queue_list) > max_history_items else action_queue_list
            for action in queue_to_serialize:
                if hasattr(action, 'agent_id'):
                    # It's an AgentAction
                    action_queue_serialized.append({
                        'agent_id': action.agent_id,
                        'action_type': action.action_type,
                        'action_parameters': self._deep_copy_dict(action.action_parameters) if hasattr(action, 'action_parameters') else {},
                        'lifepoints_investment': getattr(action, 'lifepoints_investment', 0.0),
                        'target_agents': getattr(action, 'target_agents', []).copy() if hasattr(action, 'target_agents') else []
                    })
                else:
                    # Unknown type, serialize as string
                    action_queue_serialized.append(str(action))
            
            # Note: Queue is drained during serialization - items will need to be re-queued on restore
            # For now, we don't re-queue during serialization to avoid side effects
        
        # Serialize message_queue (if async mode)
        message_queue_serialized = []
        if hasattr(execution_engine, 'message_queue') and execution_engine.message_queue:
            # Convert Queue to list (drain the queue)
            message_queue_list = []
            while not execution_engine.message_queue.empty():
                try:
                    message_queue_list.append(execution_engine.message_queue.get_nowait())
                except:
                    break
            
            # Serialize messages
            queue_to_serialize = message_queue_list[-max_history_items:] if len(message_queue_list) > max_history_items else message_queue_list
            for message in queue_to_serialize:
                if hasattr(message, 'to_dict'):
                    message_queue_serialized.append(message.to_dict())
                else:
                    message_queue_serialized.append(str(message))
        
        state = {
            'current_timestep': execution_engine.current_timestep,
            'execution_mode': execution_engine.execution_mode,
            'state_log': state_log_serialized,
            'state_log_total_count': len(execution_engine.state_log.log) if hasattr(execution_engine, 'state_log') and execution_engine.state_log else 0,
            'state_log_serialized_count': len(state_log_serialized),
            'state_log_truncated': hasattr(execution_engine, 'state_log') and execution_engine.state_log and len(execution_engine.state_log.log) > max_history_items,
            'action_queue': action_queue_serialized,
            'action_queue_total_count': len(action_queue_serialized),  # Count after draining
            'action_queue_serialized_count': len(action_queue_serialized),
            'action_queue_truncated': len(action_queue_serialized) > max_history_items if action_queue_serialized else False,
            'message_queue': message_queue_serialized,
            'message_queue_total_count': len(message_queue_serialized),  # Count after draining
            'message_queue_serialized_count': len(message_queue_serialized),
            'message_queue_truncated': len(message_queue_serialized) > max_history_items if message_queue_serialized else False,
            # Note: Queues are drained during serialization - items will be re-queued on restore
        }
        
        return state
    
    def _serialize_global_monitor(self, global_monitor, max_history_items: int = 1000) -> Dict:
        """
        Serialize global monitor state.
        
        Phase 18.5: Serialize GlobalMonitor including convergence analyzer and event log.
        
        Args:
            global_monitor: GlobalMonitor instance to serialize
            max_history_items: Maximum number of history items to serialize (default 1000)
            
        Returns:
            Dictionary containing complete global monitor state
        """
        # Serialize convergence analyzer
        convergence_state = {}
        if hasattr(global_monitor, 'convergence_analyzer') and global_monitor.convergence_analyzer:
            analyzer = global_monitor.convergence_analyzer
            convergence_state = {
                'knowledge_threshold': getattr(analyzer, 'knowledge_threshold', 0.8),
                'strategy_threshold': getattr(analyzer, 'strategy_threshold', 0.7),
                'output_threshold': getattr(analyzer, 'output_threshold', 0.9),
                'overall_threshold': getattr(analyzer, 'overall_threshold', 0.75),
                'stability_window': getattr(analyzer, 'stability_window', 3),
                'convergence_rate_threshold': getattr(analyzer, 'convergence_rate_threshold', 0.01),
                'convergence_history': list(getattr(analyzer, 'convergence_history', []))[-max_history_items:] if hasattr(analyzer, 'convergence_history') else [],
                'convergence_events': [
                    {
                        'timestep': getattr(event, 'timestep', 0),
                        'convergence_type': getattr(event, 'convergence_type', ''),
                        'confidence': getattr(event, 'confidence', 0.0),
                        'timestamp': getattr(event, 'timestamp', '')
                    }
                    for event in (list(getattr(analyzer, 'convergence_events', []))[-max_history_items:] if hasattr(analyzer, 'convergence_events') else [])
                ]
            }
        
        # Serialize event log
        event_log_serialized = []
        if hasattr(global_monitor, 'event_log') and global_monitor.event_log:
            events = list(global_monitor.event_log.events)[-max_history_items:] if hasattr(global_monitor.event_log, 'events') else []
            for event in events:
                event_log_serialized.append({
                    'event_type': getattr(event, 'event_type', ''),
                    'timestamp': getattr(event, 'timestamp', ''),
                    'data': self._deep_copy_dict(getattr(event, 'data', {}))
                })
        
        # Serialize alert history
        alert_history_serialized = []
        if hasattr(global_monitor, 'alert_history') and global_monitor.alert_history:
            alerts = list(global_monitor.alert_history)[-max_history_items:] if hasattr(global_monitor, 'alert_history') else []
            for alert in alerts:
                alert_history_serialized.append(self._deep_copy_dict(alert) if isinstance(alert, dict) else str(alert))
        
        state = {
            'metrics_config': self._deep_copy_dict(global_monitor.metrics_config) if hasattr(global_monitor, 'metrics_config') else {},
            'alert_conditions': self._deep_copy_dict(global_monitor.alert_conditions) if hasattr(global_monitor, 'alert_conditions') else {},
            'alert_enabled': getattr(global_monitor, 'alert_enabled', True),
            'emergence_enabled': getattr(global_monitor, 'emergence_enabled', True),
            'convergence_enabled': getattr(global_monitor, 'convergence_enabled', True),
            'convergence_analyzer': convergence_state,
            'event_log': event_log_serialized,
            'event_log_total_count': len(global_monitor.event_log.events) if hasattr(global_monitor, 'event_log') and global_monitor.event_log and hasattr(global_monitor.event_log, 'events') else 0,
            'event_log_serialized_count': len(event_log_serialized),
            'event_log_truncated': hasattr(global_monitor, 'event_log') and global_monitor.event_log and hasattr(global_monitor.event_log, 'events') and len(global_monitor.event_log.events) > max_history_items,
            'alert_history': alert_history_serialized,
            'alert_history_total_count': len(global_monitor.alert_history) if hasattr(global_monitor, 'alert_history') else 0,
            'alert_history_serialized_count': len(alert_history_serialized),
            'alert_history_truncated': hasattr(global_monitor, 'alert_history') and len(global_monitor.alert_history) > max_history_items,
            'emergence_history': list(global_monitor.emergence_history)[-max_history_items:] if hasattr(global_monitor, 'emergence_history') else []
        }
        
        return state
    
    def _serialize_local_monitor(self, local_monitor, max_history_items: int = 1000) -> Dict:
        """
        Serialize local monitor state.
        
        Phase 18.5: Serialize LocalMonitor including interaction history, model snapshots, and strategy history.
        
        Args:
            local_monitor: LocalMonitor instance to serialize
            max_history_items: Maximum number of history items to serialize (default 1000)
            
        Returns:
            Dictionary containing complete local monitor state
        """
        # Serialize interaction history
        interaction_history_serialized = {}
        if hasattr(local_monitor, 'interaction_history'):
            for agent_id, history in local_monitor.interaction_history.items():
                history_list = list(history)[-max_history_items:] if len(history) > max_history_items else list(history)
                interaction_history_serialized[agent_id] = [
                    self._deep_copy_dict(entry) if isinstance(entry, dict) else str(entry)
                    for entry in history_list
                ]
        
        # Serialize model snapshots
        model_snapshots_serialized = {}
        if hasattr(local_monitor, 'model_snapshots'):
            for agent_id, snapshots in local_monitor.model_snapshots.items():
                snapshots_list = list(snapshots)[-max_history_items:] if len(snapshots) > max_history_items else list(snapshots)
                model_snapshots_serialized[agent_id] = [
                    self._deep_copy_dict(snapshot) if isinstance(snapshot, dict) else str(snapshot)
                    for snapshot in snapshots_list
                ]
        
        # Serialize strategy history
        strategy_history_serialized = {}
        if hasattr(local_monitor, 'strategy_history'):
            for agent_id, strategies in local_monitor.strategy_history.items():
                strategies_list = list(strategies)[-max_history_items:] if len(strategies) > max_history_items else list(strategies)
                strategy_history_serialized[agent_id] = [
                    self._deep_copy_dict(strategy) if isinstance(strategy, dict) else str(strategy)
                    for strategy in strategies_list
                ]
        
        # Serialize relationship history
        relationship_history_serialized = {}
        if hasattr(local_monitor, 'relationship_history'):
            for agent_id, relationships in local_monitor.relationship_history.items():
                relationship_history_serialized[agent_id] = {}
                for other_id, trust_history in relationships.items():
                    history_list = list(trust_history)[-max_history_items:] if len(trust_history) > max_history_items else list(trust_history)
                    relationship_history_serialized[agent_id][other_id] = [
                        self._deep_copy_dict(entry) if isinstance(entry, dict) else str(entry)
                        for entry in history_list
                    ]
        
        state = {
            'interaction_history': interaction_history_serialized,
            'model_snapshots': model_snapshots_serialized,
            'strategy_history': strategy_history_serialized,
            'relationship_history': relationship_history_serialized
        }
        
        return state
    
    def _serialize_output_specification(self, output_spec) -> Dict:
        """
        Serialize output specification state.
        
        Phase 18.5: Serialize OutputSpecification including completion history.
        
        Args:
            output_spec: OutputSpecification instance to serialize
            
        Returns:
            Dictionary containing complete output specification state
        """
        state = {
            'output_type': output_spec.output_type,
            'validation_requirements': self._deep_copy_dict(output_spec.validation_requirements),
            'aggregation_rules': self._deep_copy_dict(output_spec.aggregation_rules),
            'completion_history': [
                self._deep_copy_dict(entry) if isinstance(entry, dict) else str(entry)
                for entry in output_spec.completion_history
            ] if hasattr(output_spec, 'completion_history') and output_spec.completion_history else []
        }
        
        return state
    
    def _serialize_provenance_tracker(self, provenance_tracker) -> Dict:
        """
        Serialize provenance tracker state.
        
        Phase 18.5: Serialize ProvenanceTracker including all provenance records.
        
        Args:
            provenance_tracker: ProvenanceTracker instance to serialize
            
        Returns:
            Dictionary containing complete provenance tracker state
        """
        # Serialize provenance records
        provenance_records_serialized = {}
        if hasattr(provenance_tracker, 'provenance_records'):
            for solution_id, record in provenance_tracker.provenance_records.items():
                # Serialize versions
                versions_serialized = []
                for version in getattr(record, 'versions', []):
                    versions_serialized.append({
                        'version': getattr(version, 'version', 0),
                        'timestep': getattr(version, 'timestep', 0),
                        'content': getattr(version, 'content', ''),
                        'agent_id': getattr(version, 'agent_id', ''),
                        'quality_metrics': self._deep_copy_dict(getattr(version, 'quality_metrics', {})),
                        'confidence': getattr(version, 'confidence', 0.0),
                        'modifications': list(getattr(version, 'modifications', []))
                    })
                
                # Serialize contributors
                contributors_serialized = []
                for contributor in getattr(record, 'contributors', []):
                    contributors_serialized.append({
                        'agent_id': getattr(contributor, 'agent_id', ''),
                        'contribution_type': getattr(contributor, 'contribution_type', ''),
                        'timestep': getattr(contributor, 'timestep', 0),
                        'contribution': getattr(contributor, 'contribution', ''),
                        'evidence': list(getattr(contributor, 'evidence', [])),
                        'confidence_impact': getattr(contributor, 'confidence_impact', 0.0)
                    })
                
                # Serialize evidence chain
                evidence_chain_serialized = []
                for evidence in getattr(record, 'evidence_chain', []):
                    evidence_chain_serialized.append({
                        'source_type': getattr(evidence, 'source_type', ''),
                        'source_id': getattr(evidence, 'source_id', ''),
                        'content': getattr(evidence, 'content', ''),
                        'strength': getattr(evidence, 'strength', 0.0),
                        'timestep': getattr(evidence, 'timestep', 0)
                    })
                
                provenance_records_serialized[solution_id] = {
                    'solution_id': getattr(record, 'solution_id', solution_id),
                    'solution_type': getattr(record, 'solution_type', ''),
                    'origin_agent': getattr(record, 'origin_agent', ''),
                    'origin_timestep': getattr(record, 'origin_timestep', 0),
                    'origin_content': getattr(record, 'origin_content', ''),
                    'origin_reasoning': getattr(record, 'origin_reasoning', ''),
                    'versions': versions_serialized,
                    'current_version': versions_serialized[-1] if versions_serialized else None,
                    'contributors': contributors_serialized,
                    'contributor_agents': list(getattr(record, 'contributor_agents', set())),
                    'evidence_chain': evidence_chain_serialized,
                    'reasoning_chain': list(getattr(record, 'reasoning_chain', [])),
                    'confidence': getattr(record, 'confidence', 0.5),
                    'quality_metrics': self._deep_copy_dict(getattr(record, 'quality_metrics', {})),
                    'created_at': getattr(record, 'created_at', ''),
                    'last_updated': getattr(record, 'last_updated', ''),
                    'tags': list(getattr(record, 'tags', []))
                }
        
        state = {
            'provenance_records': provenance_records_serialized,
            'agent_solutions': {
                agent_id: list(solution_ids)
                for agent_id, solution_ids in provenance_tracker.agent_solutions.items()
            } if hasattr(provenance_tracker, 'agent_solutions') else {},
            'timestep_solutions': {
                str(timestep): list(solution_ids)
                for timestep, solution_ids in provenance_tracker.timestep_solutions.items()
            } if hasattr(provenance_tracker, 'timestep_solutions') else {},
            'solution_index': {
                solution_type: list(solution_ids)
                for solution_type, solution_ids in provenance_tracker.solution_index.items()
            } if hasattr(provenance_tracker, 'solution_index') else {},
            'next_solution_id': getattr(provenance_tracker, '_next_solution_id', 1)
        }
        
        return state
    
    def _calculate_checksum(self, serialized: SerializedState) -> str:
        """Calculate checksum for serialized state."""
        # Create a string representation for hashing
        # Use to_dict which handles serialization properly
        state_dict = self.to_dict(serialized)
        # Convert to JSON string for hashing (this handles non-serializable objects)
        data_str = json.dumps(state_dict, sort_keys=True, default=str)
        checksum = hashlib.sha256(data_str.encode('utf-8')).hexdigest()
        return checksum
    
    def to_dict(self, serialized: SerializedState) -> Dict:
        """Convert SerializedState to dictionary."""
        # Manually convert to avoid deepcopy issues with non-serializable objects
        return {
            'version': serialized.version,
            'timestamp': serialized.timestamp,
            'checksum': serialized.checksum,
            'cosm_config': serialized.cosm_config,
            'environment_state': serialized.environment_state,
            'agent_states': serialized.agent_states,
            'network_state': serialized.network_state,
            'execution_state': serialized.execution_state,
            'global_monitor_state': serialized.global_monitor_state,
            'local_monitor_state': serialized.local_monitor_state,
            'output_spec_state': serialized.output_spec_state,
            'provenance_tracker_state': serialized.provenance_tracker_state,
            'metadata': serialized.metadata
        }
    
    def to_json(self, serialized: SerializedState, indent: int = 2) -> str:
        """Serialize to JSON string."""
        return json.dumps(
            self.to_dict(serialized),
            indent=indent,
            default=str  # Handle non-serializable objects
        )
    
    def to_pickle(self, serialized: SerializedState) -> bytes:
        """Serialize to pickle bytes."""
        return pickle.dumps(serialized)
    
    def save_to_file(self, serialized: SerializedState, filepath: str) -> None:
        """Save serialized state to file."""
        if self.format == "json":
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write(self.to_json(serialized))
        elif self.format == "pickle":
            with open(filepath, 'wb') as f:
                f.write(self.to_pickle(serialized))
        
        logger.info("Saved serialized state to %s", filepath)


class StateRestorer:
    """
    Restores COSM state from serialized data.
    
    Phase 18: Enhanced to restore all agent state completely.
    """
    
    def __init__(self):
        """Initialize restorer."""
        pass
    
    def _deep_copy_dict(self, d: Dict) -> Dict:
        """Deep copy dictionary, handling nested structures."""
        import copy
        try:
            return copy.deepcopy(d)
        except Exception as e:
            logger.warning("Error deep copying dict, using shallow copy: %s", e)
            return d.copy() if isinstance(d, dict) else d
    
    def restore_from_dict(self, state_dict: Dict, cosm_class) -> 'COSM':
        """
        Restore COSM from dictionary.
        
        Args:
            state_dict: Dictionary containing serialized state
            cosm_class: COSM class to instantiate
            
        Returns:
            Restored COSM instance
        """
        logger.info("Restoring COSM from serialized state")
        
        # Validate version
        version = state_dict.get('version', '0.0')
        if version != STATE_FORMAT_VERSION:
            logger.warning("State version mismatch: %s (expected %s)", version, STATE_FORMAT_VERSION)
            # Phase 18.8: Apply migrations / normalization
            state_dict = migrate_state_dict(state_dict, target_version=STATE_FORMAT_VERSION)
            version = state_dict.get('version', STATE_FORMAT_VERSION)
        
        # Restore COSM config
        cosm_config = state_dict.get('cosm_config', {})
        
        # Create COSM instance
        cosm = cosm_class(cosm_config)
        
        # Restore environment
        self._restore_environment(cosm.environment, state_dict.get('environment_state', {}))
        
        # Restore agents
        self._restore_agents(cosm, state_dict.get('agent_states', {}))
        
        # Restore network
        self._restore_network(cosm.network, state_dict.get('network_state', {}))
        
        # Restore execution engine
        self._restore_execution_engine(cosm.execution_engine, state_dict.get('execution_state', {}))
        
        # Phase 18.5: Restore additional COSM components
        self._restore_global_monitor(cosm.global_monitor, state_dict.get('global_monitor_state', {}))
        self._restore_local_monitor(cosm.local_monitor, state_dict.get('local_monitor_state', {}))
        self._restore_output_specification(cosm.output_spec, state_dict.get('output_spec_state', {}))
        self._restore_provenance_tracker(cosm.provenance_tracker, state_dict.get('provenance_tracker_state', {}))
        
        # Reinitialize network topology if needed
        agent_ids = [agent.agent_id for agent in cosm.agents]
        if agent_ids:
            # Ensure network is initialized
            if not cosm.network.adjacency_matrix:
                cosm.network.initialize_topology(agent_ids)
        
        logger.info("COSM restored successfully (timestep: %d)", cosm.execution_engine.current_timestep)
        
        return cosm
    
    def restore_from_json(self, json_str: str, cosm_class) -> 'COSM':
        """Restore COSM from JSON string."""
        state_dict = json.loads(json_str)
        return self.restore_from_dict(state_dict, cosm_class)
    
    def restore_from_pickle(self, pickle_bytes: bytes, cosm_class) -> 'COSM':
        """Restore COSM from pickle bytes."""
        serialized = pickle.loads(pickle_bytes)
        if isinstance(serialized, SerializedState):
            state_dict = asdict(serialized)
        else:
            state_dict = serialized
        return self.restore_from_dict(state_dict, cosm_class)
    
    def restore_from_file(self, filepath: str, cosm_class, format: str = "json") -> 'COSM':
        """Restore COSM from file."""
        if format == "json":
            with open(filepath, 'r', encoding='utf-8') as f:
                json_str = f.read()
            return self.restore_from_json(json_str, cosm_class)
        elif format == "pickle":
            with open(filepath, 'rb') as f:
                pickle_bytes = f.read()
            return self.restore_from_pickle(pickle_bytes, cosm_class)
        else:
            raise ValueError(f"Unsupported format: {format}")
    
    def _restore_environment(self, environment, env_state: Dict) -> None:
        """
        Restore environment state.
        
        Phase 18.2: Enhanced to restore complete state history and ledgers.
        
        Args:
            environment: Environment instance to restore
            env_state: Dictionary containing serialized environment state
        """
        from cosm.core.environment import EnvironmentState
        from cosm.core.agent_action import AgentAction, AgentMessage
        
        # Restore current state
        environment.state = self._deep_copy_dict(env_state.get('current_state', {}))
        environment.timestep = env_state.get('timestep', 0)
        
        # Restore observation rules
        if 'observation_rules' in env_state:
            environment.agent_observation_rules = self._deep_copy_dict(env_state['observation_rules'])
        
        # Restore state history (Phase 18.2: Full restoration)
        environment.state_history = []
        state_history_serialized = env_state.get('state_history', [])
        
        for state_dict in state_history_serialized:
            # Restore processed actions
            processed_actions = []
            for action_dict in state_dict.get('processed_actions', []):
                try:
                    # Restore messages if present
                    messages = []
                    for msg_dict in action_dict.get('messages', []):
                        if isinstance(msg_dict, dict):
                            messages.append(AgentMessage(
                                sender_id=msg_dict.get('sender_id', ''),
                                receiver_id=msg_dict.get('receiver_id', ''),
                                content=msg_dict.get('content', ''),
                                message_type=msg_dict.get('message_type', 'communication'),
                                size=msg_dict.get('size', 1),
                                metadata=msg_dict.get('metadata', {})
                            ))
                    
                    action = AgentAction(
                        agent_id=action_dict.get('agent_id', ''),
                        action_type=action_dict.get('action_type', 'observe'),
                        action_parameters=self._deep_copy_dict(action_dict.get('action_parameters', {})),
                        lifepoints_investment=action_dict.get('lifepoints_investment', 0.0),
                        target_agents=action_dict.get('target_agents', []).copy(),
                        messages=messages
                    )
                    processed_actions.append(action)
                except Exception as e:
                    logger.warning("Error restoring action in state history: %s", e)
                    # Create minimal action if restoration fails
                    processed_actions.append(AgentAction(
                        agent_id=action_dict.get('agent_id', ''),
                        action_type=action_dict.get('action_type', 'observe'),
                        action_parameters={}
                    ))
            
            # Create EnvironmentState
            env_state_obj = EnvironmentState(
                timestep=state_dict.get('timestep', 0),
                state=self._deep_copy_dict(state_dict.get('state', {})),
                processed_actions=processed_actions,
                resource_transfers=self._deep_copy_dict(state_dict.get('resource_transfers', {}))
            )
            environment.state_history.append(env_state_obj)
        
        # Restore interaction ledger (Phase 18.2: Full restoration)
        environment.interaction_ledger = []
        interaction_ledger_serialized = env_state.get('interaction_ledger', [])
        for entry in interaction_ledger_serialized:
            environment.interaction_ledger.append(self._deep_copy_dict(entry))
        
        # Restore resource transfer ledger (Phase 18.2: Full restoration)
        environment.resource_transfer_ledger = []
        resource_transfer_ledger_serialized = env_state.get('resource_transfer_ledger', [])
        for entry in resource_transfer_ledger_serialized:
            environment.resource_transfer_ledger.append(self._deep_copy_dict(entry))
        
        # Log restoration info
        if env_state.get('state_history_truncated', False):
            logger.info("Environment state history was truncated during serialization (%d/%d items restored)",
                       len(environment.state_history), env_state.get('state_history_total_count', 0))
        if env_state.get('interaction_ledger_truncated', False):
            logger.info("Environment interaction ledger was truncated during serialization (%d/%d items restored)",
                       len(environment.interaction_ledger), env_state.get('interaction_ledger_total_count', 0))
    
    def _restore_agents(self, cosm: 'COSM', agent_states: Dict[str, Dict]) -> None:
        """
        Restore agent states.
        
        Phase 18: Enhanced to handle circular references by restoring in two passes.
        """
        # Clear existing agents
        cosm.agents = []
        
        # First pass: Create all agents (without restoring references)
        agent_lookup = {}
        for agent_id, agent_state in agent_states.items():
            agent = self._restore_agent(agent_state, agent_lookup=None)  # No lookup yet
            cosm.agents.append(agent)
            agent_lookup[agent_id] = agent
        
        # Second pass: Restore circular references now that all agents exist
        for agent in cosm.agents:
            agent_state = agent_states.get(agent.agent_id, {})
            # Restore model_of_reality with agent references
            if 'model_of_reality' in agent_state:
                agent.model_of_reality = self._restore_model_of_reality(
                    agent_state['model_of_reality'],
                    agent_lookup=agent_lookup
                )
            # Restore social_model with agent references
            if 'social_model' in agent_state:
                agent.social_model = self._restore_social_model(
                    agent_state['social_model'],
                    agent_lookup=agent_lookup
                )
        
        # Update agent lookup if it exists
        if hasattr(cosm, '_agent_lookup'):
            cosm._agent_lookup = {agent.agent_id: agent for agent in cosm.agents}
    
    def _restore_agent(self, agent_state: Dict, agent_lookup: Optional[Dict[str, 'Agent']] = None) -> 'Agent':
        """
        Restore single agent from state.
        
        Phase 18: Enhanced to restore all agent state completely.
        
        Args:
            agent_state: Dictionary containing serialized agent state
            agent_lookup: Optional dictionary mapping agent_id to Agent for restoring references
            
        Returns:
            Restored Agent instance
        """
        from cosm.core.agent import Agent
        from cosm.core.agent_conditions import AgentConditions
        from cosm.core.agent_action import AgentMessage
        
        # Create agent with restored personality
        agent = Agent(
            agent_id=agent_state['agent_id'],
            personality=agent_state.get('personality', {}).copy() if isinstance(agent_state.get('personality'), dict) else agent_state.get('personality', {}),
            initial_conditions={
                'lifepoints': agent_state.get('conditions', {}).get('lifepoints', 1000.0),
                'game_properties': agent_state.get('conditions', {}).get('game_properties', {}).copy(),
                'visibility_rules': agent_state.get('conditions', {}).get('visibility_rules', {}).copy()
            },
            allowed_actions=agent_state.get('allowed_actions', []).copy() if agent_state.get('allowed_actions') else [],
            observation_permissions=agent_state.get('observation_permissions', {}).copy() if agent_state.get('observation_permissions') else {}
        )
        
        # Restore internal state (Phase 18: Full restoration)
        # Note: model_of_reality will be fully restored in second pass after all agents exist
        # Store serialized version for now
        agent.model_of_reality = agent_state.get('model_of_reality', {}).copy()
        agent.social_model = self._restore_social_model(
            agent_state.get('social_model', {}),
            agent_lookup=agent_lookup
        )
        agent.interaction_history = agent_state.get('interaction_history', []).copy()
        
        # Restore message history (convert dicts back to AgentMessage objects if needed)
        message_history = agent_state.get('message_history', [])
        restored_messages = []
        for msg_data in message_history:
            if isinstance(msg_data, dict):
                # Try to restore as AgentMessage
                try:
                    msg = AgentMessage(
                        sender_id=msg_data.get('sender_id', ''),
                        receiver_id=msg_data.get('receiver_id', ''),
                        content=msg_data.get('content', ''),
                        message_type=msg_data.get('message_type', 'communication')
                    )
                    restored_messages.append(msg)
                except Exception:
                    # If restoration fails, keep as dict
                    restored_messages.append(msg_data)
            else:
                restored_messages.append(msg_data)
        agent.message_history = restored_messages
        
        # Restore conditions (may have been updated during restoration)
        conditions_dict = agent_state.get('conditions', {})
        agent.conditions.lifepoints = conditions_dict.get('lifepoints', 1000.0)
        agent.conditions.game_properties = conditions_dict.get('game_properties', {}).copy()
        agent.conditions.visibility_rules = conditions_dict.get('visibility_rules', {}).copy()
        
        # Restore intelligence and positioning
        if 'intelligence_rating' in agent_state:
            agent.intelligence_rating = agent_state['intelligence_rating']
        if 'personality_position' in agent_state:
            agent.personality_position = agent_state['personality_position'].copy()
        if 'current_position' in agent_state:
            agent.current_position = agent_state['current_position'].copy()
        
        # Restore conviction spectrums
        if 'conviction_spectrums' in agent_state:
            agent.conviction_spectrums = self._restore_conviction_spectrums(
                agent_state['conviction_spectrums']
            )
        
        # Restore current stimulus (Phase 18: Enhanced)
        if 'current_stimulus' in agent_state and agent_state['current_stimulus']:
            from cosm.core.environment import AgentStimulus
            from cosm.core.agent_action import AgentMessage as AM
            stim_dict = agent_state['current_stimulus']
            
            # Restore messages in stimulus
            stim_messages = []
            for msg_data in stim_dict.get('messages', []):
                if isinstance(msg_data, dict):
                    try:
                        stim_messages.append(AM(
                            sender_id=msg_data.get('sender_id', ''),
                            receiver_id=msg_data.get('receiver_id', ''),
                            content=msg_data.get('content', ''),
                            message_type=msg_data.get('message_type', 'communication')
                        ))
                    except Exception:
                        pass
            
            agent.current_stimulus = AgentStimulus(
                agent_id=stim_dict.get('agent_id', agent.agent_id),
                observable_state=stim_dict.get('observable_state', {}).copy(),
                messages=stim_messages,
                action_results=stim_dict.get('action_results', {}).copy()
            )
        
        # Restore memory (Phase 18: Enhanced restoration)
        if 'memory_state' in agent_state:
            self._restore_memory(agent, agent_state['memory_state'])
        
        # Restore reasoning engine (Phase 18: New)
        if 'reasoning_engine_state' in agent_state and agent_state['reasoning_engine_state']:
            self._restore_reasoning_engine(agent, agent_state['reasoning_engine_state'])
        
        return agent
    
    def _restore_social_model(self, social_model_serialized: Dict, agent_lookup: Optional[Dict[str, 'Agent']] = None) -> Dict:
        """
        Restore social model, handling circular references.
        
        Phase 18: Restores agent references from agent_id strings.
        
        Args:
            social_model_serialized: Serialized social model
            agent_lookup: Dictionary mapping agent_id to Agent instances
            
        Returns:
            Restored social model with agent references restored
        """
        restored = {}
        
        for agent_id, relationship_data in social_model_serialized.items():
            if isinstance(relationship_data, dict):
                restored_relationship = {}
                for key, value in relationship_data.items():
                    # Check if value is an agent reference string
                    if isinstance(value, str) and value.startswith("<agent_ref:"):
                        # Extract agent_id and restore reference
                        ref_agent_id = value.replace("<agent_ref:", "").replace(">", "")
                        if agent_lookup and ref_agent_id in agent_lookup:
                            restored_relationship[key] = agent_lookup[ref_agent_id]
                        else:
                            # If agent not found, keep as string reference
                            restored_relationship[key] = value
                    elif isinstance(value, list):
                        # Handle lists that might contain agent references
                        restored_list = []
                        for item in value:
                            if isinstance(item, str) and item.startswith("<agent_ref:"):
                                ref_agent_id = item.replace("<agent_ref:", "").replace(">", "")
                                if agent_lookup and ref_agent_id in agent_lookup:
                                    restored_list.append(agent_lookup[ref_agent_id])
                                else:
                                    restored_list.append(item)
                            else:
                                restored_list.append(item)
                        restored_relationship[key] = restored_list
                    else:
                        restored_relationship[key] = value
                restored[agent_id] = restored_relationship
            else:
                restored[agent_id] = relationship_data
        
        return restored
    
    def _restore_model_of_reality(self, model_serialized: Dict, agent_lookup: Optional[Dict[str, 'Agent']] = None) -> Dict:
        """
        Restore model_of_reality, handling Agent object references.
        
        Phase 18: Restores agent references from agent_id strings.
        
        Args:
            model_serialized: Serialized model of reality
            agent_lookup: Dictionary mapping agent_id to Agent instances
            
        Returns:
            Restored model with agent references restored
        """
        restored = {}
        
        for key, value in model_serialized.items():
            if isinstance(value, dict):
                # Recursively restore nested dicts
                restored[key] = self._restore_model_of_reality(value, agent_lookup)
            elif isinstance(value, list):
                # Handle lists that might contain agent references
                restored_list = []
                for item in value:
                    if isinstance(item, str) and item.startswith("<agent_ref:"):
                        ref_agent_id = item.replace("<agent_ref:", "").replace(">", "")
                        if agent_lookup and ref_agent_id in agent_lookup:
                            restored_list.append(agent_lookup[ref_agent_id])
                        else:
                            restored_list.append(item)
                    else:
                        restored_list.append(item)
                restored[key] = restored_list
            elif isinstance(value, str) and value.startswith("<agent_ref:"):
                # Agent reference string - restore to Agent object
                ref_agent_id = value.replace("<agent_ref:", "").replace(">", "")
                if agent_lookup and ref_agent_id in agent_lookup:
                    restored[key] = agent_lookup[ref_agent_id]
                else:
                    # If agent not found, keep as string reference
                    restored[key] = value
            else:
                # Regular value
                restored[key] = value
        
        return restored
    
    def _restore_memory(self, agent: 'Agent', memory_state: Dict) -> None:
        """
        Restore agent memory state.
        
        Phase 18: Enhanced to restore recent memories and reinitialize memory system.
        
        Args:
            agent: Agent instance to restore memory for
            memory_state: Serialized memory state
        """
        if not memory_state.get('initialized', False):
            return
        
        try:
            # Restore memory configuration if available
            if 'memory_config' in memory_state and memory_state['memory_config']:
                # Memory config will be restored when memory stores are reinitialized
                pass
            
            # Restore episodic memories
            if 'recent_episodes' in memory_state and agent.memory_initialized:
                from agents.memory.episodic import EpisodicMemory
                from datetime import datetime
                
                for ep_dict in memory_state['recent_episodes']:
                    try:
                        # Parse timestamp
                        timestamp = None
                        if ep_dict.get('timestamp'):
                            try:
                                timestamp = datetime.fromisoformat(ep_dict['timestamp'].replace('Z', '+00:00'))
                            except:
                                timestamp = datetime.now()
                        
                        last_accessed = None
                        if ep_dict.get('last_accessed'):
                            try:
                                last_accessed = datetime.fromisoformat(ep_dict['last_accessed'].replace('Z', '+00:00'))
                            except:
                                pass
                        
                        # Create episodic memory
                        episode = EpisodicMemory(
                            memory_id=ep_dict.get('memory_id', ''),
                            timestamp=timestamp or datetime.now(),
                            round_num=ep_dict.get('round_num', 0),
                            episode_type=ep_dict.get('episode_type', ''),
                            what=ep_dict.get('what', ''),
                            when=ep_dict.get('when', {}),
                            where=ep_dict.get('where', {}),
                            who=ep_dict.get('who', []),
                            why=ep_dict.get('why', ''),
                            problem=ep_dict.get('problem', ''),
                            problem_type=ep_dict.get('problem_type', ''),
                            agent_state=ep_dict.get('agent_state', {}),
                            other_agents_state=ep_dict.get('other_agents_state', []),
                            outcome=ep_dict.get('outcome', {}),
                            strength=ep_dict.get('strength', 1.0),
                            access_count=ep_dict.get('access_count', 0),
                            last_accessed=last_accessed,
                            consolidated=ep_dict.get('consolidated', False),
                            semantic_extractions=ep_dict.get('semantic_extractions', [])
                        )
                        
                        # Add to memory store
                        if hasattr(agent, 'memory_episodic') and agent.memory_episodic:
                            agent.memory_episodic.add_episode(episode)
                    except Exception as e:
                        logger.warning("Error restoring episodic memory: %s", e)
            
            # Restore semantic memories
            if 'recent_knowledge' in memory_state and agent.memory_initialized:
                from agents.memory.semantic import SemanticMemory
                from datetime import datetime
                
                for k_dict in memory_state['recent_knowledge']:
                    try:
                        # Parse timestamps
                        last_updated = datetime.now()
                        if k_dict.get('last_updated'):
                            try:
                                last_updated = datetime.fromisoformat(k_dict['last_updated'].replace('Z', '+00:00'))
                            except:
                                pass
                        
                        last_validated = None
                        if k_dict.get('last_validated'):
                            try:
                                last_validated = datetime.fromisoformat(k_dict['last_validated'].replace('Z', '+00:00'))
                            except:
                                pass
                        
                        # Create semantic memory
                        knowledge = SemanticMemory(
                            knowledge_id=k_dict.get('knowledge_id', ''),
                            knowledge_type=k_dict.get('knowledge_type', ''),
                            content=k_dict.get('content', ''),
                            confidence=k_dict.get('confidence', 0.5),
                            source_episodes=k_dict.get('source_episodes', []),
                            extraction_round=k_dict.get('extraction_round', 0),
                            last_updated=last_updated,
                            applicable_problem_types=k_dict.get('applicable_problem_types', []),
                            applicable_actions=k_dict.get('applicable_actions', []),
                            validation_count=k_dict.get('validation_count', 0),
                            invalidation_count=k_dict.get('invalidation_count', 0),
                            last_validated=last_validated,
                            learned_from=k_dict.get('learned_from'),
                            is_tradeable=k_dict.get('is_tradeable', True),
                            original_owner=k_dict.get('original_owner'),
                            knowledge_value=k_dict.get('knowledge_value', 1.0),
                            trade_history=k_dict.get('trade_history', []),
                            knowledge_topic=k_dict.get('knowledge_topic')
                        )
                        
                        # Add to memory store
                        if hasattr(agent, 'memory_semantic') and agent.memory_semantic:
                            agent.memory_semantic.add_knowledge(knowledge)
                    except Exception as e:
                        logger.warning("Error restoring semantic memory: %s", e)
        
        except Exception as e:
            logger.warning("Error restoring memory for agent %s: %s", agent.agent_id, e)
    
    def _restore_reasoning_engine(self, agent: 'Agent', reasoning_state: Dict) -> None:
        """
        Restore reasoning engine state if it was initialized.
        
        Phase 18: New method to restore reasoning engine.
        
        Args:
            agent: Agent instance
            reasoning_state: Serialized reasoning engine state
        """
        # Note: Reasoning engine restoration depends on the specific implementation
        # For now, we'll store the state and let the reasoning engine restore itself if it has a restore method
        if hasattr(agent, 'reasoning_engine') and agent.reasoning_engine:
            try:
                if hasattr(agent.reasoning_engine, 'restore_state'):
                    agent.reasoning_engine.restore_state(reasoning_state)
                # Otherwise, state is stored but engine will continue from current state
            except Exception as e:
                logger.warning("Error restoring reasoning engine for agent %s: %s", agent.agent_id, e)
    
    def _restore_conviction_spectrums(self, spectrums_dict: Dict) -> Dict:
        """Restore conviction spectrums."""
        restored = {}
        
        try:
            from agents.conviction_manager import ConvictionSpectrum
            
            for name, spec_dict in spectrums_dict.items():
                if isinstance(spec_dict, dict):
                    # Check ConvictionSpectrum constructor signature
                    # It may take different parameters
                    initial_value = spec_dict.get('initial_value', 0.0)
                    try:
                        # Try with name parameter
                        spectrum = ConvictionSpectrum(name=name, initial_value=initial_value)
                    except TypeError:
                        try:
                            # Try with spectrum_name parameter
                            spectrum = ConvictionSpectrum(spectrum_name=name, initial_value=initial_value)
                        except TypeError:
                            # Try with just initial_value
                            spectrum = ConvictionSpectrum(initial_value=initial_value)
                            if hasattr(spectrum, 'name'):
                                spectrum.name = name
                            elif hasattr(spectrum, 'spectrum_name'):
                                spectrum.spectrum_name = name
                    
                    # Set current value
                    if hasattr(spectrum, 'current_value'):
                        spectrum.current_value = spec_dict.get('current_value', initial_value)
                    
                    restored[name] = spectrum
                else:
                    restored[name] = spec_dict
        except (ImportError, Exception) as e:
            logger.warning("Error restoring conviction spectrums: %s, storing as dict", e)
            restored = spectrums_dict
        
        return restored
    
    def _restore_network(self, network, network_state: Dict) -> None:
        """
        Restore network state.
        
        Phase 18.3: Enhanced to restore complete message_history and trust_history.
        
        Args:
            network: AgentNetwork instance to restore
            network_state: Dictionary containing serialized network state
        """
        from cosm.core.agent_action import AgentMessage
        from collections import defaultdict
        
        network.topology_type = network_state.get('topology_type', 'fully_connected')
        
        # Restore network_params if they exist
        if 'network_params' in network_state:
            network_params = network_state['network_params']
            if hasattr(network, 'network_params'):
                network.network_params = self._deep_copy_dict(network_params)
        
        # Helper function to parse keys (supports both :: and _ formats for backward compatibility)
        def parse_key(key_str):
            """Parse key string into tuple, supporting both :: and _ formats."""
            if '::' in key_str:
                parts = key_str.split('::', 1)
                return tuple(parts) if len(parts) == 2 else None
            else:
                # Fallback for old format (may not work correctly if agent IDs contain underscores)
                parts = key_str.split('_', 1)
                return tuple(parts) if len(parts) == 2 else None
        
        # Restore adjacency matrix
        adj_dict = network_state.get('adjacency_matrix', {})
        network.adjacency_matrix = {}
        for k, v in adj_dict.items():
            key_tuple = parse_key(k)
            if key_tuple:
                network.adjacency_matrix[key_tuple] = v
        
        # Restore connection weights
        weights_dict = network_state.get('connection_weights', {})
        network.connection_weights = {}
        for k, v in weights_dict.items():
            key_tuple = parse_key(k)
            if key_tuple:
                network.connection_weights[key_tuple] = v
        
        # Restore connection costs
        costs_dict = network_state.get('connection_costs', {})
        network.connection_costs = {}
        for k, v in costs_dict.items():
            key_tuple = parse_key(k)
            if key_tuple:
                network.connection_costs[key_tuple] = v
        
        # Restore message capacity
        capacity_dict = network_state.get('message_capacity', {})
        network.message_capacity = {}
        for k, v in capacity_dict.items():
            key_tuple = parse_key(k)
            if key_tuple:
                value = v if v != 'inf' and v != float('inf') else float('inf')
                network.message_capacity[key_tuple] = value
        
        # Restore network parameters
        network.trust_evolution_rate = network_state.get('trust_evolution_rate', 0.1)
        network.connection_decay = network_state.get('connection_decay', 0.05)
        network.initial_trust = network_state.get('initial_trust', 0.5)
        
        # Restore message_history (Phase 18.3: Full restoration)
        network.message_history = []
        message_history_serialized = network_state.get('message_history', [])
        
        for msg_dict in message_history_serialized:
            try:
                if isinstance(msg_dict, dict):
                    message = AgentMessage(
                        sender_id=msg_dict.get('sender_id', ''),
                        receiver_id=msg_dict.get('receiver_id', ''),
                        content=msg_dict.get('content', ''),
                        message_type=msg_dict.get('message_type', 'communication'),
                        size=msg_dict.get('size', 1),
                        metadata=msg_dict.get('metadata', {})
                    )
                    network.message_history.append(message)
                else:
                    # Fallback: keep as string if not a dict
                    network.message_history.append(msg_dict)
            except Exception as e:
                logger.warning("Error restoring message in network history: %s", e)
        
        # Restore trust_history (Phase 18.3: Full restoration)
        network.trust_history = defaultdict(list)
        trust_history_serialized = network_state.get('trust_history', {})
        
        for key_str, trust_values in trust_history_serialized.items():
            try:
                # Use same parsing function as other keys
                key_tuple = parse_key(key_str)
                if key_tuple:
                    network.trust_history[key_tuple] = trust_values.copy()
                else:
                    logger.warning("Could not parse trust history key: %s", key_str)
            except Exception as e:
                logger.warning("Error restoring trust history entry %s: %s", key_str, e)
        
        # Restore message_queue if it exists (Phase 18.3: New)
        if 'message_queue' in network_state and hasattr(network, 'message_queue'):
            network.message_queue = []
            message_queue_serialized = network_state.get('message_queue', [])
            
            for msg_dict in message_queue_serialized:
                try:
                    if isinstance(msg_dict, dict):
                        message = AgentMessage(
                            sender_id=msg_dict.get('sender_id', ''),
                            receiver_id=msg_dict.get('receiver_id', ''),
                            content=msg_dict.get('content', ''),
                            message_type=msg_dict.get('message_type', 'communication'),
                            size=msg_dict.get('size', 1),
                            metadata=msg_dict.get('metadata', {})
                        )
                        network.message_queue.append(message)
                    else:
                        network.message_queue.append(msg_dict)
                except Exception as e:
                    logger.warning("Error restoring message in queue: %s", e)
        
        # Log restoration info
        if network_state.get('message_history_truncated', False):
            logger.info("Network message history was truncated during serialization (%d/%d items restored)",
                       len(network.message_history), network_state.get('message_history_total_count', 0))
        if network_state.get('trust_history_truncated', False):
            logger.info("Network trust history was truncated during serialization (%d/%d items restored)",
                       sum(len(v) for v in network.trust_history.values()),
                       network_state.get('trust_history_total_count', 0))
    
    def _restore_execution_engine(self, execution_engine, exec_state: Dict) -> None:
        """
        Restore execution engine state.
        
        Phase 18.4: Enhanced to restore complete state_log and queue states.
        
        Args:
            execution_engine: COSMExecutionEngine instance to restore
            exec_state: Dictionary containing serialized execution engine state
        """
        from queue import Queue
        from cosm.execution.engine import StateLogger
        from cosm.core.agent_action import AgentAction, AgentMessage
        
        execution_engine.current_timestep = exec_state.get('current_timestep', 0)
        execution_engine.execution_mode = exec_state.get('execution_mode', 'synchronous')
        
        # Restore state_log (Phase 18.4: Full restoration)
        if hasattr(execution_engine, 'state_log'):
            if execution_engine.state_log is None:
                execution_engine.state_log = StateLogger()
            
            execution_engine.state_log.log = []
            state_log_serialized = exec_state.get('state_log', [])
            
            for entry in state_log_serialized:
                execution_engine.state_log.log.append({
                    'timestep': entry.get('timestep', 0),
                    'state': self._deep_copy_dict(entry.get('state', {}))
                })
        
        # Restore action_queue (Phase 18.4: Full restoration)
        if hasattr(execution_engine, 'action_queue'):
            # Recreate queue
            execution_engine.action_queue = Queue()
            action_queue_serialized = exec_state.get('action_queue', [])
            
            for action_dict in action_queue_serialized:
                try:
                    if isinstance(action_dict, dict) and 'agent_id' in action_dict:
                        # Restore AgentAction
                        action = AgentAction(
                            agent_id=action_dict.get('agent_id', ''),
                            action_type=action_dict.get('action_type', 'observe'),
                            action_parameters=self._deep_copy_dict(action_dict.get('action_parameters', {})),
                            lifepoints_investment=action_dict.get('lifepoints_investment', 0.0),
                            target_agents=action_dict.get('target_agents', []).copy()
                        )
                        execution_engine.action_queue.put(action)
                    # If not a dict or missing agent_id, skip (could be a string representation)
                except Exception as e:
                    logger.warning("Error restoring action in queue: %s", e)
        
        # Restore message_queue (Phase 18.4: Full restoration)
        if hasattr(execution_engine, 'message_queue'):
            # Recreate queue
            execution_engine.message_queue = Queue()
            message_queue_serialized = exec_state.get('message_queue', [])
            
            for msg_dict in message_queue_serialized:
                try:
                    if isinstance(msg_dict, dict):
                        message = AgentMessage(
                            sender_id=msg_dict.get('sender_id', ''),
                            receiver_id=msg_dict.get('receiver_id', ''),
                            content=msg_dict.get('content', ''),
                            message_type=msg_dict.get('message_type', 'communication'),
                            size=msg_dict.get('size', 1),
                            metadata=msg_dict.get('metadata', {})
                        )
                        execution_engine.message_queue.put(message)
                    # If not a dict, skip
                except Exception as e:
                    logger.warning("Error restoring message in queue: %s", e)
        
        # Log restoration info
        if exec_state.get('state_log_truncated', False):
            logger.info("Execution engine state log was truncated during serialization (%d/%d items restored)",
                       len(execution_engine.state_log.log) if hasattr(execution_engine, 'state_log') and execution_engine.state_log else 0,
                       exec_state.get('state_log_total_count', 0))
    
    def _restore_global_monitor(self, global_monitor, monitor_state: Dict) -> None:
        """
        Restore global monitor state.
        
        Phase 18.5: Enhanced to restore convergence analyzer and event log.
        
        Args:
            global_monitor: GlobalMonitor instance to restore
            monitor_state: Dictionary containing serialized global monitor state
        """
        from collections import deque
        from cosm.monitoring.event_log import Event, EventLog
        from cosm.analysis.convergence import ConvergenceEvent
        
        # Restore metrics config
        if 'metrics_config' in monitor_state:
            global_monitor.metrics_config = self._deep_copy_dict(monitor_state['metrics_config'])
        
        # Restore alert conditions
        if 'alert_conditions' in monitor_state:
            global_monitor.alert_conditions = self._deep_copy_dict(monitor_state['alert_conditions'])
        
        # Restore flags
        if 'alert_enabled' in monitor_state:
            global_monitor.alert_enabled = monitor_state['alert_enabled']
        if 'emergence_enabled' in monitor_state:
            global_monitor.emergence_enabled = monitor_state['emergence_enabled']
        if 'convergence_enabled' in monitor_state:
            global_monitor.convergence_enabled = monitor_state['convergence_enabled']
        
        # Restore convergence analyzer
        if 'convergence_analyzer' in monitor_state and hasattr(global_monitor, 'convergence_analyzer') and global_monitor.convergence_analyzer:
            analyzer_state = monitor_state['convergence_analyzer']
            analyzer = global_monitor.convergence_analyzer
            
            # Restore thresholds
            if 'knowledge_threshold' in analyzer_state:
                analyzer.knowledge_threshold = analyzer_state['knowledge_threshold']
            if 'strategy_threshold' in analyzer_state:
                analyzer.strategy_threshold = analyzer_state['strategy_threshold']
            if 'output_threshold' in analyzer_state:
                analyzer.output_threshold = analyzer_state['output_threshold']
            if 'overall_threshold' in analyzer_state:
                analyzer.overall_threshold = analyzer_state['overall_threshold']
            if 'stability_window' in analyzer_state:
                analyzer.stability_window = analyzer_state['stability_window']
            if 'convergence_rate_threshold' in analyzer_state:
                analyzer.convergence_rate_threshold = analyzer_state['convergence_rate_threshold']
            
            # Restore convergence history
            if 'convergence_history' in analyzer_state and hasattr(analyzer, 'convergence_history'):
                analyzer.convergence_history = analyzer_state['convergence_history'].copy()
            
            # Restore convergence events
            if 'convergence_events' in analyzer_state and hasattr(analyzer, 'convergence_events'):
                analyzer.convergence_events = []
                for event_dict in analyzer_state['convergence_events']:
                    try:
                        event = ConvergenceEvent(
                            timestep=event_dict.get('timestep', 0),
                            convergence_type=event_dict.get('convergence_type', ''),
                            confidence=event_dict.get('confidence', 0.0),
                            timestamp=event_dict.get('timestamp', '')
                        )
                        analyzer.convergence_events.append(event)
                    except Exception as e:
                        logger.warning("Error restoring convergence event: %s", e)
        
        # Restore event log
        if 'event_log' in monitor_state and hasattr(global_monitor, 'event_log') and global_monitor.event_log:
            global_monitor.event_log.events = deque(monitor_state['event_log'], maxlen=getattr(global_monitor.event_log, 'max_events', 10000))
        
        # Restore alert history
        if 'alert_history' in monitor_state and hasattr(global_monitor, 'alert_history'):
            maxlen = getattr(global_monitor.alert_history, 'maxlen', 1000)
            global_monitor.alert_history = deque(monitor_state['alert_history'], maxlen=maxlen)
        
        # Restore emergence history
        if 'emergence_history' in monitor_state and hasattr(global_monitor, 'emergence_history'):
            maxlen = getattr(global_monitor.emergence_history, 'maxlen', 100)
            global_monitor.emergence_history = deque(monitor_state['emergence_history'], maxlen=maxlen)
    
    def _restore_local_monitor(self, local_monitor, monitor_state: Dict) -> None:
        """
        Restore local monitor state.
        
        Phase 18.5: Enhanced to restore interaction history, model snapshots, and strategy history.
        
        Args:
            local_monitor: LocalMonitor instance to restore
            monitor_state: Dictionary containing serialized local monitor state
        """
        from collections import defaultdict, deque
        
        # Restore interaction history
        if 'interaction_history' in monitor_state and hasattr(local_monitor, 'interaction_history'):
            local_monitor.interaction_history = defaultdict(lambda: deque(maxlen=1000))
            for agent_id, history in monitor_state['interaction_history'].items():
                local_monitor.interaction_history[agent_id] = deque(history, maxlen=1000)
        
        # Restore model snapshots
        if 'model_snapshots' in monitor_state and hasattr(local_monitor, 'model_snapshots'):
            local_monitor.model_snapshots = defaultdict(lambda: deque(maxlen=100))
            for agent_id, snapshots in monitor_state['model_snapshots'].items():
                local_monitor.model_snapshots[agent_id] = deque(snapshots, maxlen=100)
        
        # Restore strategy history
        if 'strategy_history' in monitor_state and hasattr(local_monitor, 'strategy_history'):
            local_monitor.strategy_history = defaultdict(lambda: deque(maxlen=100))
            for agent_id, strategies in monitor_state['strategy_history'].items():
                local_monitor.strategy_history[agent_id] = deque(strategies, maxlen=100)
        
        # Restore relationship history
        if 'relationship_history' in monitor_state and hasattr(local_monitor, 'relationship_history'):
            local_monitor.relationship_history = defaultdict(lambda: defaultdict(lambda: deque(maxlen=100)))
            for agent_id, relationships in monitor_state['relationship_history'].items():
                for other_id, trust_history in relationships.items():
                    local_monitor.relationship_history[agent_id][other_id] = deque(trust_history, maxlen=100)
    
    def _restore_output_specification(self, output_spec, spec_state: Dict) -> None:
        """
        Restore output specification state.
        
        Phase 18.5: Enhanced to restore completion history.
        
        Args:
            output_spec: OutputSpecification instance to restore
            spec_state: Dictionary containing serialized output specification state
        """
        if 'output_type' in spec_state:
            output_spec.output_type = spec_state['output_type']
        if 'validation_requirements' in spec_state:
            output_spec.validation_requirements = self._deep_copy_dict(spec_state['validation_requirements'])
        if 'aggregation_rules' in spec_state:
            output_spec.aggregation_rules = self._deep_copy_dict(spec_state['aggregation_rules'])
        if 'completion_history' in spec_state and hasattr(output_spec, 'completion_history'):
            output_spec.completion_history = [
                self._deep_copy_dict(entry) if isinstance(entry, dict) else entry
                for entry in spec_state['completion_history']
            ]
    
    def _restore_provenance_tracker(self, provenance_tracker, tracker_state: Dict) -> None:
        """
        Restore provenance tracker state.
        
        Phase 18.5: Enhanced to restore all provenance records.
        
        Args:
            provenance_tracker: ProvenanceTracker instance to restore
            tracker_state: Dictionary containing serialized provenance tracker state
        """
        from collections import defaultdict
        from cosm.tracking.provenance import ProvenanceRecord
        
        # Restore provenance records
        if 'provenance_records' in tracker_state and hasattr(provenance_tracker, 'provenance_records'):
            from cosm.tracking.provenance import SolutionVersion, ContributorRecord, EvidenceLink
            
            provenance_tracker.provenance_records = {}
            for solution_id, record_dict in tracker_state['provenance_records'].items():
                try:
                    # Restore versions
                    versions = []
                    for version_dict in record_dict.get('versions', []):
                        version = SolutionVersion(
                            version=version_dict.get('version', 0),
                            timestep=version_dict.get('timestep', 0),
                            content=version_dict.get('content', ''),
                            agent_id=version_dict.get('agent_id', ''),
                            quality_metrics=self._deep_copy_dict(version_dict.get('quality_metrics', {})),
                            confidence=version_dict.get('confidence', 0.0),
                            modifications=list(version_dict.get('modifications', []))
                        )
                        versions.append(version)
                    
                    # Restore contributors
                    contributors = []
                    contributor_agents = set()
                    for contrib_dict in record_dict.get('contributors', []):
                        contributor = ContributorRecord(
                            agent_id=contrib_dict.get('agent_id', ''),
                            contribution_type=contrib_dict.get('contribution_type', ''),
                            timestep=contrib_dict.get('timestep', 0),
                            contribution=contrib_dict.get('contribution', ''),
                            evidence=list(contrib_dict.get('evidence', [])),
                            confidence_impact=contrib_dict.get('confidence_impact', 0.0)
                        )
                        contributors.append(contributor)
                        contributor_agents.add(contrib_dict.get('agent_id', ''))
                    
                    # Restore evidence chain
                    evidence_chain = []
                    for evidence_dict in record_dict.get('evidence_chain', []):
                        evidence = EvidenceLink(
                            source_type=evidence_dict.get('source_type', ''),
                            source_id=evidence_dict.get('source_id', ''),
                            content=evidence_dict.get('content', ''),
                            strength=evidence_dict.get('strength', 0.0),
                            timestep=evidence_dict.get('timestep', 0)
                        )
                        evidence_chain.append(evidence)
                    
                    # Create ProvenanceRecord
                    record = ProvenanceRecord(
                        solution_id=record_dict.get('solution_id', solution_id),
                        solution_type=record_dict.get('solution_type', ''),
                        origin_agent=record_dict.get('origin_agent', ''),
                        origin_timestep=record_dict.get('origin_timestep', 0),
                        origin_content=record_dict.get('origin_content', ''),
                        origin_reasoning=record_dict.get('origin_reasoning', ''),
                        versions=versions,
                        current_version=versions[-1] if versions else None,
                        contributors=contributors,
                        contributor_agents=contributor_agents,
                        evidence_chain=evidence_chain,
                        reasoning_chain=list(record_dict.get('reasoning_chain', [])),
                        confidence=record_dict.get('confidence', 0.5),
                        quality_metrics=self._deep_copy_dict(record_dict.get('quality_metrics', {})),
                        created_at=record_dict.get('created_at', ''),
                        last_updated=record_dict.get('last_updated', ''),
                        tags=list(record_dict.get('tags', []))
                    )
                    provenance_tracker.provenance_records[solution_id] = record
                except Exception as e:
                    logger.warning("Error restoring provenance record %s: %s", solution_id, e)
        
        # Restore agent_solutions
        if 'agent_solutions' in tracker_state and hasattr(provenance_tracker, 'agent_solutions'):
            provenance_tracker.agent_solutions = defaultdict(list)
            for agent_id, solution_ids in tracker_state['agent_solutions'].items():
                provenance_tracker.agent_solutions[agent_id] = list(solution_ids)
        
        # Restore timestep_solutions
        if 'timestep_solutions' in tracker_state and hasattr(provenance_tracker, 'timestep_solutions'):
            provenance_tracker.timestep_solutions = defaultdict(list)
            for timestep_str, solution_ids in tracker_state['timestep_solutions'].items():
                timestep = int(timestep_str)
                provenance_tracker.timestep_solutions[timestep] = list(solution_ids)
        
        # Restore solution_index
        if 'solution_index' in tracker_state and hasattr(provenance_tracker, 'solution_index'):
            provenance_tracker.solution_index = defaultdict(list)
            for solution_type, solution_ids in tracker_state['solution_index'].items():
                provenance_tracker.solution_index[solution_type] = list(solution_ids)
        
        # Restore next_solution_id
        if 'next_solution_id' in tracker_state and hasattr(provenance_tracker, '_next_solution_id'):
            provenance_tracker._next_solution_id = tracker_state['next_solution_id']

