"""
Phase 18.7: Integration Tests for State Serialization

Integration tests for pause/resume, fork, and rollback workflows.
"""

import pytest
import asyncio
from typing import Dict

from cosm.core.cosm import COSM
from cosm.applications.debate_consensus import create_consensus_cosm
from cosm.core.state_serialization import StateSerializer, StateRestorer


class TestPauseResumeWorkflow:
    """Test pause/resume workflow using serialization."""
    
    @pytest.mark.asyncio
    async def test_pause_resume_workflow(self):
        """Test complete pause/resume workflow."""
        config = {
            "simulation": {
                "problem": "Test pause/resume",
                "max_rounds": 10,
            },
            "agents": {
                "num_agents": 2,
            },
        }
        
        cosm = await create_consensus_cosm(config=config, socketio_instance=None, stop_flag=None)
        
        # Run initial timesteps
        for _ in range(3):
            await cosm.execution_engine.process_timestep(
                cosm.environment, cosm.agents, cosm.network
            )
        
        pause_timestep = cosm.execution_engine.current_timestep
        
        # "Pause" - create snapshot
        serializer = StateSerializer()
        serialized_state = serializer.serialize_cosm(cosm)
        state_dict = serializer.to_dict(serialized_state)
        
        # "Resume" - restore from snapshot
        restorer = StateRestorer()
        resumed_cosm = restorer.restore_from_dict(state_dict, type(cosm))
        
        # Verify state preserved
        assert resumed_cosm.execution_engine.current_timestep == pause_timestep
        assert len(resumed_cosm.agents) == len(cosm.agents)
        
        # Continue execution
        await resumed_cosm.execution_engine.process_timestep(
            resumed_cosm.environment, resumed_cosm.agents, resumed_cosm.network
        )
        
        # Verify execution continued
        assert resumed_cosm.execution_engine.current_timestep == pause_timestep + 1
    
    @pytest.mark.asyncio
    async def test_pause_resume_with_state_changes(self):
        """Test pause/resume with state changes during pause."""
        config = {
            "simulation": {
                "problem": "Test pause/resume with changes",
                "max_rounds": 10,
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
        
        # Create snapshot (pause)
        snapshot_id = cosm.create_snapshot(description="Pause point")
        
        # Continue execution (simulating work during pause)
        await cosm.execution_engine.process_timestep(
            cosm.environment, cosm.agents, cosm.network
        )
        
        # Restore snapshot (resume)
        cosm.restore_snapshot(snapshot_id)
        
        # Verify restored to pause point
        snapshot = cosm.get_snapshot(snapshot_id)
        assert cosm.execution_engine.current_timestep == snapshot.metadata.timestep


class TestForkWorkflow:
    """Test fork workflow using serialization."""
    
    @pytest.mark.asyncio
    async def test_fork_workflow(self):
        """Test complete fork workflow."""
        config = {
            "simulation": {
                "problem": "Test fork",
                "max_rounds": 10,
            },
            "agents": {
                "num_agents": 3,
            },
        }
        
        cosm = await create_consensus_cosm(config=config, socketio_instance=None, stop_flag=None)
        
        # Run timesteps
        for _ in range(3):
            await cosm.execution_engine.process_timestep(
                cosm.environment, cosm.agents, cosm.network
            )
        
        # Create snapshot for fork
        snapshot_id = cosm.create_snapshot(description="Fork point")
        snapshot = cosm.get_snapshot(snapshot_id)
        
        # Fork - create new COSM from snapshot
        serializer = StateSerializer()
        state_dict = serializer.to_dict(snapshot.serialized_state)
        
        # Note: For proper forking, we should keep agent count the same
        # or handle agent count changes by reinitializing network
        # For this test, we'll just verify the fork works with same config
        
        restorer = StateRestorer()
        forked_cosm = restorer.restore_from_dict(state_dict, type(cosm))
        
        # Verify fork created
        assert forked_cosm is not None
        assert forked_cosm.execution_engine.current_timestep == cosm.execution_engine.current_timestep
        assert len(forked_cosm.agents) == len(cosm.agents)
        
        # Forked COSM should be independent
        await forked_cosm.execution_engine.process_timestep(
            forked_cosm.environment, forked_cosm.agents, forked_cosm.network
        )
        
        # Original COSM should be unchanged
        assert cosm.execution_engine.current_timestep == 3
        assert forked_cosm.execution_engine.current_timestep == 4
    
    @pytest.mark.asyncio
    async def test_fork_with_parameter_modifications(self):
        """Test fork with parameter modifications."""
        config = {
            "simulation": {
                "problem": "Test fork with modifications",
                "max_rounds": 10,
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
        
        # Create snapshot
        snapshot_id = cosm.create_snapshot()
        snapshot = cosm.get_snapshot(snapshot_id)
        
        # Fork - create new COSM from snapshot
        serializer = StateSerializer()
        state_dict = serializer.to_dict(snapshot.serialized_state)
        
        # Add metadata to config to verify modification
        if 'metadata' not in state_dict['cosm_config']:
            state_dict['cosm_config']['metadata'] = {}
        state_dict['cosm_config']['metadata']['forked'] = True
        
        restorer = StateRestorer()
        forked_cosm = restorer.restore_from_dict(state_dict, type(cosm))
        
        # Verify fork created and state preserved
        assert forked_cosm is not None
        assert forked_cosm.execution_engine.current_timestep == cosm.execution_engine.current_timestep
        assert forked_cosm.config.get('metadata', {}).get('forked') is True
        # Note: Execution engine state and network topology are restored from serialized state
        # Config changes affect new initialization, not restored state


class TestRollbackWorkflow:
    """Test rollback workflow using snapshots."""
    
    @pytest.mark.asyncio
    async def test_rollback_workflow(self):
        """Test complete rollback workflow."""
        config = {
            "simulation": {
                "problem": "Test rollback",
                "max_rounds": 10,
            },
            "agents": {
                "num_agents": 2,
            },
        }
        
        cosm = await create_consensus_cosm(config=config, socketio_instance=None, stop_flag=None)
        
        # Run timesteps
        for _ in range(3):
            await cosm.execution_engine.process_timestep(
                cosm.environment, cosm.agents, cosm.network
            )
        
        # Create rollback point
        rollback_snapshot_id = cosm.create_snapshot(description="Rollback point")
        rollback_timestep = cosm.execution_engine.current_timestep
        
        # Continue execution
        for _ in range(5):
            await cosm.execution_engine.process_timestep(
                cosm.environment, cosm.agents, cosm.network
            )
        
        # Verify state changed
        assert cosm.execution_engine.current_timestep > rollback_timestep
        
        # Rollback
        cosm.restore_snapshot(rollback_snapshot_id)
        
        # Verify rolled back
        assert cosm.execution_engine.current_timestep == rollback_timestep
    
    @pytest.mark.asyncio
    async def test_multiple_rollbacks(self):
        """Test multiple rollbacks to different points."""
        config = {
            "simulation": {
                "problem": "Test multiple rollbacks",
                "max_rounds": 15,
            },
            "agents": {
                "num_agents": 2,
            },
        }
        
        cosm = await create_consensus_cosm(config=config, socketio_instance=None, stop_flag=None)
        
        # Create multiple rollback points
        rollback_points = []
        for i in range(3):
            await cosm.execution_engine.process_timestep(
                cosm.environment, cosm.agents, cosm.network
            )
            snapshot_id = cosm.create_snapshot(description=f"Rollback point {i}")
            rollback_points.append((snapshot_id, cosm.execution_engine.current_timestep))
        
        # Rollback to first point
        cosm.restore_snapshot(rollback_points[0][0])
        assert cosm.execution_engine.current_timestep == rollback_points[0][1]
        
        # Rollback to second point
        cosm.restore_snapshot(rollback_points[1][0])
        assert cosm.execution_engine.current_timestep == rollback_points[1][1]
        
        # Rollback to third point
        cosm.restore_snapshot(rollback_points[2][0])
        assert cosm.execution_engine.current_timestep == rollback_points[2][1]
    
    @pytest.mark.asyncio
    async def test_rollback_after_intervention(self):
        """Test rollback after intervention-like changes."""
        config = {
            "simulation": {
                "problem": "Test rollback after intervention",
                "max_rounds": 10,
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
        
        # Create rollback point
        rollback_snapshot_id = cosm.create_snapshot(description="Before intervention")
        
        # Simulate intervention - modify agent
        original_lp = cosm.agents[0].conditions.lifepoints
        cosm.agents[0].conditions.lifepoints = 50.0
        
        # Run more timesteps
        await cosm.execution_engine.process_timestep(
            cosm.environment, cosm.agents, cosm.network
        )
        
        # Rollback
        cosm.restore_snapshot(rollback_snapshot_id)
        
        # Verify agent state restored
        assert cosm.agents[0].conditions.lifepoints == original_lp


class TestRealCOSMRuns:
    """Test with real COSM runs."""
    
    @pytest.mark.asyncio
    async def test_serialization_during_real_run(self):
        """Test serialization during a real COSM run."""
        config = {
            "simulation": {
                "problem": "Test serialization during run",
                "max_rounds": 10,
            },
            "agents": {
                "num_agents": 3,
            },
        }
        
        cosm = await create_consensus_cosm(config=config, socketio_instance=None, stop_flag=None)
        
        # Run multiple timesteps with serialization checks
        for i in range(5):
            await cosm.execution_engine.process_timestep(
                cosm.environment, cosm.agents, cosm.network
            )
            
            # Serialize and restore periodically
            if i % 2 == 0:
                serializer = StateSerializer()
                serialized_state = serializer.serialize_cosm(cosm)
                state_dict = serializer.to_dict(serialized_state)
                
                restorer = StateRestorer()
                restored_cosm = restorer.restore_from_dict(state_dict, type(cosm))
                
                # Verify state preserved
                assert restored_cosm.execution_engine.current_timestep == cosm.execution_engine.current_timestep
                assert len(restored_cosm.agents) == len(cosm.agents)
    
    @pytest.mark.asyncio
    async def test_snapshot_management_during_run(self):
        """Test snapshot management during a real COSM run."""
        config = {
            "simulation": {
                "problem": "Test snapshot management",
                "max_rounds": 10,
            },
            "agents": {
                "num_agents": 2,
            },
        }
        
        cosm = await create_consensus_cosm(config=config, socketio_instance=None, stop_flag=None)
        
        # Create snapshots at different points
        snapshot_ids = []
        for i in range(5):
            await cosm.execution_engine.process_timestep(
                cosm.environment, cosm.agents, cosm.network
            )
            
            if i % 2 == 0:
                snapshot_id = cosm.create_snapshot(description=f"Checkpoint {i}")
                snapshot_ids.append(snapshot_id)
        
        # Verify snapshots created
        assert len(cosm.snapshots) == 3
        assert len(cosm.list_snapshots()) == 3
        
        # Delete a snapshot
        cosm.delete_snapshot(snapshot_ids[0])
        assert len(cosm.snapshots) == 2
        
        # Compare remaining snapshots
        comparison = cosm.compare_snapshots(snapshot_ids[1], snapshot_ids[2])
        assert comparison['timestep_diff'] > 0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
