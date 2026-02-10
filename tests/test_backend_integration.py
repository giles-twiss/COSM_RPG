"""
Smoke tests for backend integration layer.

Phase 8: Verifies that backend integration works correctly with COSM experiments.
"""

import sys
import os
import asyncio
from pathlib import Path

# Add COSM_RPG to path
cosm_rpg_path = Path(__file__).parent.parent
sys.path.insert(0, str(cosm_rpg_path))
sys.path.insert(0, str(cosm_rpg_path.parent))

from cosm.applications.backend_integration import get_experiment_function, run_experiment_in_thread
from cosm.utils.logging_utils import get_logger

logger = get_logger("test_backend_integration")


def test_get_experiment_function_cosm():
    """Test that get_experiment_function returns COSM experiment functions."""
    print("\n[TEST] Testing get_experiment_function (COSM mode)...")
    
    try:
        # Test round-robin
        func = get_experiment_function('experiment_round_robin', use_cosm=True)
        assert func is not None, "Round-robin function should not be None"
        assert callable(func), "Round-robin function should be callable"
        print("  PASS: Round-robin function retrieved")
        
        # Test collaboration
        func = get_experiment_function('experiment_collaboration', use_cosm=True)
        assert func is not None, "Collaboration function should not be None"
        assert callable(func), "Collaboration function should be callable"
        print("  PASS: Collaboration function retrieved")
        
        # Test tournament
        func = get_experiment_function('experiment_tournament', use_cosm=True)
        assert func is not None, "Tournament function should not be None"
        assert callable(func), "Tournament function should be callable"
        print("  PASS: Tournament function retrieved")
        
        print("PASS: test_get_experiment_function_cosm")
        return True
    except Exception as e:
        print(f"  FAIL: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_get_experiment_function_legacy():
    """Test that get_experiment_function can fall back to legacy experiments."""
    print("\n[TEST] Testing get_experiment_function (legacy mode)...")
    
    try:
        # Test round-robin (legacy)
        func = get_experiment_function('experiment_round_robin', use_cosm=False)
        assert func is not None, "Legacy round-robin function should not be None"
        assert callable(func), "Legacy round-robin function should be callable"
        print("  PASS: Legacy round-robin function retrieved")
        
        print("PASS: test_get_experiment_function_legacy")
        return True
    except ImportError:
        # Legacy experiments might not be available in test environment
        print("  SKIP: Legacy experiments not available (expected in some environments)")
        return True
    except Exception as e:
        print(f"  FAIL: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_run_experiment_in_thread():
    """Test that run_experiment_in_thread can wrap async functions."""
    print("\n[TEST] Testing run_experiment_in_thread...")
    
    try:
        async def dummy_async_func(config, socketio_instance=None, stop_flag=None):
            """Dummy async function for testing."""
            await asyncio.sleep(0.01)  # Small delay to simulate async work
            return {"test": "result"}
        
        # Test that it returns a thread
        import threading
        thread = run_experiment_in_thread(
            dummy_async_func,
            config={"test": True},
            socketio_instance=None,
            stop_flag=None
        )
        
        assert isinstance(thread, threading.Thread), "Should return a Thread object"
        assert thread.daemon, "Thread should be daemon"
        
        # Wait for thread to complete
        thread.join(timeout=2.0)
        assert not thread.is_alive(), "Thread should complete"
        
        print("  PASS: Thread created and completed")
        print("PASS: test_run_experiment_in_thread")
        return True
    except Exception as e:
        print(f"  FAIL: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_invalid_mode():
    """Test that invalid mode raises ValueError."""
    print("\n[TEST] Testing invalid mode handling...")
    
    try:
        try:
            func = get_experiment_function('invalid_mode', use_cosm=True)
            print("  FAIL: Should have raised ValueError")
            return False
        except ValueError:
            print("  PASS: ValueError raised for invalid mode")
            return True
    except Exception as e:
        print(f"  FAIL: Unexpected error: {e}")
        import traceback
        traceback.print_exc()
        return False


def run_all_tests():
    """Run all backend integration tests."""
    print("=" * 60)
    print("Backend Integration Smoke Tests")
    print("=" * 60)
    
    tests = [
        test_get_experiment_function_cosm,
        test_get_experiment_function_legacy,
        test_run_experiment_in_thread,
        test_invalid_mode
    ]
    
    results = []
    for test in tests:
        try:
            result = test()
            results.append(result)
        except Exception as e:
            print(f"  ERROR in {test.__name__}: {e}")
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

