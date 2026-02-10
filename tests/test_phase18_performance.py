"""
Phase 18.7: Performance Tests for State Serialization

Tests for serialization/deserialization performance.
"""

import pytest
import asyncio
import time
from typing import Dict

from cosm.core.state_serialization import StateSerializer, StateRestorer
from cosm.applications.debate_consensus import create_consensus_cosm


class TestSerializationPerformance:
    """Test serialization performance."""
    
    @pytest.mark.asyncio
    async def test_small_state_serialization_time(self):
        """Test serialization time for small state."""
        config = {
            "simulation": {
                "problem": "Performance test small",
                "max_rounds": 5,
            },
            "agents": {
                "num_agents": 2,
            },
        }
        
        cosm = await create_consensus_cosm(config=config, socketio_instance=None, stop_flag=None)
        
        # Run a few timesteps
        for _ in range(3):
            await cosm.execution_engine.process_timestep(
                cosm.environment, cosm.agents, cosm.network
            )
        
        # Measure serialization time
        serializer = StateSerializer()
        start_time = time.time()
        serialized_state = serializer.serialize_cosm(cosm)
        serialization_time = time.time() - start_time
        
        # Should be fast for small state (< 1 second)
        assert serialization_time < 1.0, f"Serialization took {serialization_time:.3f}s, expected < 1.0s"
        assert serialized_state is not None
    
    @pytest.mark.asyncio
    async def test_medium_state_serialization_time(self):
        """Test serialization time for medium state."""
        config = {
            "simulation": {
                "problem": "Performance test medium",
                "max_rounds": 20,
            },
            "agents": {
                "num_agents": 5,
            },
        }
        
        cosm = await create_consensus_cosm(config=config, socketio_instance=None, stop_flag=None)
        
        # Run more timesteps
        for _ in range(10):
            await cosm.execution_engine.process_timestep(
                cosm.environment, cosm.agents, cosm.network
            )
        
        # Measure serialization time
        serializer = StateSerializer()
        start_time = time.time()
        serialized_state = serializer.serialize_cosm(cosm)
        serialization_time = time.time() - start_time
        
        # Should still be reasonable (< 2 seconds)
        assert serialization_time < 2.0, f"Serialization took {serialization_time:.3f}s, expected < 2.0s"
        assert serialized_state is not None
    
    @pytest.mark.asyncio
    async def test_large_state_serialization_time(self):
        """Test serialization time for large state."""
        config = {
            "simulation": {
                "problem": "Performance test large",
                "max_rounds": 50,
            },
            "agents": {
                "num_agents": 10,
            },
            "serialization": {
                "max_history_items": 1000,
                "max_memory_items": 100
            }
        }
        
        cosm = await create_consensus_cosm(config=config, socketio_instance=None, stop_flag=None)
        
        # Run many timesteps
        for _ in range(30):
            await cosm.execution_engine.process_timestep(
                cosm.environment, cosm.agents, cosm.network
            )
        
        # Measure serialization time
        serializer = StateSerializer()
        start_time = time.time()
        serialized_state = serializer.serialize_cosm(cosm)
        serialization_time = time.time() - start_time
        
        # Should be acceptable (< 15 seconds for very large state with 10 agents and 30 timesteps)
        assert serialization_time < 15.0, f"Serialization took {serialization_time:.3f}s, expected < 15.0s"
        assert serialized_state is not None
        print(f"Large state serialization: {serialization_time:.3f}s")


class TestDeserializationPerformance:
    """Test deserialization performance."""
    
    @pytest.mark.asyncio
    async def test_small_state_deserialization_time(self):
        """Test deserialization time for small state."""
        config = {
            "simulation": {
                "problem": "Performance test deserialize small",
                "max_rounds": 5,
            },
            "agents": {
                "num_agents": 2,
            },
        }
        
        cosm = await create_consensus_cosm(config=config, socketio_instance=None, stop_flag=None)
        
        # Serialize
        serializer = StateSerializer()
        serialized_state = serializer.serialize_cosm(cosm)
        state_dict = serializer.to_dict(serialized_state)
        
        # Measure deserialization time
        restorer = StateRestorer()
        start_time = time.time()
        restored_cosm = restorer.restore_from_dict(state_dict, type(cosm))
        deserialization_time = time.time() - start_time
        
        # Should be fast (< 1 second)
        assert deserialization_time < 1.0, f"Deserialization took {deserialization_time:.3f}s, expected < 1.0s"
        assert restored_cosm is not None
    
    @pytest.mark.asyncio
    async def test_medium_state_deserialization_time(self):
        """Test deserialization time for medium state."""
        config = {
            "simulation": {
                "problem": "Performance test deserialize medium",
                "max_rounds": 20,
            },
            "agents": {
                "num_agents": 5,
            },
        }
        
        cosm = await create_consensus_cosm(config=config, socketio_instance=None, stop_flag=None)
        
        # Build state
        for _ in range(10):
            await cosm.execution_engine.process_timestep(
                cosm.environment, cosm.agents, cosm.network
            )
        
        # Serialize
        serializer = StateSerializer()
        serialized_state = serializer.serialize_cosm(cosm)
        state_dict = serializer.to_dict(serialized_state)
        
        # Measure deserialization time
        restorer = StateRestorer()
        start_time = time.time()
        restored_cosm = restorer.restore_from_dict(state_dict, type(cosm))
        deserialization_time = time.time() - start_time
        
        # Should be reasonable (< 2 seconds)
        assert deserialization_time < 2.0, f"Deserialization took {deserialization_time:.3f}s, expected < 2.0s"
        assert restored_cosm is not None
    
    @pytest.mark.asyncio
    async def test_round_trip_performance(self):
        """Test round-trip serialization/deserialization performance."""
        config = {
            "simulation": {
                "problem": "Performance test round trip",
                "max_rounds": 10,
            },
            "agents": {
                "num_agents": 3,
            },
        }
        
        cosm = await create_consensus_cosm(config=config, socketio_instance=None, stop_flag=None)
        
        # Build state
        for _ in range(5):
            await cosm.execution_engine.process_timestep(
                cosm.environment, cosm.agents, cosm.network
            )
        
        # Measure round-trip time
        serializer = StateSerializer()
        restorer = StateRestorer()
        
        start_time = time.time()
        serialized_state = serializer.serialize_cosm(cosm)
        state_dict = serializer.to_dict(serialized_state)
        restored_cosm = restorer.restore_from_dict(state_dict, type(cosm))
        round_trip_time = time.time() - start_time
        
        # Should be acceptable (< 2 seconds for round trip)
        assert round_trip_time < 2.0, f"Round trip took {round_trip_time:.3f}s, expected < 2.0s"
        assert restored_cosm is not None
        print(f"Round trip time: {round_trip_time:.3f}s")


class TestMemoryUsage:
    """Test memory usage during serialization."""
    
    @pytest.mark.asyncio
    async def test_serialization_memory_usage(self):
        """Test that serialization doesn't cause excessive memory usage."""
        import sys
        
        config = {
            "simulation": {
                "problem": "Memory test",
                "max_rounds": 20,
            },
            "agents": {
                "num_agents": 5,
            },
        }
        
        cosm = await create_consensus_cosm(config=config, socketio_instance=None, stop_flag=None)
        
        # Build state
        for _ in range(10):
            await cosm.execution_engine.process_timestep(
                cosm.environment, cosm.agents, cosm.network
            )
        
        # Get baseline memory (rough estimate)
        baseline_size = sys.getsizeof(cosm)
        
        # Serialize
        serializer = StateSerializer()
        serialized_state = serializer.serialize_cosm(cosm)
        state_dict = serializer.to_dict(serialized_state)
        
        # Check serialized size (should be reasonable)
        serialized_size = sys.getsizeof(str(state_dict))
        
        # Serialized size should be reasonable (not orders of magnitude larger)
        # This is a rough check - actual memory usage depends on many factors
        assert serialized_size < 10 * 1024 * 1024, f"Serialized size {serialized_size} bytes seems too large"
        assert serialized_state is not None


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
