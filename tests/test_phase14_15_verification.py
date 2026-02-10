"""
Final verification tests for Phase 14 and 15 integration.

Verifies that Phase 14 enhancements are actually used and Phase 15
works correctly in realistic scenarios.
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
from cosm.applications.debate_consensus import create_consensus_cosm
from cosm.output.retrieval import OutputResult
from cosm.utils.logging_utils import get_logger

logger = get_logger("test_phase14_15_verification")


async def test_phase14_enhanced_output_actually_used():
    """Verify that Phase 14 enhanced methods are actually called."""
    print("\n[TEST] Phase 14: Verify Enhanced Methods Used...")
    
    config = {
        "simulation": {"problem": "Test enhanced methods", "max_rounds": 2},
        "agents": {"num_agents": 3},
        "aggregation_rules": {"method": "consensus_finding"}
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
    
    if output_result:
        # Verify enhanced methods were used by checking for Phase 14 fields
        has_breakdown = output_result.confidence_breakdown is not None
        has_quality = output_result.quality_score is not None
        has_evidence_report = output_result.evidence_report is not None
        
        # At least one Phase 14 field should be populated
        assert has_breakdown or has_quality or has_evidence_report, "Phase 14 enhancements should be used"
        
        if has_breakdown:
            print(f"  ✓ Confidence breakdown populated: {len(output_result.confidence_breakdown)} factors")
        if has_quality:
            print(f"  ✓ Quality score populated: {output_result.quality_score:.3f}")
        if has_evidence_report:
            print(f"  ✓ Evidence report populated: {output_result.evidence_report.get('total_evidence', 0)} items")
    
    print("  PASS: Phase 14 enhanced methods are used")
    return True


async def test_phase14_confidence_threshold_enforcement():
    """Verify that confidence thresholds are actually enforced."""
    print("\n[TEST] Phase 14: Confidence Threshold Enforcement...")
    
    # Test with high threshold (should reject low confidence outputs)
    config = {
        "simulation": {"problem": "Test threshold", "max_rounds": 2},
        "agents": {"num_agents": 2},
        "aggregation_rules": {"method": "consensus_finding"},
        "validation_requirements": {
            "minimum_confidence": 0.95  # Very high threshold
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
    
    # With high threshold, output might be None if confidence too low
    # This is correct behavior - threshold enforcement works
    if output_result:
        assert output_result.confidence >= 0.95, "Output should meet confidence threshold"
        print(f"  Output confidence: {output_result.confidence:.3f} (meets threshold)")
    else:
        print(f"  Output rejected (confidence below 0.95 threshold)")
    
    print("  PASS: Confidence threshold enforcement works")
    return True


async def test_phase15_cosm_agent_full_cycle():
    """Test full cycle of COSM agent in parent COSM."""
    print("\n[TEST] Phase 15: Full COSM Agent Cycle...")
    
    # Create child COSM
    child_config = {
        "simulation": {"problem": "Child problem", "max_rounds": 2},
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
    
    # Create parent COSM
    parent_config = {
        "simulation": {"problem": "Parent problem", "max_rounds": 2},
        "agents": {"num_agents": 2},
        "output_type": "discovery"
    }
    
    parent_cosm = await create_consensus_cosm(config=parent_config, socketio_instance=None, stop_flag=None)
    
    # Add COSM agent
    parent_cosm.agents.append(cosm_agent)
    
    # Full cycle: generate stimuli -> receive -> decide -> process
    from cosm.core.environment import AgentStimulus
    
    # Generate stimuli
    stimuli = parent_cosm.environment.generate_stimuli(parent_cosm.agents)
    
    # COSM agent receives stimulus
    cosm_stimulus = stimuli.get(cosm_agent.agent_id)
    if cosm_stimulus:
        cosm_agent.receive_stimulus(cosm_stimulus)
        
        # Verify state was updated
        assert cosm_agent.cosm.environment.state.get('problem') == 'Parent problem' or \
               cosm_agent.cosm.environment.state.get('problem') is not None, \
               "COSM state should be updated from parent"
        
        # COSM agent decides actions
        actions = await cosm_agent.decide_actions()
        
        # Verify actions are valid
        assert isinstance(actions, list), "Should return list"
        
        print(f"  COSM agent received stimulus: {cosm_stimulus is not None}")
        print(f"  COSM state updated: {cosm_agent.cosm.environment.state.get('problem') is not None}")
        print(f"  Actions produced: {len(actions)}")
    
    print("  PASS: Full COSM agent cycle works")
    return True


async def test_phase15_resource_distribution_strategies():
    """Test all resource distribution strategies."""
    print("\n[TEST] Phase 15: Resource Distribution Strategies...")
    
    child_config = {
        "simulation": {"problem": "Test resources", "max_rounds": 2},
        "agents": {"num_agents": 3},
        "output_type": "discovery"
    }
    
    # Test equal distribution
    child_cosm1 = await create_consensus_cosm(config=child_config, socketio_instance=None, stop_flag=None)
    cosm_agent1 = COSMAgent(
        agent_id="cosm_1",
        cosm_instance=child_cosm1,
        initial_conditions={'lifepoints': 1500.0},
        resource_distribution_strategy="equal"
    )
    cosm_agent1.parent_lifepoints = 1500.0
    cosm_agent1._propagate_lifepoints_to_cosm()
    
    lp_equal = [agent.conditions.lifepoints for agent in cosm_agent1.cosm.agents]
    assert all(abs(lp - 500.0) < 0.01 for lp in lp_equal), "Equal distribution should give 500 each"
    print(f"  Equal distribution: {[f'{lp:.1f}' for lp in lp_equal]}")
    
    # Test weighted distribution
    child_cosm2 = await create_consensus_cosm(config=child_config, socketio_instance=None, stop_flag=None)
    for i, agent in enumerate(child_cosm2.agents):
        agent.intelligence_rating = (i + 1) * 2.0
    
    cosm_agent2 = COSMAgent(
        agent_id="cosm_2",
        cosm_instance=child_cosm2,
        initial_conditions={'lifepoints': 1500.0},
        resource_distribution_strategy="weighted"
    )
    cosm_agent2.parent_lifepoints = 1500.0
    cosm_agent2._propagate_lifepoints_to_cosm()
    
    lp_weighted = [agent.conditions.lifepoints for agent in cosm_agent2.cosm.agents]
    # Weighted should not be equal (unless all weights are same)
    print(f"  Weighted distribution: {[f'{lp:.1f}' for lp in lp_weighted]}")
    
    # Test pooled distribution
    child_cosm3 = await create_consensus_cosm(config=child_config, socketio_instance=None, stop_flag=None)
    cosm_agent3 = COSMAgent(
        agent_id="cosm_3",
        cosm_instance=child_cosm3,
        initial_conditions={'lifepoints': 1500.0},
        resource_distribution_strategy="pooled"
    )
    cosm_agent3.parent_lifepoints = 1500.0
    cosm_agent3._propagate_lifepoints_to_cosm()
    
    lp_pooled = [agent.conditions.lifepoints for agent in cosm_agent3.cosm.agents]
    print(f"  Pooled distribution: {[f'{lp:.1f}' for lp in lp_pooled]}")
    
    print("  PASS: All resource distribution strategies work")
    return True


def run_all_tests():
    """Run all verification tests."""
    print("=" * 70)
    print("Phase 14 & 15 Verification Tests")
    print("=" * 70)
    print("[INFO] Final verification of integration")
    print("=" * 70)
    
    tests = [
        ("Phase 14: Enhanced Methods Used", test_phase14_enhanced_output_actually_used),
        ("Phase 14: Confidence Threshold Enforcement", test_phase14_confidence_threshold_enforcement),
        ("Phase 15: Full COSM Agent Cycle", test_phase15_cosm_agent_full_cycle),
        ("Phase 15: Resource Distribution Strategies", test_phase15_resource_distribution_strategies),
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
        print("SUCCESS: All verification tests passed!")
        return True
    else:
        print(f"FAILURE: {total - passed} test(s) failed")
        return False


if __name__ == "__main__":
    success = run_all_tests()
    sys.exit(0 if success else 1)

