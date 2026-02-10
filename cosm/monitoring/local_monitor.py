"""
LocalMonitor: Enables detailed investigation of individual agents.

Phase 17.3: Enhanced with agent query system, evolution analysis,
strategy tracking, and relationship development analysis.
"""

from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, field
from collections import defaultdict, deque

from cosm.core.agent import Agent
from cosm.utils.logging_utils import get_logger

logger = get_logger("cosm.monitoring.local_monitor")


@dataclass
class AgentResponse:
    """Response from querying an agent."""
    agent_id: str
    model_state: Dict
    reasoning_trace: Optional[str]
    social_perspectives: Dict
    intelligence_state: float
    memory_state: Optional[Dict] = None


class LocalMonitor:
    """
    Enables detailed investigation of individual agents.
    
    Can operate in both memory-preserving and memory-less modes for
    different types of investigation.
    """
    
    def __init__(self):
        """
        Initialize local monitor.
        
        Phase 17.3: Enhanced with evolution tracking.
        """
        self.interaction_history: Dict[str, deque] = defaultdict(lambda: deque(maxlen=1000))
        self.model_snapshots: Dict[str, deque] = defaultdict(lambda: deque(maxlen=100))
        self.strategy_history: Dict[str, deque] = defaultdict(lambda: deque(maxlen=100))
        self.relationship_history: Dict[str, Dict[str, deque]] = defaultdict(lambda: defaultdict(lambda: deque(maxlen=100)))
    
    async def query_agent(
        self,
        agent: Agent,
        query_type: str = "full",
        memory_preserve: bool = False
    ) -> AgentResponse:
        """
        Query specific agent for detailed investigation.
        
        Phase 17.3: Complete agent query system.
        
        Args:
            agent: Agent instance to query
            query_type: Type of query ("model_state", "reasoning", "social", "memory", "full")
            memory_preserve: Whether to preserve agent memory after query
            
        Returns:
            AgentResponse with requested information
        """
        agent_id = agent.agent_id
        
        # Get agent state
        agent_state = agent._get_state()
        
        # Build response based on query type
        model_state = {}
        reasoning_trace = None
        social_perspectives = {}
        intelligence_state = 0.0
        memory_state = None
        
        if query_type in ["model_state", "full"]:
            model_state = agent_state.get('model_of_reality', {})
        
        if query_type in ["reasoning", "full"]:
            # Get recent reasoning from interaction history
            recent_history = list(self.interaction_history[agent_id])[-5:]
            if recent_history:
                reasoning_trace = f"Recent actions: {[h.get('action_type') for h in recent_history]}"
        
        if query_type in ["social", "full"]:
            social_perspectives = agent_state.get('social_model', {})
        
        if query_type in ["memory", "full"]:
            # Get memory state if available
            if hasattr(agent, 'memory_retriever'):
                memory_state = {
                    'episodic_count': len(agent.memory_retriever.episodic_store.memories) if hasattr(agent.memory_retriever, 'episodic_store') else 0,
                    'semantic_count': len(agent.memory_retriever.semantic_store.knowledge) if hasattr(agent.memory_retriever, 'semantic_store') else 0
                }
        
        intelligence_state = agent_state.get('intelligence_rating', 0.0)
        
        return AgentResponse(
            agent_id=agent_id,
            model_state=model_state,
            reasoning_trace=reasoning_trace,
            social_perspectives=social_perspectives,
            intelligence_state=intelligence_state,
            memory_state=memory_state
        )
    
    def record_agent_state(self, agent: Agent, timestep: int) -> None:
        """
        Record agent state snapshot.
        
        Phase 17.3: Track agent state over time.
        """
        agent_id = agent.agent_id
        agent_state = agent._get_state()
        
        # Record model snapshot
        self.model_snapshots[agent_id].append({
            'timestep': timestep,
            'model': agent_state.get('model_of_reality', {}),
            'intelligence': agent_state.get('intelligence_rating', 0.0),
            'lifepoints': agent_state.get('conditions', {}).get('lifepoints', 0.0)
        })
        
        # Record strategy (from interaction history)
        history = agent_state.get('interaction_history', [])
        if history:
            recent_actions = [h.get('action_type') for h in history[-5:]]
            self.strategy_history[agent_id].append({
                'timestep': timestep,
                'actions': recent_actions,
                'action_pattern': tuple(recent_actions)
            })
        
        # Record relationships (from social model)
        social_model = agent_state.get('social_model', {})
        for other_id, relationship in social_model.items():
            if isinstance(relationship, dict):
                trust = relationship.get('trust', 0.0)
                self.relationship_history[agent_id][other_id].append({
                    'timestep': timestep,
                    'trust': trust
                })
    
    def analyze_agent_evolution(
        self,
        agent_id: str,
        timespan: Optional[Tuple[int, int]] = None
    ) -> Dict:
        """
        Generate detailed analysis of agent development.
        
        Phase 17.3: Complete agent evolution analysis.
        
        Args:
            agent_id: ID of agent
            timespan: Optional (start_timestep, end_timestep) to filter
            
        Returns:
            Analysis of agent evolution
        """
        # Filter snapshots by timespan
        model_snapshots = list(self.model_snapshots.get(agent_id, []))
        strategy_history = list(self.strategy_history.get(agent_id, []))
        
        if timespan:
            start, end = timespan
            model_snapshots = [s for s in model_snapshots if start <= s['timestep'] <= end]
            strategy_history = [s for s in strategy_history if start <= s['timestep'] <= end]
        
        # Analyze strategy evolution
        strategy_evolution = self._analyze_strategy_evolution(strategy_history)
        
        # Analyze relationship development
        relationship_development = self._analyze_relationship_development(agent_id, timespan)
        
        # Analyze model refinement
        model_refinement = self._analyze_model_refinement(model_snapshots)
        
        return {
            'agent_id': agent_id,
            'timespan': timespan,
            'strategy_evolution': strategy_evolution,
            'relationship_development': relationship_development,
            'model_refinement': model_refinement,
            'snapshot_count': len(model_snapshots)
        }
    
    def _analyze_strategy_evolution(self, strategy_history: List[Dict]) -> Dict:
        """Analyze how agent strategy changes over time."""
        if not strategy_history:
            return {
                'pattern_stability': 0.0,
                'strategy_changes': 0,
                'dominant_patterns': []
            }
        
        # Count strategy changes
        patterns = [s['action_pattern'] for s in strategy_history]
        strategy_changes = sum(
            1 for i in range(1, len(patterns))
            if patterns[i] != patterns[i-1]
        )
        
        # Calculate pattern stability
        if len(patterns) > 1:
            unique_patterns = len(set(patterns))
            pattern_stability = 1.0 - (unique_patterns / len(patterns))
        else:
            pattern_stability = 1.0
        
        # Find dominant patterns
        pattern_counts = defaultdict(int)
        for pattern in patterns:
            pattern_counts[pattern] += 1
        
        dominant_patterns = sorted(
            pattern_counts.items(),
            key=lambda x: x[1],
            reverse=True
        )[:5]
        
        return {
            'pattern_stability': pattern_stability,
            'strategy_changes': strategy_changes,
            'dominant_patterns': [{'pattern': list(p[0]), 'count': p[1]} for p in dominant_patterns],
            'total_patterns': len(patterns)
        }
    
    def _analyze_relationship_development(
        self,
        agent_id: str,
        timespan: Optional[Tuple[int, int]]
    ) -> List[Dict]:
        """Analyze how agent relationships develop over time."""
        relationships = self.relationship_history.get(agent_id, {})
        
        if not relationships:
            return []
        
        relationship_analysis = []
        
        for other_id, trust_history in relationships.items():
            trust_values = [h['trust'] for h in trust_history]
            
            if timespan:
                start, end = timespan
                trust_values = [
                    h['trust'] for h in trust_history
                    if start <= h['timestep'] <= end
                ]
            
            if not trust_values:
                continue
            
            # Calculate relationship metrics
            initial_trust = trust_values[0] if trust_values else 0.0
            final_trust = trust_values[-1] if trust_values else 0.0
            trust_change = final_trust - initial_trust
            avg_trust = sum(trust_values) / len(trust_values) if trust_values else 0.0
            
            relationship_analysis.append({
                'other_agent_id': other_id,
                'initial_trust': initial_trust,
                'final_trust': final_trust,
                'trust_change': trust_change,
                'average_trust': avg_trust,
                'trust_trend': 'increasing' if trust_change > 0.1 else 'decreasing' if trust_change < -0.1 else 'stable'
            })
        
        return relationship_analysis
    
    def _analyze_model_refinement(self, model_snapshots: List[Dict]) -> Dict:
        """Analyze how agent model of reality refines over time."""
        if not model_snapshots:
            return {
                'model_size_change': 0,
                'knowledge_growth': 0.0,
                'refinement_rate': 0.0
            }
        
        # Compare first and last snapshot
        first_model = model_snapshots[0].get('model', {})
        last_model = model_snapshots[-1].get('model', {})
        
        first_size = len(first_model)
        last_size = len(last_model)
        model_size_change = last_size - first_size
        
        # Calculate knowledge growth (new keys)
        first_keys = set(first_model.keys())
        last_keys = set(last_model.keys())
        new_keys = last_keys - first_keys
        knowledge_growth = len(new_keys)
        
        # Calculate refinement rate (changes per timestep)
        if len(model_snapshots) > 1:
            timestep_span = model_snapshots[-1]['timestep'] - model_snapshots[0]['timestep']
            refinement_rate = knowledge_growth / max(timestep_span, 1)
        else:
            refinement_rate = 0.0
        
        return {
            'model_size_change': model_size_change,
            'knowledge_growth': knowledge_growth,
            'refinement_rate': refinement_rate,
            'new_concepts': list(new_keys)[:10]  # Top 10 new concepts
        }
    
    def get_agent_strategy_summary(self, agent_id: str) -> Dict:
        """
        Get summary of agent strategy patterns.
        
        Phase 17.3: Strategy tracking.
        """
        strategy_history = list(self.strategy_history.get(agent_id, []))
        
        if not strategy_history:
            return {
                'agent_id': agent_id,
                'strategy_count': 0,
                'current_strategy': None
            }
        
        current_strategy = strategy_history[-1] if strategy_history else None
        
        return {
            'agent_id': agent_id,
            'strategy_count': len(strategy_history),
            'current_strategy': current_strategy['actions'] if current_strategy else None,
            'recent_strategies': [s['actions'] for s in strategy_history[-5:]]
        }

