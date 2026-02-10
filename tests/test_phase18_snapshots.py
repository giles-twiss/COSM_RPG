"""
Phase 18.6: Deep State Snapshots for Rollback Tests

Comprehensive tests for snapshot creation, restoration, and management.
"""

import pytest
import asyncio
from typing import Dict

from cosm.core.cosm import COSM
from cosm.applications.debate_consensus import create_consensus_cosm


class TestSnapshotCreation:
    """Test snapshot creation."""
    
    @pytest.mark.asyncio
    async def test_create_snapshot(self):
        """Test creating a snapshot."""
        config = {
            "simulation": {
                "problem": "Test snapshot creation",
                "max_rounds": 5,
            },
            "agents": {
                "num_agents": 2,
            },
        }
        
        cosm = await create_consensus_cosm(config=config, socketio_instance=None, stop_flag=None)
        
        # Run some timesteps
        for _ in range(2):
            await cosm.execution_engine.process_timestep(
                cosm.environment, cosm.agents, cosm.network
            )
        
        # Create snapshot
        snapshot_id = cosm.create_snapshot(description="Test snapshot")
        
        assert snapshot_id is not None
        assert snapshot_id in cosm.snapshots
        assert cosm.snapshots[snapshot_id].metadata.timestep == cosm.execution_engine.current_timestep
    
    @pytest.mark.asyncio
    async def test_create_snapshot_with_metadata(self):
        """Test creating a snapshot with metadata."""
        config = {
            "simulation": {
                "problem": "Test snapshot with metadata",
                "max_rounds": 3,
            },
            "agents": {
                "num_agents": 2,
            },
        }
        
        cosm = await create_consensus_cosm(config=config, socketio_instance=None, stop_flag=None)
        
        # Create snapshot with metadata
        snapshot_id = cosm.create_snapshot(
            description="Snapshot with metadata",
            tags=["test", "metadata"],
            metadata={"test_key": "test_value"}
        )
        
        snapshot = cosm.snapshots[snapshot_id]
        assert snapshot.metadata.description == "Snapshot with metadata"
        assert "test" in snapshot.metadata.tags
        assert snapshot.metadata.metadata["test_key"] == "test_value"


class TestSnapshotRestoration:
    """Test snapshot restoration."""
    
    @pytest.mark.asyncio
    async def test_restore_snapshot(self):
        """Test restoring from a snapshot."""
        config = {
            "simulation": {
                "problem": "Test snapshot restoration",
                "max_rounds": 5,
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
        
        # Capture state before snapshot
        original_timestep = cosm.execution_engine.current_timestep
        original_agent_count = len(cosm.agents)
        
        # Create snapshot
        snapshot_id = cosm.create_snapshot()
        
        # Continue execution
        await cosm.execution_engine.process_timestep(
            cosm.environment, cosm.agents, cosm.network
        )
        
        # Verify state changed
        assert cosm.execution_engine.current_timestep == original_timestep + 1
        
        # Restore snapshot
        cosm.restore_snapshot(snapshot_id)
        
        # Verify state restored
        assert cosm.execution_engine.current_timestep == original_timestep
        assert len(cosm.agents) == original_agent_count
    
    @pytest.mark.asyncio
    async def test_restore_snapshot_preserves_all_state(self):
        """Test that restoring preserves all state components."""
        config = {
            "simulation": {
                "problem": "Test complete state restoration",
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
            solution_content="Test solution",
            solution_type="proposal",
            reasoning="Test reasoning"
        )
        
        # Record agent state
        cosm.local_monitor.record_agent_state(cosm.agents[0], 1)
        
        # Create snapshot
        snapshot_id = cosm.create_snapshot()
        
        # Continue execution
        await cosm.execution_engine.process_timestep(
            cosm.environment, cosm.agents, cosm.network
        )
        
        # Restore snapshot
        cosm.restore_snapshot(snapshot_id)
        
        # Verify all components restored
        assert solution_id in cosm.provenance_tracker.provenance_records
        assert len(cosm.local_monitor.model_snapshots[cosm.agents[0].agent_id]) > 0


class TestSnapshotManagement:
    """Test snapshot management."""
    
    @pytest.mark.asyncio
    async def test_list_snapshots(self):
        """Test listing snapshots."""
        config = {
            "simulation": {
                "problem": "Test list snapshots",
                "max_rounds": 3,
            },
            "agents": {
                "num_agents": 2,
            },
        }
        
        cosm = await create_consensus_cosm(config=config, socketio_instance=None, stop_flag=None)
        
        # Create multiple snapshots
        snapshot_id1 = cosm.create_snapshot(description="First snapshot")
        await cosm.execution_engine.process_timestep(
            cosm.environment, cosm.agents, cosm.network
        )
        snapshot_id2 = cosm.create_snapshot(description="Second snapshot")
        
        # List snapshots
        snapshots = cosm.list_snapshots()
        
        assert len(snapshots) == 2
        # Should be sorted by timestamp (newest first)
        assert snapshots[0].snapshot_id == snapshot_id2
        assert snapshots[1].snapshot_id == snapshot_id1
    
    @pytest.mark.asyncio
    async def test_delete_snapshot(self):
        """Test deleting a snapshot."""
        config = {
            "simulation": {
                "problem": "Test delete snapshot",
                "max_rounds": 2,
            },
            "agents": {
                "num_agents": 2,
            },
        }
        
        cosm = await create_consensus_cosm(config=config, socketio_instance=None, stop_flag=None)
        
        # Create snapshot
        snapshot_id = cosm.create_snapshot()
        assert snapshot_id in cosm.snapshots
        
        # Delete snapshot
        result = cosm.delete_snapshot(snapshot_id)
        assert result is True
        assert snapshot_id not in cosm.snapshots
        
        # Try to delete non-existent snapshot
        result = cosm.delete_snapshot("nonexistent")
        assert result is False
    
    @pytest.mark.asyncio
    async def test_get_snapshot(self):
        """Test getting a snapshot."""
        config = {
            "simulation": {
                "problem": "Test get snapshot",
                "max_rounds": 2,
            },
            "agents": {
                "num_agents": 2,
            },
        }
        
        cosm = await create_consensus_cosm(config=config, socketio_instance=None, stop_flag=None)
        
        # Create snapshot
        snapshot_id = cosm.create_snapshot(description="Test snapshot")
        
        # Get snapshot
        snapshot = cosm.get_snapshot(snapshot_id)
        assert snapshot is not None
        assert snapshot.snapshot_id == snapshot_id
        assert snapshot.metadata.description == "Test snapshot"
        
        # Get non-existent snapshot
        snapshot = cosm.get_snapshot("nonexistent")
        assert snapshot is None


class TestSnapshotComparison:
    """Test snapshot comparison."""
    
    @pytest.mark.asyncio
    async def test_compare_snapshots(self):
        """Test comparing two snapshots."""
        config = {
            "simulation": {
                "problem": "Test compare snapshots",
                "max_rounds": 5,
            },
            "agents": {
                "num_agents": 2,
            },
        }
        
        cosm = await create_consensus_cosm(config=config, socketio_instance=None, stop_flag=None)
        
        # Create first snapshot
        snapshot_id1 = cosm.create_snapshot(description="First snapshot")
        timestep1 = cosm.execution_engine.current_timestep
        
        # Run timesteps
        for _ in range(3):
            await cosm.execution_engine.process_timestep(
                cosm.environment, cosm.agents, cosm.network
            )
        
        # Create second snapshot
        snapshot_id2 = cosm.create_snapshot(description="Second snapshot")
        timestep2 = cosm.execution_engine.current_timestep
        
        # Compare snapshots
        comparison = cosm.compare_snapshots(snapshot_id1, snapshot_id2)
        
        assert comparison['timestep_diff'] == timestep2 - timestep1
        assert comparison['timestep_diff'] == 3
        assert comparison['checksum_diff'] is True  # States should be different
        assert comparison['agent_count_diff'] == 0  # Agent count should be same


class TestRollbackScenarios:
    """Test rollback scenarios."""
    
    @pytest.mark.asyncio
    async def test_rollback_after_multiple_timesteps(self):
        """Test rolling back after multiple timesteps."""
        config = {
            "simulation": {
                "problem": "Test rollback after multiple timesteps",
                "max_rounds": 10,
            },
            "agents": {
                "num_agents": 2,
            },
        }
        
        cosm = await create_consensus_cosm(config=config, socketio_instance=None, stop_flag=None)
        
        # Create snapshot at timestep 2
        for _ in range(2):
            await cosm.execution_engine.process_timestep(
                cosm.environment, cosm.agents, cosm.network
            )
        
        snapshot_id = cosm.create_snapshot()
        snapshot_timestep = cosm.execution_engine.current_timestep
        
        # Continue execution
        for _ in range(5):
            await cosm.execution_engine.process_timestep(
                cosm.environment, cosm.agents, cosm.network
            )
        
        # Rollback
        cosm.restore_snapshot(snapshot_id)
        
        # Verify rollback
        assert cosm.execution_engine.current_timestep == snapshot_timestep
    
    @pytest.mark.asyncio
    async def test_multiple_rollbacks(self):
        """Test multiple rollbacks to different snapshots."""
        config = {
            "simulation": {
                "problem": "Test multiple rollbacks",
                "max_rounds": 10,
            },
            "agents": {
                "num_agents": 2,
            },
        }
        
        cosm = await create_consensus_cosm(config=config, socketio_instance=None, stop_flag=None)
        
        # Create snapshots at different timesteps
        snapshot_ids = []
        for i in range(3):
            await cosm.execution_engine.process_timestep(
                cosm.environment, cosm.agents, cosm.network
            )
            snapshot_id = cosm.create_snapshot(description=f"Snapshot at timestep {cosm.execution_engine.current_timestep}")
            snapshot_ids.append((snapshot_id, cosm.execution_engine.current_timestep))
        
        # Rollback to first snapshot
        cosm.restore_snapshot(snapshot_ids[0][0])
        assert cosm.execution_engine.current_timestep == snapshot_ids[0][1]
        
        # Rollback to second snapshot
        cosm.restore_snapshot(snapshot_ids[1][0])
        assert cosm.execution_engine.current_timestep == snapshot_ids[1][1]
        
        # Rollback to third snapshot
        cosm.restore_snapshot(snapshot_ids[2][0])
        assert cosm.execution_engine.current_timestep == snapshot_ids[2][1]
    
    @pytest.mark.asyncio
    async def test_rollback_preserves_execution_capability(self):
        """Test that COSM can continue execution after rollback."""
        config = {
            "simulation": {
                "problem": "Test execution after rollback",
                "max_rounds": 5,
            },
            "agents": {
                "num_agents": 2,
            },
        }
        
        cosm = await create_consensus_cosm(config=config, socketio_instance=None, stop_flag=None)
        
        # Create snapshot
        for _ in range(2):
            await cosm.execution_engine.process_timestep(
                cosm.environment, cosm.agents, cosm.network
            )
        
        snapshot_id = cosm.create_snapshot()
        snapshot_timestep = cosm.execution_engine.current_timestep
        
        # Continue and rollback
        await cosm.execution_engine.process_timestep(
            cosm.environment, cosm.agents, cosm.network
        )
        cosm.restore_snapshot(snapshot_id)
        
        # Continue execution after rollback
        await cosm.execution_engine.process_timestep(
            cosm.environment, cosm.agents, cosm.network
        )
        
        # Verify execution continued
        assert cosm.execution_engine.current_timestep == snapshot_timestep + 1


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
