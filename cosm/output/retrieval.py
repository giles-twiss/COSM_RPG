"""
OutputRetriever: Implements mechanics for extracting outputs.

Phase 12.4: Enhanced with provenance tracking and reporting.
Phase 14: Enhanced with confidence scoring, evidence collection, and advanced aggregation methods.
"""

from typing import Dict, List, Optional, Any, Callable
from dataclasses import dataclass, field
from collections import defaultdict
import statistics

from cosm.output.specification import OutputSpecification


@dataclass
class OutputResult:
    """Result from output retrieval."""
    value: Dict
    confidence: float
    supporting_evidence: List[Dict]
    agent_contributions: Dict[str, float]  # agent_id -> contribution weight
    provenance: Optional[Dict[str, Any]] = None  # Phase 12.4: Provenance information
    confidence_breakdown: Optional[Dict[str, float]] = None  # Phase 14.1: Confidence breakdown by factor
    quality_score: Optional[float] = None  # Phase 14.4: Output quality score
    evidence_report: Optional[Dict[str, Any]] = None  # Phase 14.2: Evidence report


class OutputRetriever:
    """
    Implements mechanics for extracting outputs.
    
    Provides multiple methods for combining agent knowledge:
    - Weighted voting
    - Consensus finding
    - Best agent selection
    - Synthesis
    - Intelligence aggregation
    """
    
    def __init__(self, output_spec: OutputSpecification, provenance_tracker=None):
        """
        Initialize output retriever.
        
        Phase 12.4: Enhanced with provenance tracker support.
        Phase 14: Enhanced with agent success tracking and custom aggregation support.
        
        Args:
            output_spec: Output specification to use
            provenance_tracker: Optional ProvenanceTracker instance
        """
        self.spec = output_spec
        self.provenance_tracker = provenance_tracker
        
        # Phase 14.1: Agent success tracking
        self.agent_success_history: Dict[str, List[bool]] = defaultdict(list)  # agent_id -> [success, ...]
        self.agent_success_rates: Dict[str, float] = {}  # agent_id -> success_rate
        
        # Phase 14.3: Custom aggregation functions
        self.custom_aggregation_functions: Dict[str, Callable] = {}
        
        self.retrieval_methods = {
            "weighted_voting": self._retrieve_by_voting,
            "consensus_finding": self._retrieve_by_consensus,
            "best_agent": self._retrieve_from_best,
            "synthesis": self._retrieve_by_synthesis,
            "intelligence_aggregation": self._retrieve_intelligence_results
        }
    
    async def retrieve_output(
        self,
        agent_states: List[Dict],
        environment_state: Dict
    ) -> Optional[OutputResult]:
        """
        Extract output according to specification rules.
        
        Phase 12.4: Enhanced to attach provenance information.
        
        Args:
            agent_states: List of agent state dictionaries
            environment_state: Current environment state
            
        Returns:
            OutputResult if valid output found, None otherwise
        """
        method = self.spec.aggregation_rules.get('method', 'consensus')
        
        if method not in self.retrieval_methods:
            raise ValueError(f"Unknown retrieval method: {method}")
        
        retrieval_func = self.retrieval_methods[method]
        raw_output = await retrieval_func(agent_states, environment_state)
        
        if self._validate_output(raw_output, agent_states):
            # Phase 12.4: Collect provenance information
            provenance = self._collect_provenance(raw_output, agent_states, environment_state)
            
            # Phase 14.1: Calculate enhanced confidence with breakdown
            confidence, confidence_breakdown = self._calculate_confidence_enhanced(
                raw_output, agent_states, environment_state
            )
            
            # Phase 14.2: Collect enhanced evidence
            evidence, evidence_report = self._collect_evidence_enhanced(
                raw_output, agent_states, environment_state
            )
            
            # Phase 14.4: Calculate quality score
            quality_score = self._calculate_quality_score(raw_output, agent_states, evidence)
            
            # Phase 14.4: Validate confidence threshold (after calculation)
            requirements = self.spec.validation_requirements
            if 'minimum_confidence' in requirements:
                if confidence < requirements['minimum_confidence']:
                    return None
            
            # Phase 14.4: Validate quality threshold
            if 'minimum_quality' in requirements:
                if quality_score < requirements['minimum_quality']:
                    return None
            
            return OutputResult(
                value=raw_output,
                confidence=confidence,
                supporting_evidence=evidence,
                agent_contributions=self._get_agent_contributions(raw_output, agent_states),
                provenance=provenance,
                confidence_breakdown=confidence_breakdown,
                quality_score=quality_score,
                evidence_report=evidence_report
            )
        
        return None
    
    async def _retrieve_by_consensus(
        self,
        agent_states: List[Dict],
        environment_state: Dict
    ) -> Dict:
        """
        Retrieve output by finding consensus with evidence filtering.
        
        Phase 14.3: Enhanced with evidence-based consensus finding.
        """
        if not agent_states:
            return {}
        
        # Extract solution perspectives from agents with evidence filtering
        solutions = {}
        solution_evidence = {}
        
        for agent_state in agent_states:
            agent_id = agent_state.get('agent_id')
            solution = agent_state.get('model_of_reality', {}).get('solution')
            
            if solution:
                # Calculate evidence strength for this agent's solution
                evidence_strength = self._calculate_evidence_strength(agent_state, 'solution')
                
                # Filter by minimum evidence strength (if configured)
                min_evidence = self.spec.validation_requirements.get('minimum_evidence_strength', 0.0)
                if evidence_strength >= min_evidence:
                    solution_key = str(solution)[:100] if solution else None
                    if solution_key:
                        if solution_key not in solutions:
                            solutions[solution_key] = []
                            solution_evidence[solution_key] = []
                        
                        solutions[solution_key].append(agent_id)
                        solution_evidence[solution_key].append(evidence_strength)
        
        if not solutions:
            return {}
        
        # Find solution with most support and highest evidence strength
        solution_scores = {}
        for solution_key, agents in solutions.items():
            agent_count = len(agents)
            avg_evidence = statistics.mean(solution_evidence[solution_key]) if solution_evidence[solution_key] else 0.0
            # Score = agent_count * avg_evidence (weighted by evidence)
            solution_scores[solution_key] = agent_count * (0.6 + avg_evidence * 0.4)
        
        # Get consensus solution
        consensus_key = max(solution_scores.items(), key=lambda x: x[1])[0]
        supporting_agents = solutions[consensus_key]
        
        # Get actual solution from first supporting agent
        first_agent = next(
            (a for a in agent_states if a.get('agent_id') == supporting_agents[0]),
            None
        )
        consensus_solution = first_agent.get('model_of_reality', {}).get('solution') if first_agent else consensus_key
        
        consensus_level = len(supporting_agents) / len(agent_states) if agent_states else 0.0
        
        return {
            'type': 'consensus',
            'solution': consensus_solution,
            'agent_count': len(supporting_agents),
            'supporting_agents': supporting_agents,
            'consensus_level': max(consensus_level, environment_state.get('consensus_level', 0.0)),
            'evidence_strength': statistics.mean(solution_evidence[consensus_key]) if solution_evidence[consensus_key] else 0.0
        }
    
    async def _retrieve_by_voting(
        self,
        agent_states: List[Dict],
        environment_state: Dict
    ) -> Dict:
        """
        Retrieve output by weighted voting with confidence.
        
        Phase 14.3: Enhanced with confidence-weighted voting.
        """
        if not agent_states:
            return {}
        
        # Collect votes (solutions) from agents
        votes = {}
        vote_weights = {}
        
        for agent_state in agent_states:
            agent_id = agent_state.get('agent_id')
            solution = agent_state.get('model_of_reality', {}).get('solution')
            
            if solution:
                # Calculate vote weight based on confidence factors
                intelligence = agent_state.get('intelligence_rating', 0.0)
                success_rate = self.agent_success_rates.get(agent_id, 0.5)
                lifepoints = agent_state.get('conditions', {}).get('lifepoints', 0.0)
                
                # Weight = intelligence * success_rate * (normalized lifepoints)
                weight = (intelligence / 10.0) * success_rate * min(lifepoints / 1000.0, 1.0)
                
                # Normalize solution for comparison (simple string representation)
                solution_key = str(solution)[:100] if solution else None
                
                if solution_key:
                    if solution_key not in votes:
                        votes[solution_key] = []
                        vote_weights[solution_key] = 0.0
                    
                    votes[solution_key].append(agent_id)
                    vote_weights[solution_key] += weight
        
        if not votes:
            return {}
        
        # Find solution with highest weighted vote
        winning_solution = max(vote_weights.items(), key=lambda x: x[1])
        solution_key, total_weight = winning_solution
        supporting_agents = votes[solution_key]
        
        # Get actual solution from first supporting agent
        first_agent = next(
            (a for a in agent_states if a.get('agent_id') == supporting_agents[0]),
            None
        )
        actual_solution = first_agent.get('model_of_reality', {}).get('solution') if first_agent else solution_key
        
        return {
            'type': 'weighted_voting',
            'solution': actual_solution,
            'agent_count': len(supporting_agents),
            'supporting_agents': supporting_agents,
            'vote_weight': total_weight,
            'consensus_level': len(supporting_agents) / len(agent_states) if agent_states else 0.0
        }
    
    async def _retrieve_from_best(
        self,
        agent_states: List[Dict],
        environment_state: Dict
    ) -> Dict:
        """Retrieve output from best performing agent."""
        if not agent_states:
            return {}
        
        # Find best agent (by lifepoints for now)
        best_agent = max(
            agent_states,
            key=lambda a: a.get('conditions', {}).get('lifepoints', 0)
        )
        
        return {
            'type': 'best_agent',
            'agent_id': best_agent.get('agent_id'),
            'solution': best_agent.get('model_of_reality', {}).get('solution'),
            'quality': best_agent.get('solution_quality', 0.0)
        }
    
    async def _retrieve_by_synthesis(
        self,
        agent_states: List[Dict],
        environment_state: Dict
    ) -> Dict:
        """
        Retrieve output by synthesizing agent knowledge.
        
        Phase 14.3: Intelligent synthesis with conflict resolution.
        """
        if not agent_states:
            return {}
        
        # Collect all solutions from agents
        solutions = []
        solution_weights = []
        
        for agent_state in agent_states:
            agent_id = agent_state.get('agent_id')
            solution = agent_state.get('model_of_reality', {}).get('solution')
            
            if solution:
                # Calculate weight for this solution
                intelligence = agent_state.get('intelligence_rating', 0.0)
                success_rate = self.agent_success_rates.get(agent_id, 0.5)
                evidence_strength = self._calculate_evidence_strength(agent_state, 'solution')
                
                weight = (intelligence / 10.0) * 0.4 + success_rate * 0.3 + evidence_strength * 0.3
                
                solutions.append({
                    'agent_id': agent_id,
                    'solution': solution,
                    'weight': weight
                })
                solution_weights.append(weight)
        
        if not solutions:
            return {}
        
        # Synthesize solutions
        # Strategy: Combine elements from multiple solutions, weighted by confidence
        # For now, use a simple approach: weighted combination of solution elements
        
        # If solutions are strings, combine them intelligently
        if all(isinstance(s['solution'], str) for s in solutions):
            # Simple synthesis: combine unique elements
            solution_elements = set()
            for sol in solutions:
                solution_str = str(sol['solution'])
                # Split into sentences or key phrases
                elements = solution_str.split('. ')
                for element in elements:
                    if element.strip():
                        solution_elements.add(element.strip())
            
            synthesized = '. '.join(sorted(solution_elements))[:1000]  # Limit length
        else:
            # For non-string solutions, use weighted average approach
            # This is a simplified version - could be enhanced for specific types
            synthesized = solutions[0]['solution']  # Fallback to first solution
        
        # Calculate synthesis quality
        avg_weight = statistics.mean(solution_weights) if solution_weights else 0.0
        contributing_agents = [s['agent_id'] for s in solutions]
        
        return {
            'type': 'synthesis',
            'solution': synthesized,
            'agent_count': len(contributing_agents),
            'contributing_agents': contributing_agents,
            'synthesis_quality': avg_weight,
            'synthesis_method': 'weighted_combination'
        }
    
    async def _retrieve_intelligence_results(
        self,
        agent_states: List[Dict],
        environment_state: Dict
    ) -> Dict:
        """Retrieve intelligence progression results."""
        if not agent_states:
            return {}
        
        # Aggregate intelligence scores
        baseline_scores = {}
        final_scores = {}
        deltas = {}
        
        for agent_state in agent_states:
            agent_id = agent_state.get('agent_id')
            intelligence = agent_state.get('intelligence_rating', 0.0)
            
            # TODO: Get baseline from history
            baseline_scores[agent_id] = intelligence  # Placeholder
            final_scores[agent_id] = intelligence
            deltas[agent_id] = 0.0  # Placeholder
        
        # Calculate rankings
        sorted_agents = sorted(
            agent_states,
            key=lambda a: a.get('intelligence_rating', 0.0),
            reverse=True
        )
        
        rankings = [
            {
                'rank': i + 1,
                'agent_id': a.get('agent_id'),
                'intelligence': a.get('intelligence_rating', 0.0)
            }
            for i, a in enumerate(sorted_agents)
        ]
        
        return {
            'type': 'intelligence',
            'baseline_scores': baseline_scores,
            'final_scores': final_scores,
            'deltas': deltas,
            'rankings': rankings,
            'average_intelligence': sum(final_scores.values()) / len(final_scores) if final_scores else 0.0
        }
    
    def _validate_output(self, raw_output: Dict, agent_states: List[Dict] = None) -> bool:
        """
        Validate that output meets requirements.
        
        Phase 14.4: Enhanced with confidence thresholds, evidence validation, and quality scoring.
        """
        if not raw_output:
            return False
        
        # Check validation requirements
        requirements = self.spec.validation_requirements
        
        # Minimum agents
        if 'minimum_agents' in requirements:
            agent_count = raw_output.get('agent_count', len(agent_states) if agent_states else 0)
            if agent_count < requirements['minimum_agents']:
                return False
        
        # Phase 14.4: Confidence threshold validation (will be checked after confidence calculation)
        # This is handled in retrieve_output after confidence is calculated
        
        # Phase 14.4: Evidence validation
        if 'minimum_evidence_strength' in requirements and agent_states:
            evidence = self._collect_evidence(raw_output, agent_states)
            if evidence:
                avg_strength = statistics.mean(
                    e.get('strength', 0.0) for e in evidence if isinstance(e, dict)
                )
                if avg_strength < requirements['minimum_evidence_strength']:
                    return False
        
        if 'minimum_evidence_sources' in requirements and agent_states:
            evidence = self._collect_evidence(raw_output, agent_states)
            unique_sources = len(set(e.get('source_type', 'unknown') for e in evidence if isinstance(e, dict)))
            if unique_sources < requirements['minimum_evidence_sources']:
                return False
        
        return True
    
    def _calculate_confidence(
        self,
        raw_output: Dict,
        agent_states: List[Dict]
    ) -> float:
        """
        Calculate confidence in output (legacy method for backward compatibility).
        
        Phase 14.1: Use _calculate_confidence_enhanced() for new features.
        """
        confidence, _ = self._calculate_confidence_enhanced(raw_output, agent_states, {})
        return confidence
    
    def _calculate_confidence_enhanced(
        self,
        raw_output: Dict,
        agent_states: List[Dict],
        environment_state: Dict
    ) -> tuple:
        """
        Calculate enhanced confidence in output with multiple factors.
        
        Phase 14.1: Multi-factor confidence calculation.
        
        Returns:
            Tuple of (combined_confidence, confidence_breakdown)
        """
        if not agent_states:
            return 0.0, {}
        
        breakdown = {}
        
        # Factor 1: Agreement confidence (how many agents agree)
        agent_count = raw_output.get('agent_count', len(agent_states))
        total_agents = len(agent_states)
        agreement_confidence = min(1.0, agent_count / total_agents) if total_agents > 0 else 0.0
        breakdown['agreement'] = agreement_confidence
        
        # Factor 2: Quality confidence (solution quality indicators)
        solution_quality = raw_output.get('quality', 0.0)
        consensus_level = raw_output.get('consensus_level', environment_state.get('consensus_level', 0.0))
        quality_confidence = (solution_quality * 0.6) + (consensus_level * 0.4)
        breakdown['quality'] = quality_confidence
        
        # Factor 3: Evidence confidence (strength of supporting evidence)
        evidence = self._collect_evidence(raw_output, agent_states)
        if evidence:
            evidence_strengths = [
                e.get('strength', e.get('intelligence', 0.0) / 10.0) 
                for e in evidence 
                if isinstance(e, dict)
            ]
            evidence_confidence = statistics.mean(evidence_strengths) if evidence_strengths else 0.0
        else:
            evidence_confidence = 0.0
        breakdown['evidence'] = evidence_confidence
        
        # Factor 4: Historical confidence (agent success history)
        historical_confidence = self._calculate_historical_confidence(agent_states)
        breakdown['historical'] = historical_confidence
        
        # Factor 5: Agent contribution confidence (weighted by agent quality)
        contributions = self._get_agent_contributions(raw_output, agent_states)
        if contributions:
            # Weight by agent intelligence and success rates
            weighted_contributions = []
            for agent_state in agent_states:
                agent_id = agent_state.get('agent_id')
                contribution = contributions.get(agent_id, 0.0)
                intelligence = agent_state.get('intelligence_rating', 0.0)
                success_rate = self.agent_success_rates.get(agent_id, 0.5)
                weighted = contribution * (intelligence * 0.6 + success_rate * 0.4)
                weighted_contributions.append(weighted)
            contribution_confidence = sum(weighted_contributions) if weighted_contributions else 0.0
        else:
            contribution_confidence = 0.0
        breakdown['contribution'] = contribution_confidence
        
        # Combine factors with configurable weights
        weights = {
            'agreement': 0.25,
            'quality': 0.25,
            'evidence': 0.20,
            'historical': 0.15,
            'contribution': 0.15
        }
        
        combined_confidence = sum(
            breakdown.get(factor, 0.0) * weight
            for factor, weight in weights.items()
        )
        
        return combined_confidence, breakdown
    
    def _calculate_historical_confidence(self, agent_states: List[Dict]) -> float:
        """
        Calculate confidence based on agent success history.
        
        Phase 14.1: Uses agent success rates.
        """
        if not agent_states:
            return 0.0
        
        # Update success rates
        for agent_state in agent_states:
            agent_id = agent_state.get('agent_id')
            if agent_id in self.agent_success_history:
                history = self.agent_success_history[agent_id]
                if history:
                    self.agent_success_rates[agent_id] = sum(history) / len(history)
                else:
                    self.agent_success_rates[agent_id] = 0.5  # Default
            else:
                self.agent_success_rates[agent_id] = 0.5  # Default
        
        # Average success rate across agents
        success_rates = [
            self.agent_success_rates.get(agent_state.get('agent_id'), 0.5)
            for agent_state in agent_states
        ]
        
        return statistics.mean(success_rates) if success_rates else 0.5
    
    def update_agent_success(self, agent_id: str, success: bool) -> None:
        """
        Update agent success history.
        
        Phase 14.1: Track agent success for confidence weighting.
        
        Args:
            agent_id: Agent identifier
            success: Whether the agent's contribution was successful
        """
        self.agent_success_history[agent_id].append(success)
        # Keep only recent history (last 100)
        if len(self.agent_success_history[agent_id]) > 100:
            self.agent_success_history[agent_id] = self.agent_success_history[agent_id][-100:]
        
        # Update success rate
        history = self.agent_success_history[agent_id]
        self.agent_success_rates[agent_id] = sum(history) / len(history) if history else 0.5
    
    def _collect_evidence(
        self,
        raw_output: Dict,
        agent_states: List[Dict]
    ) -> List[Dict]:
        """
        Collect supporting evidence for output (legacy method).
        
        Phase 14.2: Use _collect_evidence_enhanced() for new features.
        """
        evidence, _ = self._collect_evidence_enhanced(raw_output, agent_states, {})
        return evidence
    
    def _collect_evidence_enhanced(
        self,
        raw_output: Dict,
        agent_states: List[Dict],
        environment_state: Dict
    ) -> tuple:
        """
        Collect enhanced evidence from multiple sources.
        
        Phase 14.2: Comprehensive evidence collection with weighting and reporting.
        
        Returns:
            Tuple of (evidence_list, evidence_report)
        """
        evidence = []
        evidence_by_source = defaultdict(list)
        evidence_by_agent = defaultdict(list)
        
        # Collect evidence from agents
        for agent_state in agent_states:
            agent_id = agent_state.get('agent_id')
            
            # Source 1: Agent solution (model_of_reality)
            solution = agent_state.get('model_of_reality', {}).get('solution')
            if solution:
                strength = self._calculate_evidence_strength(agent_state, 'solution')
                evidence_item = {
                    'agent_id': agent_id,
                    'source_type': 'solution',
                    'evidence': solution,
                    'strength': strength,
                    'intelligence': agent_state.get('intelligence_rating', 0.0),
                    'timestep': environment_state.get('timestep', 0)
                }
                evidence.append(evidence_item)
                evidence_by_source['solution'].append(evidence_item)
                evidence_by_agent[agent_id].append(evidence_item)
            
            # Source 2: Agent memory (if available)
            if hasattr(agent_state, 'memory_semantic') or 'memory_semantic' in agent_state:
                # Extract relevant memory (simplified)
                memory_evidence = self._extract_memory_evidence(agent_state, raw_output)
                for mem_item in memory_evidence:
                    evidence.append(mem_item)
                    evidence_by_source['memory'].append(mem_item)
                    evidence_by_agent[agent_id].append(mem_item)
            
            # Source 3: Agent reasoning (if available)
            reasoning = agent_state.get('reasoning', agent_state.get('last_reasoning'))
            if reasoning:
                strength = self._calculate_evidence_strength(agent_state, 'reasoning')
                evidence_item = {
                    'agent_id': agent_id,
                    'source_type': 'reasoning',
                    'evidence': reasoning[:500] if isinstance(reasoning, str) else str(reasoning)[:500],
                    'strength': strength,
                    'intelligence': agent_state.get('intelligence_rating', 0.0),
                    'timestep': environment_state.get('timestep', 0)
                }
                evidence.append(evidence_item)
                evidence_by_source['reasoning'].append(evidence_item)
                evidence_by_agent[agent_id].append(evidence_item)
            
            # Source 4: Provenance records (if available)
            if self.provenance_tracker:
                provenance_evidence = self._extract_provenance_evidence(agent_id, raw_output)
                for prov_item in provenance_evidence:
                    evidence.append(prov_item)
                    evidence_by_source['provenance'].append(prov_item)
                    evidence_by_agent[agent_id].append(prov_item)
        
        # Source 5: Environment observations
        env_observations = environment_state.get('observations', {})
        if env_observations:
            evidence_item = {
                'agent_id': None,
                'source_type': 'environment',
                'evidence': env_observations,
                'strength': 0.7,  # Environment evidence is generally reliable
                'timestep': environment_state.get('timestep', 0)
            }
            evidence.append(evidence_item)
            evidence_by_source['environment'].append(evidence_item)
        
        # Generate evidence report
        evidence_report = {
            'total_evidence': len(evidence),
            'evidence_by_source': {
                source: len(items) for source, items in evidence_by_source.items()
            },
            'evidence_by_agent': {
                agent_id: len(items) for agent_id, items in evidence_by_agent.items()
            },
            'average_strength': statistics.mean(
                [e.get('strength', 0.0) for e in evidence]
            ) if evidence else 0.0,
            'strength_distribution': self._calculate_strength_distribution(evidence)
        }
        
        return evidence, evidence_report
    
    def _calculate_evidence_strength(self, agent_state: Dict, source_type: str) -> float:
        """Calculate evidence strength based on agent state and source type."""
        base_strength = 0.5
        
        # Factor in agent intelligence
        intelligence = agent_state.get('intelligence_rating', 0.0)
        intelligence_factor = intelligence / 10.0  # Normalize to 0-1
        
        # Factor in agent success rate
        agent_id = agent_state.get('agent_id')
        success_rate = self.agent_success_rates.get(agent_id, 0.5)
        
        # Factor in source type reliability
        source_reliability = {
            'solution': 0.9,
            'reasoning': 0.8,
            'memory': 0.7,
            'provenance': 0.85,
            'environment': 0.7
        }.get(source_type, 0.5)
        
        # Combine factors
        strength = (
            base_strength * 0.3 +
            intelligence_factor * 0.3 +
            success_rate * 0.2 +
            source_reliability * 0.2
        )
        
        return min(1.0, max(0.0, strength))
    
    def _extract_memory_evidence(self, agent_state: Dict, raw_output: Dict) -> List[Dict]:
        """Extract evidence from agent memory."""
        evidence = []
        # Simplified extraction - could be enhanced with actual memory access
        return evidence
    
    def _extract_provenance_evidence(self, agent_id: str, raw_output: Dict) -> List[Dict]:
        """Extract evidence from provenance records."""
        evidence = []
        if not self.provenance_tracker:
            return evidence
        
        try:
            agent_solutions = self.provenance_tracker.get_agent_solutions(agent_id)
            for solution in agent_solutions[:3]:  # Limit to 3 most recent
                evidence.append({
                    'agent_id': agent_id,
                    'source_type': 'provenance',
                    'evidence': solution.origin_content[:500] if solution.origin_content else '',
                    'strength': solution.confidence,
                    'timestep': solution.origin_timestep
                })
        except Exception:
            pass
        
        return evidence
    
    def _calculate_strength_distribution(self, evidence: List[Dict]) -> Dict[str, int]:
        """Calculate distribution of evidence strengths."""
        distribution = {'high': 0, 'medium': 0, 'low': 0}
        for item in evidence:
            strength = item.get('strength', 0.0)
            if strength >= 0.7:
                distribution['high'] += 1
            elif strength >= 0.4:
                distribution['medium'] += 1
            else:
                distribution['low'] += 1
        return distribution
    
    def _get_agent_contributions(
        self,
        raw_output: Dict,
        agent_states: List[Dict]
    ) -> Dict[str, float]:
        """Calculate contribution weights for each agent."""
        contributions = {}
        
        for agent_state in agent_states:
            agent_id = agent_state.get('agent_id')
            
            # Weight by intelligence and lifepoints
            intelligence = agent_state.get('intelligence_rating', 0.0)
            lifepoints = agent_state.get('conditions', {}).get('lifepoints', 0.0)
            
            # Simple weighting (will be enhanced)
            weight = (intelligence * 0.6) + (min(lifepoints / 1000.0, 1.0) * 0.4)
            contributions[agent_id] = weight
        
        # Normalize
        total = sum(contributions.values())
        if total > 0:
            contributions = {
                k: v / total
                for k, v in contributions.items()
            }
        
        return contributions
    
    def _collect_provenance(
        self,
        raw_output: Dict,
        agent_states: List[Dict],
        environment_state: Dict
    ) -> Optional[Dict[str, Any]]:
        """
        Collect provenance information for output.
        
        Phase 12.4: Attaches provenance to outputs.
        
        Args:
            raw_output: Raw output dictionary
            agent_states: List of agent state dictionaries
            environment_state: Current environment state
            
        Returns:
            Provenance dictionary or None
        """
        if not self.provenance_tracker:
            return None
        
        try:
            # Get solution IDs from output
            solution_ids = []
            
            # Try to extract solution IDs from output
            if 'solution_id' in raw_output:
                solution_ids.append(raw_output['solution_id'])
            
            # Check agent states for solution IDs
            for agent_state in agent_states:
                agent_id = agent_state.get('agent_id')
                # Get recent solutions from this agent
                agent_solutions = self.provenance_tracker.get_agent_solutions(agent_id)
                if agent_solutions:
                    # Get most recent solution
                    most_recent = max(agent_solutions, key=lambda s: s.origin_timestep)
                    if most_recent.solution_id not in solution_ids:
                        solution_ids.append(most_recent.solution_id)
            
            # If no solution IDs found, try to find solutions by content matching
            if not solution_ids:
                output_solution = raw_output.get('solution') or raw_output.get('value', {}).get('solution')
                if output_solution:
                    # Find solutions with similar content
                    all_solutions = self.provenance_tracker.get_all_solutions()
                    for solution in all_solutions:
                        solution_content = solution.current_version.content if solution.current_version else solution.origin_content
                        if solution_content and len(solution_content) > 50:
                            # Simple content matching (could be enhanced with embeddings)
                            if any(word in output_solution.lower() for word in solution_content.lower().split()[:10]):
                                solution_ids.append(solution.solution_id)
                                break
            
            # Generate provenance report for each solution
            provenance_reports = []
            for solution_id in solution_ids[:5]:  # Limit to top 5 solutions
                report = self.provenance_tracker.generate_provenance_report(solution_id)
                if report and 'error' not in report:
                    provenance_reports.append(report)
            
            # Generate summary
            summary = self.provenance_tracker.generate_summary_report()
            
            return {
                'solution_ids': solution_ids,
                'provenance_reports': provenance_reports,
                'summary': summary,
                'total_solutions_tracked': len(self.provenance_tracker.provenance_records),
                'contributing_agents': list(set(
                    agent_id
                    for solution_id in solution_ids
                    for record in [self.provenance_tracker.get_provenance(solution_id)]
                    if record
                    for agent_id in record.contributor_agents
                ))
            }
        except Exception as e:
            # Provenance collection is optional - don't fail if it errors
            from cosm.utils.logging_utils import get_logger
            logger = get_logger("cosm.output.retrieval")
            logger.warning("Error collecting provenance: %s", e)
            return None
    
    def _calculate_quality_score(
        self,
        raw_output: Dict,
        agent_states: List[Dict],
        evidence: List[Dict]
    ) -> float:
        """
        Calculate output quality score.
        
        Phase 14.4: Multi-factor quality scoring.
        
        Returns:
            Quality score (0.0-1.0)
        """
        if not raw_output:
            return 0.0
        
        quality_factors = []
        
        # Factor 1: Solution quality (if available)
        solution_quality = raw_output.get('quality', 0.0)
        if solution_quality > 0:
            quality_factors.append(solution_quality)
        
        # Factor 2: Consensus level
        consensus_level = raw_output.get('consensus_level', 0.0)
        quality_factors.append(consensus_level)
        
        # Factor 3: Evidence strength
        if evidence:
            avg_evidence_strength = statistics.mean(
                [e.get('strength', 0.0) for e in evidence if isinstance(e, dict)]
            )
            quality_factors.append(avg_evidence_strength)
        
        # Factor 4: Agent count (more agents = higher quality)
        agent_count = raw_output.get('agent_count', len(agent_states) if agent_states else 0)
        total_agents = len(agent_states) if agent_states else 1
        agent_factor = min(1.0, agent_count / max(total_agents, 1))
        quality_factors.append(agent_factor)
        
        # Factor 5: Agent quality (average intelligence of contributing agents)
        if agent_states:
            contributing_agent_ids = raw_output.get('supporting_agents', raw_output.get('contributing_agents', []))
            if contributing_agent_ids:
                contributing_intelligence = [
                    a.get('intelligence_rating', 0.0)
                    for a in agent_states
                    if a.get('agent_id') in contributing_agent_ids
                ]
                if contributing_intelligence:
                    avg_intelligence = statistics.mean(contributing_intelligence) / 10.0
                    quality_factors.append(avg_intelligence)
        
        # Calculate overall quality score
        if quality_factors:
            quality_score = statistics.mean(quality_factors)
        else:
            quality_score = 0.5  # Default
        
        return min(1.0, max(0.0, quality_score))
    
    def register_custom_aggregation(
        self,
        method_name: str,
        aggregation_func: Callable
    ) -> None:
        """
        Register a custom aggregation function.
        
        Phase 14.3: Support for custom aggregation methods.
        
        Args:
            method_name: Name of the aggregation method
            aggregation_func: Function that takes (agent_states, environment_state) and returns Dict
        """
        self.custom_aggregation_functions[method_name] = aggregation_func
        self.retrieval_methods[method_name] = aggregation_func

