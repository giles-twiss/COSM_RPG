"""
Debate Tournament Mode: COSM-based tournament with bracket system.

Phase 5: Refactored from game_modes/tournament.py to use COSM execution engine.
Handles bracket structure and 1v1 debates using COSM.
"""

import asyncio
from typing import Dict, List, Optional, Callable, Tuple
from datetime import datetime

from cosm.core.cosm import COSM, COSMResult
from cosm.applications.agent_factory import create_cosm_agents, create_network_for_agents
from cosm.applications.debate_reality import debate_reality_function
from cosm.utils.logging_utils import get_logger

logger = get_logger("cosm.applications.debate_tournament")


def validate_bracket_size(num_agents: int) -> bool:
    """Validate that number of agents is valid for tournament bracket."""
    return num_agents in [2, 4, 8, 16]


def build_bracket_structure(agents: List) -> List[List[Tuple]]:
    """
    Build tournament bracket structure.
    
    Args:
        agents: List of agents
        
    Returns:
        List of rounds, each round contains list of (agent1, agent2) tuples
    """
    num_agents = len(agents)
    num_rounds = int(num_agents.bit_length() - 1)  # log2(num_agents)
    
    bracket = []
    current_agents = agents.copy()
    
    for round_num in range(num_rounds):
        round_pairs = []
        for i in range(0, len(current_agents), 2):
            if i + 1 < len(current_agents):
                round_pairs.append((current_agents[i], current_agents[i + 1]))
        bracket.append(round_pairs)
        # For next round, we'll use winners (handled by tournament execution)
        current_agents = current_agents[:len(round_pairs)]  # Placeholder
    
    return bracket


async def create_1v1_debate_cosm(
    agent1,
    agent2,
    problem: str,
    max_rounds: int = 5,
    socketio_instance=None,
    stop_flag=None,
    debate_id: str = None
) -> COSM:
    """
    Create COSM instance for 1v1 debate.
    
    Phase 5: Uses COSM execution engine for 1v1 debates.
    
    Args:
        agent1: First debater
        agent2: Second debater
        problem: Problem statement
        max_rounds: Maximum rounds per debate
        socketio_instance: Socket.IO instance (optional)
        stop_flag: Threading event to signal stop (optional)
        debate_id: Unique identifier for this debate (optional)
        
    Returns:
        Initialized COSM instance for 1v1 debate
    """
    agents = [agent1, agent2]
    agent_lookup = {agent.agent_id: agent for agent in agents}
    
    # Create network for 1v1 (fully connected)
    network = create_network_for_agents(
        agents=agents,
        topology_type='fully_connected',
        network_params={}
    )
    
    # Create reality function wrapper
    def reality_function_wrapper(current_state: Dict, interactions: List) -> Dict:
        """Wrapper that injects agents into state."""
        if '_agents' not in current_state:
            current_state['_agents'] = agent_lookup
        if '_network' not in current_state:
            current_state['_network'] = network
        
        new_state = debate_reality_function(current_state, interactions)
        
        # Update agent lookup
        for agent_id, agent in agent_lookup.items():
            if agent_id in new_state.get('_agents', {}):
                agent_lookup[agent_id] = new_state['_agents'][agent_id]
        
        return new_state
    
    # Create initial state
    initial_state = {
        'problem': problem,
        'round': 0,
        'debate_id': debate_id or f"{agent1.name}_vs_{agent2.name}",
        'debater1': agent1.agent_id,
        'debater2': agent2.agent_id,
        'combat_log': [],
        '_agents': agent_lookup,
        '_network': network,
        'timestep': 0
    }
    
    # Observation rules
    observation_rules = {
        agent.agent_id: {
            'problem': True,
            'round': True,
            'agents': True,
            'combat_log': True
        }
        for agent in agents
    }
    
    # COSM configuration
    cosm_config = {
        'reality_function': reality_function_wrapper,
        'initial_state': initial_state,
        'observation_rules': observation_rules,
        'network_topology': 'fully_connected',
        'output_type': 'debate_winner',
        'validation_requirements': {
            'max_rounds': max_rounds
        },
        'aggregation_rules': {
            'method': 'best_agent'
        },
        'execution_mode': 'synchronous',
        'monitoring': {
            'enabled': True
        }
    }
    
    cosm = COSM(cosm_config)
    cosm.agents = agents
    cosm.network = network
    cosm.network.initialize_from_agent_personalities(agents)
    
    # Store references
    cosm._socketio_instance = socketio_instance
    cosm._stop_flag = stop_flag
    cosm._debate_id = debate_id
    
    return cosm


async def run_1v1_debate_cosm(
    cosm: COSM,
    max_rounds: int = 5,
    on_round_end: Optional[Callable] = None
) -> Dict:
    """
    Run 1v1 debate COSM.
    
    Phase 5: Uses COSM execution engine.
    
    Args:
        cosm: COSM instance for 1v1 debate
        max_rounds: Maximum rounds
        on_round_end: Callback for end of round
        
    Returns:
        Dictionary with debate results
    """
    debater1_id = cosm.environment.get_state().get('debater1')
    debater2_id = cosm.environment.get_state().get('debater2')
    
    debater1 = next((a for a in cosm.agents if a.agent_id == debater1_id), None)
    debater2 = next((a for a in cosm.agents if a.agent_id == debater2_id), None)
    
    if not debater1 or not debater2:
        return {'error': 'Debaters not found'}
    
    # Run debate rounds
    final_round = 0
    
    for round_num in range(1, max_rounds + 1):
        if cosm._stop_flag and cosm._stop_flag.is_set():
            break

        # Advance round/timestep BEFORE processing so combat_log tags align.
        env_state = cosm.environment.get_state()
        env_state["round"] = round_num
        env_state["timestep"] = round_num

        # Process timestep
        timestep_result = await cosm.execution_engine.process_timestep(
            cosm.environment,
            cosm.agents,
            cosm.network
        )
        
        final_round = round_num
        
        # Monitor
        from cosm.core.cosm_state import COSMState
        cosm_state = COSMState.from_cosm(cosm)
        monitoring_report = cosm.global_monitor.process_timestep(cosm_state)
        cosm.monitoring_reports.append(monitoring_report)
        
        # Emit round update
        if cosm._socketio_instance:
            _emit_debate_round_update(cosm, round_num, timestep_result)
        
        # Call round end callback
        if on_round_end:
            try:
                on_round_end(round_num, cosm.agents, env_state.get('combat_log', []))
            except Exception as e:
                logger.warning("Error in on_round_end: %s", e)
        
        # Check for winner (one agent's HP reaches 0 or significantly lower)
        debater1_hp = debater1.conditions.game_properties.get('hp', 100.0)
        debater2_hp = debater2.conditions.game_properties.get('hp', 100.0)
        
        if debater1_hp <= 0 or debater2_hp <= 0:
            break
        
        # Check max rounds
        if round_num >= max_rounds:
            break
    
    # Determine winner
    final_hp1 = debater1.conditions.game_properties.get('hp', 100.0)
    final_hp2 = debater2.conditions.game_properties.get('hp', 100.0)
    
    if final_hp1 > final_hp2:
        winner = debater1
        loser = debater2
    elif final_hp2 > final_hp1:
        winner = debater2
        loser = debater1
    else:
        # Tie - use other metrics
        winner = debater1 if debater1.conditions.lifepoints > debater2.conditions.lifepoints else debater2
        loser = debater2 if winner == debater1 else debater1
    
    env_state = cosm.environment.get_state()
    
    return {
        'winner': winner,
        'loser': loser,
        'final_round': final_round,
        'debater1_hp': final_hp1,
        'debater2_hp': final_hp2,
        'combat_log': env_state.get('combat_log', []),
        'cosm_result': COSMResult(
            output={'winner': winner.agent_id},
            final_state=COSMState.from_cosm(cosm),
            timesteps=final_round,
            monitoring_reports=cosm.monitoring_reports
        )
    }


def _emit_debate_round_update(cosm: COSM, round_num: int, timestep_result) -> None:
    """Emit debate round update to frontend."""
    if not cosm._socketio_instance:
        return
    
    try:
        # Phase 6: Emit a stable, LLM-free visualization payload compatible with frontend.
        # Uses the same payload shape as consensus viz: {round, nodes, links, battle_log}
        from utils.viz_payload import build_round_payload

        env_state = cosm.environment.get_state()
        debater1_id = env_state.get('debater1')
        debater2_id = env_state.get('debater2')
        
        debater1 = next((a for a in cosm.agents if a.agent_id == debater1_id), None)
        debater2 = next((a for a in cosm.agents if a.agent_id == debater2_id), None)
        
        if debater1 and debater2:
            combat_log = env_state.get("combat_log", [])

            # Viz payload (LLM-free by default)
            payload = build_round_payload(
                round_num=round_num,
                agents=[debater1, debater2],
                combat_log=combat_log,
                llm_scoring=False,
                llm_coloring=False,
            )

            # Keep tournament-specific fields for UI wiring
            payload["debate_id"] = cosm._debate_id
            payload["debater1"] = {
                "name": debater1.name,
                "hp": debater1.conditions.game_properties.get("hp", 0),
                "max_hp": debater1.conditions.game_properties.get("max_hp", 100),
            }
            payload["debater2"] = {
                "name": debater2.name,
                "hp": debater2.conditions.game_properties.get("hp", 0),
                "max_hp": debater2.conditions.game_properties.get("max_hp", 100),
            }
            
            cosm._socketio_instance.emit('debate_round', payload)
    except Exception as e:
        logger.warning("Error emitting debate round update: %s", e)


async def run_tournament_cosm(
    agents: List,
    problem: str,
    bracket: List[List[Tuple]],
    max_rounds_per_debate: int = 5,
    socketio_instance=None,
    stop_flag=None
) -> Dict:
    """
    Run tournament using COSM execution engine.
    
    Phase 5: Uses COSM for all debates.
    
    Args:
        agents: List of all agents
        problem: Problem statement
        bracket: Bracket structure (from build_bracket_structure)
        max_rounds_per_debate: Maximum rounds per 1v1 debate
        socketio_instance: Socket.IO instance (optional)
        stop_flag: Threading event (optional)
        
    Returns:
        Dictionary with tournament results
    """
    winners = agents.copy()
    tournament_results = {
        'rounds': [],
        'final_winner': None,
        'bracket_history': []
    }
    
    round_num = 1
    
    for round_pairs in bracket:
        if stop_flag and stop_flag.is_set():
            break
        
        logger.info("TOURNAMENT ROUND %s", round_num)
        
        # Get current winners for this round
        current_debaters = winners[:len(round_pairs) * 2]
        if len(current_debaters) < len(round_pairs) * 2:
            # Fill with byes if needed
            current_debaters.extend([None] * (len(round_pairs) * 2 - len(current_debaters)))
        
        round_winners = []
        round_results = []
        
        # Run all debates in parallel
        debate_tasks = []
        for idx, (agent1_template, agent2_template) in enumerate(round_pairs):
            # Find actual agents
            agent1 = next((a for a in current_debaters if a and a.name == agent1_template.name), None)
            agent2 = next((a for a in current_debaters if a and a.name == agent2_template.name), None)
            
            if not agent1 or not agent2:
                continue
            
            debate_id = f"round{round_num}_debate{idx+1}"
            
            # Create and run debate
            cosm = await create_1v1_debate_cosm(
                agent1=agent1,
                agent2=agent2,
                problem=problem,
                max_rounds=max_rounds_per_debate,
                socketio_instance=socketio_instance,
                stop_flag=stop_flag,
                debate_id=debate_id
            )
            
            task = run_1v1_debate_cosm(cosm, max_rounds=max_rounds_per_debate)
            debate_tasks.append((agent1, agent2, task, debate_id))
        
        # Wait for all debates
        debate_results = await asyncio.gather(*[task for _, _, task, _ in debate_tasks])
        
        # Process results
        for (agent1, agent2, _, debate_id), result in zip(debate_tasks, debate_results):
            if 'error' in result:
                continue
            
            winner = result['winner']
            round_winners.append(winner)
            round_results.append({
                'debate_id': debate_id,
                'agent1': agent1.name,
                'agent2': agent2.name,
                'winner': winner.name,
                'final_round': result['final_round']
            })
            
            logger.info("%s vs %s: %s wins", agent1.name, agent2.name, winner.name)
        
        tournament_results['rounds'].append({
            'round_num': round_num,
            'results': round_results
        })
        
        winners = round_winners
        round_num += 1
        
        if len(winners) == 1:
            break
    
    # Final winner
    if winners:
        tournament_results['final_winner'] = winners[0]
    
    return tournament_results


# Main entry point
async def run_tournament_async(
    sim_config: Dict,
    socketio_instance=None,
    stop_flag=None
) -> Dict:
    """
    Main entry point for tournament mode (replaces game_modes/tournament.py).
    
    Phase 5: Uses COSM execution engine.
    
    Args:
        sim_config: Simulation configuration dictionary
        socketio_instance: Socket.IO instance
        stop_flag: Threading event
        
    Returns:
        Dictionary with tournament results
    """
    sim = sim_config.get('simulation', {})
    problem = sim.get('problem', 'Default problem')
    
    tournament_config = sim_config.get('tournament', {})
    max_rounds_per_debate = tournament_config.get('max_rounds_per_debate', 5)
    
    # Create COSM agents
    agents = create_cosm_agents(
        config=sim_config,
        initialize_network=False,
        initialize_relationships=True
    )
    
    num_agents = len(agents)
    if not validate_bracket_size(num_agents):
        error_msg = f"Invalid number of agents: {num_agents}. Must be 2, 4, 8, or 16."
        logger.warning("%s", error_msg)
        if socketio_instance:
            socketio_instance.emit('tournament_error', {'message': error_msg})
        return {'error': error_msg}
    
    # Build bracket
    bracket = build_bracket_structure(agents)
    
    # Emit tournament start
    if socketio_instance:
        socketio_instance.emit('tournament_start', {
            'num_agents': num_agents,
            'num_rounds': len(bracket),
            'bracket': [
                [
                    {'agent1': pair[0].name, 'agent2': pair[1].name}
                    for pair in round_pairs
                ]
                for round_pairs in bracket
            ]
        })
    
    # Run tournament
    results = await run_tournament_cosm(
        agents=agents,
        problem=problem,
        bracket=bracket,
        max_rounds_per_debate=max_rounds_per_debate,
        socketio_instance=socketio_instance,
        stop_flag=stop_flag
    )
    
    # Emit tournament complete
    if socketio_instance:
        socketio_instance.emit('tournament_complete', {
            'winner': results.get('final_winner').name if results.get('final_winner') else None,
            'rounds': results.get('rounds', [])
        })
    
    return results

