"""
Backend Integration Layer: Wraps COSM experiments for Flask/Socket.IO backend.

Phase 8: Provides compatibility layer between server.py and COSM experiments.
Allows seamless migration from legacy experiments to COSM experiments.
"""

import asyncio
from typing import Dict, Optional
import threading

from cosm.utils.logging_utils import get_logger

logger = get_logger("cosm.applications.backend_integration")


def run_experiment_in_thread(
    experiment_func,
    config: Dict,
    socketio_instance=None,
    stop_flag=None
):
    """
    Run async COSM experiment in a thread for Flask/Socket.IO compatibility.
    
    Phase 8: Wraps async COSM experiment functions to work with Flask threading.
    
    Args:
        experiment_func: Async function to run (e.g., run_round_robin_experiment_cosm)
        config: Simulation configuration
        socketio_instance: Socket.IO instance
        stop_flag: Threading event for stop signal
        
    Returns:
        None (runs in thread, emits via Socket.IO)
    """
    def run_async():
        """Run async function in new event loop."""
        try:
            # Create new event loop for this thread
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            
            try:
                # Run the async experiment function
                # Note: COSM experiment functions use sim_config parameter
                result = loop.run_until_complete(
                    experiment_func(
                        sim_config=config,
                        socketio_instance=socketio_instance,
                        stop_flag=stop_flag
                    )
                )
                
                # Emit completion if successful
                if socketio_instance and result:
                    socketio_instance.emit('experiment_complete', result)
                    
            except Exception as e:
                logger.error("Error running experiment: %s", e, exc_info=True)
                if socketio_instance:
                    socketio_instance.emit('experiment_error', {
                        'error': str(e),
                        'message': 'Experiment failed'
                    })
            finally:
                loop.close()
                
        except Exception as e:
            logger.error("Error in experiment thread: %s", e, exc_info=True)
            if socketio_instance:
                socketio_instance.emit('experiment_error', {
                    'error': str(e),
                    'message': 'Thread error'
                })
    
    # Start thread
    thread = threading.Thread(target=run_async, daemon=True)
    thread.start()
    return thread


def get_experiment_function(mode: str, use_cosm: bool = True):
    """
    Get experiment function (COSM or legacy) based on mode.
    
    Phase 8: Allows switching between COSM and legacy experiments.
    
    Args:
        mode: Experiment mode ('experiment_round_robin', 'experiment_collaboration', 'experiment_tournament')
        use_cosm: If True, use COSM experiments; if False, use legacy
        
    Returns:
        Function to run (sync wrapper for async COSM functions)
    """
    if use_cosm:
        # Use COSM experiments
        if mode == 'experiment_round_robin':
            from cosm.applications.experiment_round_robin import run_round_robin_experiment_cosm
            return lambda config, socketio, stop_flag: run_experiment_in_thread(
                run_round_robin_experiment_cosm,
                config,
                socketio,
                stop_flag
            )
        elif mode == 'experiment_collaboration':
            from cosm.applications.experiment_collaboration import run_collaboration_experiment_cosm
            return lambda config, socketio, stop_flag: run_experiment_in_thread(
                run_collaboration_experiment_cosm,
                config,
                socketio,
                stop_flag
            )
        elif mode == 'experiment_tournament':
            from cosm.applications.experiment_tournament import run_tournament_experiment_cosm
            return lambda config, socketio, stop_flag: run_experiment_in_thread(
                run_tournament_experiment_cosm,
                config,
                socketio,
                stop_flag
            )
        else:
            raise ValueError(f"Unknown experiment mode: {mode}")
    else:
        # Use legacy experiments (backward compatibility)
        if mode == 'experiment_round_robin':
            from experiments.round_robin import run_round_robin_experiment
            return run_round_robin_experiment
        elif mode == 'experiment_collaboration':
            from experiments.collaboration import run_collaboration_experiment
            return run_collaboration_experiment
        elif mode == 'experiment_tournament':
            from experiments.tournament import run_tournament_experiment
            return run_tournament_experiment
        else:
            raise ValueError(f"Unknown experiment mode: {mode}")

