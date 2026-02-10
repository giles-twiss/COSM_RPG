"""
Phase 18.4: Execution Engine State Serialization Tests

Comprehensive tests for execution engine state serialization and restoration.
"""

import pytest
import asyncio
from typing import Dict

from cosm.execution.engine import COSMExecutionEngine, StateLogger
from cosm.core.state_serialization import StateSerializer, StateRestorer
from cosm.core.agent_action import AgentAction, AgentMessage
from cosm.applications.debate_consensus import create_consensus_cosm


class TestExecutionEngineSerialization:
    """Test execution engine state serialization."""
    
    def test_basic_execution_engine_serialization(self):
        """Test serializing a basic execution engine."""
        engine = COSMExecutionEngine(execution_mode='synchronous')
        engine.current_timestep = 5
        
        serializer = StateSerializer()
        exec_state = serializer._serialize_execution_engine(engine)
        
        assert exec_state['current_timestep'] == 5
        assert exec_state['execution_mode'] == 'synchronous'
        assert len(exec_state['state_log']) == 0
        assert len(exec_state['action_queue']) == 0
        assert len(exec_state['message_queue']) == 0
    
    def test_execution_engine_with_state_log(self):
        """Test serializing execution engine with state log."""
        engine = COSMExecutionEngine(execution_mode='synchronous')
        engine.current_timestep = 3
        
        # Add some state log entries
        for i in range(3):
            engine.state_log.log_state(i, {'problem': f'State {i}', 'round': i})
        
        serializer = StateSerializer()
        exec_state = serializer._serialize_execution_engine(engine)
        
        assert len(exec_state['state_log']) == 3
        assert exec_state['state_log'][0]['timestep'] == 0
        assert exec_state['state_log'][0]['state']['problem'] == 'State 0'
        assert exec_state['state_log'][2]['timestep'] == 2
        assert exec_state['state_log_total_count'] == 3
        assert exec_state['state_log_truncated'] is False
    
    def test_execution_engine_with_action_queue(self):
        """Test serializing execution engine with action queue."""
        engine = COSMExecutionEngine(execution_mode='asynchronous')
        
        # Add some actions to queue
        for i in range(3):
            action = AgentAction(
                agent_id=f'agent_{i}',
                action_type='argue',
                action_parameters={'content': f'Argument {i}'}
            )
            engine.action_queue.put(action)
        
        serializer = StateSerializer()
        exec_state = serializer._serialize_execution_engine(engine)
        
        # Queue should be drained during serialization
        assert len(exec_state['action_queue']) == 3
        assert exec_state['action_queue'][0]['agent_id'] == 'agent_0'
        assert exec_state['action_queue'][0]['action_type'] == 'argue'
        assert exec_state['action_queue_total_count'] == 3
        assert exec_state['action_queue_truncated'] is False
    
    def test_execution_engine_with_message_queue(self):
        """Test serializing execution engine with message queue."""
        engine = COSMExecutionEngine(execution_mode='asynchronous')
        
        # Add some messages to queue
        for i in range(2):
            message = AgentMessage(
                sender_id='agent_0',
                receiver_id='agent_1',
                content=f'Message {i}'
            )
            engine.message_queue.put(message)
        
        serializer = StateSerializer()
        exec_state = serializer._serialize_execution_engine(engine)
        
        # Queue should be drained during serialization
        assert len(exec_state['message_queue']) == 2
        assert exec_state['message_queue'][0]['sender_id'] == 'agent_0'
        assert exec_state['message_queue'][0]['content'] == 'Message 0'
        assert exec_state['message_queue_total_count'] == 2
        assert exec_state['message_queue_truncated'] is False


class TestExecutionEngineRestoration:
    """Test execution engine state restoration."""
    
    def test_basic_execution_engine_restoration(self):
        """Test restoring a basic execution engine."""
        original_engine = COSMExecutionEngine(execution_mode='synchronous')
        original_engine.current_timestep = 7
        
        serializer = StateSerializer()
        exec_state = serializer._serialize_execution_engine(original_engine)
        
        # Create new engine for restoration
        restored_engine = COSMExecutionEngine()
        
        restorer = StateRestorer()
        restorer._restore_execution_engine(restored_engine, exec_state)
        
        assert restored_engine.current_timestep == 7
        assert restored_engine.execution_mode == 'synchronous'
    
    def test_execution_engine_state_log_restoration(self):
        """Test restoring execution engine with state log."""
        original_engine = COSMExecutionEngine(execution_mode='synchronous')
        
        # Add state log entries
        for i in range(3):
            original_engine.state_log.log_state(i, {'problem': f'State {i}', 'round': i})
        
        serializer = StateSerializer()
        exec_state = serializer._serialize_execution_engine(original_engine)
        
        # Restore
        restored_engine = COSMExecutionEngine()
        restorer = StateRestorer()
        restorer._restore_execution_engine(restored_engine, exec_state)
        
        assert len(restored_engine.state_log.log) == 3
        assert restored_engine.state_log.log[0]['timestep'] == 0
        assert restored_engine.state_log.log[0]['state']['problem'] == 'State 0'
        assert restored_engine.state_log.log[2]['timestep'] == 2
    
    def test_execution_engine_action_queue_restoration(self):
        """Test restoring execution engine with action queue."""
        original_engine = COSMExecutionEngine(execution_mode='asynchronous')
        
        # Add actions to queue
        for i in range(2):
            action = AgentAction(
                agent_id=f'agent_{i}',
                action_type='argue',
                action_parameters={'content': f'Arg {i}'}
            )
            original_engine.action_queue.put(action)
        
        serializer = StateSerializer()
        exec_state = serializer._serialize_execution_engine(original_engine)
        
        # Restore
        restored_engine = COSMExecutionEngine(execution_mode='asynchronous')
        restorer = StateRestorer()
        restorer._restore_execution_engine(restored_engine, exec_state)
        
        # Verify queue was restored
        assert not restored_engine.action_queue.empty()
        restored_action = restored_engine.action_queue.get()
        assert restored_action.agent_id == 'agent_0'
        assert restored_action.action_type == 'argue'
        assert restored_action.action_parameters['content'] == 'Arg 0'
    
    def test_execution_engine_message_queue_restoration(self):
        """Test restoring execution engine with message queue."""
        original_engine = COSMExecutionEngine(execution_mode='asynchronous')
        
        # Add messages to queue
        for i in range(2):
            message = AgentMessage(
                sender_id='agent_0',
                receiver_id='agent_1',
                content=f'Message {i}'
            )
            original_engine.message_queue.put(message)
        
        serializer = StateSerializer()
        exec_state = serializer._serialize_execution_engine(original_engine)
        
        # Restore
        restored_engine = COSMExecutionEngine(execution_mode='asynchronous')
        restorer = StateRestorer()
        restorer._restore_execution_engine(restored_engine, exec_state)
        
        # Verify queue was restored
        assert not restored_engine.message_queue.empty()
        restored_message = restored_engine.message_queue.get()
        assert restored_message.sender_id == 'agent_0'
        assert restored_message.receiver_id == 'agent_1'
        assert restored_message.content == 'Message 0'


class TestExecutionEngineRoundTrip:
    """Test execution engine serialization round-trip."""
    
    def test_execution_engine_round_trip(self):
        """Test complete round-trip serialization of execution engine."""
        original_engine = COSMExecutionEngine(execution_mode='synchronous')
        original_engine.current_timestep = 5
        
        # Add some state
        for i in range(2):
            original_engine.state_log.log_state(i, {'problem': f'State {i}'})
        
        # Serialize
        serializer = StateSerializer()
        exec_state = serializer._serialize_execution_engine(original_engine)
        
        # Restore
        restored_engine = COSMExecutionEngine()
        restorer = StateRestorer()
        restorer._restore_execution_engine(restored_engine, exec_state)
        
        # Verify
        assert restored_engine.current_timestep == original_engine.current_timestep
        assert restored_engine.execution_mode == original_engine.execution_mode
        assert len(restored_engine.state_log.log) == len(original_engine.state_log.log)
        assert restored_engine.state_log.log[0]['timestep'] == original_engine.state_log.log[0]['timestep']


class TestExecutionEngineHistoryTruncation:
    """Test execution engine history truncation."""
    
    def test_execution_engine_state_log_truncation(self):
        """Test that large state logs are truncated correctly."""
        engine = COSMExecutionEngine(execution_mode='synchronous')
        
        # Build large state log
        for i in range(1500):
            engine.state_log.log_state(i, {'problem': f'State {i}'})
        
        serializer = StateSerializer()
        exec_state = serializer._serialize_execution_engine(engine, max_history_items=1000)
        
        # Should be truncated
        assert exec_state['state_log_truncated'] is True
        assert exec_state['state_log_total_count'] == 1500
        assert exec_state['state_log_serialized_count'] == 1000
        assert len(exec_state['state_log']) == 1000
        
        # Should contain most recent items
        assert exec_state['state_log'][0]['timestep'] == 500
        assert exec_state['state_log'][-1]['timestep'] == 1499


@pytest.mark.asyncio
class TestExecutionEngineIntegration:
    """Integration tests for execution engine serialization in COSM runs."""
    
    async def test_execution_engine_serialization_in_cosm_run(self):
        """Test that execution engine can be serialized and restored during a COSM run."""
        config = {
            "simulation": {
                "problem": "Test execution engine serialization",
                "max_rounds": 5,
            },
            "agents": {
                "num_agents": 2,
            },
        }
        
        cosm = await create_consensus_cosm(config=config, socketio_instance=None, stop_flag=None)
        
        # Run timesteps to build execution engine state
        for _ in range(3):
            await cosm.execution_engine.process_timestep(
                cosm.environment, cosm.agents, cosm.network
            )
        
        # Capture original state
        original_timestep = cosm.execution_engine.current_timestep
        original_log_count = len(cosm.execution_engine.state_log.log)
        
        # Serialize
        serializer = StateSerializer()
        serialized_state = serializer.serialize_cosm(cosm)
        state_dict = serializer.to_dict(serialized_state)
        
        # Restore
        restorer = StateRestorer()
        restored_cosm = restorer.restore_from_dict(state_dict, type(cosm))
        
        # Verify execution engine restoration
        assert restored_cosm.execution_engine.current_timestep == original_timestep
        assert restored_cosm.execution_engine.execution_mode == cosm.execution_engine.execution_mode
        assert len(restored_cosm.execution_engine.state_log.log) == original_log_count
    
    async def test_execution_engine_resumes_after_restore(self):
        """Test that execution engine can resume execution after restore."""
        config = {
            "simulation": {
                "problem": "Test execution resume",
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
        
        # Continue execution
        await restored_cosm.execution_engine.process_timestep(
            restored_cosm.environment, restored_cosm.agents, restored_cosm.network
        )
        
        # Verify execution continued
        assert restored_cosm.execution_engine.current_timestep == original_timestep + 1
        assert len(restored_cosm.execution_engine.state_log.log) == original_timestep + 1


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
