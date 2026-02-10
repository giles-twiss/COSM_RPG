"""
Phase 18.5: Complete COSM State Serialization Tests

Comprehensive tests for complete COSM state serialization and restoration,
including all components: monitors, output spec, and provenance tracker.
"""

import pytest
import asyncio
from typing import Dict

from cosm.core.cosm import COSM
from cosm.core.state_serialization import StateSerializer, StateRestorer
from cosm.applications.debate_consensus import create_consensus_cosm


class TestCompleteCOSMSerialization:
    """Test complete COSM state serialization."""
    
    @pytest.mark.asyncio
    async def test_complete_cosm_serialization(self):
        """Test that complete COSM can be serialized."""
        config = {
            "simulation": {
                "problem": "Test complete COSM serialization",
                "max_rounds": 5,
            },
            "agents": {
                "num_agents": 3,
            },
        }
        
        cosm = await create_consensus_cosm(config=config, socketio_instance=None, stop_flag=None)
        
        # Run timesteps to build state
        for _ in range(2):
            await cosm.execution_engine.process_timestep(
                cosm.environment, cosm.agents, cosm.network
            )
        
        # Serialize
        serializer = StateSerializer()
        serialized_state = serializer.serialize_cosm(cosm)
        
        # Verify all components are serialized
        assert serialized_state.environment_state is not None
        assert serialized_state.agent_states is not None
        assert serialized_state.network_state is not None
        assert serialized_state.execution_state is not None
        assert serialized_state.global_monitor_state is not None
        assert serialized_state.local_monitor_state is not None
        assert serialized_state.output_spec_state is not None
        assert serialized_state.provenance_tracker_state is not None
        assert serialized_state.version == "1.0"
        assert serialized_state.checksum is not None
    
    @pytest.mark.asyncio
    async def test_complete_cosm_restoration(self):
        """Test that complete COSM can be restored."""
        config = {
            "simulation": {
                "problem": "Test complete COSM restoration",
                "max_rounds": 5,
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
        
        # Capture original state
        original_timestep = cosm.execution_engine.current_timestep
        original_agent_count = len(cosm.agents)
        
        # Serialize
        serializer = StateSerializer()
        serialized_state = serializer.serialize_cosm(cosm)
        state_dict = serializer.to_dict(serialized_state)
        
        # Restore
        restorer = StateRestorer()
        restored_cosm = restorer.restore_from_dict(state_dict, type(cosm))
        
        # Verify restoration
        assert restored_cosm.execution_engine.current_timestep == original_timestep
        assert len(restored_cosm.agents) == original_agent_count
        assert restored_cosm.global_monitor is not None
        assert restored_cosm.local_monitor is not None
        assert restored_cosm.output_spec is not None
        assert restored_cosm.provenance_tracker is not None
    
    @pytest.mark.asyncio
    async def test_global_monitor_serialization(self):
        """Test that global monitor state is serialized."""
        config = {
            "simulation": {
                "problem": "Test global monitor",
                "max_rounds": 3,
            },
            "agents": {
                "num_agents": 2,
            },
        }
        
        cosm = await create_consensus_cosm(config=config, socketio_instance=None, stop_flag=None)
        
        # Run timesteps to generate monitoring data
        for _ in range(2):
            await cosm.execution_engine.process_timestep(
                cosm.environment, cosm.agents, cosm.network
            )
        
        # Serialize
        serializer = StateSerializer()
        serialized_state = serializer.serialize_cosm(cosm)
        monitor_state = serialized_state.global_monitor_state
        
        # Verify global monitor state
        assert 'metrics_config' in monitor_state
        assert 'convergence_analyzer' in monitor_state
        assert 'event_log' in monitor_state
        assert 'alert_history' in monitor_state
        assert monitor_state.get('convergence_enabled') == cosm.global_monitor.convergence_enabled
    
    @pytest.mark.asyncio
    async def test_local_monitor_serialization(self):
        """Test that local monitor state is serialized."""
        config = {
            "simulation": {
                "problem": "Test local monitor",
                "max_rounds": 2,
            },
            "agents": {
                "num_agents": 2,
            },
        }
        
        cosm = await create_consensus_cosm(config=config, socketio_instance=None, stop_flag=None)
        
        # Run timesteps
        await cosm.execution_engine.process_timestep(
            cosm.environment, cosm.agents, cosm.network
        )
        
        # Record some agent state
        cosm.local_monitor.record_agent_state(cosm.agents[0], cosm.execution_engine.current_timestep)
        
        # Serialize
        serializer = StateSerializer()
        serialized_state = serializer.serialize_cosm(cosm)
        monitor_state = serialized_state.local_monitor_state
        
        # Verify local monitor state
        assert 'interaction_history' in monitor_state
        assert 'model_snapshots' in monitor_state
        assert 'strategy_history' in monitor_state
        assert 'relationship_history' in monitor_state
    
    @pytest.mark.asyncio
    async def test_output_specification_serialization(self):
        """Test that output specification state is serialized."""
        config = {
            "simulation": {
                "problem": "Test output spec",
                "max_rounds": 2,
            },
            "agents": {
                "num_agents": 2,
            },
        }
        
        cosm = await create_consensus_cosm(config=config, socketio_instance=None, stop_flag=None)
        
        # Serialize
        serializer = StateSerializer()
        serialized_state = serializer.serialize_cosm(cosm)
        spec_state = serialized_state.output_spec_state
        
        # Verify output spec state
        assert spec_state['output_type'] == cosm.output_spec.output_type
        assert 'validation_requirements' in spec_state
        assert 'aggregation_rules' in spec_state
        assert 'completion_history' in spec_state
    
    @pytest.mark.asyncio
    async def test_provenance_tracker_serialization(self):
        """Test that provenance tracker state is serialized."""
        config = {
            "simulation": {
                "problem": "Test provenance tracker",
                "max_rounds": 2,
            },
            "agents": {
                "num_agents": 2,
            },
        }
        
        cosm = await create_consensus_cosm(config=config, socketio_instance=None, stop_flag=None)
        
        # Track a solution
        solution_id = cosm.provenance_tracker.track_solution_proposal(
            agent_id=cosm.agents[0].agent_id,
            timestep=1,
            solution_content="Test solution",
            solution_type="proposal",
            reasoning="Test reasoning"
        )
        
        # Serialize
        serializer = StateSerializer()
        serialized_state = serializer.serialize_cosm(cosm)
        tracker_state = serialized_state.provenance_tracker_state
        
        # Verify provenance tracker state
        assert 'provenance_records' in tracker_state
        assert solution_id in tracker_state['provenance_records']
        assert 'agent_solutions' in tracker_state
        assert 'timestep_solutions' in tracker_state
        assert 'solution_index' in tracker_state
        assert 'next_solution_id' in tracker_state


class TestCompleteCOSMRestoration:
    """Test complete COSM state restoration."""
    
    @pytest.mark.asyncio
    async def test_global_monitor_restoration(self):
        """Test that global monitor is restored correctly."""
        config = {
            "simulation": {
                "problem": "Test global monitor restoration",
                "max_rounds": 2,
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
        
        original_convergence_enabled = cosm.global_monitor.convergence_enabled
        
        # Serialize and restore
        serializer = StateSerializer()
        serialized_state = serializer.serialize_cosm(cosm)
        state_dict = serializer.to_dict(serialized_state)
        
        restorer = StateRestorer()
        restored_cosm = restorer.restore_from_dict(state_dict, type(cosm))
        
        # Verify global monitor restoration
        assert restored_cosm.global_monitor.convergence_enabled == original_convergence_enabled
        assert restored_cosm.global_monitor.convergence_analyzer is not None
        assert hasattr(restored_cosm.global_monitor, 'event_log')
    
    @pytest.mark.asyncio
    async def test_local_monitor_restoration(self):
        """Test that local monitor is restored correctly."""
        config = {
            "simulation": {
                "problem": "Test local monitor restoration",
                "max_rounds": 2,
            },
            "agents": {
                "num_agents": 2,
            },
        }
        
        cosm = await create_consensus_cosm(config=config, socketio_instance=None, stop_flag=None)
        
        # Record agent state
        agent_id = cosm.agents[0].agent_id
        cosm.local_monitor.record_agent_state(cosm.agents[0], 1)
        
        original_snapshot_count = len(cosm.local_monitor.model_snapshots[agent_id])
        assert original_snapshot_count > 0, "Should have at least one snapshot"
        
        # Serialize and restore
        serializer = StateSerializer()
        serialized_state = serializer.serialize_cosm(cosm)
        
        # Verify serialization captured the data
        serialized_snapshots = serialized_state.local_monitor_state.get('model_snapshots', {})
        assert agent_id in serialized_snapshots, f"Agent {agent_id} should be in serialized snapshots"
        assert len(serialized_snapshots[agent_id]) == original_snapshot_count, "Serialized snapshot count should match original"
        
        state_dict = serializer.to_dict(serialized_state)
        
        restorer = StateRestorer()
        restored_cosm = restorer.restore_from_dict(state_dict, type(cosm))
        
        # Verify local monitor restoration (use same agent_id)
        assert agent_id in restored_cosm.local_monitor.model_snapshots, f"Agent {agent_id} should be in restored snapshots"
        assert len(restored_cosm.local_monitor.model_snapshots[agent_id]) == original_snapshot_count
    
    @pytest.mark.asyncio
    async def test_output_specification_restoration(self):
        """Test that output specification is restored correctly."""
        config = {
            "simulation": {
                "problem": "Test output spec restoration",
                "max_rounds": 2,
            },
            "agents": {
                "num_agents": 2,
            },
        }
        
        cosm = await create_consensus_cosm(config=config, socketio_instance=None, stop_flag=None)
        
        original_output_type = cosm.output_spec.output_type
        
        # Serialize and restore
        serializer = StateSerializer()
        serialized_state = serializer.serialize_cosm(cosm)
        state_dict = serializer.to_dict(serialized_state)
        
        restorer = StateRestorer()
        restored_cosm = restorer.restore_from_dict(state_dict, type(cosm))
        
        # Verify output spec restoration
        assert restored_cosm.output_spec.output_type == original_output_type
        assert restored_cosm.output_spec.validation_requirements == cosm.output_spec.validation_requirements
    
    @pytest.mark.asyncio
    async def test_provenance_tracker_restoration(self):
        """Test that provenance tracker is restored correctly."""
        config = {
            "simulation": {
                "problem": "Test provenance tracker restoration",
                "max_rounds": 2,
            },
            "agents": {
                "num_agents": 2,
            },
        }
        
        cosm = await create_consensus_cosm(config=config, socketio_instance=None, stop_flag=None)
        
        # Track a solution
        solution_id = cosm.provenance_tracker.track_solution_proposal(
            agent_id=cosm.agents[0].agent_id,
            timestep=1,
            solution_content="Test solution",
            solution_type="proposal",
            reasoning="Test reasoning"
        )
        
        original_record_count = len(cosm.provenance_tracker.provenance_records)
        
        # Serialize and restore
        serializer = StateSerializer()
        serialized_state = serializer.serialize_cosm(cosm)
        state_dict = serializer.to_dict(serialized_state)
        
        restorer = StateRestorer()
        restored_cosm = restorer.restore_from_dict(state_dict, type(cosm))
        
        # Verify provenance tracker restoration
        assert len(restored_cosm.provenance_tracker.provenance_records) == original_record_count
        assert solution_id in restored_cosm.provenance_tracker.provenance_records
        restored_record = restored_cosm.provenance_tracker.provenance_records[solution_id]
        assert restored_record.origin_agent == cosm.agents[0].agent_id
        assert restored_record.origin_content == "Test solution"


class TestCompleteCOSMRoundTrip:
    """Test complete COSM serialization round-trip."""
    
    @pytest.mark.asyncio
    async def test_complete_cosm_round_trip(self):
        """Test complete round-trip serialization of COSM."""
        config = {
            "simulation": {
                "problem": "Test complete round trip",
                "max_rounds": 3,
            },
            "agents": {
                "num_agents": 2,
            },
        }
        
        cosm = await create_consensus_cosm(config=config, socketio_instance=None, stop_flag=None)
        
        # Run timesteps and build state
        for _ in range(2):
            await cosm.execution_engine.process_timestep(
                cosm.environment, cosm.agents, cosm.network
            )
        
        # Track a solution
        solution_id = cosm.provenance_tracker.track_solution_proposal(
            agent_id=cosm.agents[0].agent_id,
            timestep=1,
            solution_content="Round trip solution",
            solution_type="proposal",
            reasoning="Round trip reasoning"
        )
        
        # Record agent state
        cosm.local_monitor.record_agent_state(cosm.agents[0], 1)
        
        # Serialize
        serializer = StateSerializer()
        serialized_state = serializer.serialize_cosm(cosm)
        state_dict = serializer.to_dict(serialized_state)
        
        # Restore
        restorer = StateRestorer()
        restored_cosm = restorer.restore_from_dict(state_dict, type(cosm))
        
        # Verify all components
        assert restored_cosm.execution_engine.current_timestep == cosm.execution_engine.current_timestep
        assert len(restored_cosm.agents) == len(cosm.agents)
        assert restored_cosm.global_monitor.convergence_enabled == cosm.global_monitor.convergence_enabled
        assert restored_cosm.output_spec.output_type == cosm.output_spec.output_type
        assert solution_id in restored_cosm.provenance_tracker.provenance_records
    
    @pytest.mark.asyncio
    async def test_cosm_continues_after_restore(self):
        """Test that COSM can continue execution after complete restore."""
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
        
        # Continue execution
        await restored_cosm.execution_engine.process_timestep(
            restored_cosm.environment, restored_cosm.agents, restored_cosm.network
        )
        
        # Verify execution continued
        assert restored_cosm.execution_engine.current_timestep == original_timestep + 1
        
        # Verify monitoring still works
        cosm_state = restored_cosm._get_cosm_state()
        monitoring_report = restored_cosm.global_monitor.process_timestep(cosm_state)
        assert monitoring_report is not None


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
