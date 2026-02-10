"""
Smoke test for convergence analysis.

Phase 11: Verifies that convergence analysis works correctly.
"""

import asyncio
import sys
from pathlib import Path

# Add COSM_RPG to path
cosm_rpg_path = Path(__file__).parent.parent
sys.path.insert(0, str(cosm_rpg_path))
sys.path.insert(0, str(cosm_rpg_path.parent))

from cosm.analysis.convergence import ConvergenceAnalyzer
from cosm.core.cosm_state import COSMState
from cosm.applications.debate_consensus import create_consensus_cosm
from cosm.utils.logging_utils import get_logger

logger = get_logger("test_convergence")


async def test_convergence_metrics():
    """Test that convergence metrics are calculated."""
    print("\n[TEST] Testing convergence metrics calculation...")
    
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
    
    print(f"  Knowledge convergence: {metrics.knowledge_convergence:.3f}")
    print(f"  Strategy convergence: {metrics.strategy_convergence:.3f}")
    print(f"  Output convergence: {metrics.output_convergence:.3f}")
    print(f"  Overall convergence: {metrics.overall_convergence:.3f}")
    print(f"  Confidence: {metrics.confidence:.3f}")
    
    print("  PASS: Convergence metrics calculated correctly")
    print("PASS: test_convergence_metrics")
    return True


async def test_convergence_detection():
    """Test convergence detection."""
    print("\n[TEST] Testing convergence detection...")
    
    # Create analyzer with low thresholds (easier to trigger)
    analyzer = ConvergenceAnalyzer(
        knowledge_threshold=0.5,
        strategy_threshold=0.5,
        output_threshold=0.5,
        overall_threshold=0.5,
        stability_window=2
    )
    
    # Create a minimal COSM
    config = {
        "simulation": {
            "problem": "Test convergence detection",
            "max_rounds": 3,
        },
        "agents": {
            "num_agents": 2,
        },
    }
    
    cosm = await create_consensus_cosm(config=config, socketio_instance=None, stop_flag=None)
    
    # Run a few timesteps
    for _ in range(3):
        await cosm.execution_engine.process_timestep(
            cosm.environment, cosm.agents, cosm.network
        )
        
        cosm_state = COSMState.from_cosm(cosm)
        result = analyzer.detect_convergence(cosm_state, use_stability=False)
        
        print(f"  Timestep {cosm_state.timestep}: converged={result.converged}, type={result.convergence_type}")
    
    # Check that detection works
    final_state = COSMState.from_cosm(cosm)
    final_result = analyzer.detect_convergence(final_state, use_stability=False)
    
    assert hasattr(final_result, 'converged'), "Result should have converged"
    assert hasattr(final_result, 'convergence_type'), "Result should have convergence_type"
    assert hasattr(final_result, 'confidence'), "Result should have confidence"
    assert hasattr(final_result, 'metrics'), "Result should have metrics"
    assert hasattr(final_result, 'threshold_met'), "Result should have threshold_met"
    
    print(f"  Final result: converged={final_result.converged}, type={final_result.convergence_type}")
    print("  PASS: Convergence detection works")
    print("PASS: test_convergence_detection")
    return True


async def test_convergence_integration():
    """Test convergence integration with GlobalMonitor."""
    print("\n[TEST] Testing convergence integration with GlobalMonitor...")
    
    # Create COSM with convergence enabled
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
    
    print(f"  Convergence enabled: {report.convergence_metrics.get('enabled')}")
    print(f"  Overall convergence: {report.convergence_metrics.get('overall_convergence', 0.0):.3f}")
    
    # Test summary
    summary = cosm.global_monitor.get_convergence_summary()
    assert summary.get('has_data'), "Summary should have data"
    
    print("  PASS: Convergence integration works")
    print("PASS: test_convergence_integration")
    return True


def run_all_tests():
    """Run all convergence tests."""
    print("=" * 60)
    print("Convergence Analysis Tests")
    print("=" * 60)
    print("[INFO] Tests use minimal configs to avoid long LLM calls")
    print("=" * 60)
    
    tests = [
        ("Convergence Metrics", test_convergence_metrics),
        ("Convergence Detection", test_convergence_detection),
        ("Convergence Integration", test_convergence_integration),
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

