"""
Provenance Tracking: Record origin and evolution of emergent solutions.

Phase 12: Implements complete provenance tracking to record origin and
evolution of all emergent solutions with full chain of evidence.
"""

from typing import Dict, List, Optional, Any, Set
from dataclasses import dataclass, field
from datetime import datetime
from collections import defaultdict

from cosm.utils.logging_utils import get_logger

logger = get_logger("cosm.tracking.provenance")


@dataclass
class SolutionVersion:
    """A version of a solution at a point in time."""
    version: int
    timestep: int
    content: str
    agent_id: str
    quality_metrics: Dict[str, float]
    confidence: float
    modifications: List[str]  # Description of changes


@dataclass
class ContributorRecord:
    """Record of an agent's contribution to a solution."""
    agent_id: str
    contribution_type: str  # "originator", "modifier", "enhancer", "validator"
    timestep: int
    contribution: str  # Description of contribution
    evidence: List[str]  # Supporting evidence
    confidence_impact: float  # How contribution affected confidence


@dataclass
class EvidenceLink:
    """Link to evidence supporting a solution."""
    source_type: str  # "memory", "reasoning", "observation", "collaboration"
    source_id: str  # Identifier of source
    content: str  # Evidence content
    strength: float  # Strength of evidence (0.0-1.0)
    timestep: int


@dataclass
class ProvenanceRecord:
    """
    Complete provenance record for a solution.
    
    Phase 12: Tracks origin, evolution, and evidence chain for solutions.
    """
    solution_id: str
    solution_type: str  # "synthesis", "proposal", "consensus", "discovery"
    
    # Origin
    origin_agent: str
    origin_timestep: int
    origin_content: str
    origin_reasoning: str
    
    # Evolution
    versions: List[SolutionVersion] = field(default_factory=list)
    current_version: Optional[SolutionVersion] = None
    
    # Contributors
    contributors: List[ContributorRecord] = field(default_factory=list)
    contributor_agents: Set[str] = field(default_factory=set)
    
    # Evidence
    evidence_chain: List[EvidenceLink] = field(default_factory=list)
    reasoning_chain: List[str] = field(default_factory=list)
    
    # Quality
    confidence: float = 0.5
    quality_metrics: Dict[str, float] = field(default_factory=dict)
    
    # Metadata
    created_at: str = field(default_factory=lambda: datetime.utcnow().isoformat() + "Z")
    last_updated: str = field(default_factory=lambda: datetime.utcnow().isoformat() + "Z")
    tags: List[str] = field(default_factory=list)
    
    def add_version(
        self,
        version: int,
        timestep: int,
        content: str,
        agent_id: str,
        quality_metrics: Dict[str, float],
        confidence: float,
        modifications: List[str]
    ) -> None:
        """Add a new version of the solution."""
        new_version = SolutionVersion(
            version=version,
            timestep=timestep,
            content=content,
            agent_id=agent_id,
            quality_metrics=quality_metrics,
            confidence=confidence,
            modifications=modifications
        )
        self.versions.append(new_version)
        self.current_version = new_version
        self.last_updated = datetime.utcnow().isoformat() + "Z"
    
    def add_contributor(
        self,
        agent_id: str,
        contribution_type: str,
        timestep: int,
        contribution: str,
        evidence: List[str],
        confidence_impact: float
    ) -> None:
        """Add a contributor record."""
        contributor = ContributorRecord(
            agent_id=agent_id,
            contribution_type=contribution_type,
            timestep=timestep,
            contribution=contribution,
            evidence=evidence,
            confidence_impact=confidence_impact
        )
        self.contributors.append(contributor)
        self.contributor_agents.add(agent_id)
    
    def add_evidence(
        self,
        source_type: str,
        source_id: str,
        content: str,
        strength: float,
        timestep: int
    ) -> None:
        """Add evidence to the chain."""
        evidence = EvidenceLink(
            source_type=source_type,
            source_id=source_id,
            content=content,
            strength=strength,
            timestep=timestep
        )
        self.evidence_chain.append(evidence)
    
    def add_reasoning_step(self, reasoning: str) -> None:
        """Add a step to the reasoning chain."""
        self.reasoning_chain.append(reasoning)
    
    def get_contributor_summary(self) -> Dict[str, Any]:
        """Get summary of contributors."""
        return {
            'total_contributors': len(self.contributor_agents),
            'contributors': list(self.contributor_agents),
            'contribution_types': {
                c.contribution_type: sum(
                    1 for contrib in self.contributors
                    if contrib.contribution_type == c.contribution_type
                )
                for c in self.contributors
            }
        }
    
    def get_evolution_summary(self) -> Dict[str, Any]:
        """Get summary of solution evolution."""
        return {
            'total_versions': len(self.versions),
            'evolution_timeline': [
                {
                    'version': v.version,
                    'timestep': v.timestep,
                    'agent': v.agent_id,
                    'confidence': v.confidence
                }
                for v in self.versions
            ],
            'confidence_progression': [v.confidence for v in self.versions]
        }


@dataclass
class SolutionProvenance:
    """Container for solution with its provenance."""
    solution: Dict[str, Any]
    provenance: ProvenanceRecord


class ProvenanceTracker:
    """
    Tracks provenance for all solutions in a COSM.
    
    Phase 12: Maintains complete provenance records for all emergent solutions.
    """
    
    def __init__(self):
        """Initialize provenance tracker."""
        self.provenance_records: Dict[str, ProvenanceRecord] = {}
        self.agent_solutions: Dict[str, List[str]] = defaultdict(list)  # agent_id -> solution_ids
        self.timestep_solutions: Dict[int, List[str]] = defaultdict(list)  # timestep -> solution_ids
        self.solution_index: Dict[str, List[str]] = defaultdict(list)  # solution_type -> solution_ids
        self._next_solution_id = 1
    
    def track_solution_proposal(
        self,
        agent_id: str,
        timestep: int,
        solution_content: str,
        solution_type: str,
        reasoning: str,
        quality_metrics: Optional[Dict[str, float]] = None,
        confidence: float = 0.5,
        evidence: Optional[List[EvidenceLink]] = None
    ) -> str:
        """
        Track a new solution proposal.
        
        Args:
            agent_id: Agent proposing the solution
            timestep: Current timestep
            solution_content: Content of the solution
            solution_type: Type of solution
            reasoning: Reasoning behind the solution
            quality_metrics: Quality metrics for the solution
            confidence: Confidence in the solution
            evidence: Initial evidence links
            
        Returns:
            Solution ID
        """
        solution_id = f"solution_{self._next_solution_id}"
        self._next_solution_id += 1
        
        if quality_metrics is None:
            quality_metrics = {}
        
        # Create provenance record
        record = ProvenanceRecord(
            solution_id=solution_id,
            solution_type=solution_type,
            origin_agent=agent_id,
            origin_timestep=timestep,
            origin_content=solution_content,
            origin_reasoning=reasoning,
            confidence=confidence,
            quality_metrics=quality_metrics
        )
        
        # Add initial version
        record.add_version(
            version=1,
            timestep=timestep,
            content=solution_content,
            agent_id=agent_id,
            quality_metrics=quality_metrics,
            confidence=confidence,
            modifications=["Initial proposal"]
        )
        
        # Add originator as contributor
        record.add_contributor(
            agent_id=agent_id,
            contribution_type="originator",
            timestep=timestep,
            contribution=f"Proposed initial solution: {solution_content[:100]}",
            evidence=[reasoning] if reasoning else [],
            confidence_impact=0.0
        )
        
        # Add initial evidence
        if evidence:
            for ev in evidence:
                record.add_evidence(
                    source_type=ev.source_type,
                    source_id=ev.source_id,
                    content=ev.content,
                    strength=ev.strength,
                    timestep=timestep
                )
        
        # Add initial reasoning
        if reasoning:
            record.add_reasoning_step(reasoning)
        
        # Store record
        self.provenance_records[solution_id] = record
        self.agent_solutions[agent_id].append(solution_id)
        self.timestep_solutions[timestep].append(solution_id)
        self.solution_index[solution_type].append(solution_id)
        
        logger.info(
            "Tracked solution proposal: %s (agent=%s, type=%s, confidence=%.2f)",
            solution_id, agent_id, solution_type, confidence
        )
        
        return solution_id
    
    def track_solution_modification(
        self,
        solution_id: str,
        agent_id: str,
        timestep: int,
        new_content: str,
        modifications: List[str],
        quality_metrics: Optional[Dict[str, float]] = None,
        confidence: float = None,
        evidence: Optional[List[EvidenceLink]] = None
    ) -> None:
        """
        Track modification to an existing solution.
        
        Args:
            solution_id: ID of solution being modified
            agent_id: Agent making the modification
            timestep: Current timestep
            new_content: New solution content
            modifications: Description of modifications
            quality_metrics: Updated quality metrics
            confidence: Updated confidence (if None, uses previous)
            evidence: Additional evidence
        """
        if solution_id not in self.provenance_records:
            logger.warning("Solution %s not found for modification", solution_id)
            return
        
        record = self.provenance_records[solution_id]
        
        # Determine new version number
        new_version = len(record.versions) + 1
        
        # Use previous confidence if not provided
        if confidence is None and record.current_version:
            confidence = record.current_version.confidence
        
        # Use previous quality metrics if not provided
        if quality_metrics is None and record.current_version:
            quality_metrics = record.current_version.quality_metrics.copy()
        
        # Add new version
        record.add_version(
            version=new_version,
            timestep=timestep,
            content=new_content,
            agent_id=agent_id,
            quality_metrics=quality_metrics or {},
            confidence=confidence or 0.5,
            modifications=modifications
        )
        
        # Add contributor
        contribution_type = "modifier" if agent_id != record.origin_agent else "enhancer"
        record.add_contributor(
            agent_id=agent_id,
            contribution_type=contribution_type,
            timestep=timestep,
            contribution=f"Modified solution: {', '.join(modifications)}",
            evidence=[],
            confidence_impact=0.0  # TODO: Calculate impact
        )
        
        # Add evidence
        if evidence:
            for ev in evidence:
                record.add_evidence(
                    source_type=ev.source_type,
                    source_id=ev.source_id,
                    content=ev.content,
                    strength=ev.strength,
                    timestep=timestep
                )
        
        # Update indices
        self.agent_solutions[agent_id].append(solution_id)
        self.timestep_solutions[timestep].append(solution_id)
        
        logger.info(
            "Tracked solution modification: %s (agent=%s, version=%d)",
            solution_id, agent_id, new_version
        )
    
    def track_solution_evidence(
        self,
        solution_id: str,
        source_type: str,
        source_id: str,
        content: str,
        strength: float,
        timestep: int
    ) -> None:
        """Track additional evidence for a solution."""
        if solution_id not in self.provenance_records:
            logger.warning("Solution %s not found for evidence", solution_id)
            return
        
        record = self.provenance_records[solution_id]
        record.add_evidence(source_type, source_id, content, strength, timestep)
    
    def track_reasoning_step(
        self,
        solution_id: str,
        reasoning: str
    ) -> None:
        """Track a reasoning step for a solution."""
        if solution_id not in self.provenance_records:
            logger.warning("Solution %s not found for reasoning", solution_id)
            return
        
        record = self.provenance_records[solution_id]
        record.add_reasoning_step(reasoning)
    
    def get_provenance(self, solution_id: str) -> Optional[ProvenanceRecord]:
        """Get provenance record for a solution."""
        return self.provenance_records.get(solution_id)
    
    def get_agent_solutions(self, agent_id: str) -> List[ProvenanceRecord]:
        """Get all solutions proposed by an agent."""
        solution_ids = self.agent_solutions.get(agent_id, [])
        return [self.provenance_records[sid] for sid in solution_ids if sid in self.provenance_records]
    
    def get_timestep_solutions(self, timestep: int) -> List[ProvenanceRecord]:
        """Get all solutions from a timestep."""
        solution_ids = self.timestep_solutions.get(timestep, [])
        return [self.provenance_records[sid] for sid in solution_ids if sid in self.provenance_records]
    
    def get_solutions_by_type(self, solution_type: str) -> List[ProvenanceRecord]:
        """Get all solutions of a specific type."""
        solution_ids = self.solution_index.get(solution_type, [])
        return [self.provenance_records[sid] for sid in solution_ids if sid in self.provenance_records]
    
    def get_all_solutions(self) -> List[ProvenanceRecord]:
        """Get all tracked solutions."""
        return list(self.provenance_records.values())
    
    def generate_provenance_report(self, solution_id: str) -> Dict[str, Any]:
        """Generate detailed provenance report for a solution."""
        record = self.provenance_records.get(solution_id)
        if not record:
            return {'error': f'Solution {solution_id} not found'}
        
        return {
            'solution_id': solution_id,
            'solution_type': record.solution_type,
            'origin': {
                'agent': record.origin_agent,
                'timestep': record.origin_timestep,
                'content': record.origin_content,
                'reasoning': record.origin_reasoning
            },
            'evolution': record.get_evolution_summary(),
            'contributors': record.get_contributor_summary(),
            'evidence': {
                'total_evidence': len(record.evidence_chain),
                'evidence_by_type': {
                    ev.source_type: sum(
                        1 for e in record.evidence_chain
                        if e.source_type == ev.source_type
                    )
                    for ev in record.evidence_chain
                },
                'evidence_chain': [
                    {
                        'source_type': ev.source_type,
                        'source_id': ev.source_id,
                        'strength': ev.strength,
                        'timestep': ev.timestep
                    }
                    for ev in record.evidence_chain
                ]
            },
            'reasoning_chain': record.reasoning_chain,
            'quality': {
                'confidence': record.confidence,
                'metrics': record.quality_metrics,
                'current_version': {
                    'version': record.current_version.version if record.current_version else None,
                    'confidence': record.current_version.confidence if record.current_version else None
                }
            },
            'metadata': {
                'created_at': record.created_at,
                'last_updated': record.last_updated,
                'tags': record.tags
            }
        }
    
    def generate_summary_report(self) -> Dict[str, Any]:
        """Generate summary report of all provenance."""
        return {
            'total_solutions': len(self.provenance_records),
            'solutions_by_type': {
                sol_type: len(sids)
                for sol_type, sids in self.solution_index.items()
            },
            'solutions_by_agent': {
                agent_id: len(sids)
                for agent_id, sids in self.agent_solutions.items()
            },
            'solutions_by_timestep': {
                timestep: len(sids)
                for timestep, sids in self.timestep_solutions.items()
            },
            'top_contributors': self._get_top_contributors(),
            'solution_evolution_stats': self._get_evolution_stats()
        }
    
    def _get_top_contributors(self, top_n: int = 10) -> List[Dict[str, Any]]:
        """Get top contributing agents."""
        agent_contributions = defaultdict(int)
        for record in self.provenance_records.values():
            for contrib in record.contributors:
                agent_contributions[contrib.agent_id] += 1
        
        sorted_agents = sorted(
            agent_contributions.items(),
            key=lambda x: x[1],
            reverse=True
        )
        
        return [
            {'agent_id': agent_id, 'contribution_count': count}
            for agent_id, count in sorted_agents[:top_n]
        ]
    
    def _get_evolution_stats(self) -> Dict[str, Any]:
        """Get statistics about solution evolution."""
        total_versions = sum(len(r.versions) for r in self.provenance_records.values())
        avg_versions = total_versions / len(self.provenance_records) if self.provenance_records else 0.0
        
        confidence_changes = []
        for record in self.provenance_records.values():
            if len(record.versions) > 1:
                initial_conf = record.versions[0].confidence
                final_conf = record.versions[-1].confidence
                confidence_changes.append(final_conf - initial_conf)
        
        avg_confidence_change = sum(confidence_changes) / len(confidence_changes) if confidence_changes else 0.0
        
        return {
            'total_versions': total_versions,
            'average_versions_per_solution': avg_versions,
            'average_confidence_change': avg_confidence_change,
            'solutions_with_evolution': sum(
                1 for r in self.provenance_records.values()
                if len(r.versions) > 1
            )
        }
    
    def query_by_agent(self, agent_id: str) -> List[ProvenanceRecord]:
        """
        Query solutions by agent.
        
        Phase 12.4: Support provenance queries.
        
        Args:
            agent_id: Agent ID to query
            
        Returns:
            List of ProvenanceRecord objects
        """
        return self.get_agent_solutions(agent_id)
    
    def query_by_timestep(self, timestep: int) -> List[ProvenanceRecord]:
        """
        Query solutions by timestep.
        
        Phase 12.4: Support provenance queries.
        
        Args:
            timestep: Timestep to query
            
        Returns:
            List of ProvenanceRecord objects
        """
        return self.get_timestep_solutions(timestep)
    
    def query_by_type(self, solution_type: str) -> List[ProvenanceRecord]:
        """
        Query solutions by type.
        
        Phase 12.4: Support provenance queries.
        
        Args:
            solution_type: Solution type to query
            
        Returns:
            List of ProvenanceRecord objects
        """
        return self.get_solutions_by_type(solution_type)
    
    def query_by_confidence(
        self,
        min_confidence: float = 0.0,
        max_confidence: float = 1.0
    ) -> List[ProvenanceRecord]:
        """
        Query solutions by confidence range.
        
        Phase 12.4: Support provenance queries.
        
        Args:
            min_confidence: Minimum confidence threshold
            max_confidence: Maximum confidence threshold
            
        Returns:
            List of ProvenanceRecord objects
        """
        results = []
        for record in self.provenance_records.values():
            if min_confidence <= record.confidence <= max_confidence:
                results.append(record)
        return results
    
    def export_to_json(self, filepath: Optional[str] = None) -> Dict[str, Any]:
        """
        Export provenance data to JSON format.
        
        Phase 12.4: Export provenance data.
        
        Args:
            filepath: Optional file path to save JSON (if None, returns dict)
            
        Returns:
            Dictionary with all provenance data
        """
        export_data = {
            'metadata': {
                'export_timestamp': datetime.utcnow().isoformat() + "Z",
                'total_solutions': len(self.provenance_records),
                'version': '1.0'
            },
            'solutions': [],
            'summary': self.generate_summary_report()
        }
        
        # Export all provenance records
        for solution_id, record in self.provenance_records.items():
            solution_data = {
                'solution_id': solution_id,
                'solution_type': record.solution_type,
                'origin': {
                    'agent': record.origin_agent,
                    'timestep': record.origin_timestep,
                    'content': record.origin_content,
                    'reasoning': record.origin_reasoning
                },
                'versions': [
                    {
                        'version': v.version,
                        'timestep': v.timestep,
                        'agent_id': v.agent_id,
                        'content': v.content,
                        'confidence': v.confidence,
                        'quality_metrics': v.quality_metrics,
                        'modifications': v.modifications
                    }
                    for v in record.versions
                ],
                'contributors': [
                    {
                        'agent_id': c.agent_id,
                        'contribution_type': c.contribution_type,
                        'timestep': c.timestep,
                        'contribution': c.contribution,
                        'evidence': c.evidence,
                        'confidence_impact': c.confidence_impact
                    }
                    for c in record.contributors
                ],
                'evidence_chain': [
                    {
                        'source_type': e.source_type,
                        'source_id': e.source_id,
                        'content': e.content,
                        'strength': e.strength,
                        'timestep': e.timestep
                    }
                    for e in record.evidence_chain
                ],
                'reasoning_chain': record.reasoning_chain,
                'confidence': record.confidence,
                'quality_metrics': record.quality_metrics,
                'metadata': {
                    'created_at': record.created_at,
                    'last_updated': record.last_updated,
                    'tags': record.tags
                }
            }
            export_data['solutions'].append(solution_data)
        
        # Save to file if path provided
        if filepath:
            import json
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(export_data, f, indent=2, ensure_ascii=False)
            logger.info("Exported provenance data to %s", filepath)
        
        return export_data
    
    def export_summary_report(self, filepath: Optional[str] = None) -> Dict[str, Any]:
        """
        Export summary report to JSON.
        
        Phase 12.4: Export summary reports.
        
        Args:
            filepath: Optional file path to save JSON (if None, returns dict)
            
        Returns:
            Summary report dictionary
        """
        summary = self.generate_summary_report()
        summary['export_timestamp'] = datetime.utcnow().isoformat() + "Z"
        
        if filepath:
            import json
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(summary, f, indent=2, ensure_ascii=False)
            logger.info("Exported summary report to %s", filepath)
        
        return summary
    
    def reset(self) -> None:
        """Reset all provenance tracking."""
        self.provenance_records.clear()
        self.agent_solutions.clear()
        self.timestep_solutions.clear()
        self.solution_index.clear()
        self._next_solution_id = 1
        logger.info("ProvenanceTracker reset")

