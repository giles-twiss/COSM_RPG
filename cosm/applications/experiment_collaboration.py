"""
Team collaboration experiment with intelligence checkpoints (COSM version).

Phase 7: Refactored from experiments/collaboration.py to use COSM execution engine.
Uses consensus mode for collaborative problem-solving.
"""

import asyncio
from typing import Dict, List, Optional
from datetime import datetime

from cosm.applications.agent_factory import create_cosm_agents
from cosm.applications.debate_consensus import create_consensus_cosm, run_consensus_cosm
from cosm.applications.intelligence_assessment import run_intelligence_test_for_cosm_agent
from cosm.utils.logging_utils import get_logger

logger = get_logger("cosm.applications.experiment_collaboration")

# Import legacy utilities
try:
    from experiments.question_bank import build_question_bank
    from experiments.reporting import save_experiment_report
    from utils.core.ai_helpers import generate_problem_steps_async
except ImportError:
    logger.warning("Legacy experiment utilities not available")
    build_question_bank = None
    save_experiment_report = None
    generate_problem_steps_async = None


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


def _chunk_teams(agents: List, team_size: int) -> List[List]:
    """Chunk agents into teams."""
    teams = []
    for i in range(0, len(agents), team_size):
        teams.append(agents[i:i + team_size])
    return teams


async def run_collaboration_experiment_cosm(
    sim_config: Dict,
    socketio_instance=None,
    stop_flag=None
) -> Dict:
    """
    Run collaboration experiment using COSM framework.
    
    Phase 7: Refactored from experiments/collaboration.py.
    Uses consensus mode for collaborative problem-solving.
    
    Args:
        sim_config: Simulation configuration
        socketio_instance: Socket.IO instance (optional)
        stop_flag: Threading event to signal stop (optional)
        
    Returns:
        Experiment report dictionary
    """
    problem = sim_config.get("simulation", {}).get("problem", "Default problem")
    experiment_config = apply_fast_mode(sim_config.get("intelligence_experiment", {}))
    team_size = experiment_config.get("collaboration_team_size", 3)
    num_problems = experiment_config.get("collaboration_problems", 5)
    baseline_questions = experiment_config.get("baseline_questions", 20)
    per_problem_questions = experiment_config.get("per_problem_questions", 5)
    post_questions = experiment_config.get("post_questions", 20)
    use_fixed = experiment_config.get("use_fixed_question_set", True)
    
    logger.info("Collaboration config: %s", experiment_config)

    # Create COSM agents
    agents = create_cosm_agents(sim_config)
    if not agents:
        return {"error": "No agents created"}

    teams = _chunk_teams(agents, team_size)
    
    # Generate problem steps
    if generate_problem_steps_async:
        problem_steps = await generate_problem_steps_async(problem, num_steps=num_problems)
        steps = problem_steps.get("steps", []) if isinstance(problem_steps, dict) else []
    else:
        steps = []
    
    if not steps:
        steps = [{
            "step_num": i + 1,
            "description": f"Problem step {i + 1}",
            "requirements": "",
            "key_considerations": "",
            "problem_type": "general"
        } for i in range(num_problems)]

    pool_size = experiment_config.get(
        "question_pool_size",
        max(50, baseline_questions + post_questions + per_problem_questions * max(1, num_problems))
    )
    question_bank = await build_question_bank(problem, steps, pool_size, sim_config) if (use_fixed and build_question_bank) else None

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

    # Collaborative problem-solving phases
    for step_index, step_info in enumerate(steps[:num_problems], 1):
        if stop_flag and stop_flag.is_set():
            break
        
        for team_index, team in enumerate(teams, 1):
            if stop_flag and stop_flag.is_set():
                break
            
            # Create problem description for this step
            step_problem = f"{problem}\n\nStep {step_index}: {step_info.get('description', '')}"
            
            # Create config for consensus mode
            team_config = {
                'simulation': {
                    'problem': step_problem,
                    'network_topology': 'fully_connected',
                    **sim_config.get('simulation', {})
                },
                'agents': sim_config.get('agents', {}),
                'intelligence_experiment': sim_config.get('intelligence_experiment', {})
            }
            
            # Temporarily replace agents in config (hack: consensus mode creates its own agents)
            # Instead, we'll create a custom COSM for the team
            from cosm.applications.agent_factory import create_network_for_agents
            from cosm.applications.debate_reality import debate_reality_function
            from cosm.core.cosm import COSM
            
            agent_lookup = {agent.agent_id: agent for agent in team}
            network = create_network_for_agents(
                agents=team,
                topology_type='fully_connected',
                network_params={}
            )
            
            def reality_function_wrapper(current_state: Dict, interactions: List) -> Dict:
                if '_agents' not in current_state:
                    current_state['_agents'] = agent_lookup
                if '_network' not in current_state:
                    current_state['_network'] = network
                new_state = debate_reality_function(current_state, interactions)
                for agent_id, agent in agent_lookup.items():
                    if agent_id in new_state.get('_agents', {}):
                        agent_lookup[agent_id] = new_state['_agents'][agent_id]
                return new_state
            
            initial_state = {
                'problem': step_problem,
                'round': 0,
                'objective_progress': 0.0,
                'consensus_level': 0.0,
                'consensus_agent': None,
                'combat_log': [],
                '_agents': agent_lookup,
                '_network': network,
                'timestep': 0
            }
            
            observation_rules = {
                agent.agent_id: {
                    'problem': True,
                    'round': True,
                    'objective_progress': True,
                    'agents': True,
                    'combat_log': True
                }
                for agent in team
            }
            
            cosm_config = {
                'reality_function': reality_function_wrapper,
                'initial_state': initial_state,
                'observation_rules': observation_rules,
                'network_topology': 'fully_connected',
                'output_type': 'consensus_finding',
                'validation_requirements': {
                    'consensus_threshold': 0.8,
                    'minimum_rounds': 1
                },
                'aggregation_rules': {
                    'method': 'consensus_finding'
                },
                'execution_mode': 'synchronous',
                'monitoring': {'enabled': True}
            }
            
            cosm = COSM(cosm_config)
            cosm.agents = team
            cosm.network = network
            cosm.network.initialize_from_agent_personalities(team)
            
            # Run consensus (collaboration)
            await run_consensus_cosm(
                cosm=cosm,
                max_rounds=experiment_config.get("collaboration_rounds", 5),
                socketio_instance=socketio_instance,
                stop_flag=stop_flag,
                testing_mode=True  # Don't check consensus for experiments
            )

        # Intelligence test after each problem
        test_key = f"collab_step_{step_index}"
        step_questions = question_bank.sample(per_problem_questions, test_key) if question_bank else []
        step_tasks = [
            run_intelligence_test_for_cosm_agent(agent, step_questions, problem, sim_config=sim_config)
            for agent in agents
        ]
        step_results = await asyncio.gather(*step_tasks)
        for agent, (score, _, usage) in zip(agents, step_results):
            checkpoints_by_agent[agent.name].append({
                "step_id": step_index,
                "score": score
            })
            logger.info("Step %d score for %s: %.3f", step_index, agent.name, score)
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
        "experiment": "collaboration",
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "problem": problem,
        "team_size": team_size,
        "problems": num_problems,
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
        report_path = save_experiment_report(report, "collaboration")
        report["report_path"] = report_path

    if socketio_instance:
        socketio_instance.emit("experiment_complete", report)

    return report

