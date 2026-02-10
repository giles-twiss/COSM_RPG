"""
Analysis modules for COSM.

Phase 11: Convergence analysis and other analytical tools.
Phase 16: Statistical analysis tools.
"""

from cosm.analysis.convergence import (
    ConvergenceAnalyzer,
    ConvergenceMetrics,
    ConvergenceResult,
    ConvergenceEvent
)

from cosm.analysis.statistics import (
    StatisticalAnalyzer,
    StatisticalSummary,
    VariationAnalysis,
    SensitivityMetric,
    ParameterSensitivity,
    ComparisonResult
)

__all__ = [
    'ConvergenceAnalyzer',
    'ConvergenceMetrics',
    'ConvergenceResult',
    'ConvergenceEvent',
    'StatisticalAnalyzer',
    'StatisticalSummary',
    'VariationAnalysis',
    'SensitivityMetric',
    'ParameterSensitivity',
    'ComparisonResult'
]

