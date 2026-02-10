"""
Convergence Analysis: Detect and measure convergence in COSM.

Phase 11: Implements convergence detection and analysis to determine when
COSM has reached valid output and measure convergence rates.
"""

from typing import Dict, List, Optional, Any
from dataclasses import dataclass, field
from collections import deque
from datetime import datetime
import statistics

from cosm.core.cosm_state import COSMState
from cosm.utils.logging_utils import get_logger

logger = get_logger("cosm.analysis.convergence")


@dataclass
class ConvergenceMetrics:
    """Convergence metrics for a single timestep."""
    timestep: int
    knowledge_convergence: float  # 0.0 (divergent) to 1.0 (converged)
    strategy_convergence: float  # 0.0 (divergent) to 1.0 (converged)
    output_convergence: float  # 0.0 (divergent) to 1.0 (converged)
    overall_convergence: float  # Weighted average
    convergence_rate: float  # Rate of change (positive = converging)
    confidence: float  # Confidence in convergence measurement (0.0 to 1.0)


@dataclass
class ConvergenceResult:
    """Result of convergence detection."""
    converged: bool
    convergence_type: str  # "knowledge", "strategy", "output", "overall"
    confidence: float
    metrics: ConvergenceMetrics
    threshold_met: Dict[str, bool]  # Which thresholds were met
    stable: bool  # Whether convergence is stable
    rate_met: bool  # Whether convergence rate threshold is met


@dataclass
class ConvergenceEvent:
    """Event in convergence history."""
    timestep: int
    event_type: str  # "converged", "diverged", "threshold_met", "rate_change"
    convergence_type: str
    metrics: ConvergenceMetrics
    timestamp: str


class ConvergenceAnalyzer:
    """
    Analyzes convergence in COSM systems.
    
    Phase 11: Tracks knowledge, strategy, and output convergence over time
    and detects when the system has converged.
    """
    
    def __init__(
        self,
        knowledge_threshold: float = 0.8,
        strategy_threshold: float = 0.7,
        output_threshold: float = 0.9,
        overall_threshold: float = 0.75,
        stability_window: int = 3,
        convergence_rate_threshold: float = 0.01,
        weights: Optional[Dict[str, float]] = None
    ):
        """
        Initialize convergence analyzer.
        
        Args:
            knowledge_threshold: Threshold for knowledge convergence (0.0-1.0)
            strategy_threshold: Threshold for strategy convergence (0.0-1.0)
            output_threshold: Threshold for output convergence (0.0-1.0)
            overall_threshold: Threshold for overall convergence (0.0-1.0)
            stability_window: Number of timesteps to check for stability
            convergence_rate_threshold: Minimum rate for convergence detection
            weights: Weights for overall convergence (default: equal)
        """
        self.knowledge_threshold = knowledge_threshold
        self.strategy_threshold = strategy_threshold
        self.output_threshold = output_threshold
        self.overall_threshold = overall_threshold
        self.stability_window = stability_window
        self.convergence_rate_threshold = convergence_rate_threshold
        
        # Weights for overall convergence
        if weights is None:
            weights = {
                'knowledge': 0.4,
                'strategy': 0.3,
                'output': 0.3
            }
        self.weights = weights
        
        # History tracking
        self.convergence_history: deque = deque(maxlen=100)  # Last 100 timesteps
        self.knowledge_history: List[float] = []
        self.strategy_history: List[float] = []
        self.output_history: List[float] = []
        
        # Event tracking
        self.convergence_events: List[ConvergenceEvent] = []
        self.last_convergence_state: Optional[bool] = None  # Track state changes
    
    def calculate_metrics(self, cosm_state: COSMState) -> ConvergenceMetrics:
        """
        Calculate convergence metrics for current state.
        
        Args:
            cosm_state: Current COSM state
            
        Returns:
            ConvergenceMetrics for this timestep
        """
        timestep = cosm_state.timestep
        
        # Calculate individual convergence metrics
        knowledge_conv = self._calculate_knowledge_convergence(cosm_state)
        strategy_conv = self._calculate_strategy_convergence(cosm_state)
        output_conv = self._calculate_output_convergence(cosm_state)
        
        # Calculate overall convergence (weighted average)
        overall_conv = (
            self.weights['knowledge'] * knowledge_conv +
            self.weights['strategy'] * strategy_conv +
            self.weights['output'] * output_conv
        )
        
        # Calculate convergence rate (change in overall convergence)
        convergence_rate = 0.0
        if len(self.convergence_history) > 0:
            prev_overall = self.convergence_history[-1].overall_convergence
            convergence_rate = overall_conv - prev_overall
        
        # Calculate confidence (based on stability and data quality)
        confidence = self._calculate_confidence(
            knowledge_conv, strategy_conv, output_conv, cosm_state
        )
        
        metrics = ConvergenceMetrics(
            timestep=timestep,
            knowledge_convergence=knowledge_conv,
            strategy_convergence=strategy_conv,
            output_convergence=output_conv,
            overall_convergence=overall_conv,
            convergence_rate=convergence_rate,
            confidence=confidence
        )
        
        # Update history
        self.convergence_history.append(metrics)
        self.knowledge_history.append(knowledge_conv)
        self.strategy_history.append(strategy_conv)
        self.output_history.append(output_conv)
        
        return metrics
    
    def _calculate_knowledge_convergence(self, cosm_state: COSMState) -> float:
        """
        Calculate knowledge convergence.
        
        Measures how similar agent models of reality are.
        Returns 0.0 (completely divergent) to 1.0 (fully converged).
        """
        agent_states = cosm_state.agent_states
        
        if len(agent_states) < 2:
            return 1.0  # Single agent is always "converged"
        
        # Extract agent models of reality
        models = []
        for state in agent_states.values():
            model = state.get('model_of_reality', {})
            if model:
                models.append(model)
        
        if len(models) < 2:
            return 0.5  # Not enough data
        
        # Calculate similarity between models
        # Simple approach: count shared keys and value similarity
        similarities = []
        for i in range(len(models)):
            for j in range(i + 1, len(models)):
                sim = self._model_similarity(models[i], models[j])
                similarities.append(sim)
        
        if not similarities:
            return 0.5
        
        # Average similarity is convergence measure
        avg_similarity = statistics.mean(similarities)
        return avg_similarity
    
    def _model_similarity(self, model1: Dict, model2: Dict) -> float:
        """
        Calculate similarity between two agent models.
        
        Returns 0.0 (completely different) to 1.0 (identical).
        """
        if not model1 and not model2:
            return 1.0
        if not model1 or not model2:
            return 0.0
        
        # Get all keys
        all_keys = set(model1.keys()) | set(model2.keys())
        if not all_keys:
            return 1.0
        
        # Compare values
        matches = 0
        total = 0
        
        for key in all_keys:
            val1 = model1.get(key)
            val2 = model2.get(key)
            
            if val1 is None or val2 is None:
                # One missing - partial match
                matches += 0.5
                total += 1
            elif isinstance(val1, (int, float)) and isinstance(val2, (int, float)):
                # Numeric comparison
                diff = abs(val1 - val2)
                max_val = max(abs(val1), abs(val2), 1.0)
                similarity = 1.0 - min(1.0, diff / max_val)
                matches += similarity
                total += 1
            elif val1 == val2:
                # Exact match
                matches += 1.0
                total += 1
            else:
                # Different values
                matches += 0.0
                total += 1
        
        return matches / total if total > 0 else 0.0
    
    def _calculate_strategy_convergence(self, cosm_state: COSMState) -> float:
        """
        Calculate strategy convergence.
        
        Measures how similar agent action patterns are.
        Returns 0.0 (divergent strategies) to 1.0 (converged strategies).
        """
        agent_states = cosm_state.agent_states
        
        if len(agent_states) < 2:
            return 1.0
        
        # Extract interaction histories (recent actions)
        action_patterns = []
        for state in agent_states.values():
            history = state.get('interaction_history', [])
            # Get recent actions (last 10)
            recent = history[-10:] if len(history) > 10 else history
            if recent:
                # Extract action types
                actions = [h.get('action_type', 'unknown') if isinstance(h, dict) else 'unknown' for h in recent]
                action_patterns.append(actions)
        
        if len(action_patterns) < 2:
            return 0.5
        
        # Calculate similarity between action patterns
        similarities = []
        for i in range(len(action_patterns)):
            for j in range(i + 1, len(action_patterns)):
                sim = self._pattern_similarity(action_patterns[i], action_patterns[j])
                similarities.append(sim)
        
        if not similarities:
            return 0.5
        
        return statistics.mean(similarities)
    
    def _pattern_similarity(self, pattern1: List[str], pattern2: List[str]) -> float:
        """Calculate similarity between two action patterns."""
        if not pattern1 and not pattern2:
            return 1.0
        if not pattern1 or not pattern2:
            return 0.0
        
        # Use longest common subsequence or simple overlap
        # Simple approach: count matching positions
        min_len = min(len(pattern1), len(pattern2))
        if min_len == 0:
            return 0.0
        
        matches = sum(1 for i in range(min_len) if pattern1[i] == pattern2[i])
        return matches / min_len
    
    def _calculate_output_convergence(self, cosm_state: COSMState) -> float:
        """
        Calculate output convergence.
        
        Measures stability of outputs/solutions over time.
        Returns 0.0 (unstable) to 1.0 (stable/converged).
        """
        # Check environment state for output indicators
        env_state = cosm_state.environment_state
        
        # Check consensus level
        consensus_level = env_state.get('consensus_level', 0.0)
        
        # Check objective progress stability
        objective_progress = env_state.get('objective_progress', 0.0)
        
        # Check if outputs are stable (using history)
        stability = 1.0
        if len(self.output_history) >= self.stability_window:
            recent = list(self.output_history[-self.stability_window:])
            if len(recent) > 1:
                variance = statistics.variance(recent) if len(recent) > 1 else 0.0
                # Lower variance = higher stability
                stability = max(0.0, 1.0 - min(1.0, variance * 10))
        
        # Combine indicators
        output_conv = (consensus_level * 0.5 + stability * 0.5)
        
        return output_conv
    
    def _calculate_confidence(
        self,
        knowledge_conv: float,
        strategy_conv: float,
        output_conv: float,
        cosm_state: COSMState
    ) -> float:
        """
        Calculate confidence in convergence measurement.
        
        Returns 0.0 (low confidence) to 1.0 (high confidence).
        """
        agent_states = cosm_state.agent_states
        
        # Confidence factors:
        # 1. Number of agents (more agents = more reliable)
        num_agents = len(agent_states)
        agent_confidence = min(1.0, num_agents / 5.0)  # Full confidence at 5+ agents
        
        # 2. Data quality (agents with models)
        models_count = sum(
            1 for state in agent_states.values()
            if state.get('model_of_reality', {})
        )
        data_quality = models_count / num_agents if num_agents > 0 else 0.0
        
        # 3. History length (more history = more reliable)
        history_confidence = min(1.0, len(self.convergence_history) / 10.0)
        
        # 4. Metric agreement (if all metrics agree, higher confidence)
        metrics = [knowledge_conv, strategy_conv, output_conv]
        if len(metrics) > 1:
            variance = statistics.variance(metrics)
            agreement = max(0.0, 1.0 - min(1.0, variance * 5))
        else:
            agreement = 1.0
        
        # Combine confidence factors
        confidence = (
            agent_confidence * 0.3 +
            data_quality * 0.3 +
            history_confidence * 0.2 +
            agreement * 0.2
        )
        
        return confidence
    
    def detect_convergence(
        self,
        cosm_state: COSMState,
        use_stability: bool = True
    ) -> ConvergenceResult:
        """
        Detect if system has converged.
        
        Args:
            cosm_state: Current COSM state
            use_stability: Whether to require stability over time
            
        Returns:
            ConvergenceResult indicating if converged and how
        """
        # Calculate current metrics
        metrics = self.calculate_metrics(cosm_state)
        
        # Check thresholds
        knowledge_met = metrics.knowledge_convergence >= self.knowledge_threshold
        strategy_met = metrics.strategy_convergence >= self.strategy_threshold
        output_met = metrics.output_convergence >= self.output_threshold
        overall_met = metrics.overall_convergence >= self.overall_threshold
        
        threshold_met = {
            'knowledge': knowledge_met,
            'strategy': strategy_met,
            'output': output_met,
            'overall': overall_met
        }
        
        # Check stability if required
        stable = True
        if use_stability and len(self.convergence_history) >= self.stability_window:
            recent = list(self.convergence_history)[-self.stability_window:]
            recent_overall = [m.overall_convergence for m in recent]
            if len(recent_overall) > 1:
                variance = statistics.variance(recent_overall)
                stable = variance < 0.01  # Low variance = stable
        
        # Check convergence rate
        rate_met = abs(metrics.convergence_rate) < self.convergence_rate_threshold
        
        # Determine convergence
        converged = False
        convergence_type = "none"
        
        if overall_met and stable and rate_met:
            converged = True
            convergence_type = "overall"
        elif output_met and stable:
            converged = True
            convergence_type = "output"
        elif knowledge_met and strategy_met and stable:
            converged = True
            convergence_type = "combined"
        elif knowledge_met and stable:
            converged = True
            convergence_type = "knowledge"
        elif strategy_met and stable:
            converged = True
            convergence_type = "strategy"
        
        # Track convergence events
        self._track_convergence_event(converged, convergence_type, metrics, threshold_met)
        
        result = ConvergenceResult(
            converged=converged,
            convergence_type=convergence_type,
            confidence=metrics.confidence,
            metrics=metrics,
            threshold_met=threshold_met,
            stable=stable,
            rate_met=rate_met
        )
        
        return result
    
    def _track_convergence_event(
        self,
        converged: bool,
        convergence_type: str,
        metrics: ConvergenceMetrics,
        threshold_met: Dict[str, bool]
    ) -> None:
        """Track convergence events for logging and analysis."""
        # Check for state change
        if self.last_convergence_state is not None:
            if self.last_convergence_state != converged:
                event_type = "converged" if converged else "diverged"
                event = ConvergenceEvent(
                    timestep=metrics.timestep,
                    event_type=event_type,
                    convergence_type=convergence_type,
                    metrics=metrics,
                    timestamp=datetime.utcnow().isoformat() + "Z"
                )
                self.convergence_events.append(event)
                logger.info(
                    "Convergence event: %s (type=%s, confidence=%.2f)",
                    event_type, convergence_type, metrics.confidence
                )
        
        # Track threshold met events
        for threshold_name, met in threshold_met.items():
            if met:
                # Check if this is a new threshold being met
                # (simplified - could track per-threshold state)
                event = ConvergenceEvent(
                    timestep=metrics.timestep,
                    event_type="threshold_met",
                    convergence_type=threshold_name,
                    metrics=metrics,
                    timestamp=datetime.utcnow().isoformat() + "Z"
                )
                # Only log significant threshold events (avoid spam)
                if threshold_name in ["overall", "output"]:
                    self.convergence_events.append(event)
        
        # Track significant rate changes
        if abs(metrics.convergence_rate) > self.convergence_rate_threshold * 2:
            event = ConvergenceEvent(
                timestep=metrics.timestep,
                event_type="rate_change",
                convergence_type=convergence_type,
                metrics=metrics,
                timestamp=datetime.utcnow().isoformat() + "Z"
            )
            self.convergence_events.append(event)
        
        self.last_convergence_state = converged
    
    def get_convergence_history(self) -> List[ConvergenceMetrics]:
        """Get convergence history."""
        return list(self.convergence_history)
    
    def get_convergence_rate(self) -> float:
        """Get current convergence rate."""
        if len(self.convergence_history) < 2:
            return 0.0
        
        recent = list(self.convergence_history)[-5:]  # Last 5 timesteps
        if len(recent) < 2:
            return 0.0
        
        rates = [m.convergence_rate for m in recent[1:]]
        return statistics.mean(rates) if rates else 0.0
    
    def get_convergence_events(self) -> List[ConvergenceEvent]:
        """Get convergence events history."""
        return list(self.convergence_events)
    
    def get_convergence_summary(self) -> Dict[str, Any]:
        """Get summary of convergence analysis."""
        if not self.convergence_history:
            return {
                'has_data': False,
                'total_timesteps': 0
            }
        
        latest = self.convergence_history[-1]
        
        return {
            'has_data': True,
            'total_timesteps': len(self.convergence_history),
            'current_convergence': {
                'overall': latest.overall_convergence,
                'knowledge': latest.knowledge_convergence,
                'strategy': latest.strategy_convergence,
                'output': latest.output_convergence
            },
            'convergence_rate': self.get_convergence_rate(),
            'confidence': latest.confidence,
            'events_count': len(self.convergence_events),
            'recent_events': [
                {
                    'timestep': e.timestep,
                    'type': e.event_type,
                    'convergence_type': e.convergence_type
                }
                for e in self.convergence_events[-5:]
            ]
        }
    
    def reset(self) -> None:
        """Reset convergence history."""
        self.convergence_history.clear()
        self.knowledge_history.clear()
        self.strategy_history.clear()
        self.output_history.clear()
        self.convergence_events.clear()
        self.last_convergence_state = None
        logger.info("ConvergenceAnalyzer reset")

