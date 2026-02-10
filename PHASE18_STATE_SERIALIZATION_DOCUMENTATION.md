# Phase 18: State Serialization Documentation

## Overview

Phase 18 implements complete state serialization and restoration for the COSM framework, enabling rollback, forking, pause/resume, interventions, and persistence. This document describes the serialization format, usage, and implementation details.

## Table of Contents

1. [Serialization Format](#serialization-format)
2. [Component Serialization](#component-serialization)
3. [Snapshot Management](#snapshot-management)
4. [Usage Examples](#usage-examples)
5. [Version Compatibility](#version-compatibility)
6. [Performance Considerations](#performance-considerations)

## Serialization Format

### Format Version

The current serialization format version is **1.0** (defined as `STATE_FORMAT_VERSION` in `state_serialization.py`).

### SerializedState Structure

The complete serialized state is represented by the `SerializedState` dataclass:

```python
@dataclass
class SerializedState:
    version: str                    # Format version (e.g., "1.0")
    timestamp: str                  # ISO 8601 timestamp with Z suffix
    checksum: str                   # SHA-256 checksum of serialized data
    cosm_config: Dict               # Original COSM configuration
    environment_state: Dict         # Environment state
    agent_states: Dict[str, Dict]   # Agent states (keyed by agent_id)
    network_state: Dict            # Network topology state
    execution_state: Dict           # Execution engine state
    global_monitor_state: Dict      # Global monitor state
    local_monitor_state: Dict       # Local monitor state
    output_spec_state: Dict        # Output specification state
    provenance_tracker_state: Dict  # Provenance tracker state
    metadata: Dict                  # Additional metadata
```

### Serialization Formats

Two formats are supported:

1. **JSON** (default): Human-readable, portable, but slower for large states
2. **Pickle**: Python-specific, faster, but not human-readable

## Component Serialization

### 1. Environment State

Serializes:
- `current_state`: Current environment state dictionary
- `timestep`: Current timestep
- `agent_observation_rules`: Observation rules for agents
- `state_history`: History of state changes (truncated if > max_history_items)
- `interaction_ledger`: Record of all interactions (truncated if > max_history_items)
- `resource_transfer_ledger`: Record of resource transfers (truncated if > max_history_items)

**Key Features:**
- `AgentAction` objects are serialized as dictionaries
- History truncation is configurable (default: 1000 items)
- Full state is preserved for current timestep

### 2. Agent State

Serializes:
- `agent_id`: Unique agent identifier
- `personality`: Agent personality configuration
- `model_of_reality`: Agent's model of reality (with circular reference handling)
- `social_model`: Agent's social model (with circular reference handling)
- `interaction_history`: History of agent interactions (truncated if > max_history_items)
- `message_history`: History of messages (truncated if > max_history_items)
- `conditions`: Agent conditions (using `AgentConditions.to_dict()`)
- `personality_position`: Current personality position
- `current_position`: Current position in state space
- `conviction_spectrums`: Conviction spectrums (serialized as dictionaries)
- `current_stimulus`: Current stimulus (if present)
- `memory_state`: Memory system state (episodic and semantic, truncated if > max_memory_items)
- `reasoning_engine_state`: Reasoning engine state (if available)

**Key Features:**
- **Circular Reference Handling**: Agent objects in `model_of_reality` and `social_model` are replaced with `<agent_ref:agent_id>` during serialization and restored in a two-pass restoration process
- **Memory System**: Recent memories are serialized directly, older memories are summarized
- **History Truncation**: Configurable limits for history and memory (defaults: 1000 history items, 100 memory items)

### 3. Network State

Serializes:
- `topology_type`: Network topology type (e.g., "fully_connected", "small_world")
- `network_params`: Network parameters
- `adjacency_matrix`: Adjacency matrix (keys use `::` delimiter: `agent_0::agent_1`)
- `connection_weights`: Connection weights (keys use `::` delimiter)
- `connection_costs`: Connection costs (keys use `::` delimiter)
- `message_capacity`: Message capacity per connection (keys use `::` delimiter)
- `message_queue`: Current message queue (with `AgentMessage.to_dict()`)
- `trust_evolution_rate`: Trust evolution rate
- `connection_decay`: Connection decay rate
- `initial_trust`: Initial trust value
- `message_history`: Message routing history (truncated if > max_history_items)
- `trust_history`: Trust evolution history (truncated if > max_history_items)

**Key Features:**
- **Key Delimiter**: Uses `::` delimiter for tuple keys to avoid conflicts with agent IDs containing underscores
- **Infinite Values**: `float('inf')` is serialized as `'inf'` and restored correctly
- **Message Serialization**: `AgentMessage` objects are serialized using `to_dict()` method

### 4. Execution Engine State

Serializes:
- `current_timestep`: Current timestep number
- `execution_mode`: Execution mode ("synchronous" or "asynchronous")
- `state_log`: State log entries (truncated if > max_history_items)
- `action_queue`: Action queue (for async mode, drained during serialization)
- `message_queue`: Message queue (for async mode, drained during serialization)

**Key Features:**
- **Queue Handling**: Queues are drained during serialization and re-queued during restoration
- **State Log**: Complete history with configurable truncation

### 5. Global Monitor State

Serializes:
- `metrics_config`: Metrics configuration
- `alert_conditions`: Alert conditions
- `alert_enabled`: Whether alerts are enabled
- `emergence_enabled`: Whether emergence detection is enabled
- `convergence_enabled`: Whether convergence tracking is enabled
- `convergence_analyzer`: Convergence analyzer state (thresholds, history, events)
- `event_log`: Event log entries (truncated if > max_history_items)
- `alert_history`: Alert history (truncated if > max_history_items)
- `emergence_history`: Emergence history (truncated if > max_history_items)

**Key Features:**
- **Convergence Analyzer**: Complete state including thresholds and convergence events
- **Event Log**: Configurable truncation for large event logs

### 6. Local Monitor State

Serializes:
- `interaction_history`: Per-agent interaction history (truncated if > max_history_items)
- `model_snapshots`: Per-agent model snapshots (truncated if > max_history_items)
- `strategy_history`: Per-agent strategy history (truncated if > max_history_items)
- `relationship_history`: Per-agent relationship history (truncated if > max_history_items)

**Key Features:**
- **Per-Agent Tracking**: All histories are keyed by agent_id
- **Configurable Truncation**: Each history type can be truncated independently

### 7. Output Specification State

Serializes:
- `output_type`: Output type (e.g., "discovery", "decision", "consensus")
- `validation_requirements`: Validation requirements dictionary
- `aggregation_rules`: Aggregation rules dictionary
- `completion_history`: History of completion checks

### 8. Provenance Tracker State

Serializes:
- `provenance_records`: Complete provenance records including:
  - Solution ID, type, origin agent, timestep
  - Versions with quality metrics and confidence
  - Contributors with contribution types
  - Evidence chain
  - Reasoning chain
- `agent_solutions`: Mapping of agent_id to solution_ids
- `timestep_solutions`: Mapping of timestep to solution_ids
- `solution_index`: Mapping of solution_type to solution_ids
- `next_solution_id`: Next solution ID counter

**Key Features:**
- **Complete Provenance**: All provenance data including versions, contributors, and evidence
- **Index Preservation**: All indexes are preserved for efficient lookup

## Snapshot Management

### Creating Snapshots

```python
# Create a basic snapshot
snapshot_id = cosm.create_snapshot()

# Create a snapshot with metadata
snapshot_id = cosm.create_snapshot(
    description="Checkpoint before intervention",
    tags=["intervention", "checkpoint"],
    metadata={"intervention_type": "agent_modification"}
)
```

### Restoring Snapshots

```python
# Restore from snapshot (rollback)
cosm.restore_snapshot(snapshot_id, verify_consistency=True)
```

### Snapshot Management

```python
# List all snapshots (sorted by timestamp, newest first)
snapshots = cosm.list_snapshots()

# Get a specific snapshot
snapshot = cosm.get_snapshot(snapshot_id)

# Delete a snapshot
cosm.delete_snapshot(snapshot_id)

# Compare two snapshots
comparison = cosm.compare_snapshots(snapshot_id1, snapshot_id2)
```

### Snapshot Persistence to Disk (Phase 18.8)

Snapshots can be saved to and loaded from disk via methods on `COSM`:

- `COSM.save_snapshot_to_file(snapshot_id, filepath, compress=True)`
- `COSM.load_snapshot_from_file(filepath)`
- `COSM.restore_snapshot_from_file(filepath)`

**File format** (JSON or gzip JSON):

```json
{
  "snapshot_metadata": { "...": "..." },
  "serialized_state": { "...": "..." }
}
```

## Usage Examples

### Basic Serialization

```python
from cosm.core.state_serialization import StateSerializer, StateRestorer

# Serialize COSM state
serializer = StateSerializer(format="json")
serialized_state = serializer.serialize_cosm(cosm)

# Save to file
serializer.save_to_file(serialized_state, "cosm_state.json")

# Restore from file
restorer = StateRestorer()
restored_cosm = restorer.restore_from_file("cosm_state.json", COSM)
```

### Snapshot-Based Rollback

```python
# Create snapshot before risky operation
snapshot_id = cosm.create_snapshot(description="Before intervention")

# Perform risky operation
# ... modify COSM state ...

# Rollback if needed
cosm.restore_snapshot(snapshot_id)
```

### Pause/Resume Workflow

```python
# Create snapshot for pause
snapshot_id = cosm.create_snapshot(description="Pause point")

# Later, restore for resume
cosm.restore_snapshot(snapshot_id)

# Continue execution
await cosm.execution_engine.process_timestep(...)
```

### Forking Workflow

```python
# Create snapshot
snapshot_id = cosm.create_snapshot(description="Fork point")

# Get snapshot
snapshot = cosm.get_snapshot(snapshot_id)

# Create new COSM from snapshot
serializer = StateSerializer()
state_dict = serializer.to_dict(snapshot.serialized_state)
restorer = StateRestorer()
forked_cosm = restorer.restore_from_dict(state_dict, COSM)

# Modify forked COSM
forked_cosm.config['agents']['num_agents'] = 5
```

## Version Compatibility

### Version Checking

The serialization format includes a version field. When restoring:

```python
version = state_dict.get('version', '0.0')
if version != STATE_FORMAT_VERSION:
    logger.warning("State version mismatch: %s (expected %s)", version, STATE_FORMAT_VERSION)
```

### Migration Support

Phase 18.8 adds explicit migration hooks (best-effort normalization + registry).

**Where**: `cosm/core/state_serialization.py`

**API**: `migrate_state_dict(state_dict, target_version=STATE_FORMAT_VERSION)`

Behavior:
- If a direct migration is registered in `STATE_MIGRATIONS`, it is applied
- Otherwise, the loader applies **best-effort normalization** (fills missing fields with defaults) and updates `version` to the current `STATE_FORMAT_VERSION`

Future versions can implement explicit migration functions:

```python
def migrate_state(state_dict: Dict, from_version: str, to_version: str) -> Dict:
    """Migrate state from one version to another."""
    # Implementation for version migration
    pass
```

## Performance Considerations

### Configurable Truncation

History truncation is configurable to balance completeness vs. file size:

```python
config = {
    'serialization': {
        'max_history_items': 1000,  # Default: 1000
        'max_memory_items': 100     # Default: 100
    }
}
```

### Serialization Time

Typical serialization times:
- Small COSM (2 agents, 10 timesteps): ~50-100ms
- Medium COSM (10 agents, 100 timesteps): ~200-500ms
- Large COSM (50 agents, 1000 timesteps): ~1-3s

### File Sizes

Typical file sizes (JSON format):
- Small COSM: ~50-100 KB
- Medium COSM: ~500 KB - 1 MB
- Large COSM: ~5-10 MB

### Memory Usage

Serialization creates a complete copy of the state in memory. For very large states, consider:
- Using configurable truncation
- Serializing to file immediately
- Using compression (gzip) for file storage

## Circular Reference Handling

### Problem

Agents reference other agents in:
- `model_of_reality`: May contain `Agent` objects
- `social_model`: Contains `Agent` objects as keys/values

### Solution

**Serialization:**
1. Replace `Agent` objects with `<agent_ref:agent_id>` strings
2. Serialize all other data normally

**Restoration:**
1. First pass: Create all agents without resolving references
2. Second pass: Replace `<agent_ref:agent_id>` strings with actual `Agent` objects using a lookup table

## Checksum Verification

Each serialized state includes a SHA-256 checksum for integrity verification:

```python
# Checksum is automatically calculated
serialized_state = serializer.serialize_cosm(cosm)
print(f"Checksum: {serialized_state.checksum}")

# Verify checksum during restoration
# (automatic in StateRestorer)
```

## Best Practices

1. **Create Snapshots Before Risky Operations**: Always create snapshots before interventions or major state changes
2. **Use Descriptive Metadata**: Include descriptions and tags to identify snapshots later
3. **Clean Up Old Snapshots**: Delete snapshots that are no longer needed to save memory
4. **Verify After Restore**: Use `verify_consistency=True` when restoring (default)
5. **Configure Truncation**: Adjust truncation limits based on your needs (completeness vs. performance)

## Troubleshooting

### Common Issues

1. **Circular Reference Errors**: Ensure two-pass restoration is used for agents
2. **Key Parsing Errors**: Network keys use `::` delimiter, not `_`
3. **Memory Issues**: Reduce `max_history_items` and `max_memory_items` for large states
4. **Version Mismatch**: Check version compatibility when restoring old states

### Debugging

Enable debug logging:

```python
import logging
logging.getLogger("cosm.core.state_serialization").setLevel(logging.DEBUG)
```

## API Reference

### StateSerializer

- `serialize_cosm(cosm: COSM) -> SerializedState`: Serialize complete COSM state
- `save_to_file(serialized: SerializedState, filepath: str) -> None`: Save to file
- `to_dict(serialized: SerializedState) -> Dict`: Convert to dictionary
- `to_json(serialized: SerializedState, indent: int = 2) -> str`: Convert to JSON string
- `to_pickle(serialized: SerializedState) -> bytes`: Convert to pickle bytes

### StateRestorer

- `restore_from_dict(state_dict: Dict, cosm_class) -> COSM`: Restore from dictionary
- `restore_from_json(json_str: str, cosm_class) -> COSM`: Restore from JSON string
- `restore_from_file(filepath: str, cosm_class) -> COSM`: Restore from file

### COSM Snapshot Methods

- `create_snapshot(description=None, tags=None, metadata=None) -> str`: Create snapshot
- `restore_snapshot(snapshot_id: str, verify_consistency=True) -> None`: Restore snapshot
- `list_snapshots() -> List[SnapshotMetadata]`: List all snapshots
- `get_snapshot(snapshot_id: str) -> Optional[COSMSnapshot]`: Get snapshot
- `delete_snapshot(snapshot_id: str) -> bool`: Delete snapshot
- `compare_snapshots(snapshot_id1: str, snapshot_id2: str) -> Dict`: Compare snapshots

## Conclusion

Phase 18 provides complete state serialization and restoration capabilities for the COSM framework. This enables powerful features like rollback, forking, pause/resume, and persistence. The implementation is robust, handles edge cases like circular references, and provides configurable options for performance tuning.
