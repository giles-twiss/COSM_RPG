"""
GlobalMonitor: Tracks population-level metrics and emergence patterns.

Phase 11: Enhanced with convergence tracking and analysis.
Phase 17: Enhanced with emergence detection, alert system, and event logging.
"""

from typing import Dict, List, Optional, Callable
from dataclasses import dataclass, field
from collections import deque

from cosm.core.cosm_state import COSMState
from cosm.analysis.convergence import ConvergenceAnalyzer, ConvergenceResult
from cosm.monitoring.event_log import EventLog, Event
from cosm.utils.logging_utils import get_logger

logger = get_logger("cosm.monitoring.global_monitor")


@dataclass
class MonitoringReport:
    """Report from global monitoring."""
    timestep: int
    population_metrics: Dict
    network_metrics: Dict
    intelligence_metrics: Dict = field(default_factory=dict)
    emergence_metrics: Dict = field(default_factory=dict)
    convergence_metrics: Dict = field(default_factory=dict)  # Phase 11: Convergence tracking
    alerts: List[Dict] = field(default_factory=list)


class GlobalMonitor:
    """
    Tracks population-level metrics and emergence patterns.
    
    Provides real-time analysis of collective behavior and enables detection
    of significant events or pattern changes.
    """
    
    def __init__(self, metrics_config: Dict = None):
        """
        Initialize global monitor.
        
        Phase 11: Enhanced with convergence analyzer.
        
        Args:
            metrics_config: Configuration for monitoring
        """
        if metrics_config is None:
            metrics_config = {}
        
        self.metrics_config = metrics_config
        self.alert_conditions = metrics_config.get('alerts', {})
        
        # Phase 17.4: Initialize event log
        self.event_log = EventLog(max_events=metrics_config.get('max_events', 10000))
        
        # Phase 17.2: Alert system configuration
        self.alert_history: deque = deque(maxlen=metrics_config.get('max_alert_history', 1000))
        self.alert_callbacks: List[Callable[[Dict], None]] = []
        self.alert_enabled = metrics_config.get('alerts', {}).get('enabled', True)
        
        # Phase 17.1: Emergence detection configuration
        emergence_config = metrics_config.get('emergence', {})
        self.emergence_enabled = emergence_config.get('enabled', True)
        self.emergence_history: deque = deque(maxlen=100)  # Track recent emergence metrics
        self.phase_transitions: List[Dict] = []
        
        # Phase 11: Initialize convergence analyzer
        convergence_config = metrics_config.get('convergence', {})
        self.convergence_analyzer = ConvergenceAnalyzer(
            knowledge_threshold=convergence_config.get('knowledge_threshold', 0.8),
            strategy_threshold=convergence_config.get('strategy_threshold', 0.7),
            output_threshold=convergence_config.get('output_threshold', 0.9),
            overall_threshold=convergence_config.get('overall_threshold', 0.75),
            stability_window=convergence_config.get('stability_window', 3),
            convergence_rate_threshold=convergence_config.get('convergence_rate_threshold', 0.01)
        )
        self.convergence_enabled = convergence_config.get('enabled', True)
    
    def process_timestep(self, cosm_state: COSMState) -> MonitoringReport:
        """
        Generate comprehensive system analysis.
        
        Args:
            cosm_state: Current COSM state
            
        Returns:
            MonitoringReport with all metrics
        """
        # Analyze population
        population_stats = self._analyze_population(cosm_state)
        
        # Analyze network
        network_stats = self._analyze_network(cosm_state)
        
        # Analyze intelligence (research focus)
        intelligence_stats = self._analyze_intelligence(cosm_state)
        
        # Detect emergence patterns
        emergence_patterns = self._detect_emergence(cosm_state)
        
        # Phase 11: Track convergence
        convergence_metrics = self._analyze_convergence(cosm_state)
        
        # Check for alerts
        # Add timestep to population_stats for alert checking
        population_stats['_timestep'] = cosm_state.timestep
        alerts = self._check_alert_conditions(
            population_stats,
            network_stats,
            intelligence_stats,
            emergence_patterns,
            convergence_metrics
        )
        
        return MonitoringReport(
            timestep=cosm_state.timestep,
            population_metrics=population_stats,
            network_metrics=network_stats,
            intelligence_metrics=intelligence_stats,
            emergence_metrics=emergence_patterns,
            convergence_metrics=convergence_metrics,
            alerts=alerts
        )
    
    def _analyze_population(self, cosm_state: COSMState) -> Dict:
        """Analyze population-level metrics."""
        agent_states = cosm_state.agent_states
        
        if not agent_states:
            return {
                'active_agents': 0,
                'total_agents': 0,
                'lifepoint_gini': 0.0,
                'average_lifepoints': 0.0,
                'strategy_clusters': []
            }
        
        # Active agents
        active_agents = sum(
            1 for state in agent_states.values()
            if state.get('conditions', {}).get('lifepoints', 0) > 0
        )
        
        # Lifepoint distribution
        lifepoints = [
            state.get('conditions', {}).get('lifepoints', 0)
            for state in agent_states.values()
        ]
        
        average_lifepoints = sum(lifepoints) / len(lifepoints) if lifepoints else 0.0
        
        # Gini coefficient (inequality measure)
        lifepoint_gini = self._calculate_gini(lifepoints)
        
        return {
            'active_agents': active_agents,
            'total_agents': len(agent_states),
            'lifepoint_gini': lifepoint_gini,
            'average_lifepoints': average_lifepoints,
            'strategy_clusters': []  # TODO: Implement clustering
        }
    
    def _analyze_network(self, cosm_state: COSMState) -> Dict:
        """Analyze network metrics."""
        network_metrics = cosm_state.network_metrics
        
        return {
            'trust_network_density': network_metrics.get('density', 0.0),
            'information_flow_rate': network_metrics.get('message_volume', 0),
            'average_trust': network_metrics.get('average_trust', 0.0),
            'community_structure': network_metrics.get('communities', [])
        }
    
    def _analyze_intelligence(self, cosm_state: COSMState) -> Dict:
        """Analyze intelligence progression (research focus)."""
        agent_states = cosm_state.agent_states
        
        if not agent_states:
            return {
                'average_intelligence': 0.0,
                'intelligence_delta': 0.0,
                'learning_rate': 0.0,
                'convergence': 0.0
            }
        
        # Intelligence scores
        intelligence_scores = [
            state.get('intelligence_rating', 0.0)
            for state in agent_states.values()
        ]
        
        average_intelligence = sum(intelligence_scores) / len(intelligence_scores)
        
        # Calculate variance (convergence measure)
        if len(intelligence_scores) > 1:
            variance = sum(
                (score - average_intelligence) ** 2
                for score in intelligence_scores
            ) / len(intelligence_scores)
            convergence = 1.0 / (1.0 + variance)  # Higher variance = lower convergence
        else:
            convergence = 1.0
        
        return {
            'average_intelligence': average_intelligence,
            'intelligence_delta': 0.0,  # TODO: Track deltas over time
            'learning_rate': 0.0,  # TODO: Calculate learning rate
            'convergence': convergence
        }
    
    def _detect_emergence(self, cosm_state: COSMState) -> Dict:
        """
        Detect emergence patterns and phase transitions.
        
        Phase 17.1: Implements emergence pattern detection.
        """
        if not self.emergence_enabled:
            return {
                'enabled': False
            }
        
        agent_states = cosm_state.agent_states
        if not agent_states:
            return {
                'enabled': True,
                'knowledge_convergence': 0.0,
                'cooperation_index': 0.0,
                'innovation_rate': 0.0,
                'phase_transition': False
            }
        
        # Calculate knowledge convergence (similarity of agent models)
        knowledge_convergence = self._calculate_knowledge_convergence(agent_states)
        
        # Calculate cooperation index (based on network trust and support actions)
        cooperation_index = self._calculate_cooperation_index(cosm_state)
        
        # Calculate innovation rate (new solutions/strategies emerging)
        innovation_rate = self._calculate_innovation_rate(cosm_state)
        
        # Detect phase transitions
        current_metrics = {
            'knowledge_convergence': knowledge_convergence,
            'cooperation_index': cooperation_index,
            'innovation_rate': innovation_rate
        }
        
        phase_transition = self._detect_phase_transition(current_metrics, cosm_state.timestep)
        
        # Store in history
        self.emergence_history.append({
            'timestep': cosm_state.timestep,
            'metrics': current_metrics
        })
        
        # Log emergence events
        if phase_transition:
            self.event_log.log_event(
                event_type="phase_transition",
                timestep=cosm_state.timestep,
                severity="info",
                data=current_metrics,
                description=f"Phase transition detected at timestep {cosm_state.timestep}",
                tags={"emergence", "phase_transition"}
            )
        
        return {
            'enabled': True,
            'knowledge_convergence': knowledge_convergence,
            'cooperation_index': cooperation_index,
            'innovation_rate': innovation_rate,
            'phase_transition': phase_transition,
            'phase_transition_type': phase_transition.get('type') if phase_transition else None
        }
    
    def _calculate_knowledge_convergence(self, agent_states: Dict[str, Dict]) -> float:
        """Calculate knowledge convergence (similarity of agent models)."""
        if len(agent_states) < 2:
            return 1.0
        
        # Extract model_of_reality from each agent
        models = []
        for state in agent_states.values():
            model = state.get('model_of_reality', {})
            if model:
                models.append(model)
        
        if len(models) < 2:
            return 0.0
        
        # Calculate pairwise similarity
        similarities = []
        for i in range(len(models)):
            for j in range(i + 1, len(models)):
                similarity = self._model_similarity(models[i], models[j])
                similarities.append(similarity)
        
        return sum(similarities) / len(similarities) if similarities else 0.0
    
    def _model_similarity(self, model1: Dict, model2: Dict) -> float:
        """Calculate similarity between two agent models."""
        if not model1 or not model2:
            return 0.0
        
        # Get shared keys
        keys1 = set(model1.keys())
        keys2 = set(model2.keys())
        shared_keys = keys1.intersection(keys2)
        
        if not shared_keys:
            return 0.0
        
        # Calculate value similarity for shared keys
        similarities = []
        for key in shared_keys:
            val1 = model1[key]
            val2 = model2[key]
            
            if isinstance(val1, (int, float)) and isinstance(val2, (int, float)):
                # Numeric similarity
                if val1 == 0 and val2 == 0:
                    similarity = 1.0
                else:
                    diff = abs(val1 - val2)
                    max_val = max(abs(val1), abs(val2), 1.0)
                    similarity = 1.0 - (diff / max_val)
            elif val1 == val2:
                similarity = 1.0
            else:
                similarity = 0.0
            
            similarities.append(similarity)
        
        return sum(similarities) / len(similarities) if similarities else 0.0
    
    def _calculate_cooperation_index(self, cosm_state: COSMState) -> float:
        """Calculate cooperation index based on network trust and interactions."""
        network_metrics = cosm_state.network_metrics
        average_trust = network_metrics.get('average_trust', 0.0)
        
        # Count support/cooperation actions from agent states
        agent_states = cosm_state.agent_states
        cooperation_count = 0
        total_actions = 0
        
        for state in agent_states.values():
            history = state.get('interaction_history', [])
            for interaction in history:
                action_type = interaction.get('action_type', '')
                if action_type in ['support', 'synthesize']:
                    cooperation_count += 1
                total_actions += 1
        
        cooperation_ratio = cooperation_count / total_actions if total_actions > 0 else 0.0
        
        # Combine trust and cooperation actions
        cooperation_index = (average_trust * 0.6 + cooperation_ratio * 0.4)
        
        return cooperation_index
    
    def _calculate_innovation_rate(self, cosm_state: COSMState) -> float:
        """Calculate innovation rate (new solutions/strategies)."""
        # Simple implementation: track unique action patterns
        agent_states = cosm_state.agent_states
        
        if not agent_states:
            return 0.0
        
        # Count unique action sequences in recent history
        unique_patterns = set()
        for state in agent_states.values():
            history = state.get('interaction_history', [])
            if len(history) >= 3:
                # Get last 3 actions as pattern
                pattern = tuple(
                    h.get('action_type', '') 
                    for h in history[-3:]
                )
                unique_patterns.add(pattern)
        
        # Innovation rate is ratio of unique patterns to agents
        innovation_rate = len(unique_patterns) / len(agent_states) if agent_states else 0.0
        
        return min(innovation_rate, 1.0)  # Cap at 1.0
    
    def _detect_phase_transition(self, current_metrics: Dict, timestep: int) -> Optional[Dict]:
        """Detect phase transitions based on metric changes."""
        if len(self.emergence_history) < 2:
            return None
        
        # Get previous metrics
        prev_metrics = self.emergence_history[-2]['metrics']
        
        # Calculate changes
        knowledge_delta = current_metrics['knowledge_convergence'] - prev_metrics.get('knowledge_convergence', 0.0)
        cooperation_delta = current_metrics['cooperation_index'] - prev_metrics.get('cooperation_index', 0.0)
        innovation_delta = current_metrics['innovation_rate'] - prev_metrics.get('innovation_rate', 0.0)
        
        # Detect significant changes (thresholds)
        transition_threshold = 0.2
        
        if abs(knowledge_delta) > transition_threshold:
            transition_type = "knowledge_convergence" if knowledge_delta > 0 else "knowledge_divergence"
            self.phase_transitions.append({
                'timestep': timestep,
                'type': transition_type,
                'metrics': current_metrics,
                'delta': knowledge_delta
            })
            return {
                'type': transition_type,
                'delta': knowledge_delta,
                'metric': 'knowledge_convergence'
            }
        
        if abs(cooperation_delta) > transition_threshold:
            transition_type = "cooperation_increase" if cooperation_delta > 0 else "cooperation_decrease"
            self.phase_transitions.append({
                'timestep': timestep,
                'type': transition_type,
                'metrics': current_metrics,
                'delta': cooperation_delta
            })
            return {
                'type': transition_type,
                'delta': cooperation_delta,
                'metric': 'cooperation_index'
            }
        
        return None
    
    def _analyze_convergence(self, cosm_state: COSMState) -> Dict:
        """
        Analyze convergence metrics.
        
        Phase 11: Tracks convergence using ConvergenceAnalyzer.
        """
        if not self.convergence_enabled:
            return {
                'enabled': False
            }
        
        try:
            # Calculate convergence metrics
            metrics = self.convergence_analyzer.calculate_metrics(cosm_state)
            
            # Detect convergence
            result = self.convergence_analyzer.detect_convergence(cosm_state, use_stability=True)
            
            return {
                'enabled': True,
                'converged': result.converged,
                'convergence_type': result.convergence_type,
                'confidence': result.confidence,
                'knowledge_convergence': metrics.knowledge_convergence,
                'strategy_convergence': metrics.strategy_convergence,
                'output_convergence': metrics.output_convergence,
                'overall_convergence': metrics.overall_convergence,
                'convergence_rate': metrics.convergence_rate,
                'stable': result.stable,
                'rate_met': result.rate_met,
                'thresholds_met': result.threshold_met
            }
        except Exception as e:
            # Log error but don't fail monitoring
            from cosm.utils.logging_utils import get_logger
            logger = get_logger("cosm.monitoring.global_monitor")
            logger.warning("Error analyzing convergence: %s", e)
            return {
                'enabled': True,
                'error': str(e)
            }
    
    def get_convergence_summary(self) -> Dict:
        """
        Get convergence analysis summary.
        
        Phase 11: Returns summary of convergence tracking.
        """
        if not self.convergence_enabled:
            return {'enabled': False}
        
        return self.convergence_analyzer.get_convergence_summary()
    
    def get_convergence_events(self) -> List[Dict]:
        """
        Get convergence events.
        
        Phase 11: Returns list of convergence events.
        """
        if not self.convergence_enabled:
            return []
        
        events = self.convergence_analyzer.get_convergence_events()
        return [
            {
                'timestep': e.timestep,
                'event_type': e.event_type,
                'convergence_type': e.convergence_type,
                'timestamp': e.timestamp,
                'metrics': {
                    'overall': e.metrics.overall_convergence,
                    'knowledge': e.metrics.knowledge_convergence,
                    'strategy': e.metrics.strategy_convergence,
                    'output': e.metrics.output_convergence
                }
            }
            for e in events
        ]
    
    def _check_alert_conditions(
        self,
        population_stats: Dict,
        network_stats: Dict,
        intelligence_stats: Dict,
        emergence_patterns: Dict,
        convergence_metrics: Dict
    ) -> List[Dict]:
        """
        Check for alert conditions.
        
        Phase 17.2: Enhanced alert system with configurable conditions and notifications.
        """
        if not self.alert_enabled:
            return []
        
        alerts = []
        timestep = population_stats.get('_timestep', 0)  # Will be set by caller
        
        # Check population alerts
        min_agents = self.alert_conditions.get('min_agents', 1)
        if population_stats.get('active_agents', 0) < min_agents:
            alert = {
                'type': 'population',
                'message': f"Only {population_stats.get('active_agents')} agents remaining (threshold: {min_agents})",
                'severity': 'high',
                'value': population_stats.get('active_agents', 0),
                'threshold': min_agents
            }
            alerts.append(alert)
            self._notify_alert(alert)
        
        # Check intelligence alerts
        min_intelligence = self.alert_conditions.get('min_intelligence', 0.0)
        avg_intelligence = intelligence_stats.get('average_intelligence', 0.0)
        if avg_intelligence < min_intelligence:
            alert = {
                'type': 'intelligence',
                'message': f"Average intelligence {avg_intelligence:.3f} below threshold {min_intelligence:.3f}",
                'severity': 'medium',
                'value': avg_intelligence,
                'threshold': min_intelligence
            }
            alerts.append(alert)
            self._notify_alert(alert)
        
        # Check network alerts
        min_trust = self.alert_conditions.get('min_trust', 0.0)
        avg_trust = network_stats.get('average_trust', 0.0)
        if avg_trust < min_trust:
            alert = {
                'type': 'network',
                'message': f"Average trust {avg_trust:.3f} below threshold {min_trust:.3f}",
                'severity': 'medium',
                'value': avg_trust,
                'threshold': min_trust
            }
            alerts.append(alert)
            self._notify_alert(alert)
        
        # Check emergence alerts
        if emergence_patterns.get('enabled'):
            min_cooperation = self.alert_conditions.get('min_cooperation', 0.0)
            cooperation = emergence_patterns.get('cooperation_index', 0.0)
            if cooperation < min_cooperation:
                alert = {
                    'type': 'emergence',
                    'message': f"Cooperation index {cooperation:.3f} below threshold {min_cooperation:.3f}",
                    'severity': 'medium',
                    'value': cooperation,
                    'threshold': min_cooperation
                }
                alerts.append(alert)
                self._notify_alert(alert)
        
        # Phase 11: Check convergence alerts
        if convergence_metrics.get('enabled') and convergence_metrics.get('converged'):
            alert = {
                'type': 'convergence',
                'message': f"System converged (type: {convergence_metrics.get('convergence_type')})",
                'severity': 'info',
                'convergence_type': convergence_metrics.get('convergence_type'),
                'confidence': convergence_metrics.get('confidence', 0.0)
            }
            alerts.append(alert)
            self._notify_alert(alert)
        
        # Phase 17.1: Check emergence phase transition alerts
        if emergence_patterns.get('phase_transition'):
            transition = emergence_patterns.get('phase_transition_type')
            alert = {
                'type': 'phase_transition',
                'message': f"Phase transition detected: {transition}",
                'severity': 'info',
                'transition_type': transition
            }
            alerts.append(alert)
            self._notify_alert(alert)
        
        # Store alerts in history
        for alert in alerts:
            self.alert_history.append(alert)
            # Log to event log
            self.event_log.log_event(
                event_type=alert['type'],
                timestep=timestep,
                severity=alert['severity'],
                data=alert,
                description=alert['message'],
                tags={"alert", alert['type']}
            )
        
        return alerts
    
    def _notify_alert(self, alert: Dict) -> None:
        """
        Notify alert callbacks.
        
        Phase 17.2: Alert notification system.
        """
        for callback in self.alert_callbacks:
            try:
                callback(alert)
            except Exception as e:
                logger.warning("Alert callback error: %s", e)
    
    def register_alert_callback(self, callback: Callable[[Dict], None]) -> None:
        """
        Register a callback for alert notifications.
        
        Phase 17.2: Configurable alert notifications.
        
        Args:
            callback: Function that takes an alert dict and handles notification
        """
        self.alert_callbacks.append(callback)
    
    def get_alert_history(
        self,
        alert_type: Optional[str] = None,
        severity: Optional[str] = None,
        limit: Optional[int] = None
    ) -> List[Dict]:
        """
        Get alert history.
        
        Phase 17.2: Alert history tracking.
        
        Args:
            alert_type: Filter by alert type
            severity: Filter by severity
            limit: Maximum number of alerts to return
            
        Returns:
            List of alerts
        """
        alerts = list(self.alert_history)
        
        if alert_type:
            alerts = [a for a in alerts if a.get('type') == alert_type]
        if severity:
            alerts = [a for a in alerts if a.get('severity') == severity]
        
        if limit:
            alerts = alerts[-limit:]
        
        return alerts
    
    def _calculate_gini(self, values: List[float]) -> float:
        """Calculate Gini coefficient for inequality."""
        if not values or len(values) < 2:
            return 0.0
        
        sorted_values = sorted(values)
        n = len(sorted_values)
        total = sum(sorted_values)
        if total == 0:
            return 0.0
        cumsum = 0.0
        
        for i, value in enumerate(sorted_values):
            cumsum += (i + 1) * value
        
        return (2 * cumsum) / (n * total) - (n + 1) / n
    
    def get_emergence_report(self) -> Dict:
        """
        Generate emergence analysis report.
        
        Phase 17.1: Emergence pattern reports.
        """
        if not self.emergence_enabled:
            return {'enabled': False}
        
        return {
            'enabled': True,
            'phase_transitions': list(self.phase_transitions),
            'recent_metrics': list(self.emergence_history),
            'total_transitions': len(self.phase_transitions)
        }
    
    def get_event_log(self) -> EventLog:
        """
        Get the event log instance.
        
        Phase 17.4: Event log access.
        """
        return self.event_log

