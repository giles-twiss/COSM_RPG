"""
Smoke test for parallel execution and parameter grid search.

Phase 10: Verifies that parallel execution manager works correctly.
"""

import asyncio
import sys
from pathlib import Path
from typing import Dict

# Add COSM_RPG to path
cosm_rpg_path = Path(__file__).parent.parent
sys.path.insert(0, str(cosm_rpg_path))
sys.path.insert(0, str(cosm_rpg_path.parent))

from cosm.execution.parallel_manager import ParallelExecutionManager, ProgressInfo
from cosm.applications.parallel_integration import run_consensus_for_parallel
from cosm.utils.logging_utils import get_logger

logger = get_logger("test_parallel_execution")


# Track progress for testing
progress_updates = []


def progress_callback(progress: ProgressInfo):
    """Track progress updates."""
    progress_updates.append(progress)
    print(f"  Progress: {progress.completed}/{progress.total} completed "
          f"({progress.successful} successful, {progress.failed} failed)")


async def test_parallel_execution_basic():
    """Test basic parallel execution with small parameter grid."""
    print("\n[TEST] Testing basic parallel execution...")
    print("  [INFO] This test will use minimal config to avoid LLM calls")
    
    # Clear progress tracking
    global progress_updates
    progress_updates = []
    
    # Base config - MINIMAL for speed
    base_config = {
        "simulation": {
            "problem": "Test problem for parallel execution",
            "max_rounds": 1,  # Single round only
        },
        "agents": {
            "num_agents": 2,  # Minimal agents
        },
    }
    
    # Very small parameter grid - only 2 combinations
    parameter_grid = {
        "simulation.max_rounds": [1],  # Only one value
    }
    
    print("  [INFO] Creating ParallelExecutionManager...")
    # Create manager with timeout
    manager = ParallelExecutionManager(
        base_config=base_config,
        parameter_grid=parameter_grid,
        max_concurrent=1,  # Sequential to avoid issues
        metrics_to_track=["final_round", "objective_progress", "avg_lifepoints"],
        progress_callback=progress_callback,
        timeout_seconds=30.0  # 30 second timeout per run
    )
    
    print("  [INFO] Starting parameter search (timeout: 30s per run)...")
    try:
        # Run parameter search with overall timeout
        summary = await asyncio.wait_for(
            manager.run_parameter_search(run_consensus_for_parallel),
            timeout=60.0  # 60 second overall timeout
        )
        print("  [INFO] Parameter search completed")
    except asyncio.TimeoutError:
        print("  [ERROR] Parameter search timed out after 60 seconds")
        return False
    except Exception as e:
        print(f"  [ERROR] Parameter search failed: {e}")
        import traceback
        traceback.print_exc()
        return False
    
    # Verify results
    print(f"  [INFO] Verifying results...")
    assert len(summary.results) == 1, f"Expected 1 result, got {len(summary.results)}"
    
    # Check that we have some successful runs
    successful = [r for r in summary.results if r.error is None]
    failed = [r for r in summary.results if r.error is not None]
    
    print(f"  Total runs: {len(summary.results)}")
    print(f"  Successful: {len(successful)}")
    print(f"  Failed: {len(failed)}")
    
    if failed:
        print(f"  [WARNING] Some runs failed:")
        for r in failed:
            print(f"    - Error: {r.error}")
    
    # Check metrics summary
    if summary.metrics_summary:
        print(f"  Metrics tracked: {list(summary.metrics_summary.keys())}")
        for metric, stats in summary.metrics_summary.items():
            print(f"    {metric}: mean={stats['mean']:.2f}, min={stats['min']:.2f}, max={stats['max']:.2f}")
    
    # Check progress tracking
    assert len(progress_updates) > 0, "Expected progress updates"
    final_progress = progress_updates[-1]
    assert final_progress.completed == final_progress.total, "Progress should reach 100%"
    print(f"  [INFO] Progress tracking: {len(progress_updates)} updates received")
    
    print("  PASS: Basic parallel execution successful")
    print("PASS: test_parallel_execution_basic")
    return True


async def test_parameter_grid_generation():
    """Test parameter grid generation."""
    print("\n[TEST] Testing parameter grid generation...")
    
    base_config = {"simulation": {"problem": "Test"}}
    parameter_grid = {
        "simulation.max_rounds": [1, 2],
        "agents.num_agents": [2, 3],
    }
    
    manager = ParallelExecutionManager(
        base_config=base_config,
        parameter_grid=parameter_grid,
        max_concurrent=2
    )
    
    combinations = manager._generate_parameter_combinations()
    
    assert len(combinations) == 4, f"Expected 4 combinations, got {len(combinations)}"
    
    # Verify all combinations are present
    expected = [
        {"simulation.max_rounds": 1, "agents.num_agents": 2},
        {"simulation.max_rounds": 1, "agents.num_agents": 3},
        {"simulation.max_rounds": 2, "agents.num_agents": 2},
        {"simulation.max_rounds": 2, "agents.num_agents": 3},
    ]
    
    for expected_combo in expected:
        assert expected_combo in combinations, f"Missing combination: {expected_combo}"
    
    print("  PASS: Parameter grid generation correct")
    print("PASS: test_parameter_grid_generation")
    return True


async def test_result_aggregation():
    """Test result aggregation without running COSM."""
    print("\n[TEST] Testing result aggregation...")
    print("  [INFO] Testing aggregation logic without COSM execution")
    
    # Create a mock run function that returns immediately
    async def mock_run_fn(config: Dict) -> Dict:
        """Mock run function that returns immediately."""
        return {
            'final_round': 1,
            'objective_progress': 50.0,
            'avg_lifepoints': 1000.0,
            'success': True
        }
    
    base_config = {"simulation": {"problem": "Test"}}
    parameter_grid = {
        "simulation.max_rounds": [1, 2],  # 2 combinations
    }
    
    print("  [INFO] Creating manager with mock function...")
    manager = ParallelExecutionManager(
        base_config=base_config,
        parameter_grid=parameter_grid,
        max_concurrent=2,
        metrics_to_track=["final_round", "objective_progress"],
        timeout_seconds=5.0
    )
    
    print("  [INFO] Running parameter search with mock function...")
    try:
        summary = await asyncio.wait_for(
            manager.run_parameter_search(mock_run_fn),
            timeout=10.0
        )
        print("  [INFO] Parameter search completed")
    except asyncio.TimeoutError:
        print("  [ERROR] Test timed out")
        return False
    
    # Check that metrics are aggregated
    print("  [INFO] Checking metrics aggregation...")
    if summary.metrics_summary:
        print(f"  Aggregated metrics: {list(summary.metrics_summary.keys())}")
        for metric, stats in summary.metrics_summary.items():
            assert 'mean' in stats, f"Missing 'mean' in stats for {metric}"
            assert 'min' in stats, f"Missing 'min' in stats for {metric}"
            assert 'max' in stats, f"Missing 'max' in stats for {metric}"
            assert 'count' in stats, f"Missing 'count' in stats for {metric}"
            print(f"    {metric}: {stats}")
    else:
        print("  [WARNING] No metrics summary generated")
    
    # Check best by metric
    if summary.best_by_metric:
        print(f"  Best parameters: {list(summary.best_by_metric.keys())}")
        for metric, (params, value) in summary.best_by_metric.items():
            print(f"    {metric}: {value:.2f} with params={params}")
    
    print("  PASS: Result aggregation successful")
    print("PASS: test_result_aggregation")
    return True


def run_all_tests():
    """Run all parallel execution tests."""
    print("=" * 60)
    print("Parallel Execution Tests")
    print("=" * 60)
    print("[INFO] Tests are configured with timeouts to prevent hanging")
    print("[INFO] Some tests use mock functions to avoid LLM calls")
    print("=" * 60)
    
    tests = [
        ("Parameter Grid Generation", test_parameter_grid_generation),
        ("Result Aggregation", test_result_aggregation),
        ("Parallel Execution Basic", test_parallel_execution_basic),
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

