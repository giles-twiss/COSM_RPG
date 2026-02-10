"""
OutputSpecification: Defines requirements for valid COSM output.

Phase 11: Enhanced with convergence-based completion criteria.
Phase 14: Enhanced with validation reporting and quality scoring.
"""

from typing import Dict, List, Optional, Any
from dataclasses import dataclass, field
import statistics

from cosm.core.cosm_state import COSMState


@dataclass
class OutputSpecification:
    """
    Defines requirements for valid COSM output.
    
    The specification must define both what constitutes a valid output
    and how to aggregate agent knowledge to produce it.
    """
    output_type: str  # "discovery", "decision", "consensus", "intelligence"
    validation_requirements: Dict
    aggregation_rules: Dict
    completion_history: List[Dict] = field(default_factory=list)
    
    def check_completion(
        self,
        agent_states: List[Dict],
        environment_state: Dict,
        cosm_state: Optional[COSMState] = None,
        convergence_analyzer: Optional = None
    ) -> bool:
        """
        Determine if COSM has reached desired output state.
        
        Phase 11: Enhanced to support convergence-based completion.
        
        Args:
            agent_states: List of agent state dictionaries
            environment_state: Current environment state
            cosm_state: Optional COSMState for convergence analysis
            convergence_analyzer: Optional ConvergenceAnalyzer instance
            
        Returns:
            True if output specification is met
        """
        method = self.aggregation_rules.get('method', 'consensus')
        
        # Phase 11: Check for convergence-based completion
        if method == "convergence" or method == "convergence_based":
            return self._check_convergence_completion(cosm_state, convergence_analyzer)
        
        # Check for hybrid methods (convergence + other)
        if method.startswith("convergence+"):
            base_method = method.split("+", 1)[1]
            convergence_met = self._check_convergence_completion(cosm_state, convergence_analyzer)
            base_met = self._check_base_method(base_method, agent_states, environment_state)
            # Both must be met for hybrid
            return convergence_met and base_met
        
        # Original methods
        if method == "consensus" or method == "consensus_finding":
            return self._check_consensus_reached(agent_states, environment_state)
        elif method == "voting":
            return self._check_voting_convergence(agent_states)
        elif method == "best_agent":
            return self._check_solution_quality(
                self._get_best_agent(agent_states),
                environment_state
            )
        elif method == "intelligence_threshold":
            return self._check_intelligence_threshold(agent_states)
        elif method == "timestep_limit":
            return self._check_timestep_limit(environment_state)
        
        return False
    
    def _check_base_method(
        self,
        method: str,
        agent_states: List[Dict],
        environment_state: Dict
    ) -> bool:
        """Check base completion method (for hybrid methods)."""
        if method == "consensus" or method == "consensus_finding":
            return self._check_consensus_reached(agent_states, environment_state)
        elif method == "voting":
            return self._check_voting_convergence(agent_states)
        elif method == "best_agent":
            return self._check_solution_quality(
                self._get_best_agent(agent_states),
                environment_state
            )
        elif method == "intelligence_threshold":
            return self._check_intelligence_threshold(agent_states)
        elif method == "timestep_limit":
            return self._check_timestep_limit(environment_state)
        return False
    
    def _check_convergence_completion(
        self,
        cosm_state: Optional[COSMState],
        convergence_analyzer: Optional
    ) -> bool:
        """
        Check if system has converged based on convergence analysis.
        
        Phase 11: Uses ConvergenceAnalyzer to detect convergence.
        """
        if cosm_state is None or convergence_analyzer is None:
            return False
        
        # Get convergence thresholds from validation requirements
        convergence_type = self.validation_requirements.get('convergence_type', 'overall')
        require_stability = self.validation_requirements.get('convergence_stability', True)
        
        # Detect convergence
        result = convergence_analyzer.detect_convergence(cosm_state, use_stability=require_stability)
        
        # Check if the requested convergence type is met
        if convergence_type == 'overall':
            converged = result.converged and result.convergence_type in ['overall', 'combined']
        elif convergence_type == 'any':
            converged = result.converged
        else:
            # Specific type (knowledge, strategy, output)
            converged = (
                result.converged and
                (result.convergence_type == convergence_type or
                 result.convergence_type == 'combined')
            )
        
        # Check confidence threshold if specified
        confidence_threshold = self.validation_requirements.get('convergence_confidence', 0.0)
        if confidence_threshold > 0.0:
            converged = converged and result.confidence >= confidence_threshold
        
        # Record in completion history
        if converged:
            self.completion_history.append({
                'timestep': cosm_state.timestep,
                'method': 'convergence',
                'convergence_type': result.convergence_type,
                'confidence': result.confidence,
                'metrics': {
                    'overall': result.metrics.overall_convergence,
                    'knowledge': result.metrics.knowledge_convergence,
                    'strategy': result.metrics.strategy_convergence,
                    'output': result.metrics.output_convergence
                }
            })
        
        return converged
    
    def _check_consensus_reached(
        self,
        agent_states: List[Dict],
        environment_state: Dict
    ) -> bool:
        """Check if agents have reached consensus."""
        threshold = self.validation_requirements.get('consensus_threshold', 0.7)
        minimum_rounds = self.validation_requirements.get('minimum_rounds', 3)
        
        # Check minimum rounds
        current_round = environment_state.get('round', 0)
        if current_round < minimum_rounds:
            return False
        
        # Check consensus level (simplified - will be enhanced)
        # TODO: Implement proper consensus calculation
        consensus_level = environment_state.get('consensus_level', 0.0)
        
        return consensus_level >= threshold
    
    def _check_voting_convergence(self, agent_states: List[Dict]) -> bool:
        """Check if voting has converged."""
        # TODO: Implement voting convergence check
        return False
    
    def _check_solution_quality(
        self,
        best_agent: Dict,
        environment_state: Dict
    ) -> bool:
        """Check if best agent's solution meets quality threshold."""
        quality_threshold = self.validation_requirements.get('quality_threshold', 0.8)
        solution_quality = best_agent.get('solution_quality', 0.0)
        return solution_quality >= quality_threshold
    
    def _get_best_agent(self, agent_states: List[Dict]) -> Dict:
        """Get the best performing agent."""
        if not agent_states:
            return {}
        
        # Sort by some metric (e.g., intelligence, lifepoints, solution quality)
        # For now, use lifepoints
        return max(agent_states, key=lambda a: a.get('conditions', {}).get('lifepoints', 0))
    
    def _check_intelligence_threshold(self, agent_states: List[Dict]) -> bool:
        """Check if intelligence threshold is met."""
        threshold = self.validation_requirements.get('intelligence_threshold', 0.8)
        
        if not agent_states:
            return False
        
        # Check average intelligence
        intelligence_scores = [
            a.get('intelligence_rating', 0.0) for a in agent_states
        ]
        average_intelligence = sum(intelligence_scores) / len(intelligence_scores)
        
        return average_intelligence >= threshold
    
    def _check_timestep_limit(self, environment_state: Dict) -> bool:
        """Check if timestep limit reached."""
        max_timesteps = self.validation_requirements.get('max_timesteps')
        if max_timesteps is None:
            return False
        
        current_timestep = environment_state.get('timestep', 0)
        return current_timestep >= max_timesteps
    
    def generate_validation_report(
        self,
        output_result: Optional[Any],
        raw_output: Dict,
        agent_states: List[Dict]
    ) -> Dict[str, Any]:
        """
        Generate validation report for output.
        
        Phase 14.4: Comprehensive validation reporting.
        
        Args:
            output_result: OutputResult if validation passed, None otherwise
            raw_output: Raw output dictionary
            agent_states: List of agent state dictionaries
            
        Returns:
            Validation report dictionary
        """
        report = {
            'valid': output_result is not None,
            'requirements': self.validation_requirements.copy(),
            'checks': {}
        }
        
        if output_result:
            # Check confidence threshold
            if 'minimum_confidence' in self.validation_requirements:
                min_conf = self.validation_requirements['minimum_confidence']
                actual_conf = getattr(output_result, 'confidence', 0.0)
                report['checks']['confidence'] = {
                    'required': min_conf,
                    'actual': actual_conf,
                    'passed': actual_conf >= min_conf
                }
            
            # Check quality threshold
            if 'minimum_quality' in self.validation_requirements:
                min_quality = self.validation_requirements['minimum_quality']
                actual_quality = getattr(output_result, 'quality_score', None)
                if actual_quality is not None:
                    report['checks']['quality'] = {
                        'required': min_quality,
                        'actual': actual_quality,
                        'passed': actual_quality >= min_quality
                    }
            
            # Check evidence strength
            if 'minimum_evidence_strength' in self.validation_requirements:
                min_strength = self.validation_requirements['minimum_evidence_strength']
                evidence = getattr(output_result, 'supporting_evidence', [])
                if evidence:
                    avg_strength = statistics.mean(
                        [e.get('strength', 0.0) for e in evidence if isinstance(e, dict)]
                    ) if evidence else 0.0
                    report['checks']['evidence_strength'] = {
                        'required': min_strength,
                        'actual': avg_strength,
                        'passed': avg_strength >= min_strength
                    }
            
            # Check evidence sources
            if 'minimum_evidence_sources' in self.validation_requirements:
                min_sources = self.validation_requirements['minimum_evidence_sources']
                evidence = getattr(output_result, 'supporting_evidence', [])
                if evidence:
                    unique_sources = len(set(
                        e.get('source_type', 'unknown') for e in evidence if isinstance(e, dict)
                    ))
                    report['checks']['evidence_sources'] = {
                        'required': min_sources,
                        'actual': unique_sources,
                        'passed': unique_sources >= min_sources
                    }
            
            # Check minimum agents
            if 'minimum_agents' in self.validation_requirements:
                min_agents = self.validation_requirements['minimum_agents']
                actual_agents = raw_output.get('agent_count', len(agent_states) if agent_states else 0)
                report['checks']['minimum_agents'] = {
                    'required': min_agents,
                    'actual': actual_agents,
                    'passed': actual_agents >= min_agents
                }
        else:
            # Output was invalid
            report['checks']['basic_validation'] = {
                'passed': False,
                'reason': 'Output did not pass basic validation'
            }
        
        # Summary
        report['summary'] = {
            'total_checks': len(report['checks']),
            'passed_checks': sum(1 for check in report['checks'].values() if check.get('passed', False)),
            'all_passed': all(check.get('passed', False) for check in report['checks'].values()) if report['checks'] else False
        }
        
        return report

