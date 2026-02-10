"""
Intelligence Assessment: COSM application for testing agent intelligence.

Phase 7: Wraps legacy intelligence assessment to work with COSM agents.
Provides baseline and post-test capabilities for experiments.
"""

import asyncio
from typing import Dict, List, Optional, Tuple

from cosm.core.agent import Agent
from cosm.adapters.legacy_agent import create_legacy_agent_adapter


async def assess_cosm_agent_on_problem_async(
    agent: Agent,
    problem_data: Dict,
    original_problem: str = "",
    sim_config: Optional[Dict] = None
) -> Dict:
    """
    Assess a COSM agent on an intelligence test problem.
    
    Phase 7: Wraps legacy assess_agent_on_problem_async to work with COSM agents.
    
    Args:
        agent: COSM Agent instance
        problem_data: Question/problem data dict
        original_problem: Original debate problem (for context)
        sim_config: Simulation configuration
        
    Returns:
        Dict with assessment results:
        {
            'agent_answer': str,
            'correct_answer': str,
            'is_correct': bool,
            'score': float,
            'web_search_used': bool,
            'market_lookup_used': bool,
            'market_purchase_used': bool
        }
    """
    try:
        from game_modes.intelligence_assessment import assess_agent_on_problem_async
        
        # Create legacy adapter for COSM agent
        legacy_agent = create_legacy_agent_adapter(agent)
        
        if not legacy_agent:
            return {
                'agent_answer': '',
                'correct_answer': problem_data.get('correct_answer', ''),
                'is_correct': False,
                'score': 0.0,
                'web_search_used': False,
                'market_lookup_used': False,
                'market_purchase_used': False
            }
        
        # Call legacy assessment function
        result = await assess_agent_on_problem_async(
            agent=legacy_agent,
            problem_data=problem_data,
            original_problem=original_problem,
            sim_config=sim_config
        )
        
        return result
        
    except Exception as e:
        print(f"[intelligence_assessment] Error assessing COSM agent {agent.name}: {e}")
        import traceback
        traceback.print_exc()
        return {
            'agent_answer': '',
            'correct_answer': problem_data.get('correct_answer', ''),
            'is_correct': False,
            'score': 0.0,
            'web_search_used': False,
            'market_lookup_used': False,
            'market_purchase_used': False
        }


async def run_intelligence_test_for_cosm_agent(
    agent: Agent,
    questions: List[Dict],
    problem: str,
    sim_config: Optional[Dict] = None
) -> Tuple[float, List[Dict], Dict]:
    """
    Run intelligence test for a COSM agent.
    
    Phase 7: Wraps legacy run_intelligence_test_for_agent to work with COSM agents.
    
    Args:
        agent: COSM Agent instance
        questions: List of question dicts
        problem: Original problem context
        sim_config: Simulation configuration
        
    Returns:
        Tuple of (accuracy, results_list, tool_usage_dict)
    """
    if not questions:
        return 0.0, [], {"web_search_used": 0, "market_lookup_used": 0, "market_purchase_used": 0}
    
    # Filter questions (same logic as legacy)
    original_problem_norm = " ".join((problem or "").lower().split())
    filtered_questions: List[Dict] = []
    for q in questions:
        q_text = (q.get("question") or "").strip()
        if not q_text:
            continue
        if " ".join(q_text.lower().split()) == original_problem_norm:
            continue
        filtered_questions.append(q)
    
    if not filtered_questions:
        raise RuntimeError(
            "No usable intelligence questions (all empty or identical to debate problem)."
        )
    
    results = []
    for question in filtered_questions:
        result = await assess_cosm_agent_on_problem_async(
            agent=agent,
            problem_data=question,
            original_problem=problem,
            sim_config=sim_config
        )
        results.append(result)
    
    correct = sum(1 for r in results if r.get("is_correct"))
    accuracy = correct / max(1, len(results))
    usage = {
        "web_search_used": sum(1 for r in results if r.get("web_search_used")),
        "market_lookup_used": sum(1 for r in results if r.get("market_lookup_used")),
        "market_purchase_used": sum(1 for r in results if r.get("market_purchase_used"))
    }
    
    return accuracy, results, usage

