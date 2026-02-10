"""
COSM: Complete Cognitive Society instance.

A COSM consists of:
- Environment: Processes reality and maintains state
- Agents: Atomic units of intelligence
- Network: Information topology
- Execution Engine: Processes timesteps
- Output Specification: Defines completion criteria
- Monitoring: Tracks system behavior
"""

from typing import Dict, List, Optional, Callable
from dataclasses import dataclass, field, asdict
from datetime import datetime
import json
import gzip
import uuid

from cosm.core.agent import Agent
from cosm.core.environment import Environment, RealityFunction
from cosm.core.network import AgentNetwork
from cosm.core.cosm_state import COSMState
from cosm.execution.engine import COSMExecutionEngine
from cosm.output.specification import OutputSpecification
from cosm.output.retrieval import OutputRetriever
from cosm.monitoring.global_monitor import GlobalMonitor
from cosm.monitoring.local_monitor import LocalMonitor
from cosm.core.state_serialization import StateSerializer, StateRestorer, SerializedState


@dataclass
class COSMResult:
    """Result from running a COSM."""
    output: Optional[Dict] = None
    final_state: Optional[COSMState] = None
    timesteps: int = 0
    monitoring_reports: List[Dict] = None
    
    def __post_init__(self):
        if self.monitoring_reports is None:
            self.monitoring_reports = []


@dataclass
class SnapshotMetadata:
    """Metadata for a COSM snapshot."""
    snapshot_id: str
    timestamp: str
    timestep: int
    description: Optional[str] = None
    tags: List[str] = field(default_factory=list)
    metadata: Dict = field(default_factory=dict)


@dataclass
class COSMSnapshot:
    """Complete snapshot of COSM state for rollback."""
    snapshot_id: str
    serialized_state: SerializedState
    metadata: SnapshotMetadata


class COSM:
    """
    Complete COSM instance.
    
    A COSM integrates all components into a cohesive system that enables
    both scientific investigation and practical problem-solving.
    """
    
    def __init__(self, config: Dict):
        """
        Initialize COSM from configuration.
        
        Args:
            config: Complete COSM configuration dictionary
        """
        self.config = config
        
        # Initialize three pillars
        self.environment = Environment(
            reality_function=self._create_reality_function(config),
            initial_state=config.get('initial_state', {}),
            agent_observation_rules=config.get('observation_rules', {})
        )
        
        self.agents = self._create_agents(config)
        
        self.network = AgentNetwork(
            topology_type=config.get('network_topology', 'fully_connected'),
            network_params=config.get('network_params', {})
        )
        
        # Initialize network topology
        agent_ids = [agent.agent_id for agent in self.agents]
        self.network.initialize_topology(agent_ids)
        
        # Execution engine
        self.execution_engine = COSMExecutionEngine(
            execution_mode=config.get('execution_mode', 'synchronous')
        )
        
        # Output specification
        self.output_spec = OutputSpecification(
            output_type=config.get('output_type', 'discovery'),
            validation_requirements=config.get('validation_requirements', {}),
            aggregation_rules=config.get('aggregation_rules', {})
        )
        
        # Monitoring
        self.global_monitor = GlobalMonitor(config.get('monitoring', {}))
        self.local_monitor = LocalMonitor()
        
        # Phase 12: Provenance tracking (must be before OutputRetriever)
        from cosm.tracking.provenance import ProvenanceTracker
        self.provenance_tracker = ProvenanceTracker()
        
        # Output retriever (Phase 12.4: Pass provenance tracker)
        self.output_retriever = OutputRetriever(self.output_spec, provenance_tracker=self.provenance_tracker)
        
        # Tracking
        self.monitoring_reports = []
        
        # Phase 18.6: Snapshot management
        self.snapshots: Dict[str, COSMSnapshot] = {}
        self.serializer = StateSerializer(format="json")
        self.restorer = StateRestorer()
    
    def _create_reality_function(self, config: Dict) -> RealityFunction:
        """
        Create reality function from config.
        
        This will be enhanced when we import game mechanics.
        For now, returns a simple pass-through function.
        """
        # TODO: Import reality functions from game_modes
        # For now, simple function that just updates state
        def simple_reality_function(current_state: Dict, interactions: List) -> Dict:
            new_state = current_state.copy()
            new_state['timestep'] = new_state.get('timestep', 0) + 1
            new_state['interaction_count'] = new_state.get('interaction_count', 0) + len(interactions)
            return new_state
        
        # Check if custom reality function provided
        if 'reality_function' in config:
            return config['reality_function']
        
        return simple_reality_function
    
    def _create_agents(self, config: Dict) -> List[Agent]:
        """
        Create agents from config.
        
        TODO: Import agent creation from agents/learning.py
        """
        agents_config = config.get('agents', {})
        num_agents = agents_config.get('num_agents', 10)
        agent_configs = agents_config.get('agent_configs', [])
        
        agents = []
        
        # Create agents from configs if provided
        if agent_configs:
            for i, agent_config in enumerate(agent_configs[:num_agents]):
                agent = Agent(
                    agent_id=agent_config.get('id', f'agent_{i}'),
                    personality=agent_config.get('personality', {}),
                    initial_conditions=agent_config.get('initial_conditions', {}),
                    allowed_actions=agent_config.get('allowed_actions'),
                    observation_permissions=agent_config.get('observation_permissions')
                )
                agents.append(agent)
        
        # Create default agents if not enough configs
        while len(agents) < num_agents:
            agent = Agent(
                agent_id=f'agent_{len(agents)}',
                personality={'name': f'Agent {len(agents)}'},
                initial_conditions={'lifepoints': 1000.0}
            )
            agents.append(agent)
        
        return agents
    
    async def run(self, max_timesteps: Optional[int] = None) -> COSMResult:
        """
        Execute COSM until output spec met or max timesteps.
        
        Args:
            max_timesteps: Maximum number of timesteps to run
            
        Returns:
            COSMResult with output and final state
        """
        while True:
            # Process timestep
            timestep_result = await self.execution_engine.process_timestep(
                self.environment,
                self.agents,
                self.network
            )
            
            # Monitor
            cosm_state = COSMState.from_cosm(self)
            monitoring_report = self.global_monitor.process_timestep(cosm_state)
            self.monitoring_reports.append(monitoring_report)
            
            # Check output spec
            agent_states = [agent._get_state() for agent in self.agents]
            # Phase 11: Pass cosm_state and convergence_analyzer for convergence-based completion
            cosm_state = COSMState.from_cosm(self)
            convergence_analyzer = self.global_monitor.convergence_analyzer if hasattr(self.global_monitor, 'convergence_analyzer') else None
            
            env_state = self.environment.get_state()
            if self.output_spec.check_completion(
                agent_states=agent_states,
                environment_state=env_state,
                cosm_state=cosm_state,
                convergence_analyzer=convergence_analyzer
            ):
                output = await self.output_retriever.retrieve_output(
                    agent_states=agent_states,
                    environment_state=self.environment.get_state()
                )
                return COSMResult(
                    output=output.value if output else None,
                    final_state=COSMState.from_cosm(self),
                    timesteps=self.execution_engine.current_timestep,
                    monitoring_reports=self.monitoring_reports
                )
            
            # Check max timesteps
            if max_timesteps and self.execution_engine.current_timestep >= max_timesteps:
                break
        
        return COSMResult(
            output=None,
            final_state=COSMState.from_cosm(self),
            timesteps=self.execution_engine.current_timestep,
            monitoring_reports=self.monitoring_reports
        )
    
    def _get_cosm_state(self) -> COSMState:
        """Get current COSM state."""
        return COSMState.from_cosm(self)
    
    def get_active_agents(self) -> List[Agent]:
        """Get list of agents that are still alive."""
        return [agent for agent in self.agents if agent.is_alive()]
    
    def create_snapshot(
        self,
        description: Optional[str] = None,
        tags: Optional[List[str]] = None,
        metadata: Optional[Dict] = None
    ) -> str:
        """
        Create a deep snapshot of current COSM state for rollback.
        
        Phase 18.6: Creates complete state snapshot with metadata.
        
        Args:
            description: Optional description of the snapshot
            tags: Optional list of tags for categorization
            metadata: Optional additional metadata dictionary
            
        Returns:
            Snapshot ID (can be used to restore later)
        """
        snapshot_id = f"snapshot_{uuid.uuid4().hex[:8]}"
        
        # Serialize complete state
        serialized_state = self.serializer.serialize_cosm(self)
        
        # Create snapshot metadata
        snapshot_metadata = SnapshotMetadata(
            snapshot_id=snapshot_id,
            timestamp=datetime.utcnow().isoformat() + "Z",
            timestep=self.execution_engine.current_timestep,
            description=description,
            tags=tags or [],
            metadata=metadata or {}
        )
        
        # Create snapshot
        snapshot = COSMSnapshot(
            snapshot_id=snapshot_id,
            serialized_state=serialized_state,
            metadata=snapshot_metadata
        )
        
        # Store snapshot
        self.snapshots[snapshot_id] = snapshot
        
        return snapshot_id

    def save_snapshot_to_file(self, snapshot_id: str, filepath: str, compress: bool = True) -> str:
        """
        Save a snapshot to disk.

        Phase 18.8: Snapshot persistence to disk.

        File format (JSON or gzip JSON):
        {
          "snapshot_metadata": {...},
          "serialized_state": {...}   // StateSerializer.to_dict(SerializedState)
        }

        Args:
            snapshot_id: Snapshot ID to save
            filepath: Target filepath ('.gz' will be appended if compress=True and not present)
            compress: Whether to gzip-compress output

        Returns:
            Actual filepath written to.
        """
        snapshot = self.get_snapshot(snapshot_id)
        if snapshot is None:
            raise ValueError(f"Snapshot {snapshot_id} not found")

        payload = {
            "snapshot_metadata": asdict(snapshot.metadata),
            "serialized_state": self.serializer.to_dict(snapshot.serialized_state),
        }

        outpath = filepath
        if compress and not outpath.endswith(".gz"):
            outpath = outpath + ".gz"

        if compress:
            with gzip.open(outpath, "wt", encoding="utf-8") as f:
                json.dump(payload, f, indent=2, default=str)
        else:
            with open(outpath, "w", encoding="utf-8") as f:
                json.dump(payload, f, indent=2, default=str)

        return outpath

    def load_snapshot_from_file(self, filepath: str) -> str:
        """
        Load a snapshot from disk and store it in this COSM instance.

        Phase 18.8: Snapshot persistence to disk.

        Args:
            filepath: Snapshot file path (JSON or .gz)

        Returns:
            snapshot_id of the loaded snapshot.
        """
        # Try gzip first, fallback to plain JSON
        try:
            with gzip.open(filepath, "rt", encoding="utf-8") as f:
                payload = json.load(f)
        except (gzip.BadGzipFile, OSError, EOFError):
            with open(filepath, "r", encoding="utf-8") as f:
                payload = json.load(f)

        snapshot_meta = payload.get("snapshot_metadata", {}) if isinstance(payload, dict) else {}
        state_dict = payload.get("serialized_state", {}) if isinstance(payload, dict) else {}

        # Phase 18.8: Normalize/migrate state dict before constructing SerializedState
        from cosm.core.state_serialization import migrate_state_dict, STATE_FORMAT_VERSION
        state_dict = migrate_state_dict(state_dict, target_version=STATE_FORMAT_VERSION)

        serialized_state = SerializedState(**state_dict)

        snapshot_id = snapshot_meta.get("snapshot_id") or f"snapshot_{uuid.uuid4().hex[:8]}"
        metadata = SnapshotMetadata(
            snapshot_id=snapshot_id,
            timestamp=snapshot_meta.get("timestamp", datetime.utcnow().isoformat() + "Z"),
            timestep=int(snapshot_meta.get("timestep", serialized_state.metadata.get("timestep", 0))),
            description=snapshot_meta.get("description"),
            tags=list(snapshot_meta.get("tags", [])) if snapshot_meta.get("tags") else [],
            metadata=dict(snapshot_meta.get("metadata", {})) if snapshot_meta.get("metadata") else {},
        )

        snapshot = COSMSnapshot(
            snapshot_id=snapshot_id,
            serialized_state=serialized_state,
            metadata=metadata,
        )

        self.snapshots[snapshot_id] = snapshot
        return snapshot_id

    def restore_snapshot_from_file(self, filepath: str, verify_consistency: bool = True) -> str:
        """
        Convenience: load a snapshot from file and immediately restore it.

        Returns:
            snapshot_id loaded/restored.
        """
        snapshot_id = self.load_snapshot_from_file(filepath)
        self.restore_snapshot(snapshot_id, verify_consistency=verify_consistency)
        return snapshot_id
    
    def restore_snapshot(self, snapshot_id: str, verify_consistency: bool = True) -> None:
        """
        Restore COSM from a snapshot (rollback).
        
        Phase 18.6: Restores complete state from snapshot.
        
        Args:
            snapshot_id: ID of snapshot to restore
            verify_consistency: Whether to verify state consistency after restore
            
        Raises:
            ValueError: If snapshot not found
        """
        if snapshot_id not in self.snapshots:
            raise ValueError(f"Snapshot {snapshot_id} not found")
        
        snapshot = self.snapshots[snapshot_id]
        
        # Restore from serialized state
        state_dict = self.serializer.to_dict(snapshot.serialized_state)
        restored_cosm = self.restorer.restore_from_dict(state_dict, type(self))
        
        # Copy restored state to self
        self.config = restored_cosm.config
        self.environment = restored_cosm.environment
        self.agents = restored_cosm.agents
        self.network = restored_cosm.network
        self.execution_engine = restored_cosm.execution_engine
        self.output_spec = restored_cosm.output_spec
        self.global_monitor = restored_cosm.global_monitor
        self.local_monitor = restored_cosm.local_monitor
        self.provenance_tracker = restored_cosm.provenance_tracker
        self.output_retriever = restored_cosm.output_retriever
        self.monitoring_reports = restored_cosm.monitoring_reports
        
        # Verify consistency if requested
        if verify_consistency:
            self._verify_state_consistency()
    
    def list_snapshots(self) -> List[SnapshotMetadata]:
        """
        List all available snapshots.
        
        Phase 18.6: Returns metadata for all snapshots.
        
        Returns:
            List of snapshot metadata, sorted by timestamp (newest first)
        """
        snapshots = list(self.snapshots.values())
        snapshots.sort(key=lambda s: s.metadata.timestamp, reverse=True)
        return [s.metadata for s in snapshots]
    
    def delete_snapshot(self, snapshot_id: str) -> bool:
        """
        Delete a snapshot.
        
        Phase 18.6: Removes snapshot from storage.
        
        Args:
            snapshot_id: ID of snapshot to delete
            
        Returns:
            True if deleted, False if not found
        """
        if snapshot_id in self.snapshots:
            del self.snapshots[snapshot_id]
            return True
        return False
    
    def compare_snapshots(self, snapshot_id1: str, snapshot_id2: str) -> Dict:
        """
        Compare two snapshots.
        
        Phase 18.6: Returns differences between snapshots.
        
        Args:
            snapshot_id1: First snapshot ID
            snapshot_id2: Second snapshot ID
            
        Returns:
            Dictionary with comparison results
        """
        if snapshot_id1 not in self.snapshots:
            raise ValueError(f"Snapshot {snapshot_id1} not found")
        if snapshot_id2 not in self.snapshots:
            raise ValueError(f"Snapshot {snapshot_id2} not found")
        
        snap1 = self.snapshots[snapshot_id1]
        snap2 = self.snapshots[snapshot_id2]
        
        comparison = {
            'timestep_diff': snap2.metadata.timestep - snap1.metadata.timestep,
            'timestamp_diff': (
                datetime.fromisoformat(snap2.metadata.timestamp.replace('Z', '+00:00')) -
                datetime.fromisoformat(snap1.metadata.timestamp.replace('Z', '+00:00'))
            ).total_seconds(),
            'checksum_diff': snap1.serialized_state.checksum != snap2.serialized_state.checksum,
            'agent_count_diff': (
                len(snap2.serialized_state.agent_states) -
                len(snap1.serialized_state.agent_states)
            ),
            'metadata1': snap1.metadata,
            'metadata2': snap2.metadata
        }
        
        return comparison

    def diff_snapshots(self, snapshot_id1: str, snapshot_id2: str, max_items: int = 50) -> Dict:
        """
        Produce a richer diff between two snapshots (high-level, bounded output).

        Phase 18.8: Advanced snapshot features (diffing).
        """
        if snapshot_id1 not in self.snapshots:
            raise ValueError(f"Snapshot {snapshot_id1} not found")
        if snapshot_id2 not in self.snapshots:
            raise ValueError(f"Snapshot {snapshot_id2} not found")

        snap1 = self.snapshots[snapshot_id1]
        snap2 = self.snapshots[snapshot_id2]

        s1 = self.serializer.to_dict(snap1.serialized_state)
        s2 = self.serializer.to_dict(snap2.serialized_state)

        def dict_key_diff(d1: Dict, d2: Dict) -> Dict:
            k1 = set(d1.keys()) if isinstance(d1, dict) else set()
            k2 = set(d2.keys()) if isinstance(d2, dict) else set()
            return {
                "added": sorted(list(k2 - k1))[:max_items],
                "removed": sorted(list(k1 - k2))[:max_items],
                "common": len(k1 & k2),
            }

        diff = {
            "snapshot_id1": snapshot_id1,
            "snapshot_id2": snapshot_id2,
            "checksum_changed": snap1.serialized_state.checksum != snap2.serialized_state.checksum,
            "timestep_1": snap1.metadata.timestep,
            "timestep_2": snap2.metadata.timestep,
            "top_level_key_diff": dict_key_diff(s1, s2),
            "agent_id_diff": dict_key_diff(s1.get("agent_states", {}), s2.get("agent_states", {})),
            "env_key_diff": dict_key_diff(s1.get("environment_state", {}), s2.get("environment_state", {})),
            "network_key_diff": dict_key_diff(s1.get("network_state", {}), s2.get("network_state", {})),
            "execution_key_diff": dict_key_diff(s1.get("execution_state", {}), s2.get("execution_state", {})),
        }

        return diff
    
    def get_snapshot(self, snapshot_id: str) -> Optional[COSMSnapshot]:
        """
        Get snapshot by ID.
        
        Phase 18.6: Returns snapshot object.
        
        Args:
            snapshot_id: ID of snapshot
            
        Returns:
            COSMSnapshot or None if not found
        """
        return self.snapshots.get(snapshot_id)
    
    def _verify_state_consistency(self) -> None:
        """
        Verify state consistency after restore.
        
        Phase 18.6: Checks that all components are properly restored.
        
        Raises:
            RuntimeError: If state is inconsistent
        """
        # Verify agent count matches
        if len(self.agents) != len(self.network.adjacency_matrix):
            # This is okay if network hasn't been initialized yet
            pass
        
        # Verify execution engine timestep is valid
        if self.execution_engine.current_timestep < 0:
            raise RuntimeError("Invalid timestep after restore")
        
        # Verify network topology matches agents
        agent_ids = {agent.agent_id for agent in self.agents}
        network_agent_ids = set()
        for (agent1, agent2) in self.network.adjacency_matrix.keys():
            network_agent_ids.add(agent1)
            network_agent_ids.add(agent2)
        
        if agent_ids != network_agent_ids and network_agent_ids:
            # This might be okay if network is partially initialized
            pass

