"""
ExecutionController: Manages COSM execution flow.

Phase 9: Enhanced with complete state serialization for snapshots and forking.
"""

from typing import Dict, Optional
from dataclasses import dataclass
import gzip
import json

from cosm.core.cosm import COSM
from cosm.core.state_serialization import StateSerializer, StateRestorer, SerializedState
from cosm.utils.logging_utils import get_logger

logger = get_logger("cosm.control.execution_controller")


@dataclass
class COSMSnapshot:
    """Snapshot of COSM state for pause/resume/fork."""
    cosm_id: str
    serialized_state: SerializedState
    timestep: int
    metadata: Dict


class ExecutionController:
    """
    Manages COSM execution flow.
    
    Enables:
    - Pausing and resuming COSM execution
    - Forking COSM to create variants
    - Managing multiple COSM instances
    """
    
    def __init__(self):
        """Initialize execution controller."""
        self.active_cosms: Dict[str, COSM] = {}
        self.paused_cosms: Dict[str, COSMSnapshot] = {}
        self.fork_history: Dict[str, str] = {}  # fork_id -> parent_id
        self.serializer = StateSerializer(format="json")
        self.restorer = StateRestorer()
    
    async def pause_cosm(self, cosm_id: str) -> None:
        """
        Suspend COSM execution while maintaining state.
        
        Args:
            cosm_id: ID of COSM to pause
        """
        if cosm_id not in self.active_cosms:
            raise ValueError(f"COSM {cosm_id} not found")
        
        cosm = self.active_cosms.pop(cosm_id)
        snapshot = await self._create_snapshot(cosm_id, cosm)
        self.paused_cosms[cosm_id] = snapshot
    
    async def resume_cosm(self, cosm_id: str) -> COSM:
        """
        Restore COSM execution from suspended state.
        
        Args:
            cosm_id: ID of COSM to resume
            
        Returns:
            Restored COSM instance
        """
        if cosm_id not in self.paused_cosms:
            raise ValueError(f"COSM {cosm_id} not paused")
        
        snapshot = self.paused_cosms.pop(cosm_id)
        restored_cosm = await self._restore_from_snapshot(snapshot)
        self.active_cosms[cosm_id] = restored_cosm
        return restored_cosm
    
    async def fork_cosm(
        self,
        cosm_id: str,
        parameter_modifications: Dict
    ) -> str:
        """
        Create new COSM variant from existing state.
        
        Args:
            cosm_id: ID of source COSM
            parameter_modifications: Parameters to modify in fork
            
        Returns:
            ID of new forked COSM
        """
        if cosm_id not in self.active_cosms:
            raise ValueError(f"COSM {cosm_id} not found")
        
        source_cosm = self.active_cosms[cosm_id]
        
        # Create snapshot of source
        snapshot = await self._create_snapshot(cosm_id, source_cosm)
        
        # Create new config with modifications
        new_config = snapshot.serialized_state.cosm_config.copy()
        
        # Deep merge modifications
        def deep_update(base: Dict, updates: Dict) -> Dict:
            """Deep update dictionary."""
            result = base.copy()
            for key, value in updates.items():
                if isinstance(value, dict) and key in result and isinstance(result[key], dict):
                    result[key] = deep_update(result[key], value)
                else:
                    result[key] = value
            return result
        
        new_config = deep_update(new_config, parameter_modifications)
        
        # Restore COSM from snapshot with new config
        restored_cosm = await self._restore_from_snapshot(snapshot)
        
        # Apply config modifications
        restored_cosm.config = new_config
        
        # Update config-dependent components if needed
        if 'network_topology' in parameter_modifications:
            restored_cosm.network.topology_type = new_config.get('network_topology', 'fully_connected')
            agent_ids = [a.agent_id for a in restored_cosm.agents]
            restored_cosm.network.initialize_topology(agent_ids)
        
        new_cosm_id = f"{cosm_id}_fork_{len(self.fork_history)}"
        
        self.active_cosms[new_cosm_id] = restored_cosm
        self.fork_history[new_cosm_id] = cosm_id
        
        logger.info("Forked COSM %s -> %s", cosm_id, new_cosm_id)
        return new_cosm_id
    
    async def _create_snapshot(self, cosm_id: str, cosm: COSM) -> COSMSnapshot:
        """
        Create complete snapshot of COSM state.
        
        Phase 9: Uses StateSerializer for complete state capture.
        """
        logger.info("Creating snapshot for COSM %s (timestep: %d)", cosm_id, cosm.execution_engine.current_timestep)
        
        # Serialize complete state
        serialized_state = self.serializer.serialize_cosm(cosm)
        
        # Create snapshot
        snapshot = COSMSnapshot(
            cosm_id=cosm_id,
            serialized_state=serialized_state,
            timestep=cosm.execution_engine.current_timestep,
            metadata={
                'num_agents': len(cosm.agents),
                'topology_type': cosm.network.topology_type,
                'execution_mode': cosm.execution_engine.execution_mode
            }
        )
        
        logger.info("Snapshot created (checksum: %s)", serialized_state.checksum[:8])
        return snapshot
    
    async def _restore_from_snapshot(self, snapshot: COSMSnapshot) -> COSM:
        """
        Restore COSM from snapshot.
        
        Phase 9: Uses StateRestorer for complete state restoration.
        """
        logger.info("Restoring COSM %s from snapshot (timestep: %d)", snapshot.cosm_id, snapshot.timestep)
        
        # Restore from serialized state
        restored_cosm = self.restorer.restore_from_dict(
            self.serializer.to_dict(snapshot.serialized_state),
            COSM
        )
        
        logger.info("COSM restored successfully")
        return restored_cosm
    
    def save_snapshot_to_file(self, snapshot: COSMSnapshot, filepath: str, compress: bool = True) -> None:
        """
        Save snapshot to file.
        
        Args:
            snapshot: COSM snapshot
            filepath: Path to save file
            compress: Whether to compress with gzip
        """
        if compress:
            filepath = filepath + '.gz'
            with gzip.open(filepath, 'wt', encoding='utf-8') as f:
                f.write(self.serializer.to_json(snapshot.serialized_state))
        else:
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write(self.serializer.to_json(snapshot.serialized_state))
        
        logger.info("Snapshot saved to %s", filepath)
    
    def load_snapshot_from_file(self, filepath: str, cosm_id: str) -> COSMSnapshot:
        """
        Load snapshot from file.
        
        Args:
            filepath: Path to snapshot file
            cosm_id: ID for the COSM
            
        Returns:
            COSMSnapshot object
        """
        # Try compressed first
        try:
            with gzip.open(filepath, 'rt', encoding='utf-8') as f:
                json_str = f.read()
        except (gzip.BadGzipFile, FileNotFoundError):
            # Try uncompressed
            with open(filepath, 'r', encoding='utf-8') as f:
                json_str = f.read()
        
        serialized_state = self.restorer.restore_from_json(json_str, SerializedState)
        
        snapshot = COSMSnapshot(
            cosm_id=cosm_id,
            serialized_state=serialized_state,
            timestep=serialized_state.metadata.get('timestep', 0),
            metadata=serialized_state.metadata
        )
        
        logger.info("Snapshot loaded from %s", filepath)
        return snapshot

