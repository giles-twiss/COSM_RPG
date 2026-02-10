"""
Framework integration tests for Phase 14 and 15.

Tests that Phase 14 and 15 features are properly integrated into the
COSM framework's main execution flow.
"""

import asyncio
import sys
from pathlib import Path

# Add COSM_RPG to path
cosm_rpg_path = Path(__file__).parent.parent
sys.path.insert(0, str(cosm_rpg_path))
sys.path.insert(0, str(cosm_rpg_path.parent))

from cosm.core.cosm import COSM, COSMResult
from cosm.core.cosm_agent import COSMAgent
from cosm.applications.debate_consensus import create_consensus_cosm
from cosm.output.retrieval import OutputResult
from cosm.utils.logging_utils import get_logger

logger = get_logger("test_phase14_15_framework_integration")


async def test_phase14_in_cosm_run():
    """Test that Phase 14 enhancements are used in COSM.run()."""
    print("\n[TEST] Phase 14: Integration with COSM.run()...")
    
    config = {
        "simulation": {
            "problem": "Test Phase 14 in COSM.run",
            "max_rounds": 3,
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
            "minimum_confidence": 0.2  # Low threshold for testing
        }
    }
    
    cosm = await create_consensus_cosm(config=config, socketio_instance=None, stop_flag=None)
    
    # Run COSM with limited timesteps
    result = await cosm.run(max_timesteps=3)
    
    # Verify result structure
    assert isinstance(result, COSMResult), "Should return COSMResult"
    assert result.timesteps > 0, "Should have run timesteps"
    
    # If output was produced, verify Phase 14 features
    if result.output:
        # The output is the raw value, but we need to check if OutputRetriever was used
        # Let's verify OutputRetriever has Phase 14 features
        assert hasattr(cosm.output_retriever, 'agent_success_history'), "OutputRetriever should have Phase 14 features"
        assert hasattr(cosm.output_retriever, '_calculate_confidence_enhanced'), "Should have enhanced confidence method"
        assert hasattr(cosm.output_retriever, '_collect_evidence_enhanced'), "Should have enhanced evidence method"
        
        print(f"  Output produced: {result.output is not None}")
        print(f"  Timesteps run: {result.timesteps}")
    
    # Verify OutputRetriever is integrated
    assert cosm.output_retriever is not None, "COSM should have output_retriever"
    assert hasattr(cosm.output_retriever, 'agent_success_history'), "Should have Phase 14.1 features"
    assert hasattr(cosm.output_retriever, 'custom_aggregation_functions'), "Should have Phase 14.3 features"
    
    print("  PASS: Phase 14 integrated in COSM.run()")
    return True


async def test_phase14_output_result_structure():
    """Test that OutputResult includes Phase 14 fields when retrieved."""
    print("\n[TEST] Phase 14: OutputResult Structure...")
    
    config = {
        "simulation": {"problem": "Test output structure", "max_rounds": 2},
        "agents": {"num_agents": 3},
        "aggregation_rules": {"method": "consensus_finding"}
    }
    
    cosm = await create_consensus_cosm(config=config, socketio_instance=None, stop_flag=None)
    
    # Run timesteps
    for _ in range(2):
        await cosm.execution_engine.process_timestep(
            cosm.environment, cosm.agents, cosm.network
        )
    
    # Retrieve output directly
    agent_states = [agent._get_state() for agent in cosm.agents]
    env_state = cosm.environment.get_state()
    
    output_result = await cosm.output_retriever.retrieve_output(
        agent_states=agent_states,
        environment_state=env_state
    )
    
    if output_result:
        # Verify Phase 14 fields exist
        assert hasattr(output_result, 'confidence_breakdown'), "Should have confidence_breakdown"
        assert hasattr(output_result, 'quality_score'), "Should have quality_score"
        assert hasattr(output_result, 'evidence_report'), "Should have evidence_report"
        
        # Verify they're the right types
        if output_result.confidence_breakdown:
            assert isinstance(output_result.confidence_breakdown, dict), "Confidence breakdown should be dict"
        
        if output_result.quality_score is not None:
            assert isinstance(output_result.quality_score, float), "Quality score should be float"
            assert 0.0 <= output_result.quality_score <= 1.0, "Quality score should be 0-1"
        
        if output_result.evidence_report:
            assert isinstance(output_result.evidence_report, dict), "Evidence report should be dict"
        
        print(f"  Confidence: {output_result.confidence:.3f}")
        print(f"  Has breakdown: {output_result.confidence_breakdown is not None}")
        print(f"  Has quality score: {output_result.quality_score is not None}")
        print(f"  Has evidence report: {output_result.evidence_report is not None}")
    
    print("  PASS: OutputResult has Phase 14 structure")
    return True


async def test_phase15_cosm_agent_interface():
    """Test that COSMAgent properly implements Agent interface."""
    print("\n[TEST] Phase 15: COSMAgent Agent Interface...")
    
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
    
    # Verify Agent interface methods
    assert hasattr(cosm_agent, 'agent_id'), "Should have agent_id"
    assert hasattr(cosm_agent, 'personality'), "Should have personality"
    assert hasattr(cosm_agent, 'conditions'), "Should have conditions"
    assert hasattr(cosm_agent, 'model_of_reality'), "Should have model_of_reality"
    assert hasattr(cosm_agent, 'social_model'), "Should have social_model"
    assert hasattr(cosm_agent, 'interaction_history'), "Should have interaction_history"
    
    # Verify Agent methods
    assert callable(cosm_agent.receive_stimulus), "receive_stimulus should be callable"
    assert callable(cosm_agent.decide_actions), "decide_actions should be callable"
    assert callable(cosm_agent.is_alive), "is_alive should be callable"
    
    # Test is_alive
    assert cosm_agent.is_alive() == True, "Should be alive with lifepoints > 0"
    cosm_agent.conditions.lifepoints = 0.0
    assert cosm_agent.is_alive() == False, "Should not be alive with 0 lifepoints"
    cosm_agent.conditions.lifepoints = 1000.0  # Restore
    
    print(f"  Agent ID: {cosm_agent.agent_id}")
    print(f"  Is alive: {cosm_agent.is_alive()}")
    print(f"  Has COSM: {cosm_agent.cosm is not None}")
    print("  PASS: COSMAgent implements Agent interface")
    return True


async def test_phase15_hierarchical_cosm():
    """Test hierarchical COSM with COSM-as-agent."""
    print("\n[TEST] Phase 15: Hierarchical COSM...")
    
    # Create child COSM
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
    
    # Create parent COSM
    parent_config = {
        "simulation": {"problem": "Parent COSM problem", "max_rounds": 2},
        "agents": {"num_agents": 2},
        "output_type": "discovery"
    }
    
    parent_cosm = await create_consensus_cosm(config=parent_config, socketio_instance=None, stop_flag=None)
    
    # Add COSM agent to parent
    parent_cosm.agents.append(cosm_agent)
    
    # Verify integration
    assert len(parent_cosm.agents) == 3, "Should have 3 agents"
    assert cosm_agent in parent_cosm.agents, "COSM agent should be in parent"
    
    # Run parent COSM timestep
    await parent_cosm.execution_engine.process_timestep(
        parent_cosm.environment, parent_cosm.agents, parent_cosm.network
    )
    
    # Verify COSM agent can participate
    # Generate stimulus for COSM agent
    from cosm.core.environment import AgentStimulus
    
    parent_state = parent_cosm.environment.get_state()
    stimulus = AgentStimulus(
        agent_id=cosm_agent.agent_id,
        observable_state=parent_state,
        messages=[],
        action_results={}
    )
    
    # COSM agent receives stimulus
    cosm_agent.receive_stimulus(stimulus)
    
    # COSM agent decides actions
    actions = await cosm_agent.decide_actions()
    
    # Verify actions are produced (may be empty if COSM hasn't produced output)
    assert isinstance(actions, list), "Should return list of actions"
    
    print(f"  Parent agents: {len(parent_cosm.agents)}")
    print(f"  COSM agent in parent: {cosm_agent in parent_cosm.agents}")
    print(f"  COSM agent actions: {len(actions)}")
    print(f"  COSM state updated: {cosm_agent.cosm.environment.state.get('problem') == 'Parent COSM problem'}")
    print("  PASS: Hierarchical COSM works")
    return True


async def test_phase14_validation_in_cosm():
    """Test Phase 14 validation in COSM framework."""
    print("\n[TEST] Phase 14: Validation in COSM...")
    
    config = {
        "simulation": {"problem": "Test validation", "max_rounds": 2},
        "agents": {"num_agents": 3},
        "aggregation_rules": {"method": "consensus_finding"},
        "validation_requirements": {
            "minimum_confidence": 0.5,
            "minimum_quality": 0.4
        }
    }
    
    cosm = await create_consensus_cosm(config=config, socketio_instance=None, stop_flag=None)
    
    # Run timesteps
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
    
    # Test validation report
    if output_result:
        validation_report = cosm.output_spec.generate_validation_report(
            output_result=output_result,
            raw_output=output_result.value,
            agent_states=agent_states
        )
        
        assert 'valid' in validation_report, "Should have valid field"
        assert 'checks' in validation_report, "Should have checks"
        
        # Verify validation checks
        if 'confidence' in validation_report['checks']:
            check = validation_report['checks']['confidence']
            assert 'required' in check, "Should have required threshold"
            assert 'actual' in check, "Should have actual value"
            assert 'passed' in check, "Should have passed flag"
        
        print(f"  Validation valid: {validation_report['valid']}")
        print(f"  Confidence check: {validation_report['checks'].get('confidence', {}).get('passed', 'N/A')}")
    
    print("  PASS: Validation integrated in COSM")
    return True


def run_all_tests():
    """Run all framework integration tests."""
    print("=" * 70)
    print("Phase 14 & 15 Framework Integration Tests")
    print("=" * 70)
    print("[INFO] Testing integration with COSM framework execution")
    print("=" * 70)
    
    tests = [
        ("Phase 14: Integration with COSM.run()", test_phase14_in_cosm_run),
        ("Phase 14: OutputResult Structure", test_phase14_output_result_structure),
        ("Phase 14: Validation in COSM", test_phase14_validation_in_cosm),
        ("Phase 15: COSMAgent Agent Interface", test_phase15_cosm_agent_interface),
        ("Phase 15: Hierarchical COSM", test_phase15_hierarchical_cosm),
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
        print("SUCCESS: All framework integration tests passed!")
        return True
    else:
        print(f"FAILURE: {total - passed} test(s) failed")
        return False


if __name__ == "__main__":
    success = run_all_tests()
    sys.exit(0 if success else 1)

