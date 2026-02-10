"""
Debate Consensus Mode: COSM-based consensus building.

Phase 5: Refactored from game_modes/consensus.py to use COSM execution engine.
All game logic is now in debate_reality_function, execution is handled by COSM.
"""

import asyncio
from typing import Dict, List, Optional, Callable
from datetime import datetime

from cosm.core.cosm import COSM, COSMResult
from cosm.applications.agent_factory import create_cosm_agents, create_network_for_agents
from cosm.applications.debate_reality import debate_reality_function
from cosm.output.retrieval import OutputRetriever
from cosm.utils.logging_utils import get_logger

logger = get_logger("cosm.applications.debate_consensus")


async def create_consensus_cosm(
    config: Dict,
    socketio_instance=None,
    stop_flag=None
) -> COSM:
    """
    Create COSM instance for consensus mode.
    
    Phase 5: Uses COSM execution engine instead of custom loop.
    
    Args:
        config: Simulation configuration dictionary
        socketio_instance: Socket.IO instance for frontend updates (optional)
        stop_flag: Threading event to signal stop (optional)
        
    Returns:
        Initialized COSM instance ready to run
    """
    sim_config = config.get('simulation', {})
    problem = sim_config.get('problem', '')
    
    # Create COSM agents (not RPG agents)
    agents = create_cosm_agents(
        config=config,
        initialize_network=False,  # We'll create network separately
        initialize_relationships=True
    )
    
    # Store agents in lookup for reality function
    agent_lookup = {agent.agent_id: agent for agent in agents}
    
    # Create network with agents
    network = create_network_for_agents(
        agents=agents,
        topology_type=sim_config.get('network_topology', 'fully_connected'),
        network_params=sim_config.get('network_params', {})
    )
    
    # Phase 12: Create wrapper that will have access to cosm instance
    cosm_instance_ref = {'cosm': None}  # Use dict to allow modification
    
    # Create reality function wrapper that injects agents
    def reality_function_wrapper(current_state: Dict, interactions: List) -> Dict:
        """
        Wrapper that injects agents into state for debate_reality_function.
        
        Phase 5: debate_reality_function expects agents in state['_agents'].
        """
        # Ensure agents are in state
        if '_agents' not in current_state:
            current_state['_agents'] = agent_lookup
        
        # Ensure network is in state
        if '_network' not in current_state:
            current_state['_network'] = network
        
        # Phase 12: Get provenance tracker from cosm if available
        provenance_tracker = None
        if cosm_instance_ref['cosm'] and hasattr(cosm_instance_ref['cosm'], 'provenance_tracker'):
            provenance_tracker = cosm_instance_ref['cosm'].provenance_tracker
        
        # Call debate reality function
        new_state = debate_reality_function(
            current_state, interactions,
            agents=agent_lookup,
            network=network,
            provenance_tracker=provenance_tracker
        )
        
        # Update agent lookup (agents may have been modified)
        for agent_id, agent in agent_lookup.items():
            if agent_id in new_state.get('_agents', {}):
                agent_lookup[agent_id] = new_state['_agents'][agent_id]
        
        return new_state
    
    # Create initial state
    initial_state = {
        'problem': problem,
        'round': 0,
        'objective_progress': 0.0,
        'consensus_level': 0.0,
        'consensus_agent': None,
        'combat_log': [],
        '_agents': agent_lookup,
        '_network': network,
        'timestep': 0
    }
    
    # Create observation rules (what each agent can observe)
    observation_rules = {}
    for agent in agents:
        observation_rules[agent.agent_id] = {
            'problem': True,
            'round': True,
            'objective_progress': True,
            'agents': True,  # Can see other agents' stats
            'solutions': True,  # Can see solution perspectives
            'combat_log': True  # Can see action history
        }
        
        # Store agents in model_of_reality for agent access
        agent.model_of_reality['_agents'] = agent_lookup
        agent.model_of_reality['problem'] = problem
        agent.model_of_reality['round'] = 0
        agent.model_of_reality['objective_progress'] = 0.0
        agent.model_of_reality['other_agents_list'] = [a for a in agents if a.agent_id != agent.agent_id]
    
    # Create COSM configuration
    cosm_config = {
        'reality_function': reality_function_wrapper,
        'initial_state': initial_state,
        'observation_rules': observation_rules,
        'network_topology': sim_config.get('network_topology', 'fully_connected'),
        'network_params': sim_config.get('network_params', {}),
        'output_type': 'consensus',
        'validation_requirements': {
            'consensus_threshold': sim_config.get('consensus_threshold', 0.7),
            'minimum_rounds': sim_config.get('consensus_check_start_round', 3),
            'consensus_check_interval': sim_config.get('consensus_check_interval', 2)
        },
        'aggregation_rules': {
            'method': 'consensus_finding'
        },
        'execution_mode': 'synchronous',
        'monitoring': {
            'enabled': True,
            'track_agent_states': True,
            'track_network_state': True
        }
    }
    
    # Create COSM instance
    cosm = COSM(cosm_config)
    
    # Phase 12: Set cosm instance reference for reality function wrapper
    cosm_instance_ref['cosm'] = cosm
    
    # Set agents (COSM._create_agents creates default agents, we override)
    cosm.agents = agents
    
    # Initialize network with agents
    cosm.network = network
    cosm.network.initialize_from_agent_personalities(agents)
    
    # Store references for callbacks
    cosm._socketio_instance = socketio_instance
    cosm._stop_flag = stop_flag
    cosm._config = config
    
    return cosm


async def run_consensus_cosm(
    cosm: COSM,
    max_rounds: int = 10,
    on_round_end: Optional[Callable] = None,
    on_action: Optional[Callable] = None
) -> Dict:
    """
    Run consensus COSM until consensus reached or max rounds.
    
    Phase 5: Uses COSM.run() instead of custom loop.
    
    Args:
        cosm: COSM instance
        max_rounds: Maximum number of rounds
        on_round_end: Callback function for end of round
        on_action: Callback function for each action
        
    Returns:
        Dictionary with results:
        {
            'consensus_reached': bool,
            'consensus_agent': Agent or None,
            'final_round': int,
            'objective_progress': float,
            'combat_log': List,
            'cosm_result': COSMResult
        }
    """
    # Testing suite configuration
    from utils.testing_config import is_testing_mode_enabled
    testing_enabled = is_testing_mode_enabled(cosm._config) if hasattr(cosm, '_config') else False
    
    # Apply testing override for max_rounds
    if testing_enabled:
        max_rounds = 4  # Instead of 10 (60% reduction)
        logger.info("[TESTING MODE] max_rounds reduced to %s", max_rounds)
    
    problem = cosm.environment.get_state().get('problem', '')
    
    logger.info("DEBATE COMBAT (COSM): %s", problem)
    
    # Track consensus checking
    consensus_check_start_round = cosm.output_spec.validation_requirements.get('minimum_rounds', 3)
    consensus_check_interval = cosm.output_spec.validation_requirements.get('consensus_check_interval', 2)
    consensus_threshold = cosm.output_spec.validation_requirements.get('consensus_threshold', 0.7)
    
    # Run COSM timesteps (each timestep = one round)
    consensus_agent = None
    final_round = 0
    
    # Custom run loop that checks consensus periodically
    while final_round < max_rounds:
        # Check stop flag
        if cosm._stop_flag and cosm._stop_flag.is_set():
            logger.info("Simulation stopped by user")
            break
        
        # Advance round/timestep BEFORE processing so the reality function and combat_log
        # tag entries with the correct round number (single source of truth).
        env_state = cosm.environment.get_state()
        final_round = env_state.get("round", 0) + 1
        env_state["round"] = final_round
        env_state["timestep"] = final_round

        # Process one timestep (one round)
        timestep_result = await cosm.execution_engine.process_timestep(
            cosm.environment,
            cosm.agents,
            cosm.network
        )
        
        # Monitor
        from cosm.core.cosm_state import COSMState
        cosm_state = COSMState.from_cosm(cosm)
        monitoring_report = cosm.global_monitor.process_timestep(cosm_state)
        cosm.monitoring_reports.append(monitoring_report)
        
        # Emit round update to frontend (if socketio available)
        if cosm._socketio_instance:
            _emit_round_update(cosm, final_round, timestep_result)
        
        # Check for consensus (after minimum rounds)
        if final_round >= consensus_check_start_round:
            if final_round % consensus_check_interval == 0:
                consensus_agent = await _check_consensus(
                    cosm.agents,
                    consensus_threshold,
                    env_state
                )
                
                if consensus_agent:
                    env_state['consensus_agent'] = consensus_agent.agent_id
                    env_state['consensus_reached'] = True
                    break
        
        # Call round end callback
        if on_round_end:
            try:
                on_round_end(final_round, cosm.agents, env_state.get('combat_log', []))
            except Exception as e:
                print(f"[callback] Error in on_round_end: {e}")
        
        # Check output spec (COSM's built-in consensus check)
        # Phase 11: Pass cosm_state and convergence_analyzer for convergence-based completion
        agent_states = [agent._get_state() for agent in cosm.agents]
        cosm_state = COSMState.from_cosm(cosm)
        convergence_analyzer = cosm.global_monitor.convergence_analyzer if hasattr(cosm.global_monitor, 'convergence_analyzer') else None
        
        if cosm.output_spec.check_completion(
            agent_states=agent_states,
            environment_state=env_state,
            cosm_state=cosm_state,
            convergence_analyzer=convergence_analyzer
        ):
            # Consensus reached via output spec
            consensus_agent = await _check_consensus(
                cosm.agents,
                consensus_threshold,
                env_state
            )
            break
        
        # Check objective progress (100% = complete)
        objective_progress = env_state.get('objective_progress', 0.0)
        if objective_progress >= 100.0:
            break
    
    # Get final state
    final_state = cosm.environment.get_state()
    objective_progress = final_state.get('objective_progress', 0.0)
    combat_log = final_state.get('combat_log', [])
    
    # Create COSM result
    cosm_result = COSMResult(
        output={
            'consensus_reached': consensus_agent is not None,
            'consensus_agent': consensus_agent.agent_id if consensus_agent else None,
            'final_round': final_round,
            'objective_progress': objective_progress
        },
        final_state=COSMState.from_cosm(cosm),
        timesteps=final_round,
        monitoring_reports=cosm.monitoring_reports
    )
    
    return {
        'consensus_reached': consensus_agent is not None,
        'consensus_agent': consensus_agent,
        'final_round': final_round,
        'objective_progress': objective_progress,
        'combat_log': combat_log,
        'cosm_result': cosm_result
    }


async def _check_consensus(
    agents: List,
    threshold: float,
    environment_state: Dict
) -> Optional:
    """
    Check if consensus has been reached.
    
    Phase 5: Uses AI to analyze solution similarity.
    """
    # Get recent solutions from agents
    recent_solutions = []
    for agent in agents:
        # Check agent's memory for solutions
        if hasattr(agent, 'memory') and hasattr(agent.memory, 'solutions_proposed'):
            if agent.memory.solutions_proposed:
                recent_solutions.append((
                    agent,
                    agent.memory.solutions_proposed[-1]['solution']
                ))
    
    if len(recent_solutions) < 3:
        return None
    
    # Use AI to check for consensus
    from utils.core.openai_client import get_async_client
    async_client = get_async_client()
    
    solution_summary = "\n".join([
        f"- {agent.name}: {sol}" 
        for agent, sol in recent_solutions
    ])
    
    prompt = f"""Analyze these solution proposals for consensus:

{solution_summary}

Do these solutions show strong agreement (>70% alignment)?

Respond with JSON:
{{
    "consensus_reached": true/false,
    "consensus_level": 0.0-1.0,
    "best_solution_agent": "agent_name or null",
    "reasoning": "Brief explanation"
}}"""

    try:
        import json
        response = await async_client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": "You are an objective analyzer of debate consensus."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.3,
            response_format={"type": "json_object"}
        )
        
        analysis = json.loads(response.choices[0].message.content)
        
        # Update environment state
        environment_state['consensus_level'] = analysis.get('consensus_level', 0.0)
        
        if analysis.get("consensus_reached") and analysis.get("consensus_level", 0.0) >= threshold:
            best_agent_name = analysis.get("best_solution_agent")
            best_agent = next(
                (a for a in agents if a.name == best_agent_name),
                None
            )
            
            if best_agent:
                logger.info(
                    "CONSENSUS REACHED (level=%.1f%%, best=%s)",
                    analysis["consensus_level"] * 100,
                    best_agent_name,
                )
                logger.info("Consensus reasoning: %s", analysis.get("reasoning", ""))
                
                return best_agent
    except Exception as e:
        logger.warning("Error checking consensus: %s", e)
    
    return None


def _emit_round_update(cosm: COSM, round_num: int, timestep_result) -> None:
    """
    Emit round update to frontend via Socket.IO.
    
    Phase 5: Emits COSM timestep results in format expected by frontend.
    """
    if not cosm._socketio_instance:
        return
    
    try:
        from utils.viz_payload import build_round_payload
        
        # Get agents (convert COSM agents to format expected by viz_payload)
        agents = cosm.agents
        
        # Get environment state
        env_state = cosm.environment.get_state()
        
        # Phase 6: Emit a stable, LLM-free visualization payload by default.
        # This matches the legacy frontend's expectation of {round, nodes, links, battle_log}
        # while still including a minimal "agents" list for older consumers.
        combat_log = env_state.get("combat_log", [])
        payload = build_round_payload(
            round_num=round_num,
            agents=agents,
            combat_log=combat_log,
            llm_scoring=False,
            llm_coloring=False,
        )
        payload["objective_progress"] = env_state.get("objective_progress", 0.0)
        payload["agents"] = [
            {
                "name": agent.name,
                "hp": agent.conditions.game_properties.get("hp", 0),
                "max_hp": agent.conditions.game_properties.get("max_hp", 100),
                "ep": agent.conditions.game_properties.get("ep", 0),
                "max_ep": agent.conditions.game_properties.get("max_ep", 3),
                "status_effects": agent.conditions.game_properties.get("status_effects", []),
            }
            for agent in agents
        ]
        
        cosm._socketio_instance.emit('round', payload)
        
    except Exception as e:
        logger.warning("Error emitting round update: %s", e)


# Main entry point for consensus mode
async def run_consensus_async(
    sim_config: Dict,
    socketio_instance=None,
    stop_flag=None
) -> Dict:
    """
    Main entry point for consensus mode (replaces game_modes/consensus.py).
    
    Phase 5: Uses COSM execution engine.
    
    Args:
        sim_config: Simulation configuration dictionary
        socketio_instance: Socket.IO instance for frontend communication
        stop_flag: Threading event to signal stop
        
    Returns:
        Dictionary with results
    """
    # Create COSM instance
    cosm = await create_consensus_cosm(
        config=sim_config,
        socketio_instance=socketio_instance,
        stop_flag=stop_flag
    )
    
    # Get max rounds from config
    max_rounds = sim_config.get('simulation', {}).get('max_rounds', 10)
    
    # Run consensus COSM
    result = await run_consensus_cosm(
        cosm=cosm,
        max_rounds=max_rounds
    )
    
    return result

