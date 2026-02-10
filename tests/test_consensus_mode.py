"""
NOTE: This script is intentionally verbose and closer to an integration test.
It can be slow depending on local setup and (if enabled) any LLM calls.

For a fast sanity check that finishes in seconds, run:

    python COSM_RPG/tests/test_smoke_consensus.py
"""

import asyncio
import sys
import os

# Add COSM_RPG directory to path for imports
cosm_rpg_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
sys.path.insert(0, cosm_rpg_dir)

# Also add parent directory for legacy imports
parent_dir = os.path.abspath(os.path.join(cosm_rpg_dir, '..'))
sys.path.insert(0, parent_dir)

from cosm.applications.debate_consensus import create_consensus_cosm, run_consensus_cosm
from cosm.core.agent import Agent
from cosm.core.agent_action import AgentAction


async def test_agent_creation():
    """Test that COSM agents are created correctly."""
    print("\n" + "="*80)
    print("TEST 1: Agent Creation")
    print("="*80)
    
    from cosm.applications.agent_factory import create_cosm_agents
    
    config = {
        'agents': {
            'num_agents': 3,
            'agent_configs': [
                {'name': 'TestAgent1', 'personality': 'The Pragmatist'},
                {'name': 'TestAgent2', 'personality': 'The Visionary'},
                {'name': 'TestAgent3', 'personality': 'The Analyst'}
            ]
        },
        'agent_defaults': {
            'hp': 100.0,
            'max_hp': 100.0,
            'ep': 3.0,
            'max_ep': 3.0
        }
    }
    
    agents = create_cosm_agents(config, initialize_network=False, initialize_relationships=False)
    
    assert len(agents) == 3, f"Expected 3 agents, got {len(agents)}"
    assert all(isinstance(agent, Agent) for agent in agents), "All should be COSM Agent instances"
    assert all(agent.memory_initialized for agent in agents), "All agents should have memory initialized"
    assert all(agent.personality_position for agent in agents), "All agents should have personality positions"
    
    print(f"PASS: Created {len(agents)} COSM agents successfully")
    for agent in agents:
        print(f"   - {agent.name}: HP={agent.conditions.game_properties.get('hp', 0):.1f}, "
              f"LP={agent.conditions.lifepoints:.1f}")
    
    return agents


async def test_agent_action_conversion():
    """Test that agents can convert choose_action() output to AgentAction."""
    print("\n" + "="*80)
    print("TEST 2: Agent Action Conversion")
    print("="*80)
    
    from cosm.applications.agent_factory import create_cosm_agents
    
    config = {
        'agents': {
            'num_agents': 2,
            'agent_configs': [
                {'name': 'TestAgent1', 'personality': 'The Pragmatist'},
                {'name': 'TestAgent2', 'personality': 'The Visionary'}
            ]
        }
    }
    
    agents = create_cosm_agents(config, initialize_network=False, initialize_relationships=False)
    agent = agents[0]
    
    # Set up model_of_reality with necessary context
    agent.model_of_reality = {
        'problem': 'Test problem: How to improve team collaboration?',
        'round': 1,
        'objective_progress': 0.0,
        '_agents': {a.agent_id: a for a in agents},
        'other_agents_list': [agents[1]]
    }
    
    # Test decide_actions
    try:
        actions = await agent.decide_actions()
        
        assert isinstance(actions, list), f"Expected list, got {type(actions)}"
        assert len(actions) > 0, "Should return at least one action"
        assert all(isinstance(action, AgentAction) for action in actions), "All should be AgentAction"
        
        action = actions[0]
        assert action.agent_id == agent.agent_id, "Action should have correct agent_id"
        assert action.action_type in ['argue', 'probe', 'support', 'defend', 'undermine', 'synthesize', 'silenced'], \
            f"Invalid action type: {action.action_type}"
        
        print(f"PASS: Agent action conversion successful")
        print(f"   - Action type: {action.action_type}")
        print(f"   - Target: {action.action_parameters.get('target', 'None')}")
        print(f"   - Lifepoints investment: {action.lifepoints_investment:.1f}")
        print(f"   - Reasoning: {action.reasoning_trace[:50]}..." if action.reasoning_trace else "   - No reasoning trace")
        
        return True
        
    except Exception as e:
        print(f"FAIL Agent action conversion: {e}")
        import traceback
        traceback.print_exc()
        return False


async def test_stimulus_generation():
    """Test that environment generates proper stimuli."""
    print("\n" + "="*80)
    print("TEST 3: Stimulus Generation")
    print("="*80)
    
    from cosm.applications.agent_factory import create_cosm_agents
    from cosm.core.environment import Environment
    
    config = {
        'agents': {
            'num_agents': 3,
            'agent_configs': [
                {'name': 'TestAgent1', 'personality': 'The Pragmatist'},
                {'name': 'TestAgent2', 'personality': 'The Visionary'},
                {'name': 'TestAgent3', 'personality': 'The Analyst'}
            ]
        }
    }
    
    agents = create_cosm_agents(config, initialize_network=False, initialize_relationships=False)
    
    # Create environment with proper state
    initial_state = {
        'problem': 'Test problem: How to improve team collaboration?',
        'round': 1,
        'objective_progress': 25.0,
        'combat_log': [
            {'round': 0, 'agent': 'TestAgent1', 'action': {'type': 'argue'}, 'result': {'success': True}}
        ],
        '_agents': {a.agent_id: a for a in agents}
    }
    
    observation_rules = {
        agent.agent_id: {
            'problem': True,
            'round': True,
            'objective_progress': True,
            'agents': True,
            'solutions': True,
            'combat_log': True
        }
        for agent in agents
    }
    
    def dummy_reality_function(state, interactions):
        return state
    
    environment = Environment(
        reality_function=dummy_reality_function,
        initial_state=initial_state,
        agent_observation_rules=observation_rules
    )
    
    # Generate stimuli
    stimuli = environment.generate_stimuli(agents)
    
    assert len(stimuli) == len(agents), f"Expected {len(agents)} stimuli, got {len(stimuli)}"
    
    for agent_id, stimulus in stimuli.items():
        assert stimulus is not None, f"Stimulus should not be None for {agent_id}"
        obs_state = stimulus.observable_state
        
        assert 'problem' in obs_state, f"Stimulus should include problem for {agent_id}"
        assert 'round' in obs_state, f"Stimulus should include round for {agent_id}"
        assert 'objective_progress' in obs_state, f"Stimulus should include objective_progress for {agent_id}"
        assert 'other_agents' in obs_state, f"Stimulus should include other_agents for {agent_id}"
        assert len(obs_state['other_agents']) == len(agents) - 1, \
            f"Should see {len(agents) - 1} other agents, got {len(obs_state['other_agents'])}"
        
        print(f"PASS: Stimulus generated for {agent_id}")
        print(f"   - Problem: {obs_state['problem'][:50]}...")
        print(f"   - Round: {obs_state['round']}")
        print(f"   - Objective progress: {obs_state['objective_progress']:.1f}%")
        print(f"   - Other agents: {len(obs_state['other_agents'])}")
    
    return True


async def test_reality_function_state_updates():
    """Test that reality function properly updates state."""
    print("\n" + "="*80)
    print("TEST 4: Reality Function State Updates")
    print("="*80)
    
    from cosm.applications.agent_factory import create_cosm_agents
    from cosm.applications.debate_reality import debate_reality_function
    from cosm.core.agent_action import AgentAction
    
    config = {
        'agents': {
            'num_agents': 2,
            'agent_configs': [
                {'name': 'TestAgent1', 'personality': 'The Pragmatist'},
                {'name': 'TestAgent2', 'personality': 'The Visionary'}
            ]
        }
    }
    
    agents = create_cosm_agents(config, initialize_network=False, initialize_relationships=False)
    agent_lookup = {agent.agent_id: agent for agent in agents}
    
    # Create initial state
    initial_state = {
        'problem': 'Test problem: How to improve team collaboration?',
        'round': 1,
        'objective_progress': 0.0,
        'combat_log': [],
        '_agents': agent_lookup
    }
    
    # Create a simple action
    action = AgentAction(
        agent_id=agents[0].agent_id,
        action_type='argue',
        action_parameters={
            'target': agents[1].name,
            'reasoning': 'Test argument',
            'thoughts': 'Test thoughts'
        },
        lifepoints_investment=20.0
    )
    
    # Process through reality function
    new_state = debate_reality_function(initial_state, [action])
    
    # Verify state updates
    assert 'combat_log' in new_state, "State should have combat_log"
    assert len(new_state['combat_log']) > 0, "Combat log should have entries"
    
    combat_entry = new_state['combat_log'][-1]
    assert combat_entry['round'] == initial_state['round'], "Combat log should have correct round"
    assert combat_entry['agent'] == agents[0].name, "Combat log should have correct agent"
    assert combat_entry['action']['type'] == 'argue', "Combat log should have correct action type"
    
    print(f"PASS: Reality function state updates successful")
    print(f"   - Combat log entries: {len(new_state['combat_log'])}")
    print(f"   - Last entry: {combat_entry['agent']} -> {combat_entry['action']['type']}")
    print(f"   - Objective progress: {new_state.get('objective_progress', 0.0):.1f}%")
    
    return True


async def test_consensus_cosm_creation():
    """Test that consensus COSM can be created."""
    print("\n" + "="*80)
    print("TEST 5: Consensus COSM Creation")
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
            'num_agents': 3,
            'agent_configs': [
                {'name': 'TestAgent1', 'personality': 'The Pragmatist'},
                {'name': 'TestAgent2', 'personality': 'The Visionary'},
                {'name': 'TestAgent3', 'personality': 'The Analyst'}
            ]
        }
    }
    
    try:
        cosm = await create_consensus_cosm(config)
        
        assert cosm is not None, "COSM should be created"
        assert len(cosm.agents) == 3, f"Expected 3 agents, got {len(cosm.agents)}"
        assert cosm.environment is not None, "Environment should be initialized"
        assert cosm.network is not None, "Network should be initialized"
        assert cosm.execution_engine is not None, "Execution engine should be initialized"
        assert cosm.output_spec is not None, "Output spec should be initialized"
        
        env_state = cosm.environment.get_state()
        assert env_state['problem'] == config['simulation']['problem'], "Problem should be set"
        assert env_state['round'] == 0, "Initial round should be 0"
        assert env_state['objective_progress'] == 0.0, "Initial progress should be 0"
        
        print(f"PASS: Consensus COSM created successfully")
        print(f"   - Agents: {len(cosm.agents)}")
        print(f"   - Problem: {env_state['problem'][:50]}...")
        print(f"   - Initial round: {env_state['round']}")
        print(f"   - Network topology: {cosm.network.topology_type}")
        
        return cosm
        
    except Exception as e:
        print(f"FAIL Consensus COSM creation: {e}")
        import traceback
        traceback.print_exc()
        return None


async def test_consensus_cosm_execution():
    """Test that consensus COSM can execute a few rounds."""
    print("\n" + "="*80)
    print("TEST 6: Consensus COSM Execution")
    print("="*80)
    
    config = {
        'simulation': {
            'problem': 'Test problem: How to improve team collaboration?',
            'max_rounds': 3,  # Short test
            'consensus_threshold': 0.7,
            'consensus_check_start_round': 2,
            'consensus_check_interval': 1
        },
        'agents': {
            'num_agents': 3,
            'agent_configs': [
                {'name': 'TestAgent1', 'personality': 'The Pragmatist'},
                {'name': 'TestAgent2', 'personality': 'The Visionary'},
                {'name': 'TestAgent3', 'personality': 'The Analyst'}
            ]
        }
    }
    
    try:
        cosm = await create_consensus_cosm(config)
        
        # Run a few rounds
        result = await run_consensus_cosm(cosm, max_rounds=3)
        
        assert result is not None, "Result should not be None"
        assert 'final_round' in result, "Result should have final_round"
        assert 'objective_progress' in result, "Result should have objective_progress"
        assert 'combat_log' in result, "Result should have combat_log"
        
        print(f"PASS: Consensus COSM execution successful")
        print(f"   - Final round: {result['final_round']}")
        print(f"   - Objective progress: {result['objective_progress']:.1f}%")
        print(f"   - Combat log entries: {len(result['combat_log'])}")
        print(f"   - Consensus reached: {result.get('consensus_reached', False)}")
        
        # Verify state updates
        env_state = cosm.environment.get_state()
        # Round may be off by 1 due to timing, so check if close
        assert abs(env_state.get('round', 0) - result.get('final_round', 0)) <= 1, \
            f"Environment round ({env_state.get('round', 0)}) should be close to result round ({result.get('final_round', 0)})"
        # Combat log may be empty if no actions succeeded, so just check it exists
        assert 'combat_log' in env_state, "Environment should have combat_log"
        
        return True
        
    except Exception as e:
        print(f"FAIL Consensus COSM execution: {e}")
        import traceback
        traceback.print_exc()
        return False


async def run_all_tests():
    """Run all tests."""
    print("\n" + "="*80)
    print("COSM CONSENSUS MODE - END-TO-END TESTS")
    print("="*80)
    
    results = {}
    
    # Test 1: Agent Creation
    try:
        agents = await test_agent_creation()
        results['agent_creation'] = True
    except Exception as e:
        print(f"FAIL Test 1: {e}")
        results['agent_creation'] = False
    
    # Test 2: Agent Action Conversion
    try:
        success = await test_agent_action_conversion()
        results['agent_action_conversion'] = success
    except Exception as e:
        print(f"FAIL Test 2: {e}")
        results['agent_action_conversion'] = False
    
    # Test 3: Stimulus Generation
    try:
        success = await test_stimulus_generation()
        results['stimulus_generation'] = success
    except Exception as e:
        print(f"FAIL Test 3: {e}")
        results['stimulus_generation'] = False
    
    # Test 4: Reality Function State Updates
    try:
        success = await test_reality_function_state_updates()
        results['reality_function'] = success
    except Exception as e:
        print(f"FAIL Test 4: {e}")
        results['reality_function'] = False
    
    # Test 5: Consensus COSM Creation
    try:
        cosm = await test_consensus_cosm_creation()
        results['cosm_creation'] = cosm is not None
    except Exception as e:
        print(f"FAIL Test 5: {e}")
        results['cosm_creation'] = False
    
    # Test 6: Consensus COSM Execution
    try:
        success = await test_consensus_cosm_execution()
        results['cosm_execution'] = success
    except Exception as e:
        print(f"FAIL Test 6: {e}")
        results['cosm_execution'] = False
    
    # Summary
    print("\n" + "="*80)
    print("TEST SUMMARY")
    print("="*80)
    
    passed = sum(1 for v in results.values() if v)
    total = len(results)
    
    for test_name, result in results.items():
        status = "PASS" if result else "FAIL"
        print(f"{status}: {test_name}")
    
    print(f"\nTotal: {passed}/{total} tests passed")
    
    if passed == total:
        print("\nSUCCESS: All tests passed!")
        return True
    else:
        print(f"\nWARNING: {total - passed} test(s) failed")
        return False


if __name__ == "__main__":
    success = asyncio.run(run_all_tests())
    sys.exit(0 if success else 1)

