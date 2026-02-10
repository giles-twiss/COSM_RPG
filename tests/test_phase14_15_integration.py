"""
Integration tests for Phase 14 and Phase 15.

Tests that Phase 14 (Enhanced Output Retrieval) and Phase 15 (Fractal Composability)
are properly integrated into the COSM framework.
"""

import asyncio
import sys
from pathlib import Path

# Add COSM_RPG to path
cosm_rpg_path = Path(__file__).parent.parent
sys.path.insert(0, str(cosm_rpg_path))
sys.path.insert(0, str(cosm_rpg_path.parent))

from cosm.core.cosm import COSM
from cosm.core.cosm_agent import COSMAgent
from cosm.core.agent import Agent
from cosm.applications.debate_consensus import create_consensus_cosm
from cosm.output.retrieval import OutputResult
from cosm.utils.logging_utils import get_logger

logger = get_logger("test_phase14_15_integration")


# ============================================================================
# Phase 14: Enhanced Output Retrieval Integration Tests
# ============================================================================

async def test_phase14_output_retriever_integration():
    """Test that Phase 14 enhancements are integrated into OutputRetriever."""
    print("\n[TEST] Phase 14: OutputRetriever Integration...")
    
    # Create a COSM instance
    config = {
        "simulation": {
            "problem": "Test Phase 14 integration",
            "max_rounds": 2,
        },
        "agents": {
            "num_agents": 3,
        },
        "output_type": "discovery",
        "aggregation_rules": {
            "method": "consensus_finding"
        },
        "validation_requirements": {
            "minimum_agents": 2,
            "minimum_confidence": 0.3  # Phase 14.4: Confidence threshold
        }
    }
    
    cosm = await create_consensus_cosm(config=config, socketio_instance=None, stop_flag=None)
    
    # Verify OutputRetriever has Phase 14 features
    assert hasattr(cosm.output_retriever, 'agent_success_history'), "Should have agent_success_history"
    assert hasattr(cosm.output_retriever, 'agent_success_rates'), "Should have agent_success_rates"
    assert hasattr(cosm.output_retriever, 'custom_aggregation_functions'), "Should have custom_aggregation_functions"
    
    # Run a few timesteps
    for _ in range(2):
        await cosm.execution_engine.process_timestep(
            cosm.environment, cosm.agents, cosm.network
        )
    
    # Try to retrieve output
    agent_states = [agent._get_state() for agent in cosm.agents]
    env_state = cosm.environment.get_state()
    
    output_result = await cosm.output_retriever.retrieve_output(
        agent_states=agent_states,
        environment_state=env_state
    )
    
    # Verify Phase 14 enhancements are present
    if output_result:
        assert hasattr(output_result, 'confidence_breakdown'), "Should have confidence_breakdown"
        assert hasattr(output_result, 'quality_score'), "Should have quality_score"
        assert hasattr(output_result, 'evidence_report'), "Should have evidence_report"
        
        # Verify confidence breakdown structure
        if output_result.confidence_breakdown:
            assert isinstance(output_result.confidence_breakdown, dict), "Confidence breakdown should be dict"
            print(f"  Confidence breakdown: {output_result.confidence_breakdown}")
        
        # Verify quality score
        if output_result.quality_score is not None:
            assert 0.0 <= output_result.quality_score <= 1.0, "Quality score should be 0-1"
            print(f"  Quality score: {output_result.quality_score:.3f}")
        
        # Verify evidence report
        if output_result.evidence_report:
            assert isinstance(output_result.evidence_report, dict), "Evidence report should be dict"
            print(f"  Evidence report keys: {list(output_result.evidence_report.keys())}")
    
    print("  PASS: Phase 14 OutputRetriever integration works")
    return True


async def test_phase14_confidence_scoring():
    """Test Phase 14.1: Enhanced confidence scoring."""
    print("\n[TEST] Phase 14.1: Confidence Scoring...")
    
    config = {
        "simulation": {"problem": "Test confidence", "max_rounds": 2},
        "agents": {"num_agents": 3},
        "aggregation_rules": {"method": "consensus_finding"}
    }
    
    cosm = await create_consensus_cosm(config=config, socketio_instance=None, stop_flag=None)
    
    # Run timesteps
    for _ in range(2):
        await cosm.execution_engine.process_timestep(
            cosm.environment, cosm.agents, cosm.network
        )
    
    # Update agent success (Phase 14.1 feature)
    cosm.output_retriever.update_agent_success("agent_0", True)
    cosm.output_retriever.update_agent_success("agent_1", True)
    cosm.output_retriever.update_agent_success("agent_2", False)
    
    # Verify success rates
    assert "agent_0" in cosm.output_retriever.agent_success_rates, "Should track agent_0 success"
    assert cosm.output_retriever.agent_success_rates["agent_0"] == 1.0, "Agent_0 should have 100% success"
    assert cosm.output_retriever.agent_success_rates["agent_2"] == 0.0, "Agent_2 should have 0% success"
    
    # Retrieve output and check confidence breakdown
    agent_states = [agent._get_state() for agent in cosm.agents]
    env_state = cosm.environment.get_state()
    
    output_result = await cosm.output_retriever.retrieve_output(
        agent_states=agent_states,
        environment_state=env_state
    )
    
    if output_result and output_result.confidence_breakdown:
        assert 'agreement' in output_result.confidence_breakdown, "Should have agreement confidence"
        assert 'quality' in output_result.confidence_breakdown, "Should have quality confidence"
        assert 'evidence' in output_result.confidence_breakdown, "Should have evidence confidence"
        assert 'historical' in output_result.confidence_breakdown, "Should have historical confidence"
        assert 'contribution' in output_result.confidence_breakdown, "Should have contribution confidence"
        
        print(f"  Confidence: {output_result.confidence:.3f}")
        print(f"  Breakdown factors: {len(output_result.confidence_breakdown)}")
    
    print("  PASS: Confidence scoring works")
    return True


async def test_phase14_evidence_collection():
    """Test Phase 14.2: Enhanced evidence collection."""
    print("\n[TEST] Phase 14.2: Evidence Collection...")
    
    config = {
        "simulation": {"problem": "Test evidence", "max_rounds": 2},
        "agents": {"num_agents": 3},
        "aggregation_rules": {"method": "consensus_finding"}
    }
    
    cosm = await create_consensus_cosm(config=config, socketio_instance=None, stop_flag=None)
    
    # Run timesteps to generate some solutions
    for _ in range(2):
        await cosm.execution_engine.process_timestep(
            cosm.environment, cosm.agents, cosm.network
        )
    
    # Retrieve output
    agent_states = [agent._get_state() for agent in cosm.agents]
    env_state = cosm.environment.get_state()
    
    output_result = await cosm.output_retriever.retrieve_output(
        agent_states=agent_states,
        environment_state=env_state
    )
    
    if output_result:
        # Verify evidence collection
        assert hasattr(output_result, 'supporting_evidence'), "Should have supporting_evidence"
        assert isinstance(output_result.supporting_evidence, list), "Evidence should be list"
        
        # Verify evidence report
        if output_result.evidence_report:
            assert 'total_evidence' in output_result.evidence_report, "Should have total_evidence"
            assert 'evidence_by_source' in output_result.evidence_report, "Should have evidence_by_source"
            assert 'evidence_by_agent' in output_result.evidence_report, "Should have evidence_by_agent"
            assert 'average_strength' in output_result.evidence_report, "Should have average_strength"
            
            print(f"  Total evidence: {output_result.evidence_report.get('total_evidence', 0)}")
            print(f"  Evidence sources: {list(output_result.evidence_report.get('evidence_by_source', {}).keys())}")
            print(f"  Average strength: {output_result.evidence_report.get('average_strength', 0.0):.3f}")
    
    print("  PASS: Evidence collection works")
    return True


async def test_phase14_advanced_aggregation():
    """Test Phase 14.3: Advanced aggregation methods."""
    print("\n[TEST] Phase 14.3: Advanced Aggregation...")
    
    # Test weighted voting
    config1 = {
        "simulation": {"problem": "Test voting", "max_rounds": 2},
        "agents": {"num_agents": 3},
        "aggregation_rules": {"method": "weighted_voting"}
    }
    
    cosm1 = await create_consensus_cosm(config=config1, socketio_instance=None, stop_flag=None)
    
    for _ in range(2):
        await cosm1.execution_engine.process_timestep(
            cosm1.environment, cosm1.agents, cosm1.network
        )
    
    agent_states = [agent._get_state() for agent in cosm1.agents]
    env_state = cosm1.environment.get_state()
    
    output1 = await cosm1.output_retriever.retrieve_output(
        agent_states=agent_states,
        environment_state=env_state
    )
    
    if output1:
        assert output1.value.get('type') == 'weighted_voting' or output1.value.get('type') == 'consensus', "Should use voting method"
        print(f"  Voting method output type: {output1.value.get('type')}")
    
    # Test synthesis
    config2 = {
        "simulation": {"problem": "Test synthesis", "max_rounds": 2},
        "agents": {"num_agents": 3},
        "aggregation_rules": {"method": "synthesis"}
    }
    
    cosm2 = await create_consensus_cosm(config=config2, socketio_instance=None, stop_flag=None)
    
    for _ in range(2):
        await cosm2.execution_engine.process_timestep(
            cosm2.environment, cosm2.agents, cosm2.network
        )
    
    agent_states2 = [agent._get_state() for agent in cosm2.agents]
    env_state2 = cosm2.environment.get_state()
    
    output2 = await cosm2.output_retriever.retrieve_output(
        agent_states=agent_states2,
        environment_state=env_state2
    )
    
    if output2:
        assert output2.value.get('type') == 'synthesis' or output2.value.get('type') == 'consensus', "Should use synthesis method"
        print(f"  Synthesis method output type: {output2.value.get('type')}")
    
    # Test custom aggregation
    async def custom_aggregation(agent_states, env_state):
        return {'type': 'custom', 'solution': 'Custom solution', 'agent_count': len(agent_states)}
    
    cosm2.output_retriever.register_custom_aggregation('custom_method', custom_aggregation)
    assert 'custom_method' in cosm2.output_retriever.retrieval_methods, "Custom method should be registered"
    
    print("  PASS: Advanced aggregation works")
    return True


async def test_phase14_validation_enhancement():
    """Test Phase 14.4: Enhanced validation."""
    print("\n[TEST] Phase 14.4: Validation Enhancement...")
    
    config = {
        "simulation": {"problem": "Test validation", "max_rounds": 2},
        "agents": {"num_agents": 3},
        "aggregation_rules": {"method": "consensus_finding"},
        "validation_requirements": {
            "minimum_confidence": 0.5,
            "minimum_quality": 0.4,
            "minimum_evidence_strength": 0.3,
            "minimum_evidence_sources": 1
        }
    }
    
    cosm = await create_consensus_cosm(config=config, socketio_instance=None, stop_flag=None)
    
    # Run timesteps
    for _ in range(2):
        await cosm.execution_engine.process_timestep(
            cosm.environment, cosm.agents, cosm.network
        )
    
    # Retrieve output
    agent_states = [agent._get_state() for agent in cosm.agents]
    env_state = cosm.environment.get_state()
    
    output_result = await cosm.output_retriever.retrieve_output(
        agent_states=agent_states,
        environment_state=env_state
    )
    
    # Test validation report generation
    if output_result:
        validation_report = cosm.output_spec.generate_validation_report(
            output_result=output_result,
            raw_output=output_result.value,
            agent_states=agent_states
        )
        
        assert 'valid' in validation_report, "Should have valid field"
        assert 'requirements' in validation_report, "Should have requirements"
        assert 'checks' in validation_report, "Should have checks"
        assert 'summary' in validation_report, "Should have summary"
        
        print(f"  Validation valid: {validation_report['valid']}")
        print(f"  Checks performed: {len(validation_report['checks'])}")
        print(f"  Summary: {validation_report['summary']}")
    
    print("  PASS: Validation enhancement works")
    return True


# ============================================================================
# Phase 15: Fractal Composability Integration Tests
# ============================================================================

async def test_phase15_cosm_agent_creation():
    """Test Phase 15.1: COSM-as-Agent creation."""
    print("\n[TEST] Phase 15.1: COSM-as-Agent Creation...")
    
    # Create a child COSM
    child_config = {
        "simulation": {"problem": "Child COSM problem", "max_rounds": 2},
        "agents": {"num_agents": 2},
        "output_type": "discovery"
    }
    
    child_cosm = await create_consensus_cosm(config=child_config, socketio_instance=None, stop_flag=None)
    
    # Wrap as agent
    cosm_agent = COSMAgent(
        agent_id="cosm_agent_1",
        cosm_instance=child_cosm,
        initial_conditions={'lifepoints': 1000.0}
    )
    
    # Verify it's an Agent
    assert isinstance(cosm_agent, Agent), "COSMAgent should be an Agent"
    assert cosm_agent.agent_id == "cosm_agent_1", "Agent ID should match"
    assert cosm_agent.cosm == child_cosm, "COSM instance should be stored"
    assert cosm_agent.parent_lifepoints == 1000.0, "Parent lifepoints should be set"
    
    # Verify agent interface
    assert hasattr(cosm_agent, 'receive_stimulus'), "Should have receive_stimulus"
    assert hasattr(cosm_agent, 'decide_actions'), "Should have decide_actions"
    assert hasattr(cosm_agent, 'is_alive'), "Should have is_alive"
    
    print(f"  COSM Agent ID: {cosm_agent.agent_id}")
    print(f"  Parent lifepoints: {cosm_agent.parent_lifepoints}")
    print(f"  COSM agents count: {len(cosm_agent.cosm.agents)}")
    print("  PASS: COSM-as-Agent creation works")
    return True


async def test_phase15_action_translation():
    """Test Phase 15.2: Action translation."""
    print("\n[TEST] Phase 15.2: Action Translation...")
    
    # Create child COSM
    child_config = {
        "simulation": {"problem": "Test action translation", "max_rounds": 2},
        "agents": {"num_agents": 2},
        "output_type": "discovery",
        "aggregation_rules": {"method": "consensus_finding"}
    }
    
    child_cosm = await create_consensus_cosm(config=child_config, socketio_instance=None, stop_flag=None)
    
    # Wrap as agent
    cosm_agent = COSMAgent(
        agent_id="cosm_agent_1",
        cosm_instance=child_cosm,
        initial_conditions={'lifepoints': 1000.0}
    )
    
    # Run COSM internally to produce output
    await cosm_agent._run_cosm_to_output()
    
    # Check if output was cached
    if cosm_agent.cosm_output_cache:
        # Translate to actions
        actions = cosm_agent._translate_cosm_output_to_actions(cosm_agent.cosm_output_cache)
        
        assert len(actions) > 0, "Should produce at least one action"
        assert isinstance(actions[0], AgentAction), "Should produce AgentAction"
        assert actions[0].agent_id == cosm_agent.agent_id, "Action agent_id should match"
        
        print(f"  Translated action type: {actions[0].action_type}")
        print(f"  Action parameters keys: {list(actions[0].action_parameters.keys())}")
        print(f"  Resource investment: {actions[0].lifepoints_investment}")
    
    print("  PASS: Action translation works")
    return True


async def test_phase15_state_mapping():
    """Test Phase 15.3: State mapping."""
    print("\n[TEST] Phase 15.3: State Mapping...")
    
    # Create child COSM
    child_config = {
        "simulation": {"problem": "Test state mapping", "max_rounds": 2},
        "agents": {"num_agents": 2},
        "output_type": "discovery"
    }
    
    child_cosm = await create_consensus_cosm(config=child_config, socketio_instance=None, stop_flag=None)
    
    # Wrap as agent
    cosm_agent = COSMAgent(
        agent_id="cosm_agent_1",
        cosm_instance=child_cosm,
        initial_conditions={'lifepoints': 1000.0}
    )
    
    # Create mock stimulus from parent
    from cosm.core.environment import AgentStimulus
    
    parent_observable_state = {
        'problem': 'Parent problem',
        'context': 'Parent context',
        'round': 5,
        'timestep': 10
    }
    
    stimulus = AgentStimulus(
        agent_id=cosm_agent.agent_id,
        observable_state=parent_observable_state,
        messages=[],
        action_results={}
    )
    
    # Receive stimulus (should map to COSM state)
    cosm_agent.receive_stimulus(stimulus)
    
    # Verify COSM state was updated
    cosm_state = cosm_agent.cosm.environment.state
    assert cosm_state.get('problem') == 'Parent problem', "Problem should be mapped"
    assert cosm_state.get('round') == 5, "Round should be mapped"
    
    print(f"  COSM problem: {cosm_state.get('problem')}")
    print(f"  COSM round: {cosm_state.get('round')}")
    print("  PASS: State mapping works")
    return True


async def test_phase15_resource_propagation():
    """Test Phase 15.4: Resource propagation."""
    print("\n[TEST] Phase 15.4: Resource Propagation...")
    
    # Create child COSM
    child_config = {
        "simulation": {"problem": "Test resources", "max_rounds": 2},
        "agents": {"num_agents": 3},
        "output_type": "discovery"
    }
    
    child_cosm = await create_consensus_cosm(config=child_config, socketio_instance=None, stop_flag=None)
    
    # Wrap as agent with equal distribution
    cosm_agent = COSMAgent(
        agent_id="cosm_agent_1",
        cosm_instance=child_cosm,
        initial_conditions={'lifepoints': 1500.0},
        resource_distribution_strategy="equal"
    )
    
    # Update parent lifepoints
    cosm_agent.conditions.lifepoints = 1500.0
    cosm_agent.parent_lifepoints = 1500.0
    
    # Propagate to COSM
    cosm_agent._propagate_lifepoints_to_cosm()
    
    # Verify distribution
    for agent in cosm_agent.cosm.agents:
        expected_lp = 1500.0 / len(cosm_agent.cosm.agents)
        assert abs(agent.conditions.lifepoints - expected_lp) < 0.01, f"Agent should have {expected_lp} lifepoints"
    
    print(f"  Parent lifepoints: {cosm_agent.parent_lifepoints}")
    print(f"  COSM agents: {len(cosm_agent.cosm.agents)}")
    print(f"  LP per agent (equal): {cosm_agent.cosm.agents[0].conditions.lifepoints:.1f}")
    
    # Test weighted distribution
    cosm_agent2 = COSMAgent(
        agent_id="cosm_agent_2",
        cosm_instance=child_cosm,
        initial_conditions={'lifepoints': 1500.0},
        resource_distribution_strategy="weighted"
    )
    
    # Set intelligence ratings for weighting
    for i, agent in enumerate(cosm_agent2.cosm.agents):
        agent.intelligence_rating = (i + 1) * 2.0  # Different ratings
    
    cosm_agent2.conditions.lifepoints = 1500.0
    cosm_agent2.parent_lifepoints = 1500.0
    cosm_agent2._propagate_lifepoints_to_cosm()
    
    # Verify weighted distribution (should not be equal)
    lp_values = [agent.conditions.lifepoints for agent in cosm_agent2.cosm.agents]
    assert len(set(lp_values)) > 1 or len(lp_values) == 1, "Weighted distribution should vary"
    
    print(f"  LP per agent (weighted): {[f'{lp:.1f}' for lp in lp_values]}")
    print("  PASS: Resource propagation works")
    return True


async def test_phase15_cosm_agent_in_parent():
    """Test Phase 15: COSM agent used in parent COSM."""
    print("\n[TEST] Phase 15: COSM Agent in Parent COSM...")
    
    # Create child COSM
    child_config = {
        "simulation": {"problem": "Child problem", "max_rounds": 2},
        "agents": {"num_agents": 2},
        "output_type": "discovery"
    }
    
    child_cosm = await create_consensus_cosm(config=child_config, socketio_instance=None, stop_flag=None)
    
    # Wrap as agent
    cosm_agent = COSMAgent(
        agent_id="cosm_agent_1",
        cosm_instance=child_cosm,
        initial_conditions={'lifepoints': 1000.0}
    )
    
    # Create parent COSM with regular agents + COSM agent
    parent_config = {
        "simulation": {"problem": "Parent problem", "max_rounds": 2},
        "agents": {"num_agents": 2},
        "output_type": "discovery"
    }
    
    parent_cosm = await create_consensus_cosm(config=parent_config, socketio_instance=None, stop_flag=None)
    
    # Add COSM agent to parent
    parent_cosm.agents.append(cosm_agent)
    
    # Verify COSM agent is in parent
    assert cosm_agent in parent_cosm.agents, "COSM agent should be in parent agents"
    assert len(parent_cosm.agents) == 3, "Should have 3 agents (2 regular + 1 COSM)"
    
    # Run parent COSM timestep
    await parent_cosm.execution_engine.process_timestep(
        parent_cosm.environment, parent_cosm.agents, parent_cosm.network
    )
    
    # Verify COSM agent can decide actions
    actions = await cosm_agent.decide_actions()
    assert isinstance(actions, list), "Should return list of actions"
    
    print(f"  Parent agents: {len(parent_cosm.agents)}")
    print(f"  COSM agent actions: {len(actions)}")
    print("  PASS: COSM agent works in parent COSM")
    return True


# ============================================================================
# Test Runner
# ============================================================================

def run_all_tests():
    """Run all integration tests."""
    print("=" * 70)
    print("Phase 14 & 15 Integration Tests")
    print("=" * 70)
    print("[INFO] Testing integration with COSM framework")
    print("=" * 70)
    
    tests = [
        # Phase 14 tests
        ("Phase 14: OutputRetriever Integration", test_phase14_output_retriever_integration),
        ("Phase 14.1: Confidence Scoring", test_phase14_confidence_scoring),
        ("Phase 14.2: Evidence Collection", test_phase14_evidence_collection),
        ("Phase 14.3: Advanced Aggregation", test_phase14_advanced_aggregation),
        ("Phase 14.4: Validation Enhancement", test_phase14_validation_enhancement),
        
        # Phase 15 tests
        ("Phase 15.1: COSM-as-Agent Creation", test_phase15_cosm_agent_creation),
        ("Phase 15.2: Action Translation", test_phase15_action_translation),
        ("Phase 15.3: State Mapping", test_phase15_state_mapping),
        ("Phase 15.4: Resource Propagation", test_phase15_resource_propagation),
        ("Phase 15: COSM Agent in Parent", test_phase15_cosm_agent_in_parent),
    ]
    
    results = []
    for test_name, test_func in tests:
        print(f"\n[TEST SUITE] Running: {test_name}")
        try:
            result = asyncio.run(test_func())
            results.append(result)
            if result:
                print(f"[TEST SUITE] {test_name}: PASSED")
            else:
                print(f"[TEST SUITE] {test_name}: FAILED")
        except Exception as e:
            print(f"[TEST SUITE] {test_name}: ERROR - {e}")
            import traceback
            traceback.print_exc()
            results.append(False)
    
    passed = sum(results)
    total = len(results)
    
    print("\n" + "=" * 70)
    print(f"Results: {passed}/{total} tests passed")
    print("=" * 70)
    
    if passed == total:
        print("SUCCESS: All integration tests passed!")
        return True
    else:
        print(f"FAILURE: {total - passed} test(s) failed")
        return False


if __name__ == "__main__":
    success = run_all_tests()
    sys.exit(0 if success else 1)

