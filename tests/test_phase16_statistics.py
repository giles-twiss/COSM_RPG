"""
Smoke tests for Phase 16: Statistical Analysis Tools.

Tests that Phase 16 statistics tools work correctly with parallel execution results.
Fast tests using mock data (no LLM calls).
"""

import sys
from pathlib import Path

# Add COSM_RPG to path
cosm_rpg_path = Path(__file__).parent.parent
sys.path.insert(0, str(cosm_rpg_path))
sys.path.insert(0, str(cosm_rpg_path.parent))

from cosm.analysis.statistics import (
    StatisticalAnalyzer,
    StatisticalSummary,
    VariationAnalysis,
    ParameterSensitivity,
    ComparisonResult
)
from cosm.execution.parallel_manager import SearchSummary, ParallelRunResult


# ============================================================================
# Test Data Setup
# ============================================================================

def create_mock_search_summary() -> SearchSummary:
    """Create a mock SearchSummary with sample data for testing."""
    results = []
    
    # Create results with varying parameters and metrics
    for agent_count in [3, 5, 7]:
        for learning_rate in [0.1, 0.5, 0.9]:
            # Simulate metric values that vary with parameters
            success_rate = 0.5 + (agent_count - 3) * 0.05 + (learning_rate - 0.1) * 0.1
            convergence_time = 10.0 - (agent_count - 3) * 0.5 - (learning_rate - 0.1) * 2.0
            
            # Add some noise
            import random
            success_rate += random.uniform(-0.1, 0.1)
            convergence_time += random.uniform(-1.0, 1.0)
            
            results.append(ParallelRunResult(
                params={
                    "agents": {"num_agents": agent_count},
                    "learning": {"rate": learning_rate}
                },
                result={
                    "success_rate": max(0.0, min(1.0, success_rate)),
                    "convergence_time": max(1.0, convergence_time),
                    "final_score": success_rate * 100.0
                },
                error=None,
                duration_seconds=5.0
            ))
    
    # Add a few failed runs
    results.append(ParallelRunResult(
        params={"agents": {"num_agents": 3}, "learning": {"rate": 0.1}},
        result={},
        error="Timeout",
        duration_seconds=30.0
    ))
    
    return SearchSummary(
        results=results,
        metrics_summary={},
        best_by_metric={}
    )


# ============================================================================
# Phase 16.1: Statistical Summary Generation Tests
# ============================================================================

def test_statistical_summary_generation():
    """Test 16.1: Statistical summary generation."""
    print("\n[TEST] Phase 16.1: Statistical Summary Generation...")
    
    summary = create_mock_search_summary()
    analyzer = StatisticalAnalyzer(summary)
    
    # Test single metric summary
    stat_summary = analyzer.generate_statistical_summary("success_rate")
    assert stat_summary is not None, "Should generate summary for valid metric"
    assert stat_summary.count > 0, "Should have valid count"
    assert stat_summary.mean > 0, "Mean should be positive"
    assert stat_summary.std >= 0, "Std should be non-negative"
    assert stat_summary.min <= stat_summary.mean <= stat_summary.max, "Mean should be between min and max"
    assert stat_summary.q25 <= stat_summary.median <= stat_summary.q75, "Median should be between quartiles"
    assert len(stat_summary.confidence_interval_95) == 2, "95% CI should have 2 values"
    assert len(stat_summary.confidence_interval_99) == 2, "99% CI should have 2 values"
    assert stat_summary.confidence_interval_95[0] < stat_summary.confidence_interval_95[1], "CI should be ordered"
    
    print(f"  Mean: {stat_summary.mean:.3f}")
    print(f"  Std: {stat_summary.std:.3f}")
    print(f"  Range: [{stat_summary.min:.3f}, {stat_summary.max:.3f}]")
    print(f"  95% CI: [{stat_summary.confidence_interval_95[0]:.3f}, {stat_summary.confidence_interval_95[1]:.3f}]")
    
    # Test all metrics summary
    all_summaries = analyzer.generate_summaries_for_all_metrics()
    assert len(all_summaries) > 0, "Should generate summaries for all metrics"
    assert "success_rate" in all_summaries, "Should include success_rate"
    assert "convergence_time" in all_summaries, "Should include convergence_time"
    
    print("  PASS: Statistical summary generation works")
    return True


def test_statistical_summary_invalid_metric():
    """Test that invalid metrics return None."""
    print("\n[TEST] Phase 16.1: Invalid Metric Handling...")
    
    summary = create_mock_search_summary()
    analyzer = StatisticalAnalyzer(summary)
    
    result = analyzer.generate_statistical_summary("nonexistent_metric")
    assert result is None, "Should return None for nonexistent metric"
    
    print("  PASS: Invalid metric handling works")
    return True


# ============================================================================
# Phase 16.2: Variation Analysis Tests
# ============================================================================

def test_variation_analysis():
    """Test 16.2: Variation analysis."""
    print("\n[TEST] Phase 16.2: Variation Analysis...")
    
    summary = create_mock_search_summary()
    analyzer = StatisticalAnalyzer(summary)
    
    variation = analyzer.analyze_variation("success_rate")
    assert variation is not None, "Should generate variation analysis"
    assert variation.coefficient_of_variation >= 0, "CV should be non-negative"
    assert variation.outlier_count >= 0, "Outlier count should be non-negative"
    assert variation.outlier_percentage >= 0, "Outlier percentage should be non-negative"
    assert variation.iqr >= 0, "IQR should be non-negative"
    assert variation.outlier_threshold_lower <= variation.outlier_threshold_upper, "Thresholds should be ordered"
    
    print(f"  Coefficient of Variation: {variation.coefficient_of_variation:.3f}")
    print(f"  Outliers: {variation.outlier_count} ({variation.outlier_percentage:.1f}%)")
    print(f"  IQR: {variation.iqr:.3f}")
    
    # Test IQR method
    variation_iqr = analyzer.analyze_variation("success_rate", outlier_method="iqr")
    assert variation_iqr is not None, "IQR method should work"
    
    # Test zscore method
    variation_zscore = analyzer.analyze_variation("success_rate", outlier_method="zscore")
    assert variation_zscore is not None, "Z-score method should work"
    
    print("  PASS: Variation analysis works")
    return True


# ============================================================================
# Phase 16.3: Parameter Sensitivity Analysis Tests
# ============================================================================

def test_parameter_sensitivity_analysis():
    """Test 16.3: Parameter sensitivity analysis."""
    print("\n[TEST] Phase 16.3: Parameter Sensitivity Analysis...")
    
    summary = create_mock_search_summary()
    analyzer = StatisticalAnalyzer(summary)
    
    # Test sensitivity for num_agents parameter
    sensitivity = analyzer.analyze_parameter_sensitivity(
        parameter_name="agents.num_agents",
        metric_name="success_rate"
    )
    assert sensitivity is not None, "Should generate sensitivity analysis"
    assert len(sensitivity.sensitivity_metrics) > 0, "Should have sensitivity metrics"
    assert sensitivity.overall_impact >= 0, "Overall impact should be non-negative"
    assert isinstance(sensitivity.critical, bool), "Critical should be boolean"
    
    print(f"  Parameter: {sensitivity.parameter_name}")
    print(f"  Critical: {sensitivity.critical}")
    print(f"  Overall Impact: {sensitivity.overall_impact:.3f}")
    print(f"  Impact Range: [{sensitivity.impact_range[0]:.3f}, {sensitivity.impact_range[1]:.3f}]")
    print(f"  Metrics Count: {len(sensitivity.sensitivity_metrics)}")
    
    # Check that each metric has impact score
    for metric in sensitivity.sensitivity_metrics:
        assert 0.0 <= metric.impact_score <= 1.0, "Impact score should be 0-1"
        assert metric.count > 0, "Each metric should have count > 0"
    
    print("  PASS: Parameter sensitivity analysis works")
    return True


def test_identify_critical_parameters():
    """Test critical parameter identification."""
    print("\n[TEST] Phase 16.3: Critical Parameter Identification...")
    
    summary = create_mock_search_summary()
    analyzer = StatisticalAnalyzer(summary)
    
    critical_params = analyzer.identify_critical_parameters(
        metric_name="success_rate",
        critical_threshold=0.1  # Low threshold to find some critical params
    )
    assert isinstance(critical_params, list), "Should return list"
    
    print(f"  Critical Parameters: {critical_params}")
    
    print("  PASS: Critical parameter identification works")
    return True


# ============================================================================
# Phase 16.4: Result Comparison Tests
# ============================================================================

def test_result_comparison():
    """Test 16.4: Result comparison tools."""
    print("\n[TEST] Phase 16.4: Result Comparison...")
    
    summary = create_mock_search_summary()
    analyzer = StatisticalAnalyzer(summary)
    
    # Compare two parameter values
    comparison = analyzer.compare_parameter_values(
        parameter_name="agents.num_agents",
        parameter_value1=3,
        parameter_value2=7,
        metric_name="success_rate"
    )
    
    assert comparison is not None, "Should generate comparison"
    assert comparison.group1_count > 0, "Group 1 should have data"
    assert comparison.group2_count > 0, "Group 2 should have data"
    assert comparison.effect_size is not None, "Effect size should be calculated"
    
    print(f"  Group 1 ({comparison.group1_name}): mean={comparison.group1_mean:.3f}, n={comparison.group1_count}")
    print(f"  Group 2 ({comparison.group2_name}): mean={comparison.group2_mean:.3f}, n={comparison.group2_count}")
    print(f"  Mean Difference: {comparison.mean_difference:.3f}")
    print(f"  Effect Size (Cohen's d): {comparison.effect_size:.3f}")
    if comparison.significant is not None:
        print(f"  Significant: {comparison.significant} (p={comparison.p_value:.3f})")
    
    print("  PASS: Result comparison works")
    return True


def test_custom_group_comparison():
    """Test custom group comparison with filters."""
    print("\n[TEST] Phase 16.4: Custom Group Comparison...")
    
    summary = create_mock_search_summary()
    analyzer = StatisticalAnalyzer(summary)
    
    # Compare groups using custom filters
    def filter_low_agents(result: ParallelRunResult) -> bool:
        return result.params.get("agents", {}).get("num_agents", 0) <= 5
    
    def filter_high_agents(result: ParallelRunResult) -> bool:
        return result.params.get("agents", {}).get("num_agents", 0) > 5
    
    comparison = analyzer.compare_groups(
        metric_name="success_rate",
        group1_filter=filter_low_agents,
        group2_filter=filter_high_agents,
        group1_name="Low Agent Count",
        group2_name="High Agent Count"
    )
    
    assert comparison is not None, "Should generate comparison"
    assert comparison.group1_count > 0 or comparison.group2_count > 0, "At least one group should have data"
    
    print(f"  Comparison: {comparison.group1_name} vs {comparison.group2_name}")
    print(f"  Mean Difference: {comparison.mean_difference:.3f}")
    
    print("  PASS: Custom group comparison works")
    return True


# ============================================================================
# Integration Tests
# ============================================================================

def test_integration_with_parallel_manager():
    """Test that statistics analyzer works with ParallelExecutionManager results."""
    print("\n[TEST] Phase 16: Integration with ParallelExecutionManager...")
    
    summary = create_mock_search_summary()
    analyzer = StatisticalAnalyzer(summary)
    
    # Verify it handles the SearchSummary structure correctly
    assert len(analyzer._successful_results) > 0, "Should have successful results"
    assert len(analyzer._successful_results) < len(summary.results), "Should filter out failed results"
    
    # Test that all main features work together
    summaries = analyzer.generate_summaries_for_all_metrics()
    assert len(summaries) > 0, "Should generate summaries"
    
    for metric_name in summaries.keys():
        variation = analyzer.analyze_variation(metric_name)
        assert variation is not None, f"Should analyze variation for {metric_name}"
    
    print("  PASS: Integration with parallel manager works")
    return True


# ============================================================================
# Main Test Runner
# ============================================================================

def run_all_tests():
    """Run all Phase 16 smoke tests."""
    print("=" * 70)
    print("Phase 16: Statistical Analysis Tools - Smoke Tests")
    print("=" * 70)
    
    tests = [
        test_statistical_summary_generation,
        test_statistical_summary_invalid_metric,
        test_variation_analysis,
        test_parameter_sensitivity_analysis,
        test_identify_critical_parameters,
        test_result_comparison,
        test_custom_group_comparison,
        test_integration_with_parallel_manager,
    ]
    
    passed = 0
    failed = 0
    
    for test_func in tests:
        try:
            if test_func():
                passed += 1
            else:
                failed += 1
                print(f"  FAIL: {test_func.__name__}")
        except Exception as e:
            failed += 1
            print(f"  ERROR in {test_func.__name__}: {e}")
            import traceback
            traceback.print_exc()
    
    print("\n" + "=" * 70)
    print(f"Test Results: {passed} passed, {failed} failed")
    print("=" * 70)
    
    return failed == 0


if __name__ == "__main__":
    success = run_all_tests()
    sys.exit(0 if success else 1)
