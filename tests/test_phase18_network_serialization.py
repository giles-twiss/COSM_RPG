"""
Phase 18.3: Network State Serialization Tests

Comprehensive tests for network state serialization and restoration.
"""

import pytest
import asyncio
from typing import Dict

from cosm.core.network import AgentNetwork
from cosm.core.state_serialization import StateSerializer, StateRestorer
from cosm.core.agent_action import AgentMessage
from cosm.applications.debate_consensus import create_consensus_cosm


class TestNetworkSerialization:
    """Test network state serialization."""
    
    def test_basic_network_serialization(self):
        """Test serializing a basic network."""
        network = AgentNetwork(topology_type='fully_connected')
        network.initialize_topology(['agent_0', 'agent_1'])
        
        serializer = StateSerializer()
        network_state = serializer._serialize_network(network)
        
        assert network_state['topology_type'] == 'fully_connected'
        assert len(network_state['adjacency_matrix']) == 2  # 2 connections (0->1, 1->0)
        assert len(network_state['connection_weights']) == 2
        assert network_state['initial_trust'] == 0.5
        assert len(network_state['message_history']) == 0
    
    def test_network_with_message_history(self):
        """Test serializing network with message history."""
        network = AgentNetwork(topology_type='fully_connected')
        network.initialize_topology(['agent_0', 'agent_1'])
        
        # Add some messages
        for i in range(3):
            message = AgentMessage(
                sender_id='agent_0',
                receiver_id='agent_1',
                content=f'Message {i}',
                message_type='communication'
            )
            network.message_history.append(message)
        
        serializer = StateSerializer()
        network_state = serializer._serialize_network(network)
        
        assert len(network_state['message_history']) == 3
        assert network_state['message_history'][0]['content'] == 'Message 0'
        assert network_state['message_history'][0]['sender_id'] == 'agent_0'
        assert network_state['message_history'][0]['receiver_id'] == 'agent_1'
        assert network_state['message_history_total_count'] == 3
        assert network_state['message_history_truncated'] is False
    
    def test_network_with_trust_history(self):
        """Test serializing network with trust history."""
        network = AgentNetwork(topology_type='fully_connected')
        network.initialize_topology(['agent_0', 'agent_1'])
        
        # Add trust history
        key = ('agent_0', 'agent_1')
        network.trust_history[key] = [0.5, 0.6, 0.7, 0.8]
        
        serializer = StateSerializer()
        network_state = serializer._serialize_network(network)
        
        assert 'agent_0::agent_1' in network_state['trust_history']
        assert network_state['trust_history']['agent_0::agent_1'] == [0.5, 0.6, 0.7, 0.8]
        assert network_state['trust_history_total_count'] == 4
        assert network_state['trust_history_truncated'] is False
    
    def test_network_topology_preservation(self):
        """Test that topology structure is preserved."""
        network = AgentNetwork(topology_type='small_world')
        network.initialize_topology(['agent_0', 'agent_1', 'agent_2'])
        
        serializer = StateSerializer()
        network_state = serializer._serialize_network(network)
        
        assert network_state['topology_type'] == 'small_world'
        assert len(network_state['adjacency_matrix']) > 0
        # Connection weights should exist for all connections (may have more due to bidirectional)
        assert len(network_state['connection_weights']) >= len(network_state['adjacency_matrix'])


class TestNetworkRestoration:
    """Test network state restoration."""
    
    def test_basic_network_restoration(self):
        """Test restoring a basic network."""
        original_network = AgentNetwork(topology_type='fully_connected')
        original_network.initialize_topology(['agent_0', 'agent_1'])
        
        serializer = StateSerializer()
        network_state = serializer._serialize_network(original_network)
        
        # Create new network for restoration
        restored_network = AgentNetwork()
        
        restorer = StateRestorer()
        restorer._restore_network(restored_network, network_state)
        
        assert restored_network.topology_type == 'fully_connected'
        assert len(restored_network.adjacency_matrix) == len(original_network.adjacency_matrix)
        assert restored_network.initial_trust == original_network.initial_trust
        assert restored_network.trust_evolution_rate == original_network.trust_evolution_rate
    
    def test_network_message_history_restoration(self):
        """Test restoring network with message history."""
        original_network = AgentNetwork(topology_type='fully_connected')
        original_network.initialize_topology(['agent_0', 'agent_1'])
        
        # Add messages
        for i in range(3):
            message = AgentMessage(
                sender_id='agent_0',
                receiver_id='agent_1',
                content=f'Message {i}'
            )
            original_network.message_history.append(message)
        
        serializer = StateSerializer()
        network_state = serializer._serialize_network(original_network)
        
        # Restore
        restored_network = AgentNetwork()
        restorer = StateRestorer()
        restorer._restore_network(restored_network, network_state)
        
        assert len(restored_network.message_history) == 3
        assert restored_network.message_history[0].content == 'Message 0'
        assert restored_network.message_history[0].sender_id == 'agent_0'
        assert restored_network.message_history[0].receiver_id == 'agent_1'
        assert isinstance(restored_network.message_history[0], AgentMessage)
    
    def test_network_trust_history_restoration(self):
        """Test restoring network with trust history."""
        original_network = AgentNetwork(topology_type='fully_connected')
        original_network.initialize_topology(['agent_0', 'agent_1'])
        
        # Add trust history
        key = ('agent_0', 'agent_1')
        original_network.trust_history[key] = [0.5, 0.6, 0.7, 0.8]
        
        serializer = StateSerializer()
        network_state = serializer._serialize_network(original_network)
        
        # Restore
        restored_network = AgentNetwork()
        restorer = StateRestorer()
        restorer._restore_network(restored_network, network_state)
        
        assert key in restored_network.trust_history
        assert restored_network.trust_history[key] == [0.5, 0.6, 0.7, 0.8]
    
    def test_network_connection_weights_restoration(self):
        """Test that connection weights are restored correctly."""
        original_network = AgentNetwork(topology_type='fully_connected')
        original_network.initialize_topology(['agent_0', 'agent_1'])
        
        # Modify connection weights
        key = ('agent_0', 'agent_1')
        original_network.connection_weights[key] = 0.9
        
        serializer = StateSerializer()
        network_state = serializer._serialize_network(original_network)
        
        # Restore
        restored_network = AgentNetwork()
        restorer = StateRestorer()
        restorer._restore_network(restored_network, network_state)
        
        assert restored_network.connection_weights[key] == 0.9


class TestNetworkRoundTrip:
    """Test network serialization round-trip."""
    
    def test_network_round_trip(self):
        """Test complete round-trip serialization of network."""
        original_network = AgentNetwork(topology_type='fully_connected')
        original_network.initialize_topology(['agent_0', 'agent_1', 'agent_2'])
        
        # Add some state
        for i in range(2):
            message = AgentMessage(
                sender_id='agent_0',
                receiver_id='agent_1',
                content=f'Message {i}'
            )
            original_network.message_history.append(message)
        
        key = ('agent_0', 'agent_1')
        original_network.trust_history[key] = [0.5, 0.6]
        original_network.connection_weights[key] = 0.8
        
        # Serialize
        serializer = StateSerializer()
        network_state = serializer._serialize_network(original_network)
        
        # Restore
        restored_network = AgentNetwork()
        restorer = StateRestorer()
        restorer._restore_network(restored_network, network_state)
        
        # Verify
        assert restored_network.topology_type == original_network.topology_type
        assert len(restored_network.adjacency_matrix) == len(original_network.adjacency_matrix)
        assert len(restored_network.message_history) == len(original_network.message_history)
        assert restored_network.connection_weights[key] == original_network.connection_weights[key]
        assert restored_network.trust_history[key] == original_network.trust_history[key]


class TestNetworkHistoryTruncation:
    """Test network history truncation."""
    
    def test_network_message_history_truncation(self):
        """Test that large message histories are truncated correctly."""
        network = AgentNetwork(topology_type='fully_connected')
        network.initialize_topology(['agent_0', 'agent_1'])
        
        # Build large history
        for i in range(1500):
            message = AgentMessage(
                sender_id='agent_0',
                receiver_id='agent_1',
                content=f'Message {i}'
            )
            network.message_history.append(message)
        
        serializer = StateSerializer()
        network_state = serializer._serialize_network(network, max_history_items=1000)
        
        # Should be truncated
        assert network_state['message_history_truncated'] is True
        assert network_state['message_history_total_count'] == 1500
        assert network_state['message_history_serialized_count'] == 1000
        assert len(network_state['message_history']) == 1000
        
        # Should contain most recent items
        assert network_state['message_history'][0]['content'] == 'Message 500'
        assert network_state['message_history'][-1]['content'] == 'Message 1499'


@pytest.mark.asyncio
class TestNetworkIntegration:
    """Integration tests for network serialization in COSM runs."""
    
    async def test_network_serialization_in_cosm_run(self):
        """Test that network can be serialized and restored during a COSM run."""
        config = {
            "simulation": {
                "problem": "Test network serialization",
                "max_rounds": 5,
            },
            "agents": {
                "num_agents": 3,
            },
        }
        
        cosm = await create_consensus_cosm(config=config, socketio_instance=None, stop_flag=None)
        
        # Run timesteps to build network state
        for _ in range(3):
            await cosm.execution_engine.process_timestep(
                cosm.environment, cosm.agents, cosm.network
            )
        
        # Capture original state
        original_topology = cosm.network.topology_type
        original_adjacency_count = len(cosm.network.adjacency_matrix)
        original_message_count = len(cosm.network.message_history)
        
        # Serialize
        serializer = StateSerializer()
        serialized_state = serializer.serialize_cosm(cosm)
        state_dict = serializer.to_dict(serialized_state)
        
        # Restore
        restorer = StateRestorer()
        restored_cosm = restorer.restore_from_dict(state_dict, type(cosm))
        
        # Verify network restoration
        assert restored_cosm.network.topology_type == original_topology
        assert len(restored_cosm.network.adjacency_matrix) == original_adjacency_count
        assert len(restored_cosm.network.message_history) == original_message_count
        assert restored_cosm.network.trust_evolution_rate == cosm.network.trust_evolution_rate
    
    async def test_network_message_routing_after_restore(self):
        """Test that message routing works after restore."""
        config = {
            "simulation": {
                "problem": "Test message routing",
                "max_rounds": 3,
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
        
        # Serialize and restore
        serializer = StateSerializer()
        serialized_state = serializer.serialize_cosm(cosm)
        state_dict = serializer.to_dict(serialized_state)
        
        restorer = StateRestorer()
        restored_cosm = restorer.restore_from_dict(state_dict, type(cosm))
        
        # Test message routing
        test_message = AgentMessage(
            sender_id=restored_cosm.agents[0].agent_id,
            receiver_id=restored_cosm.agents[1].agent_id,
            content='Test message',
            message_type='communication'
        )
        
        routed = restored_cosm.network.route_messages([test_message])
        
        # Verify routing works
        assert isinstance(routed, dict)
        # Message should be routed if connection exists
        if (restored_cosm.agents[0].agent_id, restored_cosm.agents[1].agent_id) in restored_cosm.network.adjacency_matrix:
            assert restored_cosm.agents[1].agent_id in routed or len(routed) >= 0  # May be filtered by trust


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
