"""
Smoke tests for Phases 11, 12, and 13.

Quick tests to verify core functionality without LLM calls.
"""

import asyncio
import sys
from pathlib import Path

# Add COSM_RPG to path
cosm_rpg_path = Path(__file__).parent.parent
sys.path.insert(0, str(cosm_rpg_path))
sys.path.insert(0, str(cosm_rpg_path.parent))

from cosm.analysis.convergence import ConvergenceAnalyzer, ConvergenceMetrics
from cosm.tracking.provenance import ProvenanceTracker, ProvenanceRecord
from cosm.control.intervention import InterventionManager, InterventionResult
from cosm.core.cosm import COSM
from cosm.core.cosm_state import COSMState
from cosm.applications.debate_consensus import create_consensus_cosm
from cosm.utils.logging_utils import get_logger

logger = get_logger("test_phase11_12_13_smoke")


async def test_phase11_convergence():
    """Test Phase 11: Convergence Analysis."""
    print("\n[TEST] Phase 11: Convergence Analysis...")
    
    # Create a minimal COSM
    config = {
        "simulation": {
            "problem": "Test convergence",
            "max_rounds": 2,
        },
        "agents": {
            "num_agents": 3,
        },
    }
    
    cosm = await create_consensus_cosm(config=config, socketio_instance=None, stop_flag=None)
    
    # Create analyzer
    analyzer = ConvergenceAnalyzer(
        knowledge_threshold=0.8,
        strategy_threshold=0.7,
        output_threshold=0.9,
        overall_threshold=0.75
    )
    
    # Run one timestep
    await cosm.execution_engine.process_timestep(
        cosm.environment, cosm.agents, cosm.network
    )
    
    # Calculate metrics
    cosm_state = COSMState.from_cosm(cosm)
    metrics = analyzer.calculate_metrics(cosm_state)
    
    # Verify metrics structure
    assert hasattr(metrics, 'timestep'), "Metrics should have timestep"
    assert hasattr(metrics, 'knowledge_convergence'), "Metrics should have knowledge_convergence"
    assert hasattr(metrics, 'strategy_convergence'), "Metrics should have strategy_convergence"
    assert hasattr(metrics, 'output_convergence'), "Metrics should have output_convergence"
    assert hasattr(metrics, 'overall_convergence'), "Metrics should have overall_convergence"
    assert hasattr(metrics, 'convergence_rate'), "Metrics should have convergence_rate"
    assert hasattr(metrics, 'confidence'), "Metrics should have confidence"
    
    # Verify values are in valid range
    assert 0.0 <= metrics.knowledge_convergence <= 1.0, "Knowledge convergence should be 0-1"
    assert 0.0 <= metrics.strategy_convergence <= 1.0, "Strategy convergence should be 0-1"
    assert 0.0 <= metrics.output_convergence <= 1.0, "Output convergence should be 0-1"
    assert 0.0 <= metrics.overall_convergence <= 1.0, "Overall convergence should be 0-1"
    assert 0.0 <= metrics.confidence <= 1.0, "Confidence should be 0-1"
    
    # Test detection
    result = analyzer.detect_convergence(cosm_state, use_stability=False)
    assert hasattr(result, 'converged'), "Result should have converged"
    assert hasattr(result, 'convergence_type'), "Result should have convergence_type"
    assert hasattr(result, 'confidence'), "Result should have confidence"
    assert hasattr(result, 'stable'), "Result should have stable"
    assert hasattr(result, 'rate_met'), "Result should have rate_met"
    
    # Test summary
    summary = analyzer.get_convergence_summary()
    assert summary.get('has_data'), "Summary should have data"
    
    # Test GlobalMonitor integration
    report = cosm.global_monitor.process_timestep(cosm_state)
    assert hasattr(report, 'convergence_metrics'), "Report should have convergence_metrics"
    assert report.convergence_metrics.get('enabled'), "Convergence should be enabled"
    
    print("  PASS: Convergence analysis works")
    print("PASS: test_phase11_convergence")
    return True


async def test_phase12_provenance():
    """Test Phase 12: Provenance Tracking."""
    print("\n[TEST] Phase 12: Provenance Tracking...")
    
    # Create tracker
    tracker = ProvenanceTracker()
    
    # Track a solution proposal
    solution_id = tracker.track_solution_proposal(
        agent_id="agent_1",
        timestep=5,
        solution_content="Test solution content",
        solution_type="synthesis",
        reasoning="Test reasoning",
        quality_metrics={'progress': 10.0},
        confidence=0.8
    )
    
    assert solution_id is not None, "Solution ID should be returned"
    assert solution_id.startswith("solution_"), "Solution ID should start with 'solution_'"
    
    # Get provenance
    provenance = tracker.get_provenance(solution_id)
    assert provenance is not None, "Provenance should be found"
    assert provenance.origin_agent == "agent_1", "Origin agent should match"
    assert provenance.origin_timestep == 5, "Origin timestep should match"
    assert provenance.solution_type == "synthesis", "Solution type should match"
    assert len(provenance.versions) == 1, "Should have one version"
    
    # Track modification
    tracker.track_solution_modification(
        solution_id=solution_id,
        agent_id="agent_2",
        timestep=6,
        new_content="Modified solution",
        modifications=["Added detail"],
        quality_metrics={'progress': 15.0},
        confidence=0.85
    )
    
    # Verify modification
    provenance = tracker.get_provenance(solution_id)
    assert len(provenance.versions) == 2, "Should have two versions"
    assert len(provenance.contributors) == 2, "Should have two contributors"
    assert "agent_2" in provenance.contributor_agents, "Agent 2 should be contributor"
    
    # Test queries
    agent_solutions = tracker.query_by_agent("agent_1")
    assert len(agent_solutions) > 0, "Should find solutions by agent"
    
    timestep_solutions = tracker.query_by_timestep(5)
    assert len(timestep_solutions) > 0, "Should find solutions by timestep"
    
    type_solutions = tracker.query_by_type("synthesis")
    assert len(type_solutions) > 0, "Should find solutions by type"
    
    # Test report generation
    report = tracker.generate_provenance_report(solution_id)
    assert 'solution_id' in report, "Report should have solution_id"
    assert 'origin' in report, "Report should have origin"
    assert 'evolution' in report, "Report should have evolution"
    assert 'contributors' in report, "Report should have contributors"
    
    # Test summary
    summary = tracker.generate_summary_report()
    assert summary.get('total_solutions') > 0, "Summary should have solutions"
    
    # Test export
    export_data = tracker.export_to_json()
    assert 'metadata' in export_data, "Export should have metadata"
    assert 'solutions' in export_data, "Export should have solutions"
    
    print("  PASS: Provenance tracking works")
    print("PASS: test_phase12_provenance")
    return True


async def test_phase13_interventions():
    """Test Phase 13: Enhanced Interventions."""
    print("\n[TEST] Phase 13: Enhanced Interventions...")
    
    # Create a minimal COSM
    config = {
        "simulation": {
            "problem": "Test interventions",
            "max_rounds": 2,
        },
        "agents": {
            "num_agents": 3,
        },
    }
    
    cosm = await create_consensus_cosm(config=config, socketio_instance=None, stop_flag=None)
    
    # Create intervention manager
    intervention_manager = InterventionManager(cosm)
    
    # Test memory-preserving intervention
    result = await intervention_manager.apply_intervention(
        intervention_type="resource_adjustment",
        target_scope="all_agents",
        parameters={'lifepoint_change': 50.0},
        preserve_memory=True,
        track_cascade=False
    )
    
    assert result is not None, "Result should be returned"
    assert result.success, "Intervention should succeed"
    assert result.memory_mode == "preserve", "Memory mode should be preserve"
    assert result.immediate_effects is not None, "Should have immediate effects"
    assert 'affected_agents' in result.immediate_effects, "Should have affected agents"
    
    # Verify intervention was recorded
    assert len(intervention_manager.intervention_history) == 1, "Should have one intervention"
    intervention = intervention_manager.intervention_history[0]
    assert intervention['type'] == "resource_adjustment", "Type should match"
    assert intervention['memory_mode'] == "preserve", "Memory mode should match"
    
    # Test memory-less intervention
    initial_lifepoints = {agent.agent_id: agent.conditions.lifepoints for agent in cosm.agents}
    
    result2 = await intervention_manager.apply_intervention(
        intervention_type="resource_adjustment",
        target_scope="all_agents",
        parameters={'lifepoint_change': 100.0},
        preserve_memory=False,
        track_cascade=False
    )
    
    assert result2 is not None, "Result should be returned"
    assert result2.memory_mode == "memory_less", "Memory mode should be memory_less"
    
    # Verify rollback (lifepoints should be restored)
    final_lifepoints = {agent.agent_id: agent.conditions.lifepoints for agent in cosm.agents}
    for agent_id in initial_lifepoints:
        # After rollback, lifepoints should be close to initial (within small tolerance)
        diff = abs(final_lifepoints[agent_id] - initial_lifepoints[agent_id])
        assert diff < 10.0, f"Lifepoints should be restored (diff: {diff})"
    
    # Test rollback points
    rollback_points = intervention_manager.list_rollback_points()
    # Note: rollback points are cleared after restoration for memory-less interventions
    
    # Test analysis
    analysis = intervention_manager.analyze_intervention_history()
    assert analysis.get('total_interventions') == 2, "Should have 2 interventions"
    assert 'success_rate' in analysis, "Should have success rate"
    assert 'interventions_by_type' in analysis, "Should have interventions by type"
    
    # Test report generation
    report = intervention_manager.generate_intervention_report()
    assert 'total_interventions' in report, "Report should have total_interventions"
    assert 'interventions' in report, "Report should have interventions"
    
    print("  PASS: Intervention system works")
    print("PASS: test_phase13_interventions")
    return True


async def test_phase12_provenance_integration():
    """Test Phase 12: Provenance integration with COSM."""
    print("\n[TEST] Phase 12: Provenance Integration...")
    
    # Create a minimal COSM
    config = {
        "simulation": {
            "problem": "Test provenance integration",
            "max_rounds": 1,
        },
        "agents": {
            "num_agents": 2,
        },
    }
    
    cosm = await create_consensus_cosm(config=config, socketio_instance=None, stop_flag=None)
    
    # Verify provenance tracker exists
    assert hasattr(cosm, 'provenance_tracker'), "COSM should have provenance_tracker"
    assert cosm.provenance_tracker is not None, "Provenance tracker should be initialized"
    
    # Run one timestep (should track solutions automatically)
    await cosm.execution_engine.process_timestep(
        cosm.environment, cosm.agents, cosm.network
    )
    
    # Check that provenance tracker is accessible
    tracker = cosm.provenance_tracker
    assert tracker is not None, "Tracker should be accessible"
    
    # Test that output retriever has provenance tracker
    assert hasattr(cosm.output_retriever, 'provenance_tracker'), "OutputRetriever should have provenance_tracker"
    
    print("  PASS: Provenance integration works")
    print("PASS: test_phase12_provenance_integration")
    return True


async def test_phase11_convergence_integration():
    """Test Phase 11: Convergence integration with GlobalMonitor."""
    print("\n[TEST] Phase 11: Convergence Integration...")
    
    # Create a minimal COSM
    config = {
        "simulation": {
            "problem": "Test convergence integration",
            "max_rounds": 2,
        },
        "agents": {
            "num_agents": 3,
        },
        "monitoring": {
            "convergence": {
                "enabled": True,
                "overall_threshold": 0.5
            }
        }
    }
    
    cosm = await create_consensus_cosm(config=config, socketio_instance=None, stop_flag=None)
    
    # Verify convergence analyzer exists
    assert hasattr(cosm.global_monitor, 'convergence_analyzer'), "GlobalMonitor should have convergence_analyzer"
    assert cosm.global_monitor.convergence_enabled, "Convergence should be enabled"
    
    # Run timestep and check monitoring
    await cosm.execution_engine.process_timestep(
        cosm.environment, cosm.agents, cosm.network
    )
    
    cosm_state = COSMState.from_cosm(cosm)
    report = cosm.global_monitor.process_timestep(cosm_state)
    
    # Check that convergence metrics are in report
    assert hasattr(report, 'convergence_metrics'), "Report should have convergence_metrics"
    assert report.convergence_metrics.get('enabled'), "Convergence should be enabled in report"
    assert 'overall_convergence' in report.convergence_metrics, "Should have overall_convergence"
    
    # Test summary
    summary = cosm.global_monitor.get_convergence_summary()
    assert summary.get('has_data'), "Summary should have data"
    
    print("  PASS: Convergence integration works")
    print("PASS: test_phase11_convergence_integration")
    return True


def run_all_tests():
    """Run all smoke tests."""
    print("=" * 60)
    print("Phase 11, 12, 13 Smoke Tests")
    print("=" * 60)
    print("[INFO] Quick tests to verify core functionality")
    print("=" * 60)
    
    tests = [
        ("Phase 11: Convergence Analysis", test_phase11_convergence),
        ("Phase 11: Convergence Integration", test_phase11_convergence_integration),
        ("Phase 12: Provenance Tracking", test_phase12_provenance),
        ("Phase 12: Provenance Integration", test_phase12_provenance_integration),
        ("Phase 13: Enhanced Interventions", test_phase13_interventions),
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
    
    print("\n" + "=" * 60)
    print(f"Results: {passed}/{total} tests passed")
    print("=" * 60)
    
    if passed == total:
        print("SUCCESS: All tests passed!")
        return True
    else:
        print(f"FAILURE: {total - passed} test(s) failed")
        return False


if __name__ == "__main__":
    success = run_all_tests()
    sys.exit(0 if success else 1)

