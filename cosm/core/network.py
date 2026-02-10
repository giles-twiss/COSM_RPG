"""
AgentNetwork: Defines and manages graph structure of agent interactions.

The network layer defines and manages the graph structure of agent interactions,
including connection formation, message routing, and trust evolution. This
topology determines how information and resources flow through the system.
"""

from typing import Dict, List, Set, Optional, TYPE_CHECKING
from collections import defaultdict
from dataclasses import dataclass

from cosm.core.agent_action import AgentMessage, AgentAction

if TYPE_CHECKING:
    from cosm.core.agent import Agent


@dataclass
class NetworkMetrics:
    """Metrics about network state."""
    density: float  # Network density (0.0 to 1.0)
    average_trust: float  # Average trust across all connections
    message_volume: int  # Total messages routed
    communities: List[List[str]]  # Detected communities


class AgentNetwork:
    """
    Defines and manages graph structure of agent interactions.
    
    The network:
    - Defines who can communicate with whom
    - Routes messages according to constraints
    - Evolves trust based on interactions
    - Tracks connection costs and bandwidth
    """
    
    def __init__(self, topology_type: str = "fully_connected", network_params: Optional[Dict] = None):
        """
        Initialize network.
        
        Args:
            topology_type: Type of network topology
            network_params: Network configuration parameters
        """
        if network_params is None:
            network_params = {}
        
        self.topology_type = topology_type
        
        # Connection structure
        self.adjacency_matrix: Dict[tuple, bool] = {}  # (sender, receiver) -> can_communicate
        self.connection_weights: Dict[tuple, float] = {}  # (sender, receiver) -> trust/strength
        self.connection_costs: Dict[tuple, float] = {}  # (sender, receiver) -> resource cost
        
        # Communication constraints
        self.message_capacity: Dict[tuple, int] = {}  # (sender, receiver) -> bandwidth limit
        self.message_queue: List[AgentMessage] = []  # Pending communications
        
        # Evolution rules
        self.trust_evolution_rate = network_params.get('trust_evolution_rate', 0.1)
        self.connection_decay = network_params.get('connection_decay', 0.05)
        self.initial_trust = network_params.get('initial_trust', 0.5)
        
        # Tracking
        self.message_history: List[AgentMessage] = []
        self.trust_history: Dict[tuple, List[float]] = defaultdict(list)
    
    def initialize_topology(self, agent_ids: List[str]) -> None:
        """
        Initialize network structure based on topology type.
        
        Args:
            agent_ids: List of all agent IDs
        """
        if self.topology_type == "fully_connected":
            self._create_fully_connected(agent_ids)
        elif self.topology_type == "small_world":
            self._create_small_world(agent_ids, k=4, p=0.3)
        elif self.topology_type == "hierarchical":
            self._create_hierarchical(agent_ids)
        elif self.topology_type == "scale_free":
            self._create_scale_free(agent_ids)
        else:
            raise ValueError(f"Unknown topology type: {self.topology_type}")
    
    def _create_fully_connected(self, agent_ids: List[str]) -> None:
        """Create fully connected network (all agents can communicate)."""
        for sender in agent_ids:
            for receiver in agent_ids:
                if sender != receiver:
                    key = (sender, receiver)
                    self.adjacency_matrix[key] = True
                    self.connection_weights[key] = self.initial_trust
                    self.connection_costs[key] = 0.0  # No cost in fully connected
                    self.message_capacity[key] = float('inf')  # Unlimited
    
    def _create_small_world(self, agent_ids: List[str], k: int = 4, p: float = 0.3) -> None:
        """
        Create small-world network (Watts-Strogatz model).
        
        Args:
            agent_ids: List of agent IDs
            k: Each node connected to k nearest neighbors
            p: Probability of rewiring
        """
        import random
        n = len(agent_ids)
        
        # Create ring lattice
        for i, sender in enumerate(agent_ids):
            for j in range(1, k // 2 + 1):
                receiver_idx = (i + j) % n
                receiver = agent_ids[receiver_idx]
                
                key = (sender, receiver)
                self.adjacency_matrix[key] = True
                self.connection_weights[key] = self.initial_trust
                self.connection_costs[key] = 0.1
                self.message_capacity[key] = 10
        
        # Rewire with probability p
        for sender in agent_ids:
            for receiver in agent_ids:
                if sender != receiver:
                    key = (sender, receiver)
                    if key in self.adjacency_matrix and random.random() < p:
                        # Rewire: remove connection, add random one
                        del self.adjacency_matrix[key]
                        new_receiver = random.choice([a for a in agent_ids if a != sender])
                        new_key = (sender, new_receiver)
                        self.adjacency_matrix[new_key] = True
                        self.connection_weights[new_key] = self.initial_trust
                        self.connection_costs[new_key] = 0.1
                        self.message_capacity[new_key] = 10
    
    def _create_hierarchical(self, agent_ids: List[str]) -> None:
        """Create hierarchical network (tree structure)."""
        # Simple binary tree structure
        for i, sender in enumerate(agent_ids):
            # Connect to parent
            if i > 0:
                parent_idx = (i - 1) // 2
                parent = agent_ids[parent_idx]
                key = (sender, parent)
                self.adjacency_matrix[key] = True
                self.connection_weights[key] = self.initial_trust
                self.connection_costs[key] = 0.2
            
            # Connect to children
            left_child_idx = 2 * i + 1
            right_child_idx = 2 * i + 2
            
            for child_idx in [left_child_idx, right_child_idx]:
                if child_idx < len(agent_ids):
                    child = agent_ids[child_idx]
                    key = (sender, child)
                    self.adjacency_matrix[key] = True
                    self.connection_weights[key] = self.initial_trust
                    self.connection_costs[key] = 0.2
                    self.message_capacity[key] = 5
    
    def _create_scale_free(self, agent_ids: List[str]) -> None:
        """Create scale-free network (Barabási-Albert model)."""
        import random
        
        # Start with small fully connected core
        core_size = min(3, len(agent_ids))
        core = agent_ids[:core_size]
        
        for sender in core:
            for receiver in core:
                if sender != receiver:
                    key = (sender, receiver)
                    self.adjacency_matrix[key] = True
                    self.connection_weights[key] = self.initial_trust
        
        # Add remaining agents with preferential attachment
        for new_agent in agent_ids[core_size:]:
            # Connect to existing agents with probability proportional to degree
            existing_agents = agent_ids[:agent_ids.index(new_agent)]
            degrees = {a: sum(1 for k in self.adjacency_matrix if k[0] == a or k[1] == a) 
                      for a in existing_agents}
            total_degree = sum(degrees.values())
            
            # Connect to m agents
            m = min(2, len(existing_agents))
            targets = random.choices(
                existing_agents,
                weights=[degrees.get(a, 1) for a in existing_agents],
                k=m
            )
            
            for target in targets:
                key = (new_agent, target)
                self.adjacency_matrix[key] = True
                self.connection_weights[key] = self.initial_trust
                self.connection_costs[key] = 0.15
                self.message_capacity[key] = 8
    
    def route_messages(self, agent_messages: List[AgentMessage]) -> Dict[str, List[AgentMessage]]:
        """
        Process messages according to network constraints.
        
        Args:
            agent_messages: List of messages from agents
            
        Returns:
            Dictionary mapping receiver_id to list of received messages
        """
        routed_messages = defaultdict(list)
        
        for message in agent_messages:
            sender_id = message.sender_id
            receiver_id = message.receiver_id
            
            # Check if communication is allowed
            if self._can_communicate(sender_id, receiver_id, message.size):
                # Update trust based on message
                self._update_trust(message)
                
                # Deduct costs
                self._deduct_costs(sender_id, receiver_id, message.size)
                
                # Route message
                routed_messages[receiver_id].append(message)
                self.message_history.append(message)
            else:
                # Message blocked - add to queue or drop
                self.message_queue.append(message)
        
        return dict(routed_messages)
    
    def _can_communicate(self, sender_id: str, receiver_id: str, message_size: int) -> bool:
        """Check if sender can communicate with receiver."""
        if sender_id == receiver_id:
            return False  # No self-communication
        
        key = (sender_id, receiver_id)
        
        # Check if connection exists
        if not self.adjacency_matrix.get(key, False):
            return False
        
        # Check bandwidth
        capacity = self.message_capacity.get(key, float('inf'))
        if message_size > capacity:
            return False
        
        # Check trust threshold (optional)
        trust = self.connection_weights.get(key, 0.0)
        if trust < 0.1:  # Minimum trust threshold
            return False
        
        return True
    
    def _update_trust(self, message: AgentMessage) -> None:
        """
        Update trust between agents based on message interaction.
        
        Phase 3: Enhanced with relationship system integration.
        """
        sender_id = message.sender_id
        receiver_id = message.receiver_id
        key = (sender_id, receiver_id)
        
        if key not in self.connection_weights:
            self.connection_weights[key] = self.initial_trust
        
        current_trust = self.connection_weights[key]
        
        # Enhanced trust evolution: integrate with relationship system
        # Try to use relationship_manager if available
        try:
            # Get relationship score from relationship graph
            relationship_score = self._get_relationship_score(sender_id, receiver_id)
            if relationship_score is not None:
                # Map relationship score (-1.0 to +1.0) to trust (0.0 to 1.0)
                # Relationship score of +1.0 (ally) = trust of 1.0
                # Relationship score of -1.0 (enemy) = trust of 0.0
                # Relationship score of 0.0 (neutral) = trust of 0.5
                new_trust = (relationship_score + 1.0) / 2.0
                # Smooth evolution (don't jump immediately)
                new_trust = current_trust + (new_trust - current_trust) * self.trust_evolution_rate
            else:
                # Fallback: simple positive change
                trust_change = self.trust_evolution_rate * 0.1
                new_trust = min(1.0, current_trust + trust_change)
        except:
            # Fallback: simple positive change
            trust_change = self.trust_evolution_rate * 0.1
            new_trust = min(1.0, current_trust + trust_change)
        
        self.connection_weights[key] = new_trust
        self.trust_history[key].append(new_trust)
    
    def _get_relationship_score(self, agent1_id: str, agent2_id: str) -> Optional[float]:
        """
        Get relationship score from relationship graph.
        
        Phase 3: Integrates with relationship_manager.
        """
        try:
            from agents.relationship_manager import get_relationship_graph
            graph = get_relationship_graph()
            
            # Find agents by ID (need to map ID to name)
            # This is a simplified version - will be enhanced
            agent1_name = agent1_id  # Assuming ID == name for now
            agent2_name = agent2_id
            
            if agent1_name in graph.nodes and agent2_name in graph.nodes:
                relationship = graph.get_relationship(agent1_name, agent2_name)
                return relationship.get('relationship_score', 0.0)
        except:
            pass
        
        return None
    
    def _deduct_costs(self, sender_id: str, receiver_id: str, message_size: int) -> None:
        """Deduct resource costs for message transmission."""
        key = (sender_id, receiver_id)
        cost = self.connection_costs.get(key, 0.0) * message_size
        
        # Costs are tracked but not automatically deducted from agent lifepoints
        # The environment will handle actual resource deduction
        # This is just for tracking
        if cost > 0:
            # Could emit cost event here
            pass
    
    def get_metrics(self) -> NetworkMetrics:
        """Calculate network metrics."""
        if not self.adjacency_matrix:
            return NetworkMetrics(
                density=0.0,
                average_trust=0.0,
                message_volume=len(self.message_history),
                communities=[]
            )
        
        # Calculate density
        n = len(set(a for pair in self.adjacency_matrix for a in pair))
        max_connections = n * (n - 1) if n > 1 else 0
        actual_connections = len(self.adjacency_matrix)
        density = actual_connections / max_connections if max_connections > 0 else 0.0
        
        # Average trust
        if self.connection_weights:
            average_trust = sum(self.connection_weights.values()) / len(self.connection_weights)
        else:
            average_trust = 0.0
        
        # Communities (simplified - just return all agents as one community for now)
        # TODO: Implement proper community detection
        all_agents = set(a for pair in self.adjacency_matrix for a in pair)
        communities = [list(all_agents)] if all_agents else []
        
        return NetworkMetrics(
            density=density,
            average_trust=average_trust,
            message_volume=len(self.message_history),
            communities=communities
        )
    
    def get_connections(self, agent_id: str) -> List[str]:
        """Get list of agents that agent_id can communicate with."""
        return [
            receiver for (sender, receiver) in self.adjacency_matrix
            if sender == agent_id
        ]
    
    def initialize_from_agent_personalities(self, agents: List) -> None:
        """
        Initialize network from agent personalities and relationships.
        
        Phase 3: Relationships become network connections with trust weights.
        Personality positions affect initial trust weights.
        Topology still constrains who can communicate.
        
        Args:
            agents: List of COSM Agent instances
        """
        agent_ids = [agent.agent_id for agent in agents]
        
        # Initialize based on topology type
        self.initialize_topology(agent_ids)
        
        # Phase 3: Initialize trust weights from personality positions
        # Closer agents in personality space have higher initial trust
        for agent in agents:
            for other_agent in agents:
                if agent.agent_id != other_agent.agent_id:
                    key = (agent.agent_id, other_agent.agent_id)
                    
                    # Only update if topology allows connection
                    if key in self.adjacency_matrix:
                        # Calculate trust from personality positions
                        trust = self._calculate_trust_from_positions(agent, other_agent)
                        self.connection_weights[key] = trust
        
        # Override connection weights with relationship data (if available)
        # Relationship data takes precedence over position-based trust
        try:
            from agents.relationship_manager import get_relationship_graph
            graph = get_relationship_graph()
            
            for agent in agents:
                agent_name = agent.name
                if agent_name in graph.nodes:
                    # Get relationships for this agent
                    for other_agent in agents:
                        if other_agent.agent_id != agent.agent_id:
                            other_name = other_agent.name
                            if other_name in graph.nodes:
                                try:
                                    relationship = graph.get_relationship(agent_name, other_name)
                                    relationship_score = relationship.get('relationship_score', 0.0)
                                    
                                    # Map relationship score to trust weight
                                    # Relationship score: -1.0 (enemy) to +1.0 (ally)
                                    # Trust weight: 0.0 (no trust) to 1.0 (full trust)
                                    trust = (relationship_score + 1.0) / 2.0
                                    
                                    key = (agent.agent_id, other_agent.agent_id)
                                    if key in self.adjacency_matrix:
                                        # Update trust weight (topology already allows connection)
                                        # Blend with position-based trust (70% relationship, 30% position)
                                        position_trust = self.connection_weights.get(key, 0.5)
                                        self.connection_weights[key] = 0.7 * trust + 0.3 * position_trust
                                except:
                                    pass
        except ImportError:
            # No relationship graph available, use position-based trust only
            pass
    
    def _calculate_trust_from_positions(self, agent1, agent2) -> float:
        """
        Calculate trust weight from personality positions.
        
        Phase 3: Closer agents in personality space have higher trust.
        
        Args:
            agent1: First agent
            agent2: Second agent
            
        Returns:
            Trust weight (0.0 to 1.0)
        """
        if not hasattr(agent1, 'current_position') or not hasattr(agent2, 'current_position'):
            return self.initial_trust
        
        pos1 = agent1.current_position
        pos2 = agent2.current_position
        
        if not pos1 or not pos2:
            return self.initial_trust
        
        # Calculate Euclidean distance in personality space
        dimensions = set(pos1.keys()) | set(pos2.keys())
        if not dimensions:
            return self.initial_trust
        
        squared_diffs = sum(
            (pos1.get(dim, 0.0) - pos2.get(dim, 0.0)) ** 2
            for dim in dimensions
        )
        distance = (squared_diffs ** 0.5) if squared_diffs > 0 else 0.0
        
        # Convert distance to trust (closer = higher trust)
        # Max distance in 5D space is approximately 2.24 (sqrt(5))
        max_distance = 2.24
        normalized_distance = min(distance / max_distance, 1.0)
        
        # Inverse relationship: distance 0.0 → trust 1.0, distance max → trust 0.0
        trust = 1.0 - normalized_distance
        
        # Ensure minimum trust (even enemies have some base trust)
        trust = max(0.1, trust)
        
        return trust
    
    def process_influence_propagation(
        self,
        action: AgentAction,
        result: Dict,
        agents: Dict[str, 'Agent'],
        round_num: int = 0
    ) -> None:
        """
        Process influence through network topology.
        
        Phase 3: Influence only propagates to connected agents.
        Conviction changes are applied through network.
        
        Args:
            action: The action that caused influence
            result: Action result with influence_applied and influence_strength
            agents: Dictionary of all agents (agent_id -> Agent)
        """
        if not result.get('influence_applied', False):
            return
        
        influencer_id = action.agent_id
        influence_strength = result.get('influence_strength', 0.0)
        
        if influence_strength <= 0.0:
            return
        
        # Only influence agents that are connected in network
        connected_agent_ids = self.get_connections(influencer_id)
        
        # Get target agents from action
        target_agent_ids = action.target_agents if action.target_agents else []
        
        # Also check target from action_parameters (for backward compatibility)
        target_name = action.action_parameters.get('target')
        if target_name:
            # Find agent by name
            target_agent = next((a for a in agents.values() if a.name == target_name), None)
            if target_agent and target_agent.agent_id not in target_agent_ids:
                target_agent_ids.append(target_agent.agent_id)
        
        for target_id in target_agent_ids:
            # Check if target is connected in network
            if target_id not in connected_agent_ids:
                continue  # Not connected - no influence
            
            target = agents.get(target_id)
            if not target:
                continue
            
            # Check trust threshold
            key = (influencer_id, target_id)
            trust = self.connection_weights.get(key, 0.5)
            if trust < 0.1:  # Very low trust - no influence
                continue
            
            # Calculate effective influence (scaled by trust)
            effective_influence = influence_strength * trust
            
            # Apply conviction influence through network
            self._apply_conviction_influence(
                target=target,
                influencer=agents.get(influencer_id),
                strength=effective_influence,
                action_result=result,
                round_num=round_num
            )
            
            # Update relationship based on influence outcome
            self._update_relationship_from_influence(
                influencer_id=influencer_id,
                target_id=target_id,
                influence_strength=effective_influence,
                success=result.get('success', False)
            )
    
    def _apply_conviction_influence(
        self,
        target: 'Agent',
        influencer: Optional['Agent'],
        strength: float,
        action_result: Dict,
        round_num: int
    ) -> None:
        """
        Apply conviction influence to target agent.
        
        Phase 3: Conviction changes propagate through network.
        Uses conviction_manager but only for connected agents.
        """
        if not influencer:
            return
        
        if strength <= 0.0:
            return
        
        # Check if target has conviction spectrums
        if not hasattr(target, 'conviction_spectrums') or not target.conviction_spectrums:
            return
        
        try:
            from agents.conviction_manager import track_conviction_change_from_influence
            
            # Build influence result dict
            influence_result = {
                'success': action_result.get('success', False),
                'effectiveness': strength,  # Already scaled by trust
                'problem': action_result.get('observation', {}).get('problem', ''),
                'argument': action_result.get('observation', {}).get('argument', '')
            }
            
            # Track conviction change
            conviction_result = track_conviction_change_from_influence(
                influencer=influencer,
                target=target,
                influence_result=influence_result,
                round_num=round_num
            )
            
            if conviction_result.get('success'):
                # Update network trust based on conviction change
                # Successful influence increases trust
                influencer_id = influencer.agent_id
                target_id = target.agent_id
                key = (influencer_id, target_id)
                
                if key in self.connection_weights:
                    # Small trust increase for successful influence
                    current_trust = self.connection_weights[key]
                    trust_increase = min(0.05, strength * 0.1)  # Up to 5% increase
                    self.connection_weights[key] = min(1.0, current_trust + trust_increase)
        
        except ImportError:
            # Conviction manager not available - skip
            pass
        except Exception as e:
            print(f"[Network] Error applying conviction influence: {e}")
    
    def _update_relationship_from_influence(
        self,
        influencer_id: str,
        target_id: str,
        influence_strength: float,
        success: bool
    ) -> None:
        """
        Update relationship based on influence outcome.
        
        Phase 3: Relationship updates go through network.
        Also updates network trust weights based on relationship changes.
        """
        try:
            from agents.relationship_manager import get_relationship_graph, track_interaction
            
            graph = get_relationship_graph()
            
            # Find agents by ID (simplified - assuming ID == name)
            influencer_name = influencer_id
            target_name = target_id
            
            if influencer_name in graph.nodes and target_name in graph.nodes:
                # Update relationship based on influence
                outcome = "success" if success and influence_strength > 0.5 else "failure"
                
                # Track the interaction (updates relationship graph)
                track_interaction(
                    graph.nodes[influencer_name],
                    graph.nodes[target_name],
                    "influence",
                    outcome
                )
                
                # Update network trust weight based on relationship change
                key = (influencer_id, target_id)
                if key in self.adjacency_matrix:
                    try:
                        relationship = graph.get_relationship(influencer_name, target_name)
                        relationship_score = relationship.get('relationship_score', 0.0)
                        
                        # Map relationship score to trust weight
                        new_trust = (relationship_score + 1.0) / 2.0
                        
                        # Smooth update (don't jump immediately)
                        current_trust = self.connection_weights.get(key, 0.5)
                        self.connection_weights[key] = current_trust + (new_trust - current_trust) * self.trust_evolution_rate
                    except:
                        pass
        except ImportError:
            # Relationship manager not available - skip
            pass
        except Exception as e:
            print(f"[Network] Error updating relationship: {e}")
    
    def route_messages(self, agent_messages: List[AgentMessage]) -> Dict[str, List[AgentMessage]]:
        """
        Route messages with topology constraints.
        
        Phase 3: Enhanced - Topology is primary constraint, relationships are trust weights.
        """
        routed_messages = defaultdict(list)
        
        for message in agent_messages:
            sender_id = message.sender_id
            receiver_id = message.receiver_id
            
            # PRIMARY: Check topology (can they communicate?)
            if not self._can_communicate(sender_id, receiver_id, message.size):
                continue  # Blocked by topology
            
            # SECONDARY: Check trust (relationship strength)
            trust = self.connection_weights.get((sender_id, receiver_id), 0.5)
            if trust < 0.2:  # Low trust threshold
                continue  # Blocked by low trust
            
            # Route message
            routed_messages[receiver_id].append(message)
            self._update_trust(message)
        
        return dict(routed_messages)

