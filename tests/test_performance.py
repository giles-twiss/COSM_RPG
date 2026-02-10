"""
Performance Testing: Measure execution time and resource usage.

Phase 5: Tests performance of COSM consensus mode.
"""

import asyncio
import time
import sys
import os

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
parent_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '../..'))
sys.path.insert(0, parent_dir)

from cosm.applications.debate_consensus import create_consensus_cosm, run_consensus_cosm


async def test_consensus_performance():
    """Test performance of consensus mode."""
    print("\n" + "="*80)
    print("PERFORMANCE TEST: Consensus Mode")
    print("="*80)
    
    config = {
        'simulation': {
            'problem': 'Test problem: How to improve team collaboration?',
            'max_rounds': 5,
            'consensus_threshold': 0.7,
            'consensus_check_start_round': 2,
            'consensus_check_interval': 1
        },
        'agents': {
            'num_agents': 4,
            'agent_configs': [
                {'name': 'TestAgent1', 'personality': 'The Pragmatist'},
                {'name': 'TestAgent2', 'personality': 'The Visionary'},
                {'name': 'TestAgent3', 'personality': 'The Analyst'},
                {'name': 'TestAgent4', 'personality': 'The Traditionalist'}
            ]
        }
    }
    
    # Measure creation time
    start_time = time.time()
    cosm = await create_consensus_cosm(config)
    creation_time = time.time() - start_time
    
    print(f"Creation time: {creation_time:.2f}s")
    
    # Measure execution time
    start_time = time.time()
    result = await run_consensus_cosm(cosm, max_rounds=3)
    execution_time = time.time() - start_time
    
    print(f"Execution time: {execution_time:.2f}s")
    print(f"Total time: {creation_time + execution_time:.2f}s")
    print(f"Final round: {result.get('final_round', 0)}")
    print(f"Combat log entries: {len(result.get('combat_log', []))}")
    
    # Calculate throughput
    total_actions = len(result.get('combat_log', []))
    if execution_time > 0:
        actions_per_second = total_actions / execution_time
        print(f"Actions per second: {actions_per_second:.2f}")
    
    return {
        'creation_time': creation_time,
        'execution_time': execution_time,
        'total_time': creation_time + execution_time,
        'total_actions': total_actions,
        'actions_per_second': actions_per_second if execution_time > 0 else 0
    }


if __name__ == "__main__":
    result = asyncio.run(test_consensus_performance())
    print(f"\nPerformance Summary: {result}")

