"""
Tournament-style experiment using 1v1 debates with intelligence checkpoints (COSM version).

Phase 7: Refactored from experiments/tournament.py to use COSM execution engine.
"""

import random
import asyncio
from typing import Dict, List, Optional
from datetime import datetime

from cosm.applications.agent_factory import create_cosm_agents
from cosm.applications.debate_tournament import run_tournament_cosm, build_bracket_structure
from cosm.applications.intelligence_assessment import run_intelligence_test_for_cosm_agent
from cosm.utils.logging_utils import get_logger

logger = get_logger("cosm.applications.experiment_tournament")

# Import legacy utilities
try:
    from experiments.question_bank import build_question_bank
    from experiments.reporting import save_experiment_report
except ImportError:
    logger.warning("Legacy experiment utilities not available")
    build_question_bank = None
    save_experiment_report = None


def reset_cosm_agent_state(agent) -> None:
    """Reset COSM agent combat state between matches."""
    game_props = agent.conditions.game_properties
    game_props['hp'] = game_props.get('max_hp', 100.0)
    game_props['ep'] = game_props.get('max_ep', 3.0)
    game_props['status_effects'] = []
    game_props['silenced'] = False
    game_props['silenced_turns'] = 0
    game_props['consecutive_argues'] = 0


def compute_personality_drift(agent) -> float:
    """Compute personality drift from initial position."""
    import math
    if not hasattr(agent, 'current_position') or not hasattr(agent, 'personality_position'):
        return 0.0
    if not agent.current_position or not agent.personality_position:
        return 0.0
    
    dimensions = set(agent.current_position.keys()) | set(agent.personality_position.keys())
    if not dimensions:
        return 0.0
    return math.sqrt(
        sum((agent.current_position.get(d, 0.0) - agent.personality_position.get(d, 0.0)) ** 2 for d in dimensions)
    )


def count_conviction_shifts(agent) -> int:
    """Count conviction shifts."""
    if not hasattr(agent, 'conviction_spectrums') or not agent.conviction_spectrums:
        return 0
    return sum(1 for spectrum in agent.conviction_spectrums.values() if hasattr(spectrum, 'has_crossed_threshold') and spectrum.has_crossed_threshold())


def build_agent_report(
    agent,
    baseline_score: float,
    checkpoints: List[Dict],
    post_score: float,
    tool_usage: Optional[Dict] = None
) -> Dict:
    """Build agent report for experiment results."""
    conviction_changes_count = 0
    if hasattr(agent, 'memory_episodic'):
        try:
            pass  # Placeholder for conviction changes tracking
        except:
            pass
    
    return {
        "name": agent.name,
        "personality": agent.personality if isinstance(agent.personality, dict) else {"type": str(agent.personality)},
        "baseline_score": baseline_score,
        "checkpoints": checkpoints,
        "post_score": post_score,
        "delta": post_score - baseline_score,
        "personality_drift": compute_personality_drift(agent),
        "conviction_shift_count": count_conviction_shifts(agent),
        "belief_change_count": conviction_changes_count,
        "tool_usage": tool_usage or {"web_search_used": 0, "market_lookup_used": 0, "market_purchase_used": 0}
    }


def apply_fast_mode(experiment_config: Dict) -> Dict:
    """Apply fast mode overrides to experiment config."""
    if not experiment_config:
        return {}
    run_mode = (experiment_config.get("run_mode") or "standard").lower().strip()
    if experiment_config.get("fast_mode", False):
        run_mode = "fast"
    elif experiment_config.get("quick_mode", False):
        run_mode = "quick"

    if run_mode == "fast":
        overrides = experiment_config.get("fast_mode_overrides") or {
            "baseline_questions": 2,
            "per_match_questions": 1,
            "per_problem_questions": 1,
            "post_questions": 2,
            "question_pool_size": 12,
            "match_rounds": 1,
            "collaboration_problems": 2
        }
    elif run_mode == "quick":
        overrides = experiment_config.get("quick_mode_overrides") or {
            "baseline_questions": 4,
            "per_match_questions": 1,
            "per_problem_questions": 1,
            "post_questions": 4,
            "question_pool_size": 24,
            "match_rounds": 2,
            "collaboration_problems": 3
        }
    else:
        overrides = {}

    result = experiment_config.copy()
    result.update(overrides)
    return result


async def run_tournament_experiment_cosm(
    sim_config: Dict,
    socketio_instance=None,
    stop_flag=None
) -> Dict:
    """
    Run tournament experiment using COSM framework.
    
    Phase 7: Refactored from experiments/tournament.py.
    Uses COSM tournament mode with intelligence checkpoints.
    
    Args:
        sim_config: Simulation configuration
        socketio_instance: Socket.IO instance (optional)
        stop_flag: Threading event to signal stop (optional)
        
    Returns:
        Experiment report dictionary
    """
    problem = sim_config.get("simulation", {}).get("problem", "Default problem")
    experiment_config = apply_fast_mode(sim_config.get("intelligence_experiment", {}))
    match_rounds = experiment_config.get("match_rounds", 3)
    baseline_questions = experiment_config.get("baseline_questions", 20)
    per_match_questions = experiment_config.get("per_match_questions", 5)
    post_questions = experiment_config.get("post_questions", 20)
    use_fixed = experiment_config.get("use_fixed_question_set", True)
    seed = experiment_config.get("bracket_seed", 42)
    
    logger.info("Tournament config: %s", experiment_config)

    # Create COSM agents
    agents = create_cosm_agents(sim_config)
    if not agents:
        return {"error": "No agents created"}

    # Shuffle agents for bracket
    random.Random(seed).shuffle(agents)

    pool_size = experiment_config.get(
        "question_pool_size",
        max(50, baseline_questions + post_questions + per_match_questions * max(1, len(agents)))
    )
    question_bank = await build_question_bank(problem, [{"step_num": 1, "description": problem}], pool_size, sim_config) if (use_fixed and build_question_bank) else None

    baseline_scores = {}
    checkpoints_by_agent = {agent.name: [] for agent in agents}
    post_scores = {}
    tool_usage = {agent.name: {"web_search_used": 0, "market_lookup_used": 0, "market_purchase_used": 0} for agent in agents}

    # Baseline test
    baseline_questions_list = question_bank.sample(baseline_questions, "baseline") if question_bank else []
    baseline_tasks = [
        run_intelligence_test_for_cosm_agent(agent, baseline_questions_list, problem, sim_config=sim_config)
        for agent in agents
    ]
    baseline_results = await asyncio.gather(*baseline_tasks)
    for agent, (score, _, usage) in zip(agents, baseline_results):
        baseline_scores[agent.name] = score
        logger.info("Baseline score for %s: %.3f", agent.name, score)
        tool_usage[agent.name]["web_search_used"] += usage["web_search_used"]
        tool_usage[agent.name]["market_lookup_used"] += usage["market_lookup_used"]
        tool_usage[agent.name]["market_purchase_used"] += usage["market_purchase_used"]

    # Build bracket structure
    bracket = build_bracket_structure(agents)
    
    # Track match results for intelligence testing
    match_results = []
    
    # Run tournament using COSM
    tournament_result = await run_tournament_cosm(
        agents=agents,
        problem=problem,
        bracket=bracket,
        max_rounds_per_debate=match_rounds,
        socketio_instance=socketio_instance,
        stop_flag=stop_flag
    )
    
    # Extract match results from tournament_result
    for round_info in tournament_result.get('rounds', []):
        round_num = round_info.get('round_num', 0)
        for match_info in round_info.get('results', []):
            match_results.append({
                'match_id': match_info.get('debate_id', ''),
                'winner': match_info.get('winner', ''),
                'loser': match_info.get('agent1') if match_info.get('winner') == match_info.get('agent2') else match_info.get('agent2'),
                'round': round_num,
                'debate_rounds': match_info.get('final_round', match_rounds)
            })
    
    # Intelligence tests after each match
    for match_info in match_results:
        match_id = match_info['match_id']
        winner_name = match_info.get('winner')
        loser_name = match_info.get('loser')
        
        match_questions = question_bank.sample(per_match_questions, match_id) if question_bank else []
        
        # Test both participants
        test_tasks = []
        test_agents = []
        for agent in agents:
            if agent.name == winner_name or agent.name == loser_name:
                test_tasks.append(run_intelligence_test_for_cosm_agent(agent, match_questions, problem, sim_config=sim_config))
                test_agents.append(agent)
        
        if test_tasks:
            test_results = await asyncio.gather(*test_tasks)
            for agent, (score, _, usage) in zip(test_agents, test_results):
                checkpoints_by_agent[agent.name].append({
                    "match_id": match_id,
                    "round": match_info.get('round', 0),
                    "score": score,
                    "debate_rounds": match_info.get('debate_rounds', match_rounds)
                })
                logger.info("Match %s score for %s: %.3f", match_id, agent.name, score)
                tool_usage[agent.name]["web_search_used"] += usage["web_search_used"]
                tool_usage[agent.name]["market_lookup_used"] += usage["market_lookup_used"]
                tool_usage[agent.name]["market_purchase_used"] += usage["market_purchase_used"]

    # Post-test
    post_questions_list = question_bank.sample(post_questions, "post") if question_bank else []
    post_tasks = [
        run_intelligence_test_for_cosm_agent(agent, post_questions_list, problem, sim_config=sim_config)
        for agent in agents
    ]
    post_results = await asyncio.gather(*post_tasks)
    for agent, (score, _, usage) in zip(agents, post_results):
        post_scores[agent.name] = score
        delta = score - baseline_scores.get(agent.name, 0.0)
        logger.info("Post score for %s: %.3f (delta %.3f)", agent.name, score, delta)
        tool_usage[agent.name]["web_search_used"] += usage["web_search_used"]
        tool_usage[agent.name]["market_lookup_used"] += usage["market_lookup_used"]
        tool_usage[agent.name]["market_purchase_used"] += usage["market_purchase_used"]

    # Build report
    report = {
        "experiment": "tournament",
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "problem": problem,
        "match_rounds": match_rounds,
        "tournament_winner": tournament_result.get("final_winner"),
        "agents": [
            build_agent_report(
                agent,
                baseline_scores.get(agent.name, 0.0),
                checkpoints_by_agent.get(agent.name, []),
                post_scores.get(agent.name, 0.0),
                tool_usage=tool_usage.get(agent.name)
            )
            for agent in agents
        ]
    }

    if save_experiment_report:
        report_path = save_experiment_report(report, "tournament")
        report["report_path"] = report_path

    if socketio_instance:
        socketio_instance.emit("experiment_complete", report)

    return report

