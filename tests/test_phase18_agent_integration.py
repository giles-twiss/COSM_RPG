"""
Phase 18: Agent Serialization Integration Tests

Comprehensive integration tests that verify agent serialization works
in real COSM runs and that agents continue functioning correctly after restore.
"""

import pytest
import asyncio
from typing import Dict

from cosm.core.agent import Agent
from cosm.core.state_serialization import StateSerializer, StateRestorer
from cosm.applications.debate_consensus import create_consensus_cosm
from cosm.core.agent_action import AgentAction, AgentMessage
from cosm.core.environment import AgentStimulus


class TestAgentSerializationIntegration:
    """Integration tests for agent serialization in real COSM runs."""
    
    @pytest.mark.asyncio
    async def test_agent_serialization_in_cosm_run(self):
        """Test that agents can be serialized and restored during a COSM run."""
        # Create COSM instance
        config = {
            "simulation": {
                "problem": "Test serialization during run",
                "max_rounds": 5,
            },
            "agents": {
                "num_agents": 3,
            },
        }
        
        cosm = await create_consensus_cosm(config=config, socketio_instance=None, stop_flag=None)
        
        # Run a few timesteps to build up agent state
        for _ in range(3):
            await cosm.execution_engine.process_timestep(
                cosm.environment, cosm.agents, cosm.network
            )
        
        # Capture original agent states
        original_agents = {}
        for agent in cosm.agents:
            original_agents[agent.agent_id] = {
                'model_of_reality': agent.model_of_reality.copy(),
                'social_model_keys': set(agent.social_model.keys()),
                'interaction_history_len': len(agent.interaction_history),
                'message_history_len': len(agent.message_history),
                'conditions_lifepoints': agent.conditions.lifepoints,
                'personality_position': agent.personality_position.copy() if agent.personality_position else {},
                'memory_initialized': agent.memory_initialized,
            }
        
        # Serialize
        serializer = StateSerializer()
        serialized_state = serializer.serialize_cosm(cosm)
        state_dict = serializer.to_dict(serialized_state)
        
        # Restore
        restorer = StateRestorer()
        restored_cosm = restorer.restore_from_dict(state_dict, type(cosm))
        
        # Verify all agents restored
        assert len(restored_cosm.agents) == len(cosm.agents), "Agent count mismatch"
        
        # Verify each agent's state
        for original_agent in cosm.agents:
            agent_id = original_agent.agent_id
            restored_agent = next(a for a in restored_cosm.agents if a.agent_id == agent_id)
            original_state = original_agents[agent_id]
            
            # Verify model_of_reality structure (Agent objects may differ, but structure should match)
            # Check key fields that don't contain Agent objects
            original_mor = original_state['model_of_reality']
            restored_mor = restored_agent.model_of_reality
            assert restored_mor.get('problem') == original_mor.get('problem'), \
                f"Model of reality problem mismatch for {agent_id}"
            assert restored_mor.get('round') == original_mor.get('round'), \
                f"Model of reality round mismatch for {agent_id}"
            # Check that agent references exist (may be different objects but same IDs)
            if '_agents' in original_mor:
                assert '_agents' in restored_mor, f"Model of reality missing _agents for {agent_id}"
                if isinstance(restored_mor['_agents'], dict):
                    assert set(restored_mor['_agents'].keys()) == set(original_mor['_agents'].keys()), \
                        f"Model of reality _agents keys mismatch for {agent_id}"
            
            # Verify social_model structure
            assert set(restored_agent.social_model.keys()) == original_state['social_model_keys'], \
                f"Social model keys mismatch for {agent_id}"
            
            # Verify history lengths
            assert len(restored_agent.interaction_history) == original_state['interaction_history_len'], \
                f"Interaction history length mismatch for {agent_id}"
            assert len(restored_agent.message_history) == original_state['message_history_len'], \
                f"Message history length mismatch for {agent_id}"
            
            # Verify conditions
            assert abs(restored_agent.conditions.lifepoints - original_state['conditions_lifepoints']) < 0.01, \
                f"Lifepoints mismatch for {agent_id}"
            
            # Verify personality position
            if original_state['personality_position']:
                assert restored_agent.personality_position == original_state['personality_position'], \
                    f"Personality position mismatch for {agent_id}"
            
            # Verify memory initialization
            assert restored_agent.memory_initialized == original_state['memory_initialized'], \
                f"Memory initialization mismatch for {agent_id}"
    
    @pytest.mark.asyncio
    async def test_agent_decision_making_after_restore(self):
        """Test that agents can make decisions after being restored."""
        # Create COSM and run a few timesteps
        config = {
            "simulation": {
                "problem": "Test decision making after restore",
                "max_rounds": 5,
            },
            "agents": {
                "num_agents": 2,
            },
        }
        
        cosm = await create_consensus_cosm(config=config, socketio_instance=None, stop_flag=None)
        
        # Run timesteps to build state
        for _ in range(2):
            await cosm.execution_engine.process_timestep(
                cosm.environment, cosm.agents, cosm.network
            )
        
        # Serialize and restore
        serializer = StateSerializer()
        serialized_state = serializer.serialize_cosm(cosm)
        state_dict = serializer.to_dict(serialized_state)
        
        restorer = StateRestorer()
        restored_cosm = restorer.restore_from_dict(state_dict, type(cosm))
        
        # Create stimulus for restored agents
        stimulus = AgentStimulus(
            agent_id=restored_cosm.agents[0].agent_id,
            observable_state=restored_cosm.environment.get_state(),
            messages=[],
            action_results={}
        )
        
        # Test that agent can make decisions (decide_actions is async and uses current_stimulus)
        restored_cosm.agents[0].receive_stimulus(stimulus)
        actions = await restored_cosm.agents[0].decide_actions()
        
        assert isinstance(actions, list), "Agent should return list of actions"
        assert all(isinstance(action, AgentAction) for action in actions), \
            "All actions should be AgentAction instances"
    
    @pytest.mark.asyncio
    async def test_agent_memory_after_restore(self):
        """Test that agent memory system works after restore."""
        # Create COSM
        config = {
            "simulation": {
                "problem": "Test memory after restore",
                "max_rounds": 3,
            },
            "agents": {
                "num_agents": 2,
            },
        }
        
        cosm = await create_consensus_cosm(config=config, socketio_instance=None, stop_flag=None)
        
        # Run timesteps to build memory
        for _ in range(2):
            await cosm.execution_engine.process_timestep(
                cosm.environment, cosm.agents, cosm.network
            )
        
        # Check memory was used
        agent = cosm.agents[0]
        if agent.memory_initialized:
            # Get memory counts before serialization
            episodic_count_before = len(agent.memory_episodic.get_all_episodes()) if agent.memory_episodic else 0
            semantic_count_before = len(agent.memory_semantic.get_all_knowledge()) if agent.memory_semantic else 0
        
        # Serialize and restore
        serializer = StateSerializer()
        serialized_state = serializer.serialize_cosm(cosm)
        state_dict = serializer.to_dict(serialized_state)
        
        restorer = StateRestorer()
        restored_cosm = restorer.restore_from_dict(state_dict, type(cosm))
        
        # Verify memory system still works
        restored_agent = restored_cosm.agents[0]
        assert restored_agent.memory_initialized == agent.memory_initialized, \
            "Memory initialization should match"
        
        if restored_agent.memory_initialized:
            # Memory should be functional
            assert restored_agent.memory_episodic is not None, "Episodic memory should exist"
            assert restored_agent.memory_semantic is not None, "Semantic memory should exist"
            assert restored_agent.memory_retriever is not None, "Memory retriever should exist"
            
            # Test memory retrieval
            retrieved = restored_agent.memory_retriever.retrieve_relevant(
                query="test query",
                top_k=5
            )
            assert isinstance(retrieved, list), "Memory retrieval should work"
    
    @pytest.mark.asyncio
    async def test_agent_social_model_circular_refs_after_restore(self):
        """Test that circular references in social_model are properly restored."""
        # Create COSM with multiple agents
        config = {
            "simulation": {
                "problem": "Test circular references",
                "max_rounds": 3,
            },
            "agents": {
                "num_agents": 3,
            },
        }
        
        cosm = await create_consensus_cosm(config=config, socketio_instance=None, stop_flag=None)
        
        # Run timesteps to build social models
        for _ in range(2):
            await cosm.execution_engine.process_timestep(
                cosm.environment, cosm.agents, cosm.network
            )
        
        # Verify social models have references
        agent = cosm.agents[0]
        assert len(agent.social_model) > 0, "Agent should have social model entries"
        
        # Check for agent object references
        has_agent_refs = False
        for other_id, data in agent.social_model.items():
            if 'agent_object' in data and isinstance(data['agent_object'], Agent):
                has_agent_refs = True
                break
        
        # Serialize and restore
        serializer = StateSerializer()
        serialized_state = serializer.serialize_cosm(cosm)
        state_dict = serializer.to_dict(serialized_state)
        
        restorer = StateRestorer()
        restored_cosm = restorer.restore_from_dict(state_dict, type(cosm))
        
        # Verify social model restored
        restored_agent = next(a for a in restored_cosm.agents if a.agent_id == agent.agent_id)
        assert len(restored_agent.social_model) == len(agent.social_model), \
            "Social model size should match"
        
        # If original had agent refs, restored should too
        if has_agent_refs:
            restored_has_refs = False
            for other_id, data in restored_agent.social_model.items():
                if 'agent_object' in data and isinstance(data['agent_object'], Agent):
                    restored_has_refs = True
                    # Verify it's a valid agent reference
                    assert hasattr(data['agent_object'], 'agent_id'), \
                        "Agent reference should have agent_id"
                    break
            assert restored_has_refs, "Agent references should be restored"
    
    @pytest.mark.asyncio
    async def test_agent_round_trip_with_conviction_spectrums(self):
        """Test round-trip serialization with conviction spectrums."""
        # Create COSM
        config = {
            "simulation": {
                "problem": "Test conviction spectrums",
                "max_rounds": 3,
            },
            "agents": {
                "num_agents": 2,
            },
        }
        
        cosm = await create_consensus_cosm(config=config, socketio_instance=None, stop_flag=None)
        
        # Run timesteps
        for _ in range(2):
            await cosm.execution_engine.process_timestep(
                cosm.environment, cosm.agents, cosm.network
            )
        
        # Manually set conviction spectrums for testing
        agent = cosm.agents[0]
        agent.conviction_spectrums = {
            'belief_1': {'value': 0.7, 'strength': 0.8},
            'belief_2': {'value': -0.3, 'strength': 0.5}
        }
        
        # Serialize and restore
        serializer = StateSerializer()
        serialized_state = serializer.serialize_cosm(cosm)
        state_dict = serializer.to_dict(serialized_state)
        
        restorer = StateRestorer()
        restored_cosm = restorer.restore_from_dict(state_dict, type(cosm))
        
        # Verify conviction spectrums
        restored_agent = next(a for a in restored_cosm.agents if a.agent_id == agent.agent_id)
        assert restored_agent.conviction_spectrums == agent.conviction_spectrums, \
            "Conviction spectrums should match exactly"
    
    @pytest.mark.asyncio
    async def test_agent_continues_execution_after_restore(self):
        """Test that COSM can continue execution after agent restore."""
        # Create COSM
        config = {
            "simulation": {
                "problem": "Test continued execution",
                "max_rounds": 5,
            },
            "agents": {
                "num_agents": 2,
            },
        }
        
        cosm = await create_consensus_cosm(config=config, socketio_instance=None, stop_flag=None)
        
        # Run initial timesteps
        for _ in range(2):
            await cosm.execution_engine.process_timestep(
                cosm.environment, cosm.agents, cosm.network
            )
        
        original_timestep = cosm.execution_engine.current_timestep
        
        # Serialize and restore
        serializer = StateSerializer()
        serialized_state = serializer.serialize_cosm(cosm)
        state_dict = serializer.to_dict(serialized_state)
        
        restorer = StateRestorer()
        restored_cosm = restorer.restore_from_dict(state_dict, type(cosm))
        
        # Verify timestep preserved
        assert restored_cosm.execution_engine.current_timestep == original_timestep, \
            "Timestep should be preserved"
        
        # Continue execution
        await restored_cosm.execution_engine.process_timestep(
            restored_cosm.environment, restored_cosm.agents, restored_cosm.network
        )
        
        # Verify execution continued
        assert restored_cosm.execution_engine.current_timestep == original_timestep + 1, \
            "Execution should continue after restore"
        
        # Verify agents are still functional
        for agent in restored_cosm.agents:
            stimulus = AgentStimulus(
                agent_id=agent.agent_id,
                observable_state=restored_cosm.environment.get_state(),
                messages=[],
                action_results={}
            )
            agent.receive_stimulus(stimulus)
            actions = await agent.decide_actions()
            assert isinstance(actions, list), "Agent should be able to decide actions"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
