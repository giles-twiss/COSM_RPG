"""
Statistical Analysis Tools: Analyze results across multiple COSM runs.

Phase 16: Implements statistical analysis tools for analyzing results across
multiple COSM runs, including summaries, variation analysis, sensitivity analysis,
and result comparison.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

from cosm.execution.parallel_manager import SearchSummary, ParallelRunResult
from cosm.utils.logging_utils import get_logger

logger = get_logger("cosm.analysis.statistics")


@dataclass
class StatisticalSummary:
    """Statistical summary for a metric."""
    mean: float
    std: float
    min: float
    max: float
    count: int
    median: float
    q25: float  # 25th percentile
    q75: float  # 75th percentile
    confidence_interval_95: Tuple[float, float]  # (lower, upper)
    confidence_interval_99: Tuple[float, float]  # (lower, upper)


@dataclass
class VariationAnalysis:
    """Analysis of variation across runs."""
    coefficient_of_variation: float  # std / mean
    outliers: List[Tuple[Dict[str, Any], float]]  # (params, value) for outliers
    outlier_count: int
    outlier_percentage: float
    iqr: float  # Interquartile range (q75 - q25)
    outlier_threshold_lower: float
    outlier_threshold_upper: float


@dataclass
class SensitivityMetric:
    """Sensitivity metric for a parameter."""
    parameter_name: str
    parameter_value: Any
    mean_metric_value: float
    std_metric_value: float
    count: int
    impact_score: float  # Normalized impact (0.0 to 1.0)


@dataclass
class ParameterSensitivity:
    """Sensitivity analysis for a parameter."""
    parameter_name: str
    sensitivity_metrics: List[SensitivityMetric]
    critical: bool  # Whether this parameter is critical
    impact_range: Tuple[float, float]  # (min_impact, max_impact)
    overall_impact: float  # Average impact across all values


@dataclass
class ComparisonResult:
    """Result of comparing two parameter sets or groups."""
    metric_name: str
    group1_name: str
    group2_name: str
    group1_mean: float
    group2_mean: float
    group1_std: float
    group2_std: float
    group1_count: int
    group2_count: int
    mean_difference: float
    effect_size: float  # Cohen's d
    t_statistic: Optional[float] = None
    p_value: Optional[float] = None
    significant: Optional[bool] = None  # True if p < 0.05
    confidence_interval: Optional[Tuple[float, float]] = None


class StatisticalAnalyzer:
    """
    Statistical analysis tools for COSM run results.
    
    Provides statistical summaries, variation analysis, sensitivity analysis,
    and result comparison capabilities.
    """

    def __init__(self, search_summary: SearchSummary):
        """
        Initialize statistical analyzer.
        
        Args:
            search_summary: SearchSummary from ParallelExecutionManager
        """
        self.search_summary = search_summary
        self._successful_results = [r for r in search_summary.results if r.error is None]

    # ------------------------------------------------------------------
    # 16.1 Statistical Summary Generation
    # ------------------------------------------------------------------

    def generate_statistical_summary(
        self,
        metric_name: str,
        confidence_level: float = 0.95
    ) -> Optional[StatisticalSummary]:
        """
        Generate statistical summary for a metric.
        
        Args:
            metric_name: Name of the metric to analyze
            confidence_level: Confidence level (0.95 or 0.99)
            
        Returns:
            StatisticalSummary or None if metric not found
        """
        values = self._extract_metric_values(metric_name)
        if not values:
            logger.warning(f"Metric '{metric_name}' not found or has no valid values")
            return None

        n = len(values)
        if n == 0:
            return None

        # Basic statistics
        mean = sum(values) / n
        sorted_values = sorted(values)
        median = sorted_values[n // 2] if n % 2 == 1 else (sorted_values[n // 2 - 1] + sorted_values[n // 2]) / 2
        
        # Standard deviation
        variance = sum((x - mean) ** 2 for x in values) / (n - 1) if n > 1 else 0.0
        std = math.sqrt(variance)

        # Percentiles
        q25_idx = int(n * 0.25)
        q75_idx = int(n * 0.75)
        q25 = sorted_values[q25_idx] if q25_idx < n else sorted_values[-1]
        q75 = sorted_values[q75_idx] if q75_idx < n else sorted_values[-1]

        # Confidence intervals (using t-distribution approximation)
        # For large n, t ≈ 1.96 (95%) or 2.58 (99%)
        if confidence_level == 0.95:
            t_multiplier = 1.96 if n >= 30 else self._t_value_approx(n - 1, 0.95)
        elif confidence_level == 0.99:
            t_multiplier = 2.58 if n >= 30 else self._t_value_approx(n - 1, 0.99)
        else:
            t_multiplier = 1.96  # Default to 95%

        margin_error = t_multiplier * std / math.sqrt(n) if n > 1 else 0.0
        ci_lower = mean - margin_error
        ci_upper = mean + margin_error

        # 99% CI
        t_multiplier_99 = 2.58 if n >= 30 else self._t_value_approx(n - 1, 0.99)
        margin_error_99 = t_multiplier_99 * std / math.sqrt(n) if n > 1 else 0.0
        ci_99_lower = mean - margin_error_99
        ci_99_upper = mean + margin_error_99

        return StatisticalSummary(
            mean=mean,
            std=std,
            min=min(values),
            max=max(values),
            count=n,
            median=median,
            q25=q25,
            q75=q75,
            confidence_interval_95=(ci_lower, ci_upper),
            confidence_interval_99=(ci_99_lower, ci_99_upper)
        )

    def generate_summaries_for_all_metrics(
        self,
        confidence_level: float = 0.95
    ) -> Dict[str, StatisticalSummary]:
        """
        Generate statistical summaries for all tracked metrics.
        
        Args:
            confidence_level: Confidence level for intervals
            
        Returns:
            Dict mapping metric name to StatisticalSummary
        """
        summaries = {}
        
        # Get all metrics from successful results
        all_metrics = set()
        for result in self._successful_results:
            all_metrics.update(k for k, v in result.result.items() if isinstance(v, (int, float)))
        
        for metric in all_metrics:
            summary = self.generate_statistical_summary(metric, confidence_level)
            if summary:
                summaries[metric] = summary
        
        return summaries

    # ------------------------------------------------------------------
    # 16.2 Variation Analysis
    # ------------------------------------------------------------------

    def analyze_variation(
        self,
        metric_name: str,
        outlier_method: str = "iqr"
    ) -> Optional[VariationAnalysis]:
        """
        Analyze variation across runs for a metric.
        
        Args:
            metric_name: Name of the metric to analyze
            outlier_method: Method for outlier detection ("iqr" or "zscore")
            
        Returns:
            VariationAnalysis or None if metric not found
        """
        values_with_params = self._extract_metric_values_with_params(metric_name)
        if not values_with_params:
            return None

        values = [v for _, v in values_with_params]
        n = len(values)
        if n == 0:
            return None

        mean = sum(values) / n
        variance = sum((x - mean) ** 2 for x in values) / (n - 1) if n > 1 else 0.0
        std = math.sqrt(variance)

        # Coefficient of variation
        cv = (std / mean) if mean != 0 else float('inf')

        # Outlier detection
        sorted_values = sorted(values)
        q25_idx = int(n * 0.25)
        q75_idx = int(n * 0.75)
        q25 = sorted_values[q25_idx] if q25_idx < n else sorted_values[-1]
        q75 = sorted_values[q75_idx] if q75_idx < n else sorted_values[-1]
        iqr = q75 - q25

        if outlier_method == "iqr":
            # IQR method: outliers are beyond 1.5 * IQR from quartiles
            lower_bound = q25 - 1.5 * iqr
            upper_bound = q75 + 1.5 * iqr
        else:  # zscore
            # Z-score method: outliers are beyond 3 standard deviations
            lower_bound = mean - 3 * std
            upper_bound = mean + 3 * std

        outliers = [
            (params, value)
            for params, value in values_with_params
            if value < lower_bound or value > upper_bound
        ]

        return VariationAnalysis(
            coefficient_of_variation=cv,
            outliers=outliers,
            outlier_count=len(outliers),
            outlier_percentage=(len(outliers) / n * 100) if n > 0 else 0.0,
            iqr=iqr,
            outlier_threshold_lower=lower_bound,
            outlier_threshold_upper=upper_bound
        )

    # ------------------------------------------------------------------
    # 16.3 Parameter Sensitivity Analysis
    # ------------------------------------------------------------------

    def analyze_parameter_sensitivity(
        self,
        parameter_name: str,
        metric_name: str,
        critical_threshold: float = 0.2
    ) -> Optional[ParameterSensitivity]:
        """
        Analyze how a parameter affects a metric.
        
        Args:
            parameter_name: Name of the parameter to analyze
            metric_name: Name of the metric to analyze
            critical_threshold: Impact threshold for criticality (0.0 to 1.0)
            
        Returns:
            ParameterSensitivity or None if parameter/metric not found
        """
        # Group results by parameter value
        param_groups: Dict[Any, List[float]] = {}
        
        for result in self._successful_results:
            param_value = self._get_nested_value(result.params, parameter_name)
            if param_value is None:
                continue
            
            metric_value = result.result.get(metric_name)
            if not isinstance(metric_value, (int, float)):
                continue
            
            if param_value not in param_groups:
                param_groups[param_value] = []
            param_groups[param_value].append(float(metric_value))

        if not param_groups:
            return None

        # Calculate statistics for each parameter value
        sensitivity_metrics = []
        all_means = []
        
        for param_value, values in param_groups.items():
            n = len(values)
            mean_val = sum(values) / n
            variance = sum((x - mean_val) ** 2 for x in values) / (n - 1) if n > 1 else 0.0
            std_val = math.sqrt(variance)
            all_means.append(mean_val)
            
            sensitivity_metrics.append(SensitivityMetric(
                parameter_name=parameter_name,
                parameter_value=param_value,
                mean_metric_value=mean_val,
                std_metric_value=std_val,
                count=n,
                impact_score=0.0  # Will calculate below
            ))

        # Calculate impact scores (normalized by range)
        if all_means:
            min_impact = min(all_means)
            max_impact = max(all_means)
            impact_range = max_impact - min_impact
            
            if impact_range > 0:
                for metric in sensitivity_metrics:
                    # Normalize impact: distance from min, scaled by range
                    metric.impact_score = (metric.mean_metric_value - min_impact) / impact_range
        else:
            impact_range = 0.0

        # Determine if parameter is critical
        overall_impact = impact_range / (sum(all_means) / len(all_means)) if all_means and sum(all_means) > 0 else 0.0
        critical = overall_impact >= critical_threshold

        return ParameterSensitivity(
            parameter_name=parameter_name,
            sensitivity_metrics=sensitivity_metrics,
            critical=critical,
            impact_range=(min(all_means) if all_means else 0.0, max(all_means) if all_means else 0.0),
            overall_impact=overall_impact
        )

    def identify_critical_parameters(
        self,
        metric_name: str,
        critical_threshold: float = 0.2
    ) -> List[str]:
        """
        Identify which parameters are critical for a metric.
        
        Args:
            metric_name: Name of the metric to analyze
            critical_threshold: Impact threshold for criticality
            
        Returns:
            List of critical parameter names
        """
        # Get all parameter names from results
        all_params = set()
        for result in self._successful_results:
            all_params.update(self._get_all_param_keys(result.params))

        critical_params = []
        for param_name in all_params:
            sensitivity = self.analyze_parameter_sensitivity(param_name, metric_name, critical_threshold)
            if sensitivity and sensitivity.critical:
                critical_params.append(param_name)

        return critical_params

    # ------------------------------------------------------------------
    # 16.4 Result Comparison Tools
    # ------------------------------------------------------------------

    def compare_groups(
        self,
        metric_name: str,
        group1_filter: Callable[[ParallelRunResult], bool],
        group2_filter: Callable[[ParallelRunResult], bool],
        group1_name: str = "Group 1",
        group2_name: str = "Group 2"
    ) -> Optional[ComparisonResult]:
        """
        Compare results between two groups of runs.
        
        Args:
            metric_name: Name of the metric to compare
            group1_filter: Function to filter group 1 results
            group2_filter: Function to filter group 2 results
            group1_name: Name for group 1
            group2_name: Name for group 2
            
        Returns:
            ComparisonResult or None if insufficient data
        """
        group1_values = [
            result.result.get(metric_name)
            for result in self._successful_results
            if group1_filter(result) and isinstance(result.result.get(metric_name), (int, float))
        ]
        group2_values = [
            result.result.get(metric_name)
            for result in self._successful_results
            if group2_filter(result) and isinstance(result.result.get(metric_name), (int, float))
        ]

        if not group1_values or not group2_values:
            return None

        group1_values = [float(v) for v in group1_values]
        group2_values = [float(v) for v in group2_values]

        n1 = len(group1_values)
        n2 = len(group2_values)

        mean1 = sum(group1_values) / n1
        mean2 = sum(group2_values) / n2

        var1 = sum((x - mean1) ** 2 for x in group1_values) / (n1 - 1) if n1 > 1 else 0.0
        var2 = sum((x - mean2) ** 2 for x in group2_values) / (n2 - 1) if n2 > 1 else 0.0
        std1 = math.sqrt(var1)
        std2 = math.sqrt(var2)

        mean_diff = mean1 - mean2

        # Effect size (Cohen's d)
        pooled_std = math.sqrt(((n1 - 1) * var1 + (n2 - 1) * var2) / (n1 + n2 - 2)) if (n1 + n2) > 2 else 0.0
        effect_size = (mean_diff / pooled_std) if pooled_std > 0 else 0.0

        # T-test (simplified, assumes equal variances)
        t_stat = None
        p_value = None
        significant = None
        
        if n1 > 1 and n2 > 1 and pooled_std > 0:
            se_diff = pooled_std * math.sqrt(1/n1 + 1/n2)
            t_stat = mean_diff / se_diff if se_diff > 0 else 0.0
            
            # Approximate p-value using t-distribution
            # For large samples, |t| > 1.96 ≈ p < 0.05
            df = n1 + n2 - 2
            if abs(t_stat) >= 1.96:
                p_value = 0.05  # Approximate
                significant = True
            elif abs(t_stat) >= 1.645:
                p_value = 0.10  # Approximate
                significant = False
            else:
                p_value = 0.50  # Approximate
                significant = False

        # Confidence interval for difference
        ci = None
        if n1 > 1 and n2 > 1 and pooled_std > 0:
            se_diff = pooled_std * math.sqrt(1/n1 + 1/n2)
            margin = 1.96 * se_diff  # 95% CI
            ci = (mean_diff - margin, mean_diff + margin)

        return ComparisonResult(
            metric_name=metric_name,
            group1_name=group1_name,
            group2_name=group2_name,
            group1_mean=mean1,
            group2_mean=mean2,
            group1_std=std1,
            group2_std=std2,
            group1_count=n1,
            group2_count=n2,
            mean_difference=mean_diff,
            effect_size=effect_size,
            t_statistic=t_stat,
            p_value=p_value,
            significant=significant,
            confidence_interval=ci
        )

    def compare_parameter_values(
        self,
        parameter_name: str,
        parameter_value1: Any,
        parameter_value2: Any,
        metric_name: str
    ) -> Optional[ComparisonResult]:
        """
        Compare results for two specific parameter values.
        
        Args:
            parameter_name: Name of the parameter
            parameter_value1: First parameter value to compare
            parameter_value2: Second parameter value to compare
            metric_name: Name of the metric to compare
            
        Returns:
            ComparisonResult or None if insufficient data
        """
        def filter1(result: ParallelRunResult) -> bool:
            return self._get_nested_value(result.params, parameter_name) == parameter_value1

        def filter2(result: ParallelRunResult) -> bool:
            return self._get_nested_value(result.params, parameter_name) == parameter_value2

        return self.compare_groups(
            metric_name=metric_name,
            group1_filter=filter1,
            group2_filter=filter2,
            group1_name=f"{parameter_name}={parameter_value1}",
            group2_name=f"{parameter_name}={parameter_value2}"
        )

    # ------------------------------------------------------------------
    # Helper Methods
    # ------------------------------------------------------------------

    def _extract_metric_values(self, metric_name: str) -> List[float]:
        """Extract metric values from successful results."""
        values = []
        for result in self._successful_results:
            value = result.result.get(metric_name)
            if isinstance(value, (int, float)):
                values.append(float(value))
        return values

    def _extract_metric_values_with_params(
        self,
        metric_name: str
    ) -> List[Tuple[Dict[str, Any], float]]:
        """Extract metric values with their parameter sets."""
        pairs = []
        for result in self._successful_results:
            value = result.result.get(metric_name)
            if isinstance(value, (int, float)):
                pairs.append((result.params, float(value)))
        return pairs

    def _get_nested_value(self, d: Dict[str, Any], key: str) -> Any:
        """Get value from nested dict using dot notation."""
        keys = key.split('.')
        value = d
        for k in keys:
            if isinstance(value, dict):
                value = value.get(k)
            else:
                return None
            if value is None:
                return None
        return value

    def _get_all_param_keys(self, params: Dict[str, Any], prefix: str = "") -> List[str]:
        """Get all parameter keys, including nested ones."""
        keys = []
        for key, value in params.items():
            full_key = f"{prefix}.{key}" if prefix else key
            if isinstance(value, dict):
                keys.extend(self._get_all_param_keys(value, full_key))
            else:
                keys.append(full_key)
        return keys

    def _t_value_approx(self, df: int, confidence: float) -> float:
        """Approximate t-value for given degrees of freedom and confidence level."""
        # Simplified approximation: for df >= 30, use z-value
        # For smaller df, use rough approximation
        if df >= 30:
            return 1.96 if confidence == 0.95 else 2.58
        elif df >= 10:
            return 2.0 if confidence == 0.95 else 2.8
        else:
            return 2.3 if confidence == 0.95 else 3.2


__all__ = [
    "StatisticalAnalyzer",
    "StatisticalSummary",
    "VariationAnalysis",
    "SensitivityMetric",
    "ParameterSensitivity",
    "ComparisonResult",
]
