"""
Phase 18: Agent State Serialization Tests

Comprehensive tests for agent state serialization and restoration.
"""

import pytest
import json
from datetime import datetime
from typing import Dict

from cosm.core.agent import Agent
from cosm.core.agent_conditions import AgentConditions
from cosm.core.state_serialization import StateSerializer, StateRestorer
from cosm.core.environment import AgentStimulus
from cosm.core.agent_action import AgentMessage


class TestAgentSerialization:
    """Test agent state serialization."""
    
    def test_basic_agent_serialization(self):
        """Test serializing a basic agent."""
        agent = Agent(
            agent_id="test_agent_1",
            personality={"name": "Test Agent", "type": "pragmatist"},
            initial_conditions={"lifepoints": 500.0}
        )
        
        serializer = StateSerializer()
        agent_state = serializer._serialize_agent(agent)
        
        assert agent_state['agent_id'] == "test_agent_1"
        assert agent_state['name'] == "Test Agent"
        assert agent_state['conditions']['lifepoints'] == 500.0
        assert agent_state['model_of_reality'] == {}
        assert agent_state['social_model'] == {}
    
    def test_agent_with_model_of_reality(self):
        """Test serializing agent with populated model_of_reality."""
        agent = Agent(
            agent_id="test_agent_2",
            personality={"name": "Test Agent 2"},
            initial_conditions={"lifepoints": 1000.0}
        )
        
        # Populate model of reality
        agent.model_of_reality = {
            'problem': 'Test problem',
            'round': 5,
            'current_understanding': {
                'solution': 'Test solution',
                'confidence': 0.8
            }
        }
        
        serializer = StateSerializer()
        agent_state = serializer._serialize_agent(agent)
        
        assert agent_state['model_of_reality']['problem'] == 'Test problem'
        assert agent_state['model_of_reality']['round'] == 5
        assert agent_state['model_of_reality']['current_understanding']['solution'] == 'Test solution'
    
    def test_agent_with_social_model(self):
        """Test serializing agent with social model."""
        agent1 = Agent(
            agent_id="agent_1",
            personality={"name": "Agent 1"},
            initial_conditions={"lifepoints": 1000.0}
        )
        
        agent2 = Agent(
            agent_id="agent_2",
            personality={"name": "Agent 2"},
            initial_conditions={"lifepoints": 1000.0}
        )
        
        # Create social model with reference to another agent
        agent1.social_model = {
            'agent_2': {
                'trust': 0.8,
                'interaction_count': 5,
                'last_message': 'Hello'
            }
        }
        
        serializer = StateSerializer()
        agent_state = serializer._serialize_agent(agent1)
        
        assert 'agent_2' in agent_state['social_model']
        assert agent_state['social_model']['agent_2']['trust'] == 0.8
        # Circular references should be handled (no agent objects in serialized state)
        assert not any(hasattr(v, 'agent_id') for v in agent_state['social_model'].values() if isinstance(v, dict))
    
    def test_agent_with_interaction_history(self):
        """Test serializing agent with interaction history."""
        agent = Agent(
            agent_id="test_agent_3",
            personality={"name": "Test Agent 3"},
            initial_conditions={"lifepoints": 1000.0}
        )
        
        # Add interaction history
        for i in range(150):  # More than default limit
            agent.interaction_history.append({
                'type': 'action',
                'action_type': 'argue',
                'round': i,
                'result': {'success': True}
            })
        
        serializer = StateSerializer()
        agent_state = serializer._serialize_agent(agent, max_history_items=100)
        
        # Should only serialize last 100
        assert len(agent_state['interaction_history']) == 100
        assert agent_state['interaction_history'][0]['round'] == 50  # First of last 100
    
    def test_agent_with_message_history(self):
        """Test serializing agent with message history."""
        agent = Agent(
            agent_id="test_agent_4",
            personality={"name": "Test Agent 4"},
            initial_conditions={"lifepoints": 1000.0}
        )
        
        # Add message history
        for i in range(50):
            agent.message_history.append(
                AgentMessage(
                    sender_id=f"sender_{i}",
                    receiver_id="test_agent_4",
                    content=f"Message {i}",
                    message_type="communication"
                )
            )
        
        serializer = StateSerializer()
        agent_state = serializer._serialize_agent(agent)
        
        assert len(agent_state['message_history']) == 50
        # Message history should be serialized as dicts
        first_msg = agent_state['message_history'][0]
        assert isinstance(first_msg, dict), f"Expected dict, got {type(first_msg)}"
        assert first_msg['content'] == "Message 0"
    
    def test_agent_with_conviction_spectrums(self):
        """Test serializing agent with conviction spectrums."""
        agent = Agent(
            agent_id="test_agent_5",
            personality={"name": "Test Agent 5"},
            initial_conditions={"lifepoints": 1000.0}
        )
        
        # Mock conviction spectrum
        class MockSpectrum:
            def __init__(self):
                self.current_value = 0.7
                self.initial_value = 0.5
                self.spectrum_name = "test_spectrum"
        
        agent.conviction_spectrums = {
            'test_spectrum': MockSpectrum()
        }
        
        serializer = StateSerializer()
        agent_state = serializer._serialize_agent(agent)
        
        assert 'test_spectrum' in agent_state['conviction_spectrums']
        assert agent_state['conviction_spectrums']['test_spectrum']['current_value'] == 0.7
    
    def test_agent_with_current_stimulus(self):
        """Test serializing agent with current stimulus."""
        agent = Agent(
            agent_id="test_agent_6",
            personality={"name": "Test Agent 6"},
            initial_conditions={"lifepoints": 1000.0}
        )
        
        # Set current stimulus
        agent.current_stimulus = AgentStimulus(
            agent_id="test_agent_6",
            observable_state={
                'problem': 'Test problem',
                'round': 3
            },
            messages=[
                AgentMessage(
                    sender_id="other_agent",
                    receiver_id="test_agent_6",
                    content="Test message",
                    message_type="communication"
                )
            ],
            action_results={'success': True}
        )
        
        serializer = StateSerializer()
        agent_state = serializer._serialize_agent(agent)
        
        assert agent_state['current_stimulus'] is not None
        assert agent_state['current_stimulus']['observable_state']['problem'] == 'Test problem'
        assert len(agent_state['current_stimulus']['messages']) == 1
    
    def test_agent_with_memory_initialized(self):
        """Test serializing agent with memory system initialized."""
        agent = Agent(
            agent_id="test_agent_7",
            personality={"name": "Test Agent 7"},
            initial_conditions={"lifepoints": 1000.0}
        )
        
        # Memory should be initialized by default if available
        serializer = StateSerializer()
        agent_state = serializer._serialize_agent(agent)
        
        assert 'memory_state' in agent_state
        assert 'initialized' in agent_state['memory_state']
        # Memory state structure should be present even if not initialized


class TestAgentRestoration:
    """Test agent state restoration."""
    
    def test_basic_agent_restoration(self):
        """Test restoring a basic agent."""
        agent_state = {
            'agent_id': 'restored_agent_1',
            'name': 'Restored Agent 1',
            'personality': {'name': 'Restored Agent 1', 'type': 'pragmatist'},
            'model_of_reality': {'problem': 'Test problem'},
            'social_model': {},
            'interaction_history': [],
            'message_history': [],
            'conditions': {'lifepoints': 750.0, 'game_properties': {}, 'visibility_rules': {}},
            'allowed_actions': ['argue', 'probe'],
            'observation_permissions': {},
            'intelligence_rating': 0.7,
            'personality_position': {},
            'current_position': {},
            'conviction_spectrums': {},
            'current_stimulus': None,
            'memory_state': {'initialized': False},
            'reasoning_engine_state': None
        }
        
        restorer = StateRestorer()
        agent = restorer._restore_agent(agent_state)
        
        assert agent.agent_id == 'restored_agent_1'
        assert agent.name == 'Restored Agent 1'
        assert agent.conditions.lifepoints == 750.0
        assert agent.model_of_reality['problem'] == 'Test problem'
    
    def test_agent_restoration_with_social_model(self):
        """Test restoring agent with social model."""
        agent_state = {
            'agent_id': 'restored_agent_2',
            'name': 'Restored Agent 2',
            'personality': {'name': 'Restored Agent 2'},
            'model_of_reality': {},
            'social_model': {
                'other_agent': {
                    'trust': 0.9,
                    'interaction_count': 10
                }
            },
            'interaction_history': [],
            'message_history': [],
            'conditions': {'lifepoints': 1000.0, 'game_properties': {}, 'visibility_rules': {}},
            'allowed_actions': [],
            'observation_permissions': {},
            'intelligence_rating': 0.5,
            'personality_position': {},
            'current_position': {},
            'conviction_spectrums': {},
            'current_stimulus': None,
            'memory_state': {'initialized': False},
            'reasoning_engine_state': None
        }
        
        restorer = StateRestorer()
        agent = restorer._restore_agent(agent_state)
        
        assert 'other_agent' in agent.social_model
        assert agent.social_model['other_agent']['trust'] == 0.9
    
    def test_agent_restoration_with_message_history(self):
        """Test restoring agent with message history."""
        agent_state = {
            'agent_id': 'restored_agent_3',
            'name': 'Restored Agent 3',
            'personality': {'name': 'Restored Agent 3'},
            'model_of_reality': {},
            'social_model': {},
            'interaction_history': [],
            'message_history': [
                {
                    'sender_id': 'sender_1',
                    'receiver_id': 'restored_agent_3',
                    'content': 'Test message',
                    'message_type': 'communication'
                }
            ],
            'conditions': {'lifepoints': 1000.0, 'game_properties': {}, 'visibility_rules': {}},
            'allowed_actions': [],
            'observation_permissions': {},
            'intelligence_rating': 0.5,
            'personality_position': {},
            'current_position': {},
            'conviction_spectrums': {},
            'current_stimulus': None,
            'memory_state': {'initialized': False},
            'reasoning_engine_state': None
        }
        
        restorer = StateRestorer()
        agent = restorer._restore_agent(agent_state)
        
        assert len(agent.message_history) == 1
        assert isinstance(agent.message_history[0], AgentMessage)
        assert agent.message_history[0].content == 'Test message'


class TestAgentRoundTrip:
    """Test round-trip serialization and restoration."""
    
    def test_round_trip_basic_agent(self):
        """Test serialize -> restore -> compare for basic agent."""
        original_agent = Agent(
            agent_id="round_trip_agent",
            personality={"name": "Round Trip Agent", "type": "pragmatist"},
            initial_conditions={"lifepoints": 850.0}
        )
        
        # Populate some state
        original_agent.model_of_reality = {
            'problem': 'Test problem',
            'round': 10
        }
        original_agent.interaction_history = [
            {'type': 'action', 'round': i} for i in range(5)
        ]
        
        serializer = StateSerializer()
        restorer = StateRestorer()
        
        # Serialize
        agent_state = serializer._serialize_agent(original_agent)
        
        # Restore
        restored_agent = restorer._restore_agent(agent_state)
        
        # Compare
        assert restored_agent.agent_id == original_agent.agent_id
        assert restored_agent.name == original_agent.name
        assert restored_agent.conditions.lifepoints == original_agent.conditions.lifepoints
        assert restored_agent.model_of_reality == original_agent.model_of_reality
        assert len(restored_agent.interaction_history) == len(original_agent.interaction_history)
    
    def test_round_trip_with_memory(self):
        """Test round-trip with memory system (if available)."""
        original_agent = Agent(
            agent_id="memory_agent",
            personality={"name": "Memory Agent"},
            initial_conditions={"lifepoints": 1000.0}
        )
        
        serializer = StateSerializer()
        restorer = StateRestorer()
        
        # Serialize
        agent_state = serializer._serialize_agent(original_agent)
        
        # Restore
        restored_agent = restorer._restore_agent(agent_state)
        
        # Memory initialization should match
        assert restored_agent.memory_initialized == original_agent.memory_initialized
        
        # If memory was initialized, it should still be initialized
        if original_agent.memory_initialized:
            assert restored_agent.memory_initialized
            # Memory stores should exist
            assert hasattr(restored_agent, 'memory_episodic')
            assert hasattr(restored_agent, 'memory_semantic')
    
    def test_round_trip_with_conviction_spectrums(self):
        """Test round-trip with conviction spectrums."""
        original_agent = Agent(
            agent_id="conviction_agent",
            personality={"name": "Conviction Agent"},
            initial_conditions={"lifepoints": 1000.0}
        )
        
        # Mock conviction spectrum
        class MockSpectrum:
            def __init__(self):
                self.current_value = 0.8
                self.initial_value = 0.5
                self.spectrum_name = "test_spectrum"
        
        original_agent.conviction_spectrums = {
            'test_spectrum': MockSpectrum()
        }
        
        serializer = StateSerializer()
        restorer = StateRestorer()
        
        # Serialize
        agent_state = serializer._serialize_agent(original_agent)
        
        # Restore
        restored_agent = restorer._restore_agent(agent_state)
        
        # Conviction spectrums should be restored
        assert 'test_spectrum' in restored_agent.conviction_spectrums
        # Note: Exact restoration depends on ConvictionSpectrum implementation


class TestCircularReferences:
    """Test handling of circular references in social model."""
    
    def test_circular_reference_serialization(self):
        """Test that circular references are handled in serialization."""
        agent1 = Agent(
            agent_id="agent_1",
            personality={"name": "Agent 1"},
            initial_conditions={"lifepoints": 1000.0}
        )
        
        agent2 = Agent(
            agent_id="agent_2",
            personality={"name": "Agent 2"},
            initial_conditions={"lifepoints": 1000.0}
        )
        
        # Create circular reference (agent1's social_model references agent2 object)
        agent1.social_model = {
            'agent_2': {
                'trust': 0.9,
                'agent_ref': agent2  # This is a circular reference
            }
        }
        
        serializer = StateSerializer()
        agent_state = serializer._serialize_agent(agent1)
        
        # Agent object should be replaced with reference string
        social_model = agent_state['social_model']
        assert 'agent_2' in social_model
        # The agent_ref should be a string, not an object
        agent_ref = social_model['agent_2'].get('agent_ref', '')
        assert isinstance(agent_ref, str) or agent_ref == ''  # Either string reference or not present
    
    def test_circular_reference_restoration(self):
        """Test that circular references are restored correctly."""
        agent1 = Agent(
            agent_id="agent_1",
            personality={"name": "Agent 1"},
            initial_conditions={"lifepoints": 1000.0}
        )
        
        agent2 = Agent(
            agent_id="agent_2",
            personality={"name": "Agent 2"},
            initial_conditions={"lifepoints": 1000.0}
        )
        
        # Create agent lookup
        agent_lookup = {
            'agent_1': agent1,
            'agent_2': agent2
        }
        
        # Serialized state with agent reference
        agent_state = {
            'agent_id': 'agent_1',
            'name': 'Agent 1',
            'personality': {'name': 'Agent 1'},
            'model_of_reality': {},
            'social_model': {
                'agent_2': {
                    'trust': 0.9,
                    'agent_ref': '<agent_ref:agent_2>'  # Reference string
                }
            },
            'interaction_history': [],
            'message_history': [],
            'conditions': {'lifepoints': 1000.0, 'game_properties': {}, 'visibility_rules': {}},
            'allowed_actions': [],
            'observation_permissions': {},
            'intelligence_rating': 0.5,
            'personality_position': {},
            'current_position': {},
            'conviction_spectrums': {},
            'current_stimulus': None,
            'memory_state': {'initialized': False},
            'reasoning_engine_state': None
        }
        
        restorer = StateRestorer()
        restored_agent = restorer._restore_agent(agent_state, agent_lookup=agent_lookup)
        
        # Agent reference should be restored to actual agent object
        assert 'agent_2' in restored_agent.social_model
        agent_ref = restored_agent.social_model['agent_2'].get('agent_ref')
        if agent_ref:
            assert hasattr(agent_ref, 'agent_id')
            assert agent_ref.agent_id == 'agent_2'


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
