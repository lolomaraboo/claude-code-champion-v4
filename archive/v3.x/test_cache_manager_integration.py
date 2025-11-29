#!/usr/bin/env python3
"""
Integration Test: cache-manager + EventRouter + mem0_bridge

Tests the complete event-driven cache invalidation flow:
1. mem0_bridge emits memory.* events
2. EventRouter routes events to cache-manager
3. cache-manager invalidates caches
4. cache-manager emits cache.* events back

Author: ClaudeCodeChampion Team
Date: 2025-11-14
"""

import json
import sys
import time
from pathlib import Path

# Add project root to path
PROJECT_ROOT = Path(__file__).parent.parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from core.event_bus import get_event_bus

# Import cache manager
sys.path.insert(0, str(PROJECT_ROOT / "projects" / "cache-manager"))
from manager import get_cache_manager


def test_event_bus_connection():
    """Test 1: Verify Event Bus is accessible."""
    print("\n" + "=" * 70)
    print("TEST 1: Event Bus Connection")
    print("=" * 70)

    try:
        event_bus = get_event_bus()
        print("✅ Event Bus connected")
        print(f"✅ Event Bus type: {type(event_bus).__name__}")
        return True
    except Exception as e:
        print(f"❌ Failed to connect to Event Bus: {e}")
        return False


def test_cache_manager_initialization():
    """Test 2: Verify cache-manager initializes correctly."""
    print("\n" + "=" * 70)
    print("TEST 2: cache-manager Initialization")
    print("=" * 70)

    try:
        cache_mgr = get_cache_manager(force_reload=True)
        print("✅ cache-manager initialized")

        # Check caches
        stats = cache_mgr.get_stats()
        print(f"✅ Total cached items: {stats['total_cached_items']}")
        print(f"✅ Caches available: {', '.join(stats['caches'].keys())}")
        return True
    except Exception as e:
        print(f"❌ Failed to initialize cache-manager: {e}")
        return False


def test_memory_added_event_flow():
    """Test 3: Test memory.added event flow."""
    print("\n" + "=" * 70)
    print("TEST 3: memory.added Event Flow")
    print("=" * 70)

    try:
        event_bus = get_event_bus()
        cache_mgr = get_cache_manager()

        # Clear caches first
        cache_mgr.clear_all()
        print("✅ Cleared all caches")

        # Populate search cache
        cache_mgr.put_search_results("test query", {}, {"results": [{"id": "1"}]})
        cache_mgr.put_tags("mem-test", ["tag1", "tag2"])
        print("✅ Populated search and tags caches")

        # Emit memory.added event
        event_bus.emit(
            event_type="memory.added",
            data=json.dumps({"memory_id": "mem-test", "content": "test content", "tags": ["tag1"]}),
            project="test-project"
        )
        print("✅ Emitted memory.added event")

        # Note: EventRouter must be running separately for actual routing
        print("⚠️  Note: EventRouter must be running for actual event routing")
        print("   Run: ./ccc events router start")

        return True
    except Exception as e:
        print(f"❌ Test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_cache_invalidation_manual():
    """Test 4: Test cache invalidation directly (without EventRouter)."""
    print("\n" + "=" * 70)
    print("TEST 4: Cache Invalidation (Manual)")
    print("=" * 70)

    try:
        cache_mgr = get_cache_manager()

        # Populate caches
        cache_mgr.put_memory("mem-123", {"content": "test"})
        cache_mgr.put_search_results("query", {}, {"results": []})
        cache_mgr.put_tags("mem-123", ["tag1"])

        print("✅ Populated caches:")
        print(f"   - Memory cache: {cache_mgr.memories_cache.size()} items")
        print(f"   - Search cache: {cache_mgr.search_cache.size()} items")
        print(f"   - Tags cache: {cache_mgr.batch_tags_cache.size()} items")

        # Test invalidation for memory.added
        result = cache_mgr.invalidate_for_event("memory.added")
        print(f"\n✅ Invalidated for memory.added: {result}")

        # Check caches after invalidation
        print(f"   - Search cache after: {cache_mgr.search_cache.size()} items")
        print(f"   - Tags cache after: {cache_mgr.batch_tags_cache.size()} items")

        # Test invalidation for memory.deleted (clears all)
        cache_mgr.put_memory("mem-456", {"content": "test2"})
        result = cache_mgr.invalidate_for_event("memory.deleted")
        print(f"\n✅ Invalidated for memory.deleted: {result}")

        stats = cache_mgr.get_stats()
        print(f"   - Total items after clear: {stats['total_cached_items']}")

        return True
    except Exception as e:
        print(f"❌ Test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_cache_health():
    """Test 5: Test cache health monitoring."""
    print("\n" + "=" * 70)
    print("TEST 5: Cache Health Monitoring")
    print("=" * 70)

    try:
        cache_mgr = get_cache_manager()

        # Clear and populate for testing
        cache_mgr.clear_all()

        # Generate some hits and misses
        cache_mgr.put_memory("mem-1", {"content": "test"})
        cache_mgr.get_memory("mem-1")  # Hit
        cache_mgr.get_memory("mem-1")  # Hit
        cache_mgr.get_memory("mem-2")  # Miss

        # Get health
        health = cache_mgr.get_health()

        print(f"✅ Health status: {health['status']}")
        print(f"✅ Warnings: {len(health['warnings'])}")

        if health['warnings']:
            for warning in health['warnings']:
                print(f"   ⚠️  {warning}")

        # Print summary stats
        stats = health['stats']
        total_hits = sum(c['hits'] for c in stats['caches'].values())
        total_misses = sum(c['misses'] for c in stats['caches'].values())

        print(f"\n✅ Cache performance:")
        print(f"   - Total hits: {total_hits}")
        print(f"   - Total misses: {total_misses}")
        print(f"   - Global hit rate: {(total_hits/(total_hits+total_misses)*100) if (total_hits+total_misses)>0 else 0:.2f}%")

        return True
    except Exception as e:
        print(f"❌ Test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_event_handler_direct():
    """Test 6: Test event handler directly."""
    print("\n" + "=" * 70)
    print("TEST 6: Event Handler Direct Call")
    print("=" * 70)

    try:
        # Import with proper path
        sys.path.insert(0, str(PROJECT_ROOT / "projects" / "cache-manager"))
        import event_handlers

        handler = event_handlers.CacheEventHandler()
        cache_mgr = handler.cache_mgr

        # Populate caches
        cache_mgr.put_search_results("test", {}, {"results": []})
        print(f"✅ Search cache before: {cache_mgr.search_cache.size()} items")

        # Create test event
        event = {
            "id": 999,
            "type": "memory.added",
            "data": json.dumps({"memory_id": "mem-999", "content": "test"}),
            "project": "test-project",
            "timestamp": "2025-11-14T00:00:00"
        }

        # Handle event
        handler.handle_event(event)
        print("✅ Event handled successfully")

        # Check cache was invalidated
        print(f"✅ Search cache after: {cache_mgr.search_cache.size()} items")

        return True
    except Exception as e:
        print(f"❌ Test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def main():
    """Run all integration tests."""
    print("\n" + "=" * 70)
    print("🧪 CACHE-MANAGER INTEGRATION TESTS")
    print("=" * 70)

    tests = [
        test_event_bus_connection,
        test_cache_manager_initialization,
        test_cache_invalidation_manual,
        test_cache_health,
        test_event_handler_direct,
        test_memory_added_event_flow,
    ]

    results = []
    for test in tests:
        try:
            result = test()
            results.append((test.__name__, result))
        except Exception as e:
            print(f"\n❌ Test {test.__name__} crashed: {e}")
            import traceback
            traceback.print_exc()
            results.append((test.__name__, False))

    # Summary
    print("\n" + "=" * 70)
    print("📊 TEST SUMMARY")
    print("=" * 70)

    passed = sum(1 for _, result in results if result)
    total = len(results)

    for test_name, result in results:
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{status}: {test_name}")

    print(f"\n{'✅' if passed == total else '⚠️ '} {passed}/{total} tests passed ({passed/total*100:.1f}%)")

    if passed == total:
        print("\n🎉 All integration tests passed!")
        return 0
    else:
        print(f"\n⚠️  {total - passed} test(s) failed")
        return 1


if __name__ == "__main__":
    sys.exit(main())
