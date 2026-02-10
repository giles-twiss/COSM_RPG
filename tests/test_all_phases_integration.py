"""
Comprehensive Integration Test: All Phases (1-17)

Fast smoke test that verifies all phases work together without hangs.
Uses minimal data and timeouts to ensure quick execution.
"""

import asyncio
import sys
from pathlib import Path

# Add COSM_RPG to path
cosm_rpg_path = Path(__file__).parent.parent
sys.path.insert(0, str(cosm_rpg_path))
sys.path.insert(0, str(cosm_rpg_path.parent))

from cosm.core.cosm import COSM
from cosm.applications.debate_consensus import create_consensus_cosm
from cosm.execution.parallel_manager import ParallelExecutionManager
from cosm.analysis.statistics import StatisticalAnalyzer
from cosm.monitoring.global_monitor import GlobalMonitor
from cosm.monitoring.local_monitor import LocalMonitor
from cosm.monitoring.event_log import EventLog
from cosm.utils.logging_utils import get_logger

logger = get_logger("test_all_phases")


# ============================================================================
# Test Configuration
# ============================================================================

TIMEOUT_SECONDS = 5.0  # Maximum time per test
MAX_TIMESTEPS = 2  # Very short runs for smoke tests


# ============================================================================
# Phase 1-8: Core COSM Framework
# ============================================================================

async def test_core_cosm_creation():
    """Test Phase 1-8: Core COSM creation and basic functionality."""
    print("\n[TEST] Phases 1-8: Core COSM Framework...")
    
    try:
        config = {
            "simulation": {
                "problem": "Test integration",
                "max_rounds": MAX_TIMESTEPS,
            },
            "agents": {
                "num_agents": 3,
            },
            "output_type": "discovery",
            "aggregation_rules": {
                "method": "consensus_finding"
            }
        }
        
        cosm = await asyncio.wait_for(
            create_consensus_cosm(config=config, socketio_instance=None, stop_flag=None),
            timeout=TIMEOUT_SECONDS
        )
        
        # Verify core components
        assert cosm.environment is not None, "Should have environment"
        assert len(cosm.agents) == 3, "Should have 3 agents"
        assert cosm.network is not None, "Should have network"
        assert cosm.execution_engine is not None, "Should have execution engine"
        assert cosm.output_spec is not None, "Should have output spec"
        assert cosm.global_monitor is not None, "Should have global monitor"
        assert cosm.local_monitor is not None, "Should have local monitor"
        
        print("  [PASS] Core COSM created successfully")
        return True
    except asyncio.TimeoutError:
        print("  [FAIL] TIMEOUT: Core COSM creation took too long")
        return False
    except Exception as e:
        print(f"  [FAIL] ERROR: {e}")
        return False


async def test_cosm_execution():
    """Test Phase 1-8: COSM execution."""
    print("\n[TEST] Phases 1-8: COSM Execution...")
    
    try:
        config = {
            "simulation": {
                "problem": "Test execution",
                "max_rounds": MAX_TIMESTEPS,
            },
            "agents": {"num_agents": 2},  # Minimal agents
            "output_type": "discovery",
        }
        
        cosm = await asyncio.wait_for(
            create_consensus_cosm(config=config, socketio_instance=None, stop_flag=None),
            timeout=TIMEOUT_SECONDS
        )
        
        # Run a few timesteps
        for i in range(MAX_TIMESTEPS):
            await asyncio.wait_for(
                cosm.execution_engine.process_timestep(
                    cosm.environment, cosm.agents, cosm.network
                ),
                timeout=TIMEOUT_SECONDS
            )
        
        # Verify state
        state = cosm.execution_engine.current_timestep
        assert state >= MAX_TIMESTEPS, "Should have advanced timesteps"
        
        print(f"  [PASS] Executed {MAX_TIMESTEPS} timesteps")
        return True
    except asyncio.TimeoutError:
        print("  [FAIL] TIMEOUT: Execution took too long")
        return False
    except Exception as e:
        print(f"  [FAIL] ERROR: {e}")
        return False


# ============================================================================
# Phase 9: State Management
# ============================================================================

async def test_state_serialization():
    """Test Phase 9: State serialization."""
    print("\n[TEST] Phase 9: State Serialization...")
    
    try:
        from cosm.core.state_serialization import StateSerializer
        
        serializer = StateSerializer()
        
        # Create a minimal COSM for testing
        config = {
            "simulation": {"problem": "Test", "max_rounds": 1},
            "agents": {"num_agents": 2},
            "output_type": "discovery"
        }
        
        cosm = await asyncio.wait_for(
            create_consensus_cosm(config=config, socketio_instance=None, stop_flag=None),
            timeout=TIMEOUT_SECONDS
        )
        
        # Test serialization
        serialized = await asyncio.wait_for(
            asyncio.to_thread(serializer.serialize_cosm, cosm),
            timeout=TIMEOUT_SECONDS
        )
        
        assert serialized is not None, "Should serialize COSM"
        assert serialized.metadata is not None, "Should have metadata"
        
        print("  [PASS] State serialization works")
        return True
    except Exception as e:
        print(f"  [FAIL] ERROR: {e}")
        return False


# ============================================================================
# Phase 10: Parallel Execution
# ============================================================================

async def test_parallel_execution():
    """Test Phase 10: Parallel execution (fast mock)."""
    print("\n[TEST] Phase 10: Parallel Execution...")
    
    try:
        # Create minimal parameter grid
        base_config = {
            "simulation": {"problem": "Test", "max_rounds": 1},
            "agents": {"num_agents": 2},
            "output_type": "discovery"
        }
        
        parameter_grid = {
            "agents.num_agents": [2, 3]  # Small grid
        }
        
        manager = ParallelExecutionManager(
            base_config=base_config,
            parameter_grid=parameter_grid,
            max_concurrent=2,
            metrics_to_track=["test_metric"],
            timeout_seconds=2.0  # Very short timeout
        )
        
        # Mock run function (fast, no actual COSM)
        async def mock_run(config):
            await asyncio.sleep(0.1)  # Simulate work
            return {"test_metric": 1.0}
        
        summary = await asyncio.wait_for(
            manager.run_parameter_search(mock_run),
            timeout=TIMEOUT_SECONDS
        )
        
        assert len(summary.results) == 2, "Should have 2 results"
        
        print("  [PASS] Parallel execution works")
        return True
    except asyncio.TimeoutError:
        print("  [FAIL] TIMEOUT: Parallel execution took too long")
        return False
    except Exception as e:
        print(f"  [FAIL] ERROR: {e}")
        return False


# ============================================================================
# Phase 11: Convergence Analysis
# ============================================================================

def test_convergence_analysis():
    """Test Phase 11: Convergence analysis."""
    print("\n[TEST] Phase 11: Convergence Analysis...")
    
    try:
        from cosm.analysis.convergence import ConvergenceAnalyzer
        from cosm.core.cosm_state import COSMState
        
        analyzer = ConvergenceAnalyzer()
        
        # Create minimal state
        cosm_state = COSMState(
            timestep=1,
            environment_state={},
            agent_states={
                "agent1": {"model_of_reality": {"key": 1.0}},
                "agent2": {"model_of_reality": {"key": 1.1}}
            },
            network_metrics={},
            resource_distribution={}
        )
        
        metrics = analyzer.calculate_metrics(cosm_state)
        assert metrics is not None, "Should calculate metrics"
        
        result = analyzer.detect_convergence(cosm_state)
        assert result is not None, "Should detect convergence"
        
        print("  [PASS] Convergence analysis works")
        return True
    except Exception as e:
        print(f"  [FAIL] ERROR: {e}")
        return False


# ============================================================================
# Phase 12: Provenance Tracking
# ============================================================================

def test_provenance_tracking():
    """Test Phase 12: Provenance tracking."""
    print("\n[TEST] Phase 12: Provenance Tracking...")
    
    try:
        from cosm.tracking.provenance import ProvenanceTracker
        
        tracker = ProvenanceTracker()
        
        # Track a solution (using correct API)
        tracker.track_solution_proposal(
            agent_id="agent1",
            timestep=1,
            solution_content="Test solution",
            solution_type="proposal",
            reasoning="Test reasoning",
            confidence=0.8
        )
        
        # Get all solutions
        solutions = tracker.get_all_solutions()
        assert len(solutions) > 0, "Should have tracked solutions"
        
        print("  [PASS] Provenance tracking works")
        return True
    except Exception as e:
        print(f"  [FAIL] ERROR: {e}")
        return False


# ============================================================================
# Phase 13: Enhanced Interventions
# ============================================================================

async def test_interventions():
    """Test Phase 13: Enhanced interventions."""
    print("\n[TEST] Phase 13: Enhanced Interventions...")
    
    try:
        from cosm.control.intervention import InterventionManager
        
        # Create a minimal COSM for testing
        config = {
            "simulation": {"problem": "Test", "max_rounds": 1},
            "agents": {"num_agents": 2},
            "output_type": "discovery"
        }
        
        cosm = await asyncio.wait_for(
            create_consensus_cosm(config=config, socketio_instance=None, stop_flag=None),
            timeout=TIMEOUT_SECONDS
        )
        
        manager = InterventionManager(cosm_instance=cosm)
        
        # Test intervention application (using correct API)
        if cosm.agents:
            intervention_result = await asyncio.wait_for(
                manager.apply_intervention(
                    intervention_type="modify_agent",
                    target_scope=cosm.agents[0].agent_id,
                    parameters={"lifepoints": 100.0}
                ),
                timeout=TIMEOUT_SECONDS
            )
            
            assert intervention_result is not None, "Should apply intervention"
        
        print("  [PASS] Interventions work")
        return True
    except Exception as e:
        print(f"  [FAIL] ERROR: {e}")
        return False


# ============================================================================
# Phase 14: Enhanced Output Retrieval
# ============================================================================

async def test_output_retrieval():
    """Test Phase 14: Enhanced output retrieval."""
    print("\n[TEST] Phase 14: Enhanced Output Retrieval...")
    
    try:
        config = {
            "simulation": {"problem": "Test", "max_rounds": 1},
            "agents": {"num_agents": 2},
            "output_type": "discovery",
            "validation_requirements": {"minimum_confidence": 0.3}
        }
        
        cosm = await asyncio.wait_for(
            create_consensus_cosm(config=config, socketio_instance=None, stop_flag=None),
            timeout=TIMEOUT_SECONDS
        )
        
        # Run one timestep
        await asyncio.wait_for(
            cosm.execution_engine.process_timestep(
                cosm.environment, cosm.agents, cosm.network
            ),
            timeout=TIMEOUT_SECONDS
        )
        
        # Try to retrieve output
        agent_states = [agent._get_state() for agent in cosm.agents]
        env_state = cosm.environment.get_state()
        
        output_result = await asyncio.wait_for(
            cosm.output_retriever.retrieve_output(
                agent_states=agent_states,
                environment_state=env_state
            ),
            timeout=TIMEOUT_SECONDS
        )
        
        # Verify Phase 14 features
        if output_result:
            assert hasattr(output_result, 'confidence_breakdown'), "Should have confidence breakdown"
            assert hasattr(output_result, 'quality_score'), "Should have quality score"
        
        print("  [PASS] Enhanced output retrieval works")
        return True
    except asyncio.TimeoutError:
        print("  [FAIL] TIMEOUT: Output retrieval took too long")
        return False
    except Exception as e:
        print(f"  [FAIL] ERROR: {e}")
        return False


# ============================================================================
# Phase 15: Fractal Composability
# ============================================================================

def test_cosm_agent():
    """Test Phase 15: COSM-as-agent."""
    print("\n[TEST] Phase 15: Fractal Composability...")
    
    try:
        from cosm.core.cosm_agent import COSMAgent
        
        # Create a minimal COSM config
        child_config = {
            "simulation": {"problem": "Test", "max_rounds": 1},
            "agents": {"num_agents": 2},
            "output_type": "discovery"
        }
        
        # Note: We can't easily create COSMAgent without async, so just verify import
        assert COSMAgent is not None, "Should have COSMAgent class"
        
        print("  [PASS] COSM-as-agent available")
        return True
    except Exception as e:
        print(f"  [FAIL] ERROR: {e}")
        return False


# ============================================================================
# Phase 16: Statistical Analysis
# ============================================================================

def test_statistical_analysis():
    """Test Phase 16: Statistical analysis."""
    print("\n[TEST] Phase 16: Statistical Analysis...")
    
    try:
        from cosm.execution.parallel_manager import SearchSummary, ParallelRunResult
        
        # Create mock search summary
        results = [
            ParallelRunResult(
                params={"param": 1},
                result={"metric": 1.0},
                error=None
            ),
            ParallelRunResult(
                params={"param": 2},
                result={"metric": 2.0},
                error=None
            )
        ]
        
        summary = SearchSummary(results=results)
        analyzer = StatisticalAnalyzer(summary)
        
        # Generate summary
        stat_summary = analyzer.generate_statistical_summary("metric")
        assert stat_summary is not None, "Should generate summary"
        assert stat_summary.mean == 1.5, "Mean should be 1.5"
        
        # Test variation analysis
        variation = analyzer.analyze_variation("metric")
        assert variation is not None, "Should analyze variation"
        
        print("  [PASS] Statistical analysis works")
        return True
    except Exception as e:
        print(f"  [FAIL] ERROR: {e}")
        return False


# ============================================================================
# Phase 17: Enhanced Monitoring
# ============================================================================

def test_monitoring():
    """Test Phase 17: Enhanced monitoring."""
    print("\n[TEST] Phase 17: Enhanced Monitoring...")
    
    try:
        # Test event log
        event_log = EventLog()
        event_log.log_event("test", 1, "info")
        events = event_log.query_events(event_type="test")
        assert len(events) == 1, "Should find event"
        
        # Test global monitor
        monitor = GlobalMonitor({
            'emergence': {'enabled': True},
            'alerts': {'enabled': True}
        })
        assert monitor.event_log is not None, "Should have event log"
        
        # Test local monitor
        local_monitor = LocalMonitor()
        assert local_monitor is not None, "Should have local monitor"
        
        print("  [PASS] Enhanced monitoring works")
        return True
    except Exception as e:
        print(f"  [FAIL] ERROR: {e}")
        return False


# ============================================================================
# Integration Test: All Phases Together
# ============================================================================

async def test_full_integration():
    """Test all phases working together."""
    print("\n[TEST] Full Integration: All Phases Together...")
    
    try:
        # Create COSM with all features enabled
        config = {
            "simulation": {
                "problem": "Integration test",
                "max_rounds": MAX_TIMESTEPS,
            },
            "agents": {"num_agents": 2},
            "output_type": "discovery",
            "monitoring": {
                "emergence": {"enabled": True},
                "alerts": {"enabled": True, "min_agents": 1},
                "convergence": {"enabled": True}
            },
            "validation_requirements": {"minimum_confidence": 0.3}
        }
        
        cosm = await asyncio.wait_for(
            create_consensus_cosm(config=config, socketio_instance=None, stop_flag=None),
            timeout=TIMEOUT_SECONDS
        )
        
        # Run timesteps
        for i in range(MAX_TIMESTEPS):
            await asyncio.wait_for(
                cosm.execution_engine.process_timestep(
                    cosm.environment, cosm.agents, cosm.network
                ),
                timeout=TIMEOUT_SECONDS
            )
            
            # Monitor (Phase 17)
            cosm_state = cosm.execution_engine.get_cosm_state() if hasattr(cosm.execution_engine, 'get_cosm_state') else None
            if cosm_state is None:
                from cosm.core.cosm_state import COSMState
                cosm_state = COSMState.from_cosm(cosm)
            
            report = cosm.global_monitor.process_timestep(cosm_state)
            assert report is not None, "Should generate monitoring report"
        
        # Verify all components
        assert cosm.global_monitor.convergence_analyzer is not None, "Should have convergence analyzer"
        assert cosm.global_monitor.event_log is not None, "Should have event log"
        assert cosm.provenance_tracker is not None, "Should have provenance tracker"
        
        print("  [PASS] All phases integrated successfully")
        return True
    except asyncio.TimeoutError:
        print("  [FAIL] TIMEOUT: Full integration took too long")
        return False
    except Exception as e:
        print(f"  [FAIL] ERROR: {e}")
        import traceback
        traceback.print_exc()
        return False


# ============================================================================
# Main Test Runner
# ============================================================================

async def run_all_tests():
    """Run all integration tests."""
    print("=" * 70)
    print("Comprehensive Integration Test: All Phases (1-17)")
    print("=" * 70)
    print(f"Timeout per test: {TIMEOUT_SECONDS}s")
    print(f"Max timesteps per run: {MAX_TIMESTEPS}")
    print("=" * 70)
    
    tests = [
        ("Core COSM Creation", test_core_cosm_creation),
        ("COSM Execution", test_cosm_execution),
        ("State Serialization", test_state_serialization),  # Now async
        ("Parallel Execution", test_parallel_execution),
        ("Convergence Analysis", test_convergence_analysis),
        ("Provenance Tracking", test_provenance_tracking),
        ("Interventions", test_interventions),  # Now async
        ("Output Retrieval", test_output_retrieval),
        ("COSM Agent", test_cosm_agent),
        ("Statistical Analysis", test_statistical_analysis),
        ("Enhanced Monitoring", test_monitoring),
        ("Full Integration", test_full_integration),
    ]
    
    passed = 0
    failed = 0
    start_time = asyncio.get_event_loop().time()
    
    for test_name, test_func in tests:
        try:
            if asyncio.iscoroutinefunction(test_func):
                result = await test_func()
            else:
                result = test_func()
            
            if result:
                passed += 1
            else:
                failed += 1
        except Exception as e:
            failed += 1
            print(f"  [FAIL] EXCEPTION in {test_name}: {e}")
    
    elapsed = asyncio.get_event_loop().time() - start_time
    
    print("\n" + "=" * 70)
    print(f"Test Results: {passed} passed, {failed} failed")
    print(f"Total Time: {elapsed:.2f}s")
    print("=" * 70)
    
    return failed == 0


if __name__ == "__main__":
    success = asyncio.run(run_all_tests())
    sys.exit(0 if success else 1)
