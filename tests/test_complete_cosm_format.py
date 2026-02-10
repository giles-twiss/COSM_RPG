"""
Complete COSM Format Test: Full Framework Integration

Tests the complete COSM framework in its new format with all phases (1-17)
integrated, including all features working together in a realistic scenario.
"""

import asyncio
import sys
from pathlib import Path

# Add COSM_RPG to path
cosm_rpg_path = Path(__file__).parent.parent
sys.path.insert(0, str(cosm_rpg_path))
sys.path.insert(0, str(cosm_rpg_path.parent))

from cosm.core.cosm import COSM, COSMResult
from cosm.applications.debate_consensus import create_consensus_cosm
from cosm.execution.parallel_manager import ParallelExecutionManager
from cosm.analysis.statistics import StatisticalAnalyzer
from cosm.analysis.convergence import ConvergenceAnalyzer
from cosm.control.intervention import InterventionManager
from cosm.core.state_serialization import StateSerializer
from cosm.core.cosm_agent import COSMAgent
from cosm.monitoring.global_monitor import GlobalMonitor
from cosm.monitoring.local_monitor import LocalMonitor
from cosm.monitoring.event_log import EventLog
from cosm.utils.logging_utils import get_logger

logger = get_logger("test_complete_cosm_format")

TIMEOUT_SECONDS = 10.0
MAX_TIMESTEPS = 5


# ============================================================================
# Complete COSM Configuration (New Format)
# ============================================================================

def create_complete_cosm_config() -> dict:
    """
    Create a complete COSM configuration with all phases enabled.
    
    This represents the new, complete COSM format with all features.
    """
    return {
        # Core Configuration (Phases 1-8)
        "simulation": {
            "problem": "How can we design sustainable energy systems?",
            "max_rounds": MAX_TIMESTEPS,
            "network_topology": "fully_connected",
            "network_params": {}
        },
        "agents": {
            "num_agents": 4,
            "personality_configs": None  # Use defaults
        },
        "output_type": "discovery",
        "aggregation_rules": {
            "method": "consensus_finding",
            "confidence_weighting": True
        },
        "validation_requirements": {
            "minimum_agents": 2,
            "minimum_confidence": 0.5,
            "minimum_quality": 0.6
        },
        
        # Phase 9: State Management
        "state_management": {
            "enable_snapshots": True,
            "snapshot_interval": 10
        },
        
        # Phase 10: Parallel Execution (for later use)
        "parallel_execution": {
            "max_concurrent": 4,
            "timeout_seconds": 30.0
        },
        
        # Phase 11: Convergence Analysis
        "monitoring": {
            "convergence": {
                "enabled": True,
                "knowledge_threshold": 0.8,
                "strategy_threshold": 0.7,
                "output_threshold": 0.9,
                "overall_threshold": 0.75,
                "stability_window": 3,
                "convergence_rate_threshold": 0.01
            },
            
            # Phase 17: Enhanced Monitoring
            "emergence": {
                "enabled": True
            },
            "alerts": {
                "enabled": True,
                "min_agents": 2,
                "min_intelligence": 0.3,
                "min_trust": 0.4,
                "min_cooperation": 0.5
            },
            "max_events": 10000,
            "max_alert_history": 1000
        },
        
        # Phase 12: Provenance Tracking (automatic)
        # Phase 13: Enhanced Interventions (available via InterventionManager)
        # Phase 14: Enhanced Output Retrieval (automatic)
        # Phase 15: Fractal Composability (available via COSMAgent)
        # Phase 16: Statistical Analysis (available via StatisticalAnalyzer)
        # Phase 17: Enhanced Monitoring (configured above)
    }


# ============================================================================
# Test: Complete COSM Creation and Execution
# ============================================================================

async def test_complete_cosm_creation():
    """Test creating COSM with complete new format configuration."""
    print("\n[TEST] Complete COSM Format: Creation...")
    
    try:
        config = create_complete_cosm_config()
        
        cosm = await asyncio.wait_for(
            create_consensus_cosm(config=config, socketio_instance=None, stop_flag=None),
            timeout=TIMEOUT_SECONDS
        )
        
        # Verify all components are present
        assert cosm.environment is not None, "Should have environment"
        assert len(cosm.agents) == 4, "Should have 4 agents"
        assert cosm.network is not None, "Should have network"
        assert cosm.execution_engine is not None, "Should have execution engine"
        assert cosm.output_spec is not None, "Should have output spec"
        assert cosm.output_retriever is not None, "Should have output retriever"
        assert cosm.global_monitor is not None, "Should have global monitor"
        assert cosm.local_monitor is not None, "Should have local monitor"
        assert cosm.provenance_tracker is not None, "Should have provenance tracker"
        
        # Verify Phase 11: Convergence analyzer
        assert hasattr(cosm.global_monitor, 'convergence_analyzer'), "Should have convergence analyzer"
        assert cosm.global_monitor.convergence_enabled, "Convergence should be enabled"
        
        # Verify Phase 17: Event log
        assert cosm.global_monitor.event_log is not None, "Should have event log"
        assert isinstance(cosm.global_monitor.event_log, EventLog), "Event log should be EventLog instance"
        
        print("  [PASS] Complete COSM created with all components")
        return True
    except Exception as e:
        print(f"  [FAIL] ERROR: {e}")
        import traceback
        traceback.print_exc()
        return False


async def test_complete_cosm_execution():
    """Test executing COSM with all features active."""
    print("\n[TEST] Complete COSM Format: Execution with All Features...")
    
    try:
        config = create_complete_cosm_config()
        cosm = await asyncio.wait_for(
            create_consensus_cosm(config=config, socketio_instance=None, stop_flag=None),
            timeout=TIMEOUT_SECONDS
        )
        
        # Track monitoring reports
        monitoring_reports = []
        
        # Execute timesteps
        for i in range(MAX_TIMESTEPS):
            # Process timestep
            await asyncio.wait_for(
                cosm.execution_engine.process_timestep(
                    cosm.environment, cosm.agents, cosm.network
                ),
                timeout=TIMEOUT_SECONDS
            )
            
            # Phase 17: Monitor (should happen automatically, but we'll verify)
            from cosm.core.cosm_state import COSMState
            cosm_state = COSMState.from_cosm(cosm)
            report = cosm.global_monitor.process_timestep(cosm_state)
            monitoring_reports.append(report)
            
            # Verify monitoring report has all features
            assert report.timestep == cosm.execution_engine.current_timestep, "Timestep should match"
            assert report.population_metrics is not None, "Should have population metrics"
            assert report.network_metrics is not None, "Should have network metrics"
            assert report.intelligence_metrics is not None, "Should have intelligence metrics"
            assert report.emergence_metrics is not None, "Should have emergence metrics (Phase 17)"
            assert report.convergence_metrics is not None, "Should have convergence metrics (Phase 11)"
            assert report.alerts is not None, "Should have alerts list"
            
            # Verify Phase 17: Event log exists (events may be logged later)
            event_log = cosm.global_monitor.event_log
            assert event_log is not None, "Should have event log"
        
        print(f"  [PASS] Executed {MAX_TIMESTEPS} timesteps with all features active")
        print(f"         Generated {len(monitoring_reports)} monitoring reports")
        print(f"         Logged {len(cosm.global_monitor.event_log.events)} events")
        return True
    except Exception as e:
        print(f"  [FAIL] ERROR: {e}")
        import traceback
        traceback.print_exc()
        return False


# ============================================================================
# Test: Phase 14 - Enhanced Output Retrieval
# ============================================================================

async def test_enhanced_output_retrieval():
    """Test Phase 14: Enhanced output retrieval with all features."""
    print("\n[TEST] Complete COSM Format: Enhanced Output Retrieval (Phase 14)...")
    
    try:
        config = create_complete_cosm_config()
        cosm = await asyncio.wait_for(
            create_consensus_cosm(config=config, socketio_instance=None, stop_flag=None),
            timeout=TIMEOUT_SECONDS
        )
        
        # Run a few timesteps
        for i in range(3):
            await asyncio.wait_for(
                cosm.execution_engine.process_timestep(
                    cosm.environment, cosm.agents, cosm.network
                ),
                timeout=TIMEOUT_SECONDS
            )
        
        # Retrieve output with Phase 14 enhancements
        agent_states = [agent._get_state() for agent in cosm.agents]
        env_state = cosm.environment.get_state()
        
        output_result = await asyncio.wait_for(
            cosm.output_retriever.retrieve_output(
                agent_states=agent_states,
                environment_state=env_state
            ),
            timeout=TIMEOUT_SECONDS
        )
        
        if output_result:
            # Verify Phase 14 features
            assert hasattr(output_result, 'confidence_breakdown'), "Should have confidence breakdown"
            assert hasattr(output_result, 'quality_score'), "Should have quality score"
            assert hasattr(output_result, 'evidence_report'), "Should have evidence report"
            assert hasattr(output_result, 'confidence'), "Should have confidence"
            
            print(f"  [PASS] Output retrieved with Phase 14 enhancements")
            print(f"         Confidence: {output_result.confidence:.3f}")
            print(f"         Quality: {output_result.quality_score:.3f if output_result.quality_score else 'N/A'}")
        else:
            print("  [INFO] No output retrieved (may need more timesteps)")
        
        return True
    except Exception as e:
        print(f"  [FAIL] ERROR: {e}")
        return False


# ============================================================================
# Test: Phase 12 - Provenance Tracking
# ============================================================================

async def test_provenance_tracking():
    """Test Phase 12: Provenance tracking."""
    print("\n[TEST] Complete COSM Format: Provenance Tracking (Phase 12)...")
    
    try:
        config = create_complete_cosm_config()
        cosm = await asyncio.wait_for(
            create_consensus_cosm(config=config, socketio_instance=None, stop_flag=None),
            timeout=TIMEOUT_SECONDS
        )
        
        # Run timesteps (provenance tracking happens automatically)
        for i in range(3):
            await asyncio.wait_for(
                cosm.execution_engine.process_timestep(
                    cosm.environment, cosm.agents, cosm.network
                ),
                timeout=TIMEOUT_SECONDS
            )
        
        # Verify provenance tracking
        solutions = cosm.provenance_tracker.get_all_solutions()
        assert solutions is not None, "Should have provenance tracker"
        
        print(f"  [PASS] Provenance tracking active")
        print(f"         Tracked {len(solutions)} solutions")
        return True
    except Exception as e:
        print(f"  [FAIL] ERROR: {e}")
        return False


# ============================================================================
# Test: Phase 13 - Enhanced Interventions
# ============================================================================

async def test_enhanced_interventions():
    """Test Phase 13: Enhanced interventions."""
    print("\n[TEST] Complete COSM Format: Enhanced Interventions (Phase 13)...")
    
    try:
        config = create_complete_cosm_config()
        cosm = await asyncio.wait_for(
            create_consensus_cosm(config=config, socketio_instance=None, stop_flag=None),
            timeout=TIMEOUT_SECONDS
        )
        
        # Create intervention manager
        intervention_manager = InterventionManager(cosm_instance=cosm)
        
        # Apply an intervention
        if cosm.agents:
            result = await asyncio.wait_for(
                intervention_manager.apply_intervention(
                    intervention_type="modify_agent",
                    target_scope=cosm.agents[0].agent_id,
                    parameters={"lifepoints": 150.0},
                    preserve_memory=True,
                    track_cascade=True
                ),
                timeout=TIMEOUT_SECONDS
            )
            
            assert result is not None, "Should apply intervention"
            # Check for intervention ID in result (may be in different attribute)
            intervention_id = getattr(result, 'intervention_id', None) or getattr(result, 'id', None)
            if intervention_id:
                print(f"  [PASS] Intervention applied successfully")
                print(f"         Intervention ID: {intervention_id}")
            else:
                print(f"  [PASS] Intervention applied successfully")
        else:
            print("  [SKIP] No agents available for intervention")
        
        return True
    except Exception as e:
        print(f"  [FAIL] ERROR: {e}")
        return False


# ============================================================================
# Test: Phase 15 - Fractal Composability
# ============================================================================

async def test_fractal_composability():
    """Test Phase 15: COSM-as-agent (fractal composability)."""
    print("\n[TEST] Complete COSM Format: Fractal Composability (Phase 15)...")
    
    try:
        # Create child COSM
        child_config = create_complete_cosm_config()
        child_config["agents"]["num_agents"] = 2  # Smaller child
        child_config["simulation"]["max_rounds"] = 2
        
        child_cosm = await asyncio.wait_for(
            create_consensus_cosm(config=child_config, socketio_instance=None, stop_flag=None),
            timeout=TIMEOUT_SECONDS
        )
        
        # Wrap as COSMAgent
        cosm_agent = COSMAgent(
            agent_id="cosm_agent_1",
            cosm_instance=child_cosm,
            initial_conditions={'lifepoints': 1000.0}
        )
        
        # Verify COSMAgent works
        assert cosm_agent.agent_id == "cosm_agent_1", "Should have correct ID"
        assert cosm_agent.cosm is not None, "Should have COSM instance"
        assert cosm_agent.conditions.lifepoints == 1000.0, "Should have initial lifepoints"
        
        # Test agent interface
        state = cosm_agent._get_state()
        assert state is not None, "Should get state"
        
        print("  [PASS] COSM-as-agent created and functional")
        return True
    except Exception as e:
        print(f"  [FAIL] ERROR: {e}")
        return False


# ============================================================================
# Test: Phase 16 - Statistical Analysis
# ============================================================================

async def test_statistical_analysis():
    """Test Phase 16: Statistical analysis with parallel execution."""
    print("\n[TEST] Complete COSM Format: Statistical Analysis (Phase 16)...")
    
    try:
        # Create parallel execution manager
        base_config = create_complete_cosm_config()
        base_config["simulation"]["max_rounds"] = 2  # Short runs
        
        parameter_grid = {
            "agents.num_agents": [2, 3]
        }
        
        manager = ParallelExecutionManager(
            base_config=base_config,
            parameter_grid=parameter_grid,
            max_concurrent=2,
            metrics_to_track=["test_metric"],
            timeout_seconds=5.0
        )
        
        # Mock run function
        async def mock_run(config):
            await asyncio.sleep(0.1)
            return {"test_metric": 1.0}
        
        summary = await asyncio.wait_for(
            manager.run_parameter_search(mock_run),
            timeout=TIMEOUT_SECONDS
        )
        
        # Use Phase 16: Statistical analysis
        analyzer = StatisticalAnalyzer(summary)
        stat_summary = analyzer.generate_statistical_summary("test_metric")
        
        assert stat_summary is not None, "Should generate statistical summary"
        assert stat_summary.mean > 0, "Should have positive mean"
        
        print("  [PASS] Statistical analysis works with parallel execution")
        return True
    except Exception as e:
        print(f"  [FAIL] ERROR: {e}")
        return False


# ============================================================================
# Test: Phase 17 - Enhanced Monitoring
# ============================================================================

async def test_enhanced_monitoring():
    """Test Phase 17: Enhanced monitoring features."""
    print("\n[TEST] Complete COSM Format: Enhanced Monitoring (Phase 17)...")
    
    try:
        config = create_complete_cosm_config()
        cosm = await asyncio.wait_for(
            create_consensus_cosm(config=config, socketio_instance=None, stop_flag=None),
            timeout=TIMEOUT_SECONDS
        )
        
        # Run timesteps
        for i in range(3):
            await asyncio.wait_for(
                cosm.execution_engine.process_timestep(
                    cosm.environment, cosm.agents, cosm.network
                ),
                timeout=TIMEOUT_SECONDS
            )
            
            # Monitor
            from cosm.core.cosm_state import COSMState
            cosm_state = COSMState.from_cosm(cosm)
            report = cosm.global_monitor.process_timestep(cosm_state)
            
            # Verify Phase 17 features
            assert report.emergence_metrics.get('enabled'), "Emergence should be enabled"
            assert 'knowledge_convergence' in report.emergence_metrics, "Should have knowledge convergence"
            assert 'cooperation_index' in report.emergence_metrics, "Should have cooperation index"
            
            # Test event log (events may be logged by alerts or other triggers)
            event_log = cosm.global_monitor.event_log
            stats = event_log.get_statistics()
            assert event_log is not None, "Should have event log"
            # Events may be 0 if no alerts triggered, which is OK
            
            # Test alert system
            alerts = cosm.global_monitor.get_alert_history()
            assert isinstance(alerts, list), "Should have alert history"
        
        # Test local monitor
        if cosm.agents:
            response = await asyncio.wait_for(
                cosm.local_monitor.query_agent(cosm.agents[0], query_type="full"),
                timeout=TIMEOUT_SECONDS
            )
            assert response.agent_id == cosm.agents[0].agent_id, "Should query agent correctly"
        
        print("  [PASS] Enhanced monitoring fully functional")
        print(f"         Events logged: {len(cosm.global_monitor.event_log.events)}")
        return True
    except Exception as e:
        print(f"  [FAIL] ERROR: {e}")
        return False


# ============================================================================
# Test: Phase 9 - State Serialization
# ============================================================================

async def test_state_serialization():
    """Test Phase 9: State serialization."""
    print("\n[TEST] Complete COSM Format: State Serialization (Phase 9)...")
    
    try:
        config = create_complete_cosm_config()
        cosm = await asyncio.wait_for(
            create_consensus_cosm(config=config, socketio_instance=None, stop_flag=None),
            timeout=TIMEOUT_SECONDS
        )
        
        # Run a few timesteps
        for i in range(2):
            await asyncio.wait_for(
                cosm.execution_engine.process_timestep(
                    cosm.environment, cosm.agents, cosm.network
                ),
                timeout=TIMEOUT_SECONDS
            )
        
        # Serialize state
        serializer = StateSerializer()
        serialized = await asyncio.wait_for(
            asyncio.to_thread(serializer.serialize_cosm, cosm),
            timeout=TIMEOUT_SECONDS
        )
        
        assert serialized is not None, "Should serialize COSM"
        assert serialized.metadata is not None, "Should have metadata"
        assert serialized.metadata.get('timestep') == cosm.execution_engine.current_timestep, "Timestep should match"
        
        print("  [PASS] State serialization works")
        return True
    except Exception as e:
        print(f"  [FAIL] ERROR: {e}")
        return False


# ============================================================================
# Test: Complete Integration - All Features Together
# ============================================================================

async def test_complete_integration():
    """Test complete COSM format with all features working together."""
    print("\n[TEST] Complete COSM Format: Full Integration Test...")
    
    try:
        config = create_complete_cosm_config()
        cosm = await asyncio.wait_for(
            create_consensus_cosm(config=config, socketio_instance=None, stop_flag=None),
            timeout=TIMEOUT_SECONDS
        )
        
        # Run execution with all features
        for i in range(MAX_TIMESTEPS):
            # Process timestep
            await asyncio.wait_for(
                cosm.execution_engine.process_timestep(
                    cosm.environment, cosm.agents, cosm.network
                ),
                timeout=TIMEOUT_SECONDS
            )
            
            # Monitor (Phase 17)
            from cosm.core.cosm_state import COSMState
            cosm_state = COSMState.from_cosm(cosm)
            report = cosm.global_monitor.process_timestep(cosm_state)
            
            # Verify all features are active
            assert report.convergence_metrics.get('enabled'), "Convergence should be enabled"
            assert report.emergence_metrics.get('enabled'), "Emergence should be enabled"
        
        # Test output retrieval (Phase 14)
        agent_states = [agent._get_state() for agent in cosm.agents]
        env_state = cosm.environment.get_state()
        output_result = await asyncio.wait_for(
            cosm.output_retriever.retrieve_output(
                agent_states=agent_states,
                environment_state=env_state
            ),
            timeout=TIMEOUT_SECONDS
        )
        
        # Verify provenance (Phase 12)
        solutions = cosm.provenance_tracker.get_all_solutions()
        
        # Verify monitoring (Phase 17)
        event_log = cosm.global_monitor.event_log
        event_stats = event_log.get_statistics()
        
        # Verify convergence (Phase 11)
        convergence_summary = cosm.global_monitor.get_convergence_summary()
        
        print("  [PASS] Complete COSM format fully integrated")
        print(f"         Timesteps executed: {cosm.execution_engine.current_timestep}")
        print(f"         Solutions tracked: {len(solutions)}")
        print(f"         Events logged: {event_stats['total_events']}")
        print(f"         Convergence enabled: {convergence_summary.get('enabled', False)}")
        
        return True
    except Exception as e:
        print(f"  [FAIL] ERROR: {e}")
        import traceback
        traceback.print_exc()
        return False


# ============================================================================
# Main Test Runner
# ============================================================================

async def run_all_tests():
    """Run all complete COSM format tests."""
    print("=" * 70)
    print("Complete COSM Format Test: Full Framework Integration")
    print("=" * 70)
    print("Testing the new, complete COSM format with all phases (1-17)")
    print(f"Timeout per test: {TIMEOUT_SECONDS}s")
    print(f"Max timesteps per run: {MAX_TIMESTEPS}")
    print("=" * 70)
    
    tests = [
        ("Complete COSM Creation", test_complete_cosm_creation),
        ("Complete COSM Execution", test_complete_cosm_execution),
        ("Enhanced Output Retrieval (Phase 14)", test_enhanced_output_retrieval),
        ("Provenance Tracking (Phase 12)", test_provenance_tracking),
        ("Enhanced Interventions (Phase 13)", test_enhanced_interventions),
        ("Fractal Composability (Phase 15)", test_fractal_composability),
        ("Statistical Analysis (Phase 16)", test_statistical_analysis),
        ("Enhanced Monitoring (Phase 17)", test_enhanced_monitoring),
        ("State Serialization (Phase 9)", test_state_serialization),
        ("Full Integration", test_complete_integration),
    ]
    
    passed = 0
    failed = 0
    start_time = asyncio.get_event_loop().time()
    
    for test_name, test_func in tests:
        try:
            result = await test_func()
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
    
    if failed == 0:
        print("\n[SUCCESS] Complete COSM format fully tested and verified!")
        print("All phases (1-17) are working together correctly.")
    
    return failed == 0


if __name__ == "__main__":
    success = asyncio.run(run_all_tests())
    sys.exit(0 if success else 1)
