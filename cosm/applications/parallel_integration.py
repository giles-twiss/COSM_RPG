"""
Parallel Execution Integration: Wrappers for running COSM applications in parallel.

Phase 10: Provides integration functions that wrap COSM applications
for use with ParallelExecutionManager.
"""

from typing import Dict, Any, Optional
import asyncio

from cosm.applications.debate_consensus import create_consensus_cosm, run_consensus_cosm
from cosm.applications.debate_tournament import run_tournament_async
from cosm.utils.logging_utils import get_logger

logger = get_logger("cosm.applications.parallel_integration")


async def run_consensus_for_parallel(config: Dict[str, Any]) -> Dict[str, Any]:
    """
    Run consensus mode for parallel execution.
    
    Phase 10: Wrapper function for ParallelExecutionManager.
    
    Args:
        config: Complete simulation configuration
        
    Returns:
        Dictionary with metrics:
        - consensus_reached: bool
        - final_round: int
        - objective_progress: float
        - avg_lifepoints: float
        - num_agents: int
        - timesteps: int
    """
    logger.info("run_consensus_for_parallel: Starting (max_rounds=%s, num_agents=%s)",
                config.get('simulation', {}).get('max_rounds', 'unknown'),
                config.get('agents', {}).get('num_agents', 'unknown'))
    
    try:
        logger.info("run_consensus_for_parallel: Creating COSM...")
        # Create COSM
        cosm = await create_consensus_cosm(
            config=config,
            socketio_instance=None,
            stop_flag=None
        )
        logger.info("run_consensus_for_parallel: COSM created with %d agents", len(cosm.agents))
        
        # Get max rounds from config
        sim_config = config.get('simulation', {})
        max_rounds = sim_config.get('max_rounds', 10)
        logger.info("run_consensus_for_parallel: Running consensus (max_rounds=%d)...", max_rounds)
        
        # Run consensus
        result = await run_consensus_cosm(cosm, max_rounds=max_rounds)
        logger.info("run_consensus_for_parallel: Consensus run completed (round=%d)",
                    result.get('final_round', 0))
        
        # Calculate metrics
        agents = cosm.agents
        avg_lifepoints = sum(a.conditions.lifepoints for a in agents) / len(agents) if agents else 0.0
        
        metrics = {
            'consensus_reached': result.get('consensus_reached', False),
            'final_round': result.get('final_round', 0),
            'objective_progress': result.get('objective_progress', 0.0),
            'avg_lifepoints': avg_lifepoints,
            'num_agents': len(agents),
            'timesteps': result.get('final_round', 0),
            'success': True
        }
        logger.info("run_consensus_for_parallel: Completed successfully (metrics=%s)", metrics)
        return metrics
    except Exception as e:
        logger.error("Error in run_consensus_for_parallel: %s", e, exc_info=True)
        return {
            'success': False,
            'error': str(e),
            'consensus_reached': False,
            'final_round': 0,
            'objective_progress': 0.0,
            'avg_lifepoints': 0.0,
            'num_agents': 0,
            'timesteps': 0
        }


async def run_tournament_for_parallel(config: Dict[str, Any]) -> Dict[str, Any]:
    """
    Run tournament mode for parallel execution.
    
    Phase 10: Wrapper function for ParallelExecutionManager.
    
    Args:
        config: Complete simulation configuration
        
    Returns:
        Dictionary with metrics:
        - tournament_winner: str (agent name)
        - num_rounds: int
        - num_agents: int
        - avg_debate_rounds: float
        - success: bool
    """
    try:
        # Run tournament
        result = await run_tournament_async(
            sim_config=config,
            socketio_instance=None,
            stop_flag=None
        )
        
        # Calculate metrics
        rounds = result.get('rounds', [])
        num_rounds = len(rounds)
        avg_debate_rounds = 0.0
        if rounds:
            total_rounds = sum(
                r.get('final_round', 0)
                for round_data in rounds
                for r in round_data.get('results', [])
            )
            num_debates = sum(
                len(round_data.get('results', []))
                for round_data in rounds
            )
            if num_debates > 0:
                avg_debate_rounds = total_rounds / num_debates
        
        winner = result.get('final_winner')
        
        return {
            'tournament_winner': winner.name if winner else None,
            'num_rounds': num_rounds,
            'num_agents': len(result.get('agents', [])),
            'avg_debate_rounds': avg_debate_rounds,
            'success': True
        }
    except Exception as e:
        logger.error("Error in run_tournament_for_parallel: %s", e)
        return {
            'success': False,
            'error': str(e),
            'tournament_winner': None,
            'num_rounds': 0,
            'num_agents': 0,
            'avg_debate_rounds': 0.0
        }


def create_parallel_config(
    base_config: Dict[str, Any],
    parameter_overrides: Dict[str, Any]
) -> Dict[str, Any]:
    """
    Create a config for parallel execution by merging parameter overrides.
    
    Phase 10: Helper function for deep merging parameter overrides.
    
    Args:
        base_config: Base configuration
        parameter_overrides: Parameter overrides (supports nested keys with dots)
        
    Returns:
        Merged configuration
    """
    def deep_set(d: Dict, key_path: str, value: Any) -> None:
        """Set nested dict value using dot notation."""
        keys = key_path.split('.')
        current = d
        for key in keys[:-1]:
            if key not in current:
                current[key] = {}
            current = current[key]
        current[keys[-1]] = value
    
    result = {}
    
    # Deep copy base config
    def deep_copy(d: Dict) -> Dict:
        if isinstance(d, dict):
            return {k: deep_copy(v) for k, v in d.items()}
        elif isinstance(d, list):
            return [deep_copy(item) for item in d]
        else:
            return d
    
    result = deep_copy(base_config)
    
    # Apply overrides
    for key_path, value in parameter_overrides.items():
        deep_set(result, key_path, value)
    
    return result

