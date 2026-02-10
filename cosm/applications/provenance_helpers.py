"""
Provenance Helper Functions

Phase 12.3: Helper functions for extracting and tracking solutions from actions.
"""

from typing import Dict, Optional, List
from cosm.core.agent_action import AgentAction
from cosm.tracking.provenance import ProvenanceTracker, EvidenceLink


def extract_solution_from_action(
    action: AgentAction,
    agent,
    timestep: int
) -> Optional[Dict]:
    """
    Extract solution information from an action.
    
    Phase 12.3: Comprehensive solution extraction from any action type.
    
    Args:
        action: AgentAction to extract solution from
        agent: Agent that performed the action
        timestep: Current timestep
        
    Returns:
        Dict with solution info if found, None otherwise
    """
    # Check action parameters for solution
    solution_content = action.action_parameters.get('current_solution_view', '')
    
    # If not in action, check agent's model_of_reality
    if not solution_content:
        solution_content = agent.model_of_reality.get('current_understanding', {}).get('solution', '')
        if not solution_content:
            solution_content = agent.model_of_reality.get('solution', '')
    
    # If still no solution, check if action type suggests a solution
    if not solution_content:
        # Some actions may contain solutions in their reasoning
        reasoning = action.reasoning_trace or action.action_parameters.get('reasoning', '')
        # Check if reasoning contains solution-like content (heuristic)
        if len(reasoning) > 100 and any(keyword in reasoning.lower() for keyword in ['solution', 'approach', 'strategy', 'proposal']):
            solution_content = reasoning[:500]  # Use first 500 chars as solution
    
    if not solution_content or len(solution_content.strip()) < 10:
        return None
    
    # Extract reasoning
    reasoning = action.reasoning_trace or action.action_parameters.get('reasoning', '')
    reasoning_steps = action.action_parameters.get('reasoning_steps', [])
    if reasoning_steps:
        reasoning = ' | '.join(reasoning_steps) if isinstance(reasoning_steps, list) else str(reasoning_steps)
    
    # Determine solution type based on action type
    solution_type_map = {
        'synthesize': 'synthesis',
        'argue': 'proposal',
        'support': 'enhancement',
        'defend': 'validation',
        'probe': 'discovery'
    }
    solution_type = solution_type_map.get(action.action_type, 'proposal')
    
    # Extract confidence if available
    confidence = action.action_parameters.get('solution_confidence')
    if confidence is None:
        # Estimate confidence based on action type and agent state
        confidence = _estimate_solution_confidence(action, agent)
    
    return {
        'content': solution_content,
        'reasoning': reasoning,
        'solution_type': solution_type,
        'confidence': confidence,
        'agent_id': action.agent_id,
        'timestep': timestep,
        'action_type': action.action_type
    }


def _estimate_solution_confidence(action: AgentAction, agent) -> float:
    """Estimate confidence in solution based on action and agent state."""
    base_confidence = 0.5
    
    # Action type confidence modifiers
    action_confidence = {
        'synthesize': 0.8,
        'argue': 0.6,
        'support': 0.7,
        'defend': 0.65,
        'probe': 0.5
    }
    base_confidence = action_confidence.get(action.action_type, 0.5)
    
    # Agent intelligence modifier
    if hasattr(agent, 'intelligence_rating'):
        intelligence = agent.intelligence_rating if isinstance(agent.intelligence_rating, (int, float)) else 0.5
        base_confidence = base_confidence * 0.7 + (intelligence / 100.0) * 0.3
    
    return min(1.0, base_confidence)


def extract_evidence_from_agent(
    agent,
    problem_type: str = 'general',
    max_evidence: int = 3
) -> List[EvidenceLink]:
    """
    Extract evidence links from agent's memory.
    
    Phase 12.3: Comprehensive evidence extraction from agent memory.
    
    Args:
        agent: Agent to extract evidence from
        problem_type: Type of problem (for relevance filtering)
        max_evidence: Maximum number of evidence items to extract
        
    Returns:
        List of EvidenceLink objects
    """
    evidence_links = []
    
    # Extract from semantic memory
    if hasattr(agent, 'memory_semantic') and agent.memory_semantic:
        try:
            relevant_knowledge = agent.memory_semantic.retrieve_relevant(
                query=problem_type,
                problem_type=problem_type
            )[:max_evidence]
            
            for knowledge in relevant_knowledge:
                evidence_links.append(
                    EvidenceLink(
                        source_type="memory",
                        source_id=getattr(knowledge, 'knowledge_id', 'unknown'),
                        content=getattr(knowledge, 'content', '')[:200],
                        strength=getattr(knowledge, 'confidence', 0.5),
                        timestep=0  # Will be set by caller
                    )
                )
        except Exception:
            pass  # Evidence extraction is optional
    
    # Extract from episodic memory (recent episodes)
    if hasattr(agent, 'memory_episodic') and agent.memory_episodic:
        try:
            # Get recent episodes
            recent_episodes = getattr(agent.memory_episodic, 'episodes', [])[-max_evidence:]
            for episode in recent_episodes:
                if hasattr(episode, 'what') and hasattr(episode, 'outcome'):
                    evidence_links.append(
                        EvidenceLink(
                            source_type="episode",
                            source_id=getattr(episode, 'episode_id', 'unknown'),
                            content=f"{getattr(episode, 'what', '')[:100]} -> {getattr(episode, 'outcome', '')[:100]}",
                            strength=getattr(episode, 'strength', 0.5),
                            timestep=getattr(episode, 'round_num', 0)
                        )
                    )
        except Exception:
            pass
    
    return evidence_links


def track_solution_from_action(
    action: AgentAction,
    agent,
    timestep: int,
    provenance_tracker: ProvenanceTracker,
    state: Dict
) -> Optional[str]:
    """
    Track solution from any action type.
    
    Phase 12.3: Universal solution tracking from any action.
    
    Args:
        action: AgentAction to track
        agent: Agent that performed the action
        timestep: Current timestep
        provenance_tracker: ProvenanceTracker instance
        state: Current environment state
        
    Returns:
        Solution ID if tracked, None otherwise
    """
    # Extract solution info
    solution_info = extract_solution_from_action(action, agent, timestep)
    if not solution_info:
        return None
    
    # Extract evidence
    problem_type = state.get('problem_type', 'general')
    evidence_links = extract_evidence_from_agent(agent, problem_type)
    for ev in evidence_links:
        ev.timestep = timestep  # Update timestep
    
    # Calculate quality metrics
    quality_metrics = {
        'action_type': action.action_type,
        'agent_intelligence': getattr(agent, 'intelligence_rating', 0.5) if hasattr(agent, 'intelligence_rating') else 0.5
    }
    
    # Track solution proposal
    solution_id = provenance_tracker.track_solution_proposal(
        agent_id=solution_info['agent_id'],
        timestep=timestep,
        solution_content=solution_info['content'],
        solution_type=solution_info['solution_type'],
        reasoning=solution_info['reasoning'],
        quality_metrics=quality_metrics,
        confidence=solution_info['confidence'],
        evidence=evidence_links if evidence_links else None
    )
    
    return solution_id


def check_solution_modification(
    action: AgentAction,
    agent,
    timestep: int,
    provenance_tracker: ProvenanceTracker,
    existing_solutions: List[str]
) -> Optional[str]:
    """
    Check if action modifies an existing solution.
    
    Phase 12.3: Detect and track solution modifications.
    
    Args:
        action: AgentAction to check
        agent: Agent that performed the action
        timestep: Current timestep
        provenance_tracker: ProvenanceTracker instance
        existing_solutions: List of existing solution IDs to check against
        
    Returns:
        Solution ID if modification tracked, None otherwise
    """
    # Extract solution from action
    solution_info = extract_solution_from_action(action, agent, timestep)
    if not solution_info:
        return None
    
    # Check if this solution is similar to existing ones
    # Simple heuristic: check if content is similar (could be enhanced with embeddings)
    for solution_id in existing_solutions:
        record = provenance_tracker.get_provenance(solution_id)
        if not record:
            continue
        
        # Check if current solution references or builds on existing
        existing_content = record.current_version.content if record.current_version else record.origin_content
        new_content = solution_info['content']
        
        # Simple similarity check (could be enhanced)
        if len(new_content) > 50 and len(existing_content) > 50:
            # Check for overlap or reference
            if any(word in new_content.lower() for word in existing_content.lower().split()[:10]):
                # This might be a modification
                modifications = [f"Modified by {agent.agent_id} via {action.action_type}"]
                
                provenance_tracker.track_solution_modification(
                    solution_id=solution_id,
                    agent_id=agent.agent_id,
                    timestep=timestep,
                    new_content=new_content,
                    modifications=modifications,
                    quality_metrics={'action_type': action.action_type},
                    confidence=solution_info['confidence']
                )
                
                return solution_id
    
    return None

