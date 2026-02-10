"""
Smoke test for state serialization and restoration.

Phase 9: Verifies that state serialization and restoration work correctly.
"""

import asyncio
import sys
import os
from pathlib import Path

# Add COSM_RPG to path
cosm_rpg_path = Path(__file__).parent.parent
sys.path.insert(0, str(cosm_rpg_path))
sys.path.insert(0, str(cosm_rpg_path.parent))

from cosm.core.state_serialization import StateSerializer, StateRestorer
from cosm.applications.debate_consensus import create_consensus_cosm
from cosm.utils.logging_utils import get_logger

logger = get_logger("test_state_serialization")


async def test_state_serialization_restoration():
    """Test that COSM state can be serialized and restored."""
    print("\n[TEST] Testing state serialization and restoration...")
    
    # Create a COSM instance
    config = {
        "simulation": {
            "problem": "Test problem for serialization",
            "max_rounds": 2,
        },
        "agents": {
            "num_agents": 3,
            "agent_configs": [
                {"name": "TestAgent1", "personality": "The Pragmatist"},
                {"name": "TestAgent2", "personality": "The Visionary"},
                {"name": "TestAgent3", "personality": "The Analyst"},
            ],
        },
    }
    
    cosm = await create_consensus_cosm(config=config, socketio_instance=None, stop_flag=None)
    
    # Run one timestep to create some state
    await cosm.execution_engine.process_timestep(
        cosm.environment, cosm.agents, cosm.network
    )
    
    original_timestep = cosm.execution_engine.current_timestep
    original_agent_count = len(cosm.agents)
    original_state = cosm.environment.get_state()
    
    print(f"  Original timestep: {original_timestep}")
    print(f"  Original agents: {original_agent_count}")
    
    # Serialize state
    serializer = StateSerializer(format="json")
    serialized_state = serializer.serialize_cosm(cosm)
    
    print(f"  Serialized state version: {serialized_state.version}")
    print(f"  Serialized state checksum: {serialized_state.checksum[:16]}...")
    print(f"  Serialized agents: {len(serialized_state.agent_states)}")
    
    # Convert to dict and back
    state_dict = serializer.to_dict(serialized_state)
    
    # Restore COSM
    restorer = StateRestorer()
    restored_cosm = restorer.restore_from_dict(state_dict, type(cosm))
    
    # Verify restoration
    assert restored_cosm.execution_engine.current_timestep == original_timestep, \
        f"Timestep mismatch: {restored_cosm.execution_engine.current_timestep} != {original_timestep}"
    
    assert len(restored_cosm.agents) == original_agent_count, \
        f"Agent count mismatch: {len(restored_cosm.agents)} != {original_agent_count}"
    
    # Verify agent states
    for original_agent, restored_agent in zip(cosm.agents, restored_cosm.agents):
        assert original_agent.agent_id == restored_agent.agent_id, \
            f"Agent ID mismatch: {original_agent.agent_id} != {restored_agent.agent_id}"
        assert abs(original_agent.conditions.lifepoints - restored_agent.conditions.lifepoints) < 0.01, \
            f"Lifepoints mismatch for {original_agent.agent_id}"
    
    print("  PASS: State serialization and restoration successful")
    print("PASS: test_state_serialization_restoration")
    return True


async def test_snapshot_file_io():
    """Test that snapshots can be saved to and loaded from files."""
    print("\n[TEST] Testing snapshot file I/O...")
    
    import tempfile
    
    # Create a COSM instance
    config = {
        "simulation": {
            "problem": "Test problem for file I/O",
            "max_rounds": 1,
        },
        "agents": {
            "num_agents": 2,
        },
    }
    
    cosm = await create_consensus_cosm(config=config, socketio_instance=None, stop_flag=None)
    
    # Serialize and save
    serializer = StateSerializer(format="json")
    serialized_state = serializer.serialize_cosm(cosm)
    
    with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
        temp_file = f.name
    
    try:
        serializer.save_to_file(serialized_state, temp_file)
        print(f"  Saved to: {temp_file}")
        
        # Load and restore
        restorer = StateRestorer()
        restored_cosm = restorer.restore_from_file(temp_file, type(cosm), format="json")
        
        assert len(restored_cosm.agents) == len(cosm.agents), \
            f"Agent count mismatch after file I/O"
        
        print("  PASS: File I/O successful")
        print("PASS: test_snapshot_file_io")
        return True
    finally:
        # Cleanup
        try:
            os.unlink(temp_file)
        except:
            pass


def run_all_tests():
    """Run all state serialization tests."""
    print("=" * 60)
    print("State Serialization Tests")
    print("=" * 60)
    
    tests = [
        test_state_serialization_restoration,
        test_snapshot_file_io
    ]
    
    results = []
    for test in tests:
        try:
            result = asyncio.run(test())
            results.append(result)
        except Exception as e:
            print(f"  ERROR in {test.__name__}: {e}")
            import traceback
            traceback.print_exc()
            results.append(False)
    
    passed = sum(results)
    total = len(results)
    
    print("\n" + "=" * 60)
    print(f"Results: {passed}/{total} tests passed")
    print("=" * 60)
    
    if passed == total:
        print("SUCCESS: All tests passed!")
        return True
    else:
        print(f"FAILURE: {total - passed} test(s) failed")
        return False


if __name__ == "__main__":
    success = run_all_tests()
    sys.exit(0 if success else 1)

