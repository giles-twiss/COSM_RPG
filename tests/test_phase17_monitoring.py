"""
Smoke tests for Phase 17: Enhanced Monitoring.

Tests that Phase 17 monitoring enhancements work correctly.
Fast tests using mock data (no LLM calls).
"""

import sys
from pathlib import Path
from datetime import datetime

# Add COSM_RPG to path
cosm_rpg_path = Path(__file__).parent.parent
sys.path.insert(0, str(cosm_rpg_path))
sys.path.insert(0, str(cosm_rpg_path.parent))

from cosm.monitoring.event_log import EventLog, Event
from cosm.monitoring.global_monitor import GlobalMonitor
from cosm.monitoring.local_monitor import LocalMonitor
from cosm.core.cosm_state import COSMState


# ============================================================================
# Phase 17.4: Event Log System Tests
# ============================================================================

def test_event_log_basic():
    """Test 17.4: Basic event logging."""
    print("\n[TEST] Phase 17.4: Event Log Basic...")
    
    event_log = EventLog(max_events=100)
    
    # Log some events
    event1 = event_log.log_event(
        event_type="test",
        timestep=1,
        severity="info",
        description="Test event"
    )
    
    assert event1 is not None, "Should create event"
    assert event1.event_type == "test", "Event type should match"
    assert event1.timestep == 1, "Timestep should match"
    
    # Query events
    events = event_log.query_events(event_type="test")
    assert len(events) == 1, "Should find logged event"
    
    print("  PASS: Event log basic operations work")
    return True


def test_event_log_querying():
    """Test 17.4: Event querying."""
    print("\n[TEST] Phase 17.4: Event Querying...")
    
    event_log = EventLog()
    
    # Log various events
    event_log.log_event("alert", 1, "warning", tags={"critical"})
    event_log.log_event("convergence", 2, "info")
    event_log.log_event("alert", 3, "error", tags={"critical"})
    event_log.log_event("phase_transition", 4, "info")
    
    # Query by type
    alerts = event_log.query_events(event_type="alert")
    assert len(alerts) == 2, "Should find 2 alerts"
    
    # Query by severity
    warnings = event_log.query_events(severity="warning")
    assert len(warnings) == 1, "Should find 1 warning"
    
    # Query by tags
    critical = event_log.query_events(tags={"critical"})
    assert len(critical) == 2, "Should find 2 critical events"
    
    # Query by timestep range
    recent = event_log.query_events(timestep_range=(2, 4))
    assert len(recent) == 3, "Should find 3 events in range"
    
    print("  PASS: Event querying works")
    return True


def test_event_log_patterns():
    """Test 17.4: Pattern detection."""
    print("\n[TEST] Phase 17.4: Pattern Detection...")
    
    event_log = EventLog()
    
    # Create a sequence pattern
    for i in range(5):
        event_log.log_event("alert", i, "warning")
        event_log.log_event("convergence", i, "info")
    
    # Detect patterns
    patterns = event_log.detect_patterns("sequence")
    assert len(patterns) > 0, "Should detect patterns"
    
    frequency_patterns = event_log.detect_patterns("frequency")
    assert len(frequency_patterns) > 0, "Should detect frequency patterns"
    
    stats = event_log.get_statistics()
    assert stats['total_events'] == 10, "Should have 10 events"
    
    print("  PASS: Pattern detection works")
    return True


# ============================================================================
# Phase 17.1: Emergence Detection Tests
# ============================================================================

def test_emergence_detection():
    """Test 17.1: Emergence pattern detection."""
    print("\n[TEST] Phase 17.1: Emergence Detection...")
    
    monitor = GlobalMonitor({
        'emergence': {'enabled': True}
    })
    
    # Create mock COSM state
    cosm_state = COSMState(
        timestep=1,
        environment_state={},
        agent_states={
            'agent1': {
                'model_of_reality': {'key1': 1.0, 'key2': 2.0},
                'conditions': {'lifepoints': 100.0},
                'interaction_history': [{'action_type': 'support'}],
                'social_model': {}
            },
            'agent2': {
                'model_of_reality': {'key1': 1.1, 'key2': 2.1},
                'conditions': {'lifepoints': 100.0},
                'interaction_history': [{'action_type': 'support'}],
                'social_model': {}
            }
        },
        network_metrics={'average_trust': 0.7, 'density': 0.5},
        resource_distribution={'agent1': 100.0, 'agent2': 100.0}
    )
    
    emergence = monitor._detect_emergence(cosm_state)
    assert emergence['enabled'], "Emergence detection should be enabled"
    assert 'knowledge_convergence' in emergence, "Should have knowledge convergence"
    assert 'cooperation_index' in emergence, "Should have cooperation index"
    assert 'innovation_rate' in emergence, "Should have innovation rate"
    
    print(f"  Knowledge convergence: {emergence['knowledge_convergence']:.3f}")
    print(f"  Cooperation index: {emergence['cooperation_index']:.3f}")
    print("  PASS: Emergence detection works")
    return True


# ============================================================================
# Phase 17.2: Alert System Tests
# ============================================================================

def test_alert_system():
    """Test 17.2: Alert system."""
    print("\n[TEST] Phase 17.2: Alert System...")
    
    monitor = GlobalMonitor({
        'alerts': {
            'enabled': True,
            'min_agents': 2,
            'min_intelligence': 0.5
        }
    })
    
    # Test alert callback
    alerts_received = []
    def alert_callback(alert):
        alerts_received.append(alert)
    
    monitor.register_alert_callback(alert_callback)
    
    # Create state that should trigger alerts
    cosm_state = COSMState(
        timestep=1,
        environment_state={},
        agent_states={
            'agent1': {
                'intelligence_rating': 0.3,  # Below threshold
                'conditions': {'lifepoints': 100.0},
                'model_of_reality': {},
                'interaction_history': []
            }
        },
        network_metrics={'average_trust': 0.5},
        resource_distribution={'agent1': 100.0}
    )
    
    # Process timestep (should trigger alerts)
    report = monitor.process_timestep(cosm_state)
    
    assert len(report.alerts) > 0, "Should generate alerts"
    assert len(alerts_received) > 0, "Callbacks should be called"
    
    # Test alert history
    history = monitor.get_alert_history()
    assert len(history) > 0, "Should have alert history"
    
    print(f"  Generated {len(report.alerts)} alerts")
    print("  PASS: Alert system works")
    return True


# ============================================================================
# Phase 17.3: Local Monitor Tests
# ============================================================================

def test_local_monitor_query():
    """Test 17.3: Agent query system."""
    print("\n[TEST] Phase 17.3: Local Monitor Query...")
    
    monitor = LocalMonitor()
    
    # Create mock agent
    class MockAgent:
        def __init__(self):
            self.agent_id = "test_agent"
        
        def _get_state(self):
            return {
                'model_of_reality': {'key1': 1.0},
                'social_model': {'other_agent': {'trust': 0.7}},
                'intelligence_rating': 0.8,
                'interaction_history': [{'action_type': 'support'}],
                'conditions': {'lifepoints': 100.0}
            }
    
    agent = MockAgent()
    
    # Query agent
    import asyncio
    response = asyncio.run(monitor.query_agent(agent, query_type="full"))
    
    assert response.agent_id == "test_agent", "Should return agent ID"
    assert response.model_state, "Should have model state"
    assert response.social_perspectives, "Should have social perspectives"
    assert response.intelligence_state > 0, "Should have intelligence state"
    
    print("  PASS: Agent query system works")
    return True


def test_local_monitor_evolution():
    """Test 17.3: Agent evolution analysis."""
    print("\n[TEST] Phase 17.3: Agent Evolution Analysis...")
    
    monitor = LocalMonitor()
    
    # Create mock agent and record states
    class MockAgent:
        def __init__(self):
            self.agent_id = "test_agent"
        
        def _get_state(self):
            return {
                'model_of_reality': {'key1': 1.0, 'key2': 2.0},
                'social_model': {'other': {'trust': 0.7}},
                'intelligence_rating': 0.8,
                'interaction_history': [
                    {'action_type': 'support'},
                    {'action_type': 'argue'}
                ],
                'conditions': {'lifepoints': 100.0}
            }
    
    agent = MockAgent()
    
    # Record states at different timesteps
    monitor.record_agent_state(agent, timestep=1)
    monitor.record_agent_state(agent, timestep=2)
    monitor.record_agent_state(agent, timestep=3)
    
    # Analyze evolution
    evolution = monitor.analyze_agent_evolution("test_agent")
    
    assert evolution['agent_id'] == "test_agent", "Should have agent ID"
    assert 'strategy_evolution' in evolution, "Should have strategy evolution"
    assert 'relationship_development' in evolution, "Should have relationship development"
    assert 'model_refinement' in evolution, "Should have model refinement"
    
    print("  PASS: Agent evolution analysis works")
    return True


# ============================================================================
# Integration Tests
# ============================================================================

def test_monitoring_integration():
    """Test integration of all Phase 17 features."""
    print("\n[TEST] Phase 17: Integration Test...")
    
    monitor = GlobalMonitor({
        'emergence': {'enabled': True},
        'alerts': {'enabled': True, 'min_agents': 1}
    })
    
    # Create state
    cosm_state = COSMState(
        timestep=1,
        environment_state={},
        agent_states={
            'agent1': {
                'model_of_reality': {'key': 1.0},
                'conditions': {'lifepoints': 100.0},
                'intelligence_rating': 0.8,
                'interaction_history': [],
                'social_model': {}
            }
        },
        network_metrics={'average_trust': 0.7},
        resource_distribution={'agent1': 100.0}
    )
    
    # Process timestep
    report = monitor.process_timestep(cosm_state)
    
    # Verify all features present
    assert report.emergence_metrics, "Should have emergence metrics"
    assert report.alerts is not None, "Should have alerts list"
    
    # Verify event log
    event_log = monitor.get_event_log()
    assert event_log is not None, "Should have event log"
    
    stats = event_log.get_statistics()
    assert stats['total_events'] > 0, "Should have logged events"
    
    print("  PASS: Monitoring integration works")
    return True


# ============================================================================
# Main Test Runner
# ============================================================================

def run_all_tests():
    """Run all Phase 17 smoke tests."""
    print("=" * 70)
    print("Phase 17: Enhanced Monitoring - Smoke Tests")
    print("=" * 70)
    
    tests = [
        test_event_log_basic,
        test_event_log_querying,
        test_event_log_patterns,
        test_emergence_detection,
        test_alert_system,
        test_local_monitor_query,
        test_local_monitor_evolution,
        test_monitoring_integration,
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
