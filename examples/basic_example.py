"""
Basic COSM Example

Demonstrates how to create and run a simple COSM.
"""

import asyncio
from cosm.core.cosm import COSM


async def main():
    """Run a basic COSM example."""
    
    # Create COSM configuration
    config = {
        'initial_state': {
            'problem': 'How can we design sustainable energy systems?',
            'round': 0
        },
        'observation_rules': {
            'agent_0': {'problem': True, 'round': True},
            'agent_1': {'problem': True, 'round': True},
        },
        'agents': {
            'num_agents': 2,
            'agent_configs': [
                {
                    'id': 'agent_0',
                    'personality': {'name': 'Alice'},
                    'initial_conditions': {'lifepoints': 1000.0}
                },
                {
                    'id': 'agent_1',
                    'personality': {'name': 'Bob'},
                    'initial_conditions': {'lifepoints': 1000.0}
                }
            ]
        },
        'network_topology': 'fully_connected',
        'output_type': 'consensus',
        'validation_requirements': {
            'consensus_threshold': 0.7,
            'minimum_rounds': 3
        },
        'aggregation_rules': {
            'method': 'consensus_finding'
        }
    }
    
    # Create COSM
    cosm = COSM(config)
    
    # Run COSM
    print("Running COSM...")
    result = await cosm.run(max_timesteps=10)
    
    # Print results
    print(f"\nCOSM completed after {result.timesteps} timesteps")
    if result.output:
        print(f"Output: {result.output}")
    else:
        print("No output produced (max timesteps reached)")


if __name__ == "__main__":
    asyncio.run(main())

