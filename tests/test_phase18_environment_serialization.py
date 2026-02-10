"""
Phase 18.2: Environment State Serialization Tests

Comprehensive tests for environment state serialization and restoration.
"""

import pytest
import asyncio
from typing import Dict

from cosm.core.environment import Environment, EnvironmentState
from cosm.core.state_serialization import StateSerializer, StateRestorer
from cosm.core.agent_action import AgentAction
from cosm.applications.debate_consensus import create_consensus_cosm


class TestEnvironmentSerialization:
    """Test environment state serialization."""
    
    def test_basic_environment_serialization(self):
        """Test serializing a basic environment."""
        def dummy_reality_function(current_state: Dict, interactions: list) -> Dict:
            return current_state.copy()
        
        env = Environment(
            reality_function=dummy_reality_function,
            initial_state={'problem': 'Test problem', 'round': 0},
            agent_observation_rules={'agent_0': {'problem': True, 'round': True}}
        )
        
        serializer = StateSerializer()
        env_state = serializer._serialize_environment(env)
        
        assert env_state['current_state']['problem'] == 'Test problem'
        assert env_state['timestep'] == 0
        assert env_state['observation_rules']['agent_0']['problem'] is True
        assert len(env_state['state_history']) == 0
    
    def test_environment_with_state_history(self):
        """Test serializing environment with state history."""
        def dummy_reality_function(current_state: Dict, interactions: list) -> Dict:
            new_state = current_state.copy()
            new_state['round'] = new_state.get('round', 0) + 1
            return new_state
        
        env = Environment(
            reality_function=dummy_reality_function,
            initial_state={'problem': 'Test', 'round': 0},
            agent_observation_rules={'agent_0': {}}
        )
        
        # Process some interactions to build history
        for i in range(3):
            actions = [AgentAction(agent_id='agent_0', action_type='observe', action_parameters={})]
            env.process_interactions(actions)
        
        serializer = StateSerializer()
        env_state = serializer._serialize_environment(env)
        
        assert len(env_state['state_history']) == 3
        assert env_state['state_history'][0]['timestep'] == 1
        assert env_state['state_history'][2]['timestep'] == 3
        assert env_state['timestep'] == 3
    
    def test_environment_with_ledgers(self):
        """Test serializing environment with interaction and resource transfer ledgers."""
        def dummy_reality_function(current_state: Dict, interactions: list) -> Dict:
            return current_state.copy()
        
        env = Environment(
            reality_function=dummy_reality_function,
            initial_state={'problem': 'Test'},
            agent_observation_rules={'agent_0': {}}
        )
        
        # Process interactions to build ledgers
        for i in range(2):
            actions = [AgentAction(agent_id='agent_0', action_type='argue', action_parameters={'content': f'Argument {i}'})]
            env.process_interactions(actions)
        
        serializer = StateSerializer()
        env_state = serializer._serialize_environment(env)
        
        assert len(env_state['interaction_ledger']) == 2
        assert env_state['interaction_ledger'][0]['action_type'] == 'argue'
        assert env_state['interaction_ledger_total_count'] == 2
        assert env_state['interaction_ledger_serialized_count'] == 2
        assert env_state['interaction_ledger_truncated'] is False


class TestEnvironmentRestoration:
    """Test environment state restoration."""
    
    def test_basic_environment_restoration(self):
        """Test restoring a basic environment."""
        def dummy_reality_function(current_state: Dict, interactions: list) -> Dict:
            return current_state.copy()
        
        original_env = Environment(
            reality_function=dummy_reality_function,
            initial_state={'problem': 'Test problem', 'round': 5},
            agent_observation_rules={'agent_0': {'problem': True}}
        )
        
        serializer = StateSerializer()
        env_state = serializer._serialize_environment(original_env)
        
        # Create new environment for restoration
        restored_env = Environment(
            reality_function=dummy_reality_function,
            initial_state={},
            agent_observation_rules={}
        )
        
        restorer = StateRestorer()
        restorer._restore_environment(restored_env, env_state)
        
        assert restored_env.state['problem'] == 'Test problem'
        assert restored_env.state['round'] == 5
        assert restored_env.timestep == 0
        assert restored_env.agent_observation_rules['agent_0']['problem'] is True
    
    def test_environment_state_history_restoration(self):
        """Test restoring environment with state history."""
        def dummy_reality_function(current_state: Dict, interactions: list) -> Dict:
            new_state = current_state.copy()
            new_state['round'] = new_state.get('round', 0) + 1
            return new_state
        
        original_env = Environment(
            reality_function=dummy_reality_function,
            initial_state={'problem': 'Test', 'round': 0},
            agent_observation_rules={'agent_0': {}}
        )
        
        # Build history
        for i in range(3):
            actions = [AgentAction(agent_id='agent_0', action_type='observe', action_parameters={})]
            original_env.process_interactions(actions)
        
        serializer = StateSerializer()
        env_state = serializer._serialize_environment(original_env)
        
        # Restore
        restored_env = Environment(
            reality_function=dummy_reality_function,
            initial_state={},
            agent_observation_rules={}
        )
        
        restorer = StateRestorer()
        restorer._restore_environment(restored_env, env_state)
        
        assert len(restored_env.state_history) == 3
        assert restored_env.state_history[0].timestep == 1
        assert restored_env.state_history[2].timestep == 3
        assert len(restored_env.state_history[0].processed_actions) == 1
        assert restored_env.state_history[0].processed_actions[0].agent_id == 'agent_0'
    
    def test_environment_ledgers_restoration(self):
        """Test restoring environment with ledgers."""
        def dummy_reality_function(current_state: Dict, interactions: list) -> Dict:
            return current_state.copy()
        
        original_env = Environment(
            reality_function=dummy_reality_function,
            initial_state={'problem': 'Test'},
            agent_observation_rules={'agent_0': {}}
        )
        
        # Build ledgers
        for i in range(2):
            actions = [AgentAction(agent_id='agent_0', action_type='argue', action_parameters={'content': f'Arg {i}'})]
            original_env.process_interactions(actions)
        
        serializer = StateSerializer()
        env_state = serializer._serialize_environment(original_env)
        
        # Restore
        restored_env = Environment(
            reality_function=dummy_reality_function,
            initial_state={},
            agent_observation_rules={}
        )
        
        restorer = StateRestorer()
        restorer._restore_environment(restored_env, env_state)
        
        assert len(restored_env.interaction_ledger) == 2
        assert restored_env.interaction_ledger[0]['action_type'] == 'argue'
        assert restored_env.interaction_ledger[0]['agent_id'] == 'agent_0'


class TestEnvironmentRoundTrip:
    """Test environment serialization round-trip."""
    
    def test_environment_round_trip(self):
        """Test complete round-trip serialization of environment."""
        def dummy_reality_function(current_state: Dict, interactions: list) -> Dict:
            new_state = current_state.copy()
            new_state['round'] = new_state.get('round', 0) + 1
            return new_state
        
        original_env = Environment(
            reality_function=dummy_reality_function,
            initial_state={'problem': 'Round trip test', 'round': 0},
            agent_observation_rules={'agent_0': {'problem': True, 'round': True}}
        )
        
        # Build some state
        for i in range(2):
            actions = [AgentAction(agent_id='agent_0', action_type='observe', action_parameters={})]
            original_env.process_interactions(actions)
        
        # Serialize
        serializer = StateSerializer()
        env_state = serializer._serialize_environment(original_env)
        
        # Restore
        restored_env = Environment(
            reality_function=dummy_reality_function,
            initial_state={},
            agent_observation_rules={}
        )
        
        restorer = StateRestorer()
        restorer._restore_environment(restored_env, env_state)
        
        # Verify
        assert restored_env.state['problem'] == original_env.state['problem']
        assert restored_env.timestep == original_env.timestep
        assert len(restored_env.state_history) == len(original_env.state_history)
        assert len(restored_env.interaction_ledger) == len(original_env.interaction_ledger)
        assert restored_env.agent_observation_rules == original_env.agent_observation_rules


class TestEnvironmentHistoryTruncation:
    """Test environment history truncation."""
    
    def test_environment_history_truncation(self):
        """Test that large histories are truncated correctly."""
        def dummy_reality_function(current_state: Dict, interactions: list) -> Dict:
            return current_state.copy()
        
        env = Environment(
            reality_function=dummy_reality_function,
            initial_state={'problem': 'Test'},
            agent_observation_rules={'agent_0': {}}
        )
        
        # Build large history
        for i in range(1500):
            actions = [AgentAction(agent_id='agent_0', action_type='observe', action_parameters={})]
            env.process_interactions(actions)
        
        serializer = StateSerializer()
        env_state = serializer._serialize_environment(env, max_history_items=1000)
        
        # Should be truncated
        assert env_state['state_history_truncated'] is True
        assert env_state['state_history_total_count'] == 1500
        assert env_state['state_history_serialized_count'] == 1000
        assert len(env_state['state_history']) == 1000
        
        # Should contain most recent items
        assert env_state['state_history'][0]['timestep'] == 501  # First of last 1000
        assert env_state['state_history'][-1]['timestep'] == 1500  # Most recent


@pytest.mark.asyncio
class TestEnvironmentIntegration:
    """Integration tests for environment serialization in COSM runs."""
    
    async def test_environment_serialization_in_cosm_run(self):
        """Test that environment can be serialized and restored during a COSM run."""
        config = {
            "simulation": {
                "problem": "Test environment serialization",
                "max_rounds": 5,
            },
            "agents": {
                "num_agents": 2,
            },
        }
        
        cosm = await create_consensus_cosm(config=config, socketio_instance=None, stop_flag=None)
        
        # Run timesteps to build environment state
        for _ in range(3):
            await cosm.execution_engine.process_timestep(
                cosm.environment, cosm.agents, cosm.network
            )
        
        # Capture original state
        original_timestep = cosm.environment.timestep
        original_state = cosm.environment.get_state()
        original_history_len = len(cosm.environment.state_history)
        original_ledger_len = len(cosm.environment.interaction_ledger)
        
        # Serialize
        serializer = StateSerializer()
        serialized_state = serializer.serialize_cosm(cosm)
        state_dict = serializer.to_dict(serialized_state)
        
        # Restore
        restorer = StateRestorer()
        restored_cosm = restorer.restore_from_dict(state_dict, type(cosm))
        
        # Verify environment restoration
        assert restored_cosm.environment.timestep == original_timestep
        # State may contain Agent/Network objects that differ by reference, so check key fields
        restored_state = restored_cosm.environment.get_state()
        assert restored_state.get('problem') == original_state.get('problem')
        assert restored_state.get('round') == original_state.get('round')
        assert len(restored_cosm.environment.state_history) == original_history_len
        assert len(restored_cosm.environment.interaction_ledger) == original_ledger_len
        assert restored_cosm.environment.agent_observation_rules == cosm.environment.agent_observation_rules
    
    async def test_environment_continues_after_restore(self):
        """Test that environment can continue processing after restore."""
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
        
        original_timestep = cosm.environment.timestep
        
        # Serialize and restore
        serializer = StateSerializer()
        serialized_state = serializer.serialize_cosm(cosm)
        state_dict = serializer.to_dict(serialized_state)
        
        restorer = StateRestorer()
        restored_cosm = restorer.restore_from_dict(state_dict, type(cosm))
        
        # Continue execution
        await restored_cosm.execution_engine.process_timestep(
            restored_cosm.environment, restored_cosm.agents, restored_cosm.network
        )
        
        # Verify environment advanced
        assert restored_cosm.environment.timestep == original_timestep + 1
        # State history should have increased by 1
        assert len(restored_cosm.environment.state_history) >= original_timestep


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
