"""
ParallelExecutionManager: Run multiple COSMs in parallel over a parameter grid.

Phase 10: Implements parallel execution and simple grid search helpers.

Design goals:
- Stay lightweight and generic
- Be import-safe (no heavy dependencies)
- Avoid long-running workloads in default usage
"""

from __future__ import annotations

import asyncio
import itertools
from dataclasses import dataclass, field
from typing import Any, Awaitable, Callable, Dict, List, Optional, Sequence, Tuple

from cosm.utils.logging_utils import get_logger

logger = get_logger("cosm.execution.parallel_manager")


@dataclass
class ProgressInfo:
    """Progress information for parameter search."""
    total: int
    completed: int
    successful: int
    failed: int
    current_params: Optional[Dict[str, Any]] = None


RunFunction = Callable[[Dict[str, Any]], Awaitable[Dict[str, Any]]]


@dataclass
class ParallelRunResult:
    """Result of a single parallel COSM run."""

    params: Dict[str, Any]
    result: Dict[str, Any]
    error: Optional[str] = None
    duration_seconds: Optional[float] = None


@dataclass
class SearchSummary:
    """Aggregated summary of a parameter search."""

    results: List[ParallelRunResult] = field(default_factory=list)
    metrics_summary: Dict[str, Dict[str, float]] = field(default_factory=dict)
    best_by_metric: Dict[str, Tuple[Dict[str, Any], float]] = field(default_factory=dict)


class ParallelExecutionManager:
    """
    Manage parallel execution of multiple COSMs over a parameter grid.

    This is intentionally generic: it does not know about COSM internals.
    Instead, it orchestrates an async `run_fn(config)` that:
      - Creates a COSM instance from a config
      - Runs it to completion
      - Returns a structured result dict
    """

    def __init__(
        self,
        base_config: Dict[str, Any],
        parameter_grid: Dict[str, Sequence[Any]],
        max_concurrent: int = 4,
        metrics_to_track: Optional[List[str]] = None,
        timeout_seconds: Optional[float] = None,
        progress_callback: Optional[Callable[[ProgressInfo], None]] = None,
    ) -> None:
        """
        Initialize parallel execution manager.

        Args:
            base_config: Base configuration dictionary.
            parameter_grid: Dict of parameter name -> list of values.
            max_concurrent: Maximum concurrent runs.
            metrics_to_track: Keys to aggregate from each run's result.
            timeout_seconds: Optional per-run timeout.
            progress_callback: Optional callback for progress updates.
        """
        self.base_config = base_config
        self.parameter_grid = parameter_grid
        self.max_concurrent = max_concurrent
        self.metrics_to_track = metrics_to_track or []
        self.timeout_seconds = timeout_seconds
        self.progress_callback = progress_callback

        self._validate_parameter_grid()

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    async def run_parameter_search(self, run_fn: RunFunction) -> SearchSummary:
        """
        Execute parallel COSMs across the parameter grid.

        Args:
            run_fn: Async function `run_fn(config) -> Dict` that runs one COSM.

        Returns:
            SearchSummary with individual run results and simple aggregates.
        """
        combinations = self._generate_parameter_combinations()
        total = len(combinations)
        
        logger.info(
            "ParallelExecutionManager: starting parameter search with %d combinations "
            "(max_concurrent=%d)",
            total,
            self.max_concurrent,
        )

        semaphore = asyncio.Semaphore(self.max_concurrent)
        results: List[ParallelRunResult] = []
        completed = 0
        successful = 0
        failed = 0
        
        # Progress tracking
        progress_lock = asyncio.Lock()
        
        async def run_with_progress(config: Dict[str, Any], params: Dict[str, Any]) -> ParallelRunResult:
            """Run single config and update progress."""
            nonlocal completed, successful, failed
            
            result = await self._run_single(config, params, run_fn, semaphore)
            
            async with progress_lock:
                completed += 1
                if result.error is None:
                    successful += 1
                else:
                    failed += 1
                
                # Call progress callback if provided
                if self.progress_callback:
                    progress = ProgressInfo(
                        total=total,
                        completed=completed,
                        successful=successful,
                        failed=failed,
                        current_params=params
                    )
                    try:
                        self.progress_callback(progress)
                    except Exception as e:
                        logger.warning("Progress callback error: %s", e)
            
            return result
        
        # Create all tasks
        tasks: List[Awaitable[ParallelRunResult]] = []
        for params in combinations:
            config = self._merge_config_with_params(self.base_config, params)
            tasks.append(run_with_progress(config, params))

        # Execute all tasks
        results = await asyncio.gather(*tasks)
        summary = self._analyze_results(results)

        logger.info(
            "ParallelExecutionManager: completed parameter search (%d successful, %d errors)",
            successful,
            failed,
        )

        return summary

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _validate_parameter_grid(self) -> None:
        """Validate parameter grid structure."""
        if not isinstance(self.parameter_grid, dict):
            raise ValueError("parameter_grid must be a dict of name -> sequence of values")

        for key, values in self.parameter_grid.items():
            if not isinstance(values, Sequence) or isinstance(values, (str, bytes)):
                raise ValueError(f"parameter_grid[{key!r}] must be a sequence of values")

    def _generate_parameter_combinations(self) -> List[Dict[str, Any]]:
        """
        Generate cartesian product of parameter grid.

        Returns:
            List of parameter dicts.
        """
        if not self.parameter_grid:
            return [{}]

        keys = list(self.parameter_grid.keys())
        value_lists = [list(self.parameter_grid[k]) for k in keys]

        combinations: List[Dict[str, Any]] = []
        for values in itertools.product(*value_lists):
            combo = dict(zip(keys, values))
            combinations.append(combo)

        return combinations

    async def _run_single(
        self,
        config: Dict[str, Any],
        params: Dict[str, Any],
        run_fn: RunFunction,
        semaphore: asyncio.Semaphore,
    ) -> ParallelRunResult:
        """Run a single configuration under semaphore control."""
        async with semaphore:
            logger.info("ParallelExecutionManager: starting run with params=%s", params)
            if self.timeout_seconds:
                logger.info("ParallelExecutionManager: timeout set to %.1fs", self.timeout_seconds)

            start = asyncio.get_event_loop().time()
            try:
                logger.debug("ParallelExecutionManager: calling run_fn...")
                if self.timeout_seconds is not None:
                    result = await asyncio.wait_for(run_fn(config), timeout=self.timeout_seconds)
                    logger.debug("ParallelExecutionManager: run_fn completed within timeout")
                else:
                    result = await run_fn(config)
                    logger.debug("ParallelExecutionManager: run_fn completed")
                duration = asyncio.get_event_loop().time() - start
                logger.info(
                    "ParallelExecutionManager: completed run in %.3fs (params=%s)",
                    duration,
                    params,
                )
                return ParallelRunResult(params=params, result=result, duration_seconds=duration)
            except asyncio.TimeoutError:
                duration = asyncio.get_event_loop().time() - start
                error_msg = f"Timeout after {self.timeout_seconds}s"
                logger.warning(
                    "ParallelExecutionManager: run timed out after %.3fs (params=%s)",
                    duration,
                    params,
                )
                return ParallelRunResult(
                    params=params,
                    result={},
                    error=error_msg,
                    duration_seconds=duration,
                )
            except Exception as exc:
                duration = asyncio.get_event_loop().time() - start
                logger.warning(
                    "ParallelExecutionManager: run failed after %.3fs (params=%s, error=%s)",
                    duration,
                    params,
                    exc,
                    exc_info=True
                )
                return ParallelRunResult(
                    params=params,
                    result={},
                    error=str(exc),
                    duration_seconds=duration,
                )

    def _merge_config_with_params(self, base: Dict[str, Any], params: Dict[str, Any]) -> Dict[str, Any]:
        """Deep-merge params into base config."""

        def deep_update(dst: Dict[str, Any], updates: Dict[str, Any]) -> Dict[str, Any]:
            result = dict(dst)
            for key, value in updates.items():
                if (
                    isinstance(value, dict)
                    and key in result
                    and isinstance(result[key], dict)
                ):
                    result[key] = deep_update(result[key], value)
                else:
                    result[key] = value
            return result

        return deep_update(base, params)

    def _analyze_results(self, results: List[ParallelRunResult]) -> SearchSummary:
        """Aggregate basic statistics over metrics_to_track."""
        summary = SearchSummary(results=list(results))

        # Collect values for each metric
        metric_values: Dict[str, List[float]] = {m: [] for m in self.metrics_to_track}
        metric_param_pairs: Dict[str, List[Tuple[Dict[str, Any], float]]] = {
            m: [] for m in self.metrics_to_track
        }

        for run in results:
            if run.error is not None:
                continue
            for metric in self.metrics_to_track:
                value = run.result.get(metric)
                if isinstance(value, (int, float)):
                    metric_values[metric].append(float(value))
                    metric_param_pairs[metric].append((run.params, float(value)))

        # Compute simple stats
        for metric, values in metric_values.items():
            if not values:
                continue
            stats = {
                "mean": sum(values) / len(values),
                "min": min(values),
                "max": max(values),
                "count": float(len(values)),
            }
            summary.metrics_summary[metric] = stats

            # Best parameter set (max)
            best_params, best_val = max(metric_param_pairs[metric], key=lambda p: p[1])
            summary.best_by_metric[metric] = (best_params, best_val)

        return summary


__all__ = [
    "ParallelExecutionManager",
    "ParallelRunResult",
    "SearchSummary",
]


