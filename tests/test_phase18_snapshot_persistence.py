"""
Phase 18.8: Snapshot Persistence Tests

Tests saving/loading snapshots to/from disk (JSON and gzip JSON).
"""

import pytest

from cosm.applications.debate_consensus import create_consensus_cosm


class TestSnapshotPersistence:
    @pytest.mark.asyncio
    async def test_save_and_load_snapshot_uncompressed(self, tmp_path):
        config = {
            "simulation": {"problem": "Snapshot persistence", "max_rounds": 5},
            "agents": {"num_agents": 2},
        }
        cosm = await create_consensus_cosm(config=config, socketio_instance=None, stop_flag=None)

        # Build some state
        for _ in range(2):
            await cosm.execution_engine.process_timestep(cosm.environment, cosm.agents, cosm.network)

        snapshot_id = cosm.create_snapshot(description="disk-save", tags=["disk"])
        p = tmp_path / "snapshot.json"

        outpath = cosm.save_snapshot_to_file(snapshot_id, str(p), compress=False)
        assert outpath.endswith(".json")

        # Clear in-memory snapshots, then reload
        cosm.snapshots = {}
        loaded_id = cosm.load_snapshot_from_file(outpath)
        assert loaded_id in cosm.snapshots
        assert cosm.snapshots[loaded_id].metadata.description == "disk-save"

        # Restore should work
        cosm.restore_snapshot(loaded_id)
        assert cosm.execution_engine.current_timestep == cosm.snapshots[loaded_id].metadata.timestep

    @pytest.mark.asyncio
    async def test_save_and_load_snapshot_compressed(self, tmp_path):
        config = {
            "simulation": {"problem": "Snapshot persistence gz", "max_rounds": 5},
            "agents": {"num_agents": 2},
        }
        cosm = await create_consensus_cosm(config=config, socketio_instance=None, stop_flag=None)

        # Build some state
        for _ in range(2):
            await cosm.execution_engine.process_timestep(cosm.environment, cosm.agents, cosm.network)

        snapshot_id = cosm.create_snapshot(description="disk-save-gz", tags=["disk", "gz"])
        p = tmp_path / "snapshot"

        outpath = cosm.save_snapshot_to_file(snapshot_id, str(p), compress=True)
        assert outpath.endswith(".gz")

        cosm.snapshots = {}
        loaded_id = cosm.load_snapshot_from_file(outpath)
        assert loaded_id in cosm.snapshots
        assert cosm.snapshots[loaded_id].metadata.description == "disk-save-gz"

        # Restore should work
        cosm.restore_snapshot(loaded_id)
        assert cosm.execution_engine.current_timestep == cosm.snapshots[loaded_id].metadata.timestep

    @pytest.mark.asyncio
    async def test_diff_snapshots(self):
        config = {
            "simulation": {"problem": "Snapshot diff", "max_rounds": 10},
            "agents": {"num_agents": 2},
        }
        cosm = await create_consensus_cosm(config=config, socketio_instance=None, stop_flag=None)

        for _ in range(2):
            await cosm.execution_engine.process_timestep(cosm.environment, cosm.agents, cosm.network)
        snap1 = cosm.create_snapshot(description="snap1")

        for _ in range(2):
            await cosm.execution_engine.process_timestep(cosm.environment, cosm.agents, cosm.network)
        snap2 = cosm.create_snapshot(description="snap2")

        diff = cosm.diff_snapshots(snap1, snap2)
        assert diff["timestep_2"] > diff["timestep_1"]
        assert "agent_id_diff" in diff
        assert "top_level_key_diff" in diff

