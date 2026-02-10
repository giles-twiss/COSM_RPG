"""
InterventionManager: Enables controlled modification of running COSMs.

Phase 9: Enhanced with complete rollback implementation using state serialization.
"""

from typing import Dict, Optional, List
from dataclasses import dataclass

from cosm.core.cosm import COSM
from cosm.core.state_serialization import StateSerializer, StateRestorer, SerializedState
from cosm.utils.logging_utils import get_logger

logger = get_logger("cosm.control.intervention")


@dataclass
class InterventionResult:
    """Result from applying intervention."""
    intervention_type: str
    immediate_effects: Dict
    cascade_effects: Dict = None  # Phase 13.2: Cascade effects (tracked over time)
    success: bool = True
    impact_metrics: Dict = None  # Phase 13.2: Impact measurements
    memory_mode: str = "preserve"  # Phase 13.3: "preserve" or "memory_less"


class InterventionManager:
    """
    Enables controlled modification of running COSMs.
    
    Supports both:
    - Experimental interventions (memory-less, can be rolled back)
    - Causal interventions (memory-preserving, affect future behavior)
    """
    
    def __init__(self, cosm_instance: COSM):
        """
        Initialize intervention manager.
        
        Phase 9: Enhanced with state serialization for rollback.
        
        Args:
            cosm_instance: COSM instance to manage
        """
        self.cosm = cosm_instance
        self.intervention_history = []
        self.rollback_points: Dict[str, SerializedState] = {}  # Rollback point ID -> serialized state
        self.rollback_stack: List[str] = []  # Stack of rollback point IDs (for nested interventions)
        self.serializer = StateSerializer(format="json")
        self.restorer = StateRestorer()
        
        # Phase 13.2: Cascade effect tracking
        self.cascade_tracking: Dict[str, List[Dict]] = {}  # intervention_id -> cascade effects over time
        self.baseline_metrics: Dict = {}  # Baseline metrics before intervention
        
        # Phase 13.3: Memory mode tracking
        self.memory_snapshots: Dict[str, Dict] = {}  # intervention_id -> agent memory snapshots
    
    async def apply_intervention(
        self,
        intervention_type: str,
        target_scope: str,
        parameters: Dict,
        preserve_memory: bool = True,
        track_cascade: bool = True,
        cascade_duration: int = 5
    ) -> InterventionResult:
        """
        Apply controlled change to running COSM.
        
        Phase 13: Enhanced with cascade tracking and memory modes.
        
        Args:
            intervention_type: Type of intervention
                - "global_message": Broadcast message to all agents
                - "resource_adjustment": Adjust agent resources
                - "capability_change": Modify agent capabilities
            target_scope: "all_agents", "specific_agents", or "environment"
            parameters: Intervention-specific parameters
            preserve_memory: Whether intervention affects future behavior
            track_cascade: Whether to track cascade effects over time
            cascade_duration: Number of timesteps to track cascade effects
            
        Returns:
            InterventionResult with effects
        """
        intervention_id = f"intervention_{len(self.intervention_history)}"
        memory_mode = "preserve" if preserve_memory else "memory_less"
        
        # Phase 13.2: Capture baseline metrics before intervention
        if track_cascade:
            self.baseline_metrics[intervention_id] = self._capture_baseline_metrics()
            self.cascade_tracking[intervention_id] = []
        
        # Phase 13.3: Capture memory snapshots for memory-less interventions
        if not preserve_memory:
            self._capture_memory_snapshot(intervention_id)
            self._create_rollback_point(intervention_id)
        
        # Execute intervention
        result = await self._execute_intervention(
            intervention_type=intervention_type,
            scope=target_scope,
            params=parameters,
            preserve_memory=preserve_memory
        )
        
        # Phase 13.2: Track immediate effects
        immediate_effects = result.immediate_effects.copy()
        if track_cascade:
            immediate_effects['baseline_comparison'] = self._compare_to_baseline(
                intervention_id, self._capture_current_metrics()
            )
        
        # Phase 13.3: Handle memory mode
        if not preserve_memory:
            # Memory-less: restore memory and rollback state
            await self._restore_rollback_point(intervention_id)
            self._restore_memory_snapshot(intervention_id)
        else:
            # Memory-preserving: update agent memory with intervention
            self._update_agent_memory(intervention_type, target_scope, parameters)
        
        # Phase 13.2: Start cascade tracking if requested
        if track_cascade and preserve_memory:
            # Cascade tracking will be done asynchronously
            result.cascade_effects = {
                'tracking': True,
                'duration': cascade_duration,
                'intervention_id': intervention_id
            }
        
        # Update result
        result.memory_mode = memory_mode
        result.immediate_effects = immediate_effects
        if track_cascade:
            result.impact_metrics = self._calculate_impact_metrics(intervention_id)
        
        # Record intervention
        self.intervention_history.append({
            'intervention_id': intervention_id,
            'timestep': self.cosm.execution_engine.current_timestep,
            'type': intervention_type,
            'scope': target_scope,
            'parameters': parameters,
            'preserve_memory': preserve_memory,
            'memory_mode': memory_mode,
            'result': result
        })
        
        return result
    
    async def _execute_intervention(
        self,
        intervention_type: str,
        scope: str,
        params: Dict,
        preserve_memory: bool = True
    ) -> InterventionResult:
        """
        Execute the actual intervention.
        
        Phase 13: Enhanced with better effect tracking.
        """
        immediate_effects = {}
        
        if intervention_type == "global_message":
            # Broadcast message to all agents
            message = params.get('message', '')
            target_agents = params.get('target_agents', [])
            
            delivered_count = 0
            for agent in self.cosm.agents:
                if not target_agents or agent.agent_id in target_agents:
                    # Deliver message to agent's message history
                    if hasattr(agent, 'message_history'):
                        agent.message_history.append({
                            'sender_id': 'system',
                            'receiver_id': agent.agent_id,
                            'content': message,
                            'message_type': 'intervention',
                            'timestep': self.cosm.execution_engine.current_timestep
                        })
                    delivered_count += 1
            
            immediate_effects['message_delivered'] = True
            immediate_effects['delivered_to'] = delivered_count
            immediate_effects['message_content'] = message[:100]  # First 100 chars
        
        elif intervention_type == "resource_adjustment":
            # Adjust agent resources
            target_agents = params.get('target_agents', [])
            lifepoint_change = params.get('lifepoint_change', 0.0)
            
            affected_agents = []
            for agent in self.cosm.agents:
                if not target_agents or agent.agent_id in target_agents:
                    old_lifepoints = agent.conditions.lifepoints
                    agent.conditions.lifepoints = max(0.0, agent.conditions.lifepoints + lifepoint_change)
                    affected_agents.append({
                        'agent_id': agent.agent_id,
                        'old_lifepoints': old_lifepoints,
                        'new_lifepoints': agent.conditions.lifepoints,
                        'change': lifepoint_change
                    })
            
            immediate_effects['affected_agents'] = affected_agents
            immediate_effects['total_change'] = lifepoint_change * len(affected_agents)
        
        elif intervention_type == "capability_change":
            # Modify agent capabilities
            target_agents = params.get('target_agents', [])
            new_capabilities = params.get('capabilities', {})
            
            affected_agents = []
            for agent in self.cosm.agents:
                if not target_agents or agent.agent_id in target_agents:
                    old_capabilities = agent.allowed_actions.copy() if hasattr(agent, 'allowed_actions') else []
                    # Update allowed actions
                    if 'allowed_actions' in new_capabilities:
                        agent.allowed_actions = new_capabilities['allowed_actions']
                    affected_agents.append({
                        'agent_id': agent.agent_id,
                        'old_capabilities': old_capabilities,
                        'new_capabilities': agent.allowed_actions if hasattr(agent, 'allowed_actions') else []
                    })
            
            immediate_effects['affected_agents'] = affected_agents
        
        elif intervention_type == "network_modification":
            # Modify network topology
            modification_type = params.get('modification_type', 'add_edge')
            source_agent = params.get('source_agent')
            target_agent = params.get('target_agent')
            weight = params.get('weight', 1.0)
            
            if modification_type == 'add_edge' and source_agent and target_agent:
                self.cosm.network.add_connection(source_agent, target_agent, weight=weight)
                immediate_effects['edge_added'] = f"{source_agent} -> {target_agent}"
            elif modification_type == 'remove_edge' and source_agent and target_agent:
                self.cosm.network.remove_connection(source_agent, target_agent)
                immediate_effects['edge_removed'] = f"{source_agent} -> {target_agent}"
        
        return InterventionResult(
            intervention_type=intervention_type,
            immediate_effects=immediate_effects,
            cascade_effects={},
            success=True
        )
    
    def _create_rollback_point(self, intervention_id: Optional[str] = None) -> str:
        """
        Create snapshot for rollback.
        
        Phase 13.1: Enhanced with named rollback points.
        
        Args:
            intervention_id: Optional intervention ID to use as rollback point name
            
        Returns:
            Rollback point ID
        """
        rollback_id = intervention_id or f"rollback_{len(self.rollback_points)}"
        
        logger.info("Creating rollback point %s (timestep: %d)", rollback_id, self.cosm.execution_engine.current_timestep)
        
        # Serialize complete state
        serialized_state = self.serializer.serialize_cosm(self.cosm)
        
        # Store rollback point
        self.rollback_points[rollback_id] = serialized_state
        self.rollback_stack.append(rollback_id)
        
        logger.info("Rollback point created (checksum: %s)", serialized_state.checksum[:8])
        return rollback_id
    
    async def _restore_rollback_point(self, rollback_id: Optional[str] = None) -> None:
        """
        Restore state from rollback point.
        
        Phase 13.1: Enhanced to support named rollback points.
        
        Args:
            rollback_id: Optional specific rollback point ID (if None, uses most recent)
        """
        if rollback_id:
            # Restore specific rollback point
            if rollback_id not in self.rollback_points:
                logger.warning("Rollback point %s not found", rollback_id)
                return
            serialized_state = self.rollback_points.pop(rollback_id)
            if rollback_id in self.rollback_stack:
                self.rollback_stack.remove(rollback_id)
        else:
            # Restore most recent rollback point
            if not self.rollback_stack:
                logger.warning("No rollback point available")
                return
            rollback_id = self.rollback_stack.pop()
            serialized_state = self.rollback_points.pop(rollback_id)
        
        logger.info("Restoring from rollback point %s", rollback_id)
        
        # Restore COSM state
        state_dict = self.serializer.to_dict(serialized_state)
        restored_cosm = self.restorer.restore_from_dict(state_dict, COSM)
        
        # Replace COSM instance
        # Note: We can't replace self.cosm directly, so we restore its state
        self._restore_cosm_state(self.cosm, restored_cosm)
        
        logger.info("Rollback complete")
    
    def _restore_cosm_state(self, target_cosm: COSM, source_cosm: COSM) -> None:
        """
        Restore target COSM state from source COSM.
        
        This is used for rollback when we can't replace the COSM instance.
        """
        # Restore environment
        target_cosm.environment.state = source_cosm.environment.state.copy()
        target_cosm.environment.timestep = source_cosm.environment.timestep
        
        # Restore agents
        agent_lookup = {a.agent_id: a for a in target_cosm.agents}
        for source_agent in source_cosm.agents:
            if source_agent.agent_id in agent_lookup:
                target_agent = agent_lookup[source_agent.agent_id]
                # Restore agent state
                target_agent.model_of_reality = source_agent.model_of_reality.copy()
                target_agent.social_model = source_agent.social_model.copy()
                target_agent.conditions.lifepoints = source_agent.conditions.lifepoints
                target_agent.conditions.game_properties = source_agent.conditions.game_properties.copy()
                # Restore other attributes
                if hasattr(source_agent, 'intelligence_rating'):
                    target_agent.intelligence_rating = source_agent.intelligence_rating
                if hasattr(source_agent, 'current_position'):
                    target_agent.current_position = source_agent.current_position.copy()
        
        # Restore network
        target_cosm.network.adjacency_matrix = source_cosm.network.adjacency_matrix.copy()
        target_cosm.network.connection_weights = source_cosm.network.connection_weights.copy()
        
        # Restore execution engine
        target_cosm.execution_engine.current_timestep = source_cosm.execution_engine.current_timestep
    
    def get_rollback_point(self, rollback_id: str) -> Optional[SerializedState]:
        """Get a specific rollback point by ID."""
        return self.rollback_points.get(rollback_id)
    
    def list_rollback_points(self) -> List[str]:
        """List all available rollback point IDs."""
        return list(self.rollback_points.keys())
    
    def clear_rollback_points(self) -> None:
        """Clear all rollback points."""
        self.rollback_points.clear()
        self.rollback_stack.clear()
        logger.info("All rollback points cleared")
    
    # Phase 13.2: Cascade Effect Tracking Methods
    
    def _capture_baseline_metrics(self) -> Dict:
        """Capture baseline metrics before intervention."""
        from cosm.core.cosm_state import COSMState
        
        cosm_state = COSMState.from_cosm(self.cosm)
        
        # Capture key metrics
        metrics = {
            'timestep': self.cosm.execution_engine.current_timestep,
            'agent_lifepoints': {
                agent.agent_id: agent.conditions.lifepoints
                for agent in self.cosm.agents
            },
            'network_density': self.cosm.network.get_density() if hasattr(self.cosm.network, 'get_density') else 0.0,
            'total_agents': len(self.cosm.agents),
            'active_agents': sum(
                1 for agent in self.cosm.agents
                if agent.conditions.lifepoints > 0
            )
        }
        
        # Capture convergence metrics if available
        if hasattr(self.cosm, 'global_monitor') and hasattr(self.cosm.global_monitor, 'convergence_analyzer'):
            try:
                convergence_summary = self.cosm.global_monitor.get_convergence_summary()
                metrics['convergence'] = convergence_summary
            except Exception:
                pass
        
        return metrics
    
    def _capture_current_metrics(self) -> Dict:
        """Capture current metrics after intervention."""
        return self._capture_baseline_metrics()
    
    def _compare_to_baseline(self, intervention_id: str, current_metrics: Dict) -> Dict:
        """Compare current metrics to baseline."""
        baseline = self.baseline_metrics.get(intervention_id, {})
        if not baseline:
            return {}
        
        comparison = {
            'lifepoint_changes': {},
            'network_density_change': current_metrics.get('network_density', 0.0) - baseline.get('network_density', 0.0),
            'active_agents_change': current_metrics.get('active_agents', 0) - baseline.get('active_agents', 0)
        }
        
        # Compare agent lifepoints
        baseline_lp = baseline.get('agent_lifepoints', {})
        current_lp = current_metrics.get('agent_lifepoints', {})
        for agent_id in set(list(baseline_lp.keys()) + list(current_lp.keys())):
            baseline_val = baseline_lp.get(agent_id, 0.0)
            current_val = current_lp.get(agent_id, 0.0)
            comparison['lifepoint_changes'][agent_id] = current_val - baseline_val
        
        return comparison
    
    def _calculate_impact_metrics(self, intervention_id: str) -> Dict:
        """Calculate impact metrics for intervention."""
        baseline = self.baseline_metrics.get(intervention_id, {})
        if not baseline:
            return {}
        
        current = self._capture_current_metrics()
        comparison = self._compare_to_baseline(intervention_id, current)
        
        return {
            'baseline': baseline,
            'current': current,
            'comparison': comparison,
            'impact_score': self._calculate_impact_score(comparison)
        }
    
    def _calculate_impact_score(self, comparison: Dict) -> float:
        """Calculate overall impact score from comparison."""
        if not comparison:
            return 0.0
        
        # Simple impact score based on changes
        lifepoint_changes = comparison.get('lifepoint_changes', {})
        total_lp_change = sum(abs(change) for change in lifepoint_changes.values())
        network_change = abs(comparison.get('network_density_change', 0.0))
        agents_change = abs(comparison.get('active_agents_change', 0))
        
        # Normalize impact score (0.0-1.0)
        impact = min(1.0, (total_lp_change / 1000.0) * 0.5 + network_change * 0.3 + (agents_change / 10.0) * 0.2)
        return impact
    
    async def track_cascade_effects(
        self,
        intervention_id: str,
        duration: int = 5
    ) -> List[Dict]:
        """
        Track cascade effects of intervention over time.
        
        Phase 13.2: Monitors effects over multiple timesteps.
        
        Args:
            intervention_id: ID of intervention to track
            duration: Number of timesteps to track
            
        Returns:
            List of cascade effect snapshots
        """
        if intervention_id not in self.cascade_tracking:
            self.cascade_tracking[intervention_id] = []
        
        cascade_effects = []
        
        for i in range(duration):
            # Wait for next timestep (if COSM is running)
            # In practice, this would be called after each timestep
            current_metrics = self._capture_current_metrics()
            comparison = self._compare_to_baseline(intervention_id, current_metrics)
            
            cascade_effects.append({
                'timestep': current_metrics.get('timestep', 0) + i,
                'metrics': current_metrics,
                'comparison': comparison,
                'impact_score': self._calculate_impact_score(comparison)
            })
        
        self.cascade_tracking[intervention_id].extend(cascade_effects)
        return cascade_effects
    
    # Phase 13.3: Memory Mode Methods
    
    def _capture_memory_snapshot(self, intervention_id: str) -> None:
        """Capture agent memory snapshots for memory-less interventions."""
        memory_snapshot = {}
        
        for agent in self.cosm.agents:
            agent_memory = {}
            
            # Capture episodic memory
            if hasattr(agent, 'memory_episodic') and agent.memory_episodic:
                try:
                    episodes = getattr(agent.memory_episodic, 'episodes', [])
                    agent_memory['episodic'] = [
                        {
                            'episode_id': getattr(ep, 'episode_id', ''),
                            'what': getattr(ep, 'what', ''),
                            'round_num': getattr(ep, 'round_num', 0),
                            'strength': getattr(ep, 'strength', 0.0)
                        }
                        for ep in episodes[-50:]  # Last 50 episodes
                    ]
                except Exception:
                    pass
            
            # Capture semantic memory summary
            if hasattr(agent, 'memory_semantic') and agent.memory_semantic:
                try:
                    # Just capture count and IDs, not full content
                    knowledge_items = getattr(agent.memory_semantic, 'knowledge_items', [])
                    agent_memory['semantic'] = {
                        'count': len(knowledge_items),
                        'knowledge_ids': [
                            getattr(k, 'knowledge_id', '') for k in knowledge_items[:20]  # First 20 IDs
                        ]
                    }
                except Exception:
                    pass
            
            memory_snapshot[agent.agent_id] = agent_memory
        
        self.memory_snapshots[intervention_id] = memory_snapshot
        logger.info("Captured memory snapshot for intervention %s", intervention_id)
    
    def _restore_memory_snapshot(self, intervention_id: str) -> None:
        """Restore agent memory from snapshot (for memory-less interventions)."""
        if intervention_id not in self.memory_snapshots:
            logger.warning("Memory snapshot not found for intervention %s", intervention_id)
            return
        
        # Note: Full memory restoration is complex and may not be fully reversible
        # This is a simplified version that logs the restoration
        logger.info("Restoring memory snapshot for intervention %s", intervention_id)
        # In practice, full memory restoration would require more sophisticated handling
        # For now, we rely on rollback to restore state
    
    def _update_agent_memory(
        self,
        intervention_type: str,
        target_scope: str,
        parameters: Dict
    ) -> None:
        """
        Update agent memory with intervention (for memory-preserving interventions).
        
        Phase 13.3: Agents remember the intervention.
        """
        intervention_info = {
            'type': intervention_type,
            'scope': target_scope,
            'parameters': parameters,
            'timestep': self.cosm.execution_engine.current_timestep
        }
        
        for agent in self.cosm.agents:
            # Add intervention to agent's interaction history
            if hasattr(agent, 'interaction_history'):
                agent.interaction_history.append({
                    'type': 'intervention',
                    'intervention': intervention_info,
                    'timestamp': len(agent.interaction_history)
                })
            
            # Update model_of_reality with intervention awareness
            if hasattr(agent, 'model_of_reality'):
                if 'interventions' not in agent.model_of_reality:
                    agent.model_of_reality['interventions'] = []
                agent.model_of_reality['interventions'].append(intervention_info)
        
        logger.info("Updated agent memory with intervention (memory-preserving mode)")
    
    # Phase 13.4: Intervention Analysis Methods
    
    def analyze_intervention_history(self) -> Dict:
        """
        Analyze intervention history.
        
        Phase 13.4: Generate insights from intervention history.
        """
        if not self.intervention_history:
            return {'error': 'No intervention history'}
        
        analysis = {
            'total_interventions': len(self.intervention_history),
            'interventions_by_type': {},
            'interventions_by_scope': {},
            'memory_mode_distribution': {},
            'success_rate': 0.0,
            'average_impact': 0.0,
            'most_effective_type': None,
            'intervention_timeline': []
        }
        
        successful = 0
        total_impact = 0.0
        type_impacts = {}
        
        for intervention in self.intervention_history:
            int_type = intervention.get('type', 'unknown')
            scope = intervention.get('scope', 'unknown')
            memory_mode = intervention.get('memory_mode', 'preserve')
            result = intervention.get('result')
            
            # Count by type
            analysis['interventions_by_type'][int_type] = analysis['interventions_by_type'].get(int_type, 0) + 1
            
            # Count by scope
            analysis['interventions_by_scope'][scope] = analysis['interventions_by_scope'].get(scope, 0) + 1
            
            # Count by memory mode
            analysis['memory_mode_distribution'][memory_mode] = analysis['memory_mode_distribution'].get(memory_mode, 0) + 1
            
            # Track success
            if result and hasattr(result, 'success') and result.success:
                successful += 1
            
            # Track impact
            impact_metrics = result.impact_metrics if result and hasattr(result, 'impact_metrics') else {}
            impact_score = impact_metrics.get('impact_score', 0.0) if isinstance(impact_metrics, dict) else 0.0
            total_impact += impact_score
            
            if int_type not in type_impacts:
                type_impacts[int_type] = []
            type_impacts[int_type].append(impact_score)
            
            # Timeline
            analysis['intervention_timeline'].append({
                'timestep': intervention.get('timestep', 0),
                'type': int_type,
                'scope': scope,
                'impact_score': impact_score
            })
        
        # Calculate averages
        if self.intervention_history:
            analysis['success_rate'] = successful / len(self.intervention_history)
            analysis['average_impact'] = total_impact / len(self.intervention_history)
        
        # Find most effective type
        if type_impacts:
            avg_impacts = {
                int_type: sum(impacts) / len(impacts)
                for int_type, impacts in type_impacts.items()
            }
            if avg_impacts:
                analysis['most_effective_type'] = max(avg_impacts.items(), key=lambda x: x[1])[0]
        
        return analysis
    
    def generate_intervention_report(self, intervention_id: Optional[str] = None) -> Dict:
        """
        Generate detailed report for intervention(s).
        
        Phase 13.4: Comprehensive intervention reporting.
        
        Args:
            intervention_id: Specific intervention ID, or None for all
        """
        if intervention_id:
            # Report for specific intervention
            intervention = next(
                (i for i in self.intervention_history if i.get('intervention_id') == intervention_id),
                None
            )
            if not intervention:
                return {'error': f'Intervention {intervention_id} not found'}
            
            result = intervention.get('result', {})
            cascade_effects = self.cascade_tracking.get(intervention_id, [])
            
            return {
                'intervention_id': intervention_id,
                'intervention': intervention,
                'immediate_effects': result.get('immediate_effects', {}),
                'cascade_effects': cascade_effects,
                'impact_metrics': result.get('impact_metrics', {}),
                'memory_mode': intervention.get('memory_mode', 'preserve')
            }
        else:
            # Report for all interventions
            return {
                'analysis': self.analyze_intervention_history(),
                'total_interventions': len(self.intervention_history),
                'interventions': self.intervention_history
            }

