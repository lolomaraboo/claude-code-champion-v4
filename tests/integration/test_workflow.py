"""
Integration tests - Full workflow testing.

Tests real interactions between services, repositories, and event bus.
NO MOCKS - just real components.
"""

import pytest
import tempfile
from pathlib import Path

from ccc import ServiceContainer, Config
from ccc.models.idea import Idea


@pytest.fixture
def temp_container():
    """Create ServiceContainer with temporary databases."""
    # Create temp directory
    temp_dir = Path(tempfile.mkdtemp())

    # Create config with temp paths
    config = Config()
    config.data_dir = temp_dir
    config.database.path = temp_dir / "test.db"

    # Create container
    container = ServiceContainer(config)

    yield container

    # Cleanup
    container.shutdown()
    import shutil
    shutil.rmtree(temp_dir)


class TestIdeaWorkflow:
    """Test complete idea workflows."""

    def test_create_search_update_delete_workflow(self, temp_container):
        """Test full CRUD workflow."""
        service = temp_container.idea_service

        # 1. CREATE
        idea = service.create_idea(
            title="Test Workflow Idea",
            description="Testing the full workflow",
            priority="high",
        )

        assert idea.id is not None
        assert idea.title == "Test Workflow Idea"

        # 2. READ
        retrieved = service.get_idea(idea.id)
        assert retrieved is not None
        assert retrieved.title == idea.title

        # 3. SEARCH
        results = service.search_ideas("workflow")
        assert len(results) == 1
        assert results[0].id == idea.id

        # 4. UPDATE
        updated = service.update_idea(
            idea.id,
            status="in-progress",
            priority="medium",
        )
        assert updated.status == "in-progress"
        assert updated.priority == "medium"

        # 5. DELETE
        success = service.delete_idea(idea.id)
        assert success is True

        # Verify deleted
        deleted = service.get_idea(idea.id)
        assert deleted is None

    def test_idea_with_comments_workflow(self, temp_container):
        """Test idea + comments workflow."""
        service = temp_container.idea_service

        # Create idea
        idea = service.create_idea(title="Idea with Comments")

        # Add comments
        comment1 = service.add_comment(idea.id, "First comment")
        comment2 = service.add_comment(idea.id, "Second comment")

        assert comment1.id is not None
        assert comment2.id is not None

        # Get all comments
        comments = service.get_comments(idea.id)
        assert len(comments) == 2
        assert comments[0].content == "First comment"
        assert comments[1].content == "Second comment"

        # Delete idea should cascade delete comments
        service.delete_idea(idea.id)

        # Comments should be gone
        comments_after = service.get_comments(idea.id)
        assert len(comments_after) == 0

    def test_multiple_ideas_filtering(self, temp_container):
        """Test filtering across multiple ideas."""
        service = temp_container.idea_service

        # Create various ideas
        service.create_idea(title="High Priority Bug", priority="high", status="todo")
        service.create_idea(title="Medium Feature", priority="medium", status="inbox")
        service.create_idea(title="High Priority Feature", priority="high", status="inbox")
        service.create_idea(title="Low Priority Task", priority="low", status="done")

        # Filter by priority
        high_priority = service.list_ideas(priority="high")
        assert len(high_priority) == 2

        # Filter by status
        inbox_ideas = service.list_ideas(status="inbox")
        assert len(inbox_ideas) == 2

        # Combined filter
        high_inbox = service.list_ideas(priority="high", status="inbox")
        assert len(high_inbox) == 1

        # Get stats
        stats = service.get_stats()
        assert stats.total == 4
        assert stats.by_priority["high"] == 2
        assert stats.by_status["inbox"] == 2


class TestCacheWorkflow:
    """Test cache workflows."""

    def test_cache_create_use_workflow(self, temp_container):
        """Test creating and using cache."""
        cache_service = temp_container.cache_service

        # Create cache
        cache_service.create_cache(
            cache_name="test_cache",
            max_size=10,
            ttl_seconds=60,
        )

        # Set values
        cache_service.set("test_cache", "key1", "value1")
        cache_service.set("test_cache", "key2", "value2")

        # Get values
        value1 = cache_service.get("test_cache", "key1")
        value2 = cache_service.get("test_cache", "key2")

        assert value1 == "value1"
        assert value2 == "value2"

        # Check stats
        stats = cache_service.get_stats("test_cache")
        assert stats.size == 2
        assert stats.hits == 2
        assert stats.misses == 0
        assert stats.hit_rate == 100.0

        # Cache miss
        missing = cache_service.get("test_cache", "nonexistent")
        assert missing is None

        # Stats updated
        stats = cache_service.get_stats("test_cache")
        assert stats.misses == 1
        assert stats.hit_rate < 100.0

    def test_cache_lru_eviction(self, temp_container):
        """Test LRU eviction when cache is full."""
        cache_service = temp_container.cache_service

        # Create small cache
        cache_service.create_cache(
            cache_name="small_cache",
            max_size=3,
            ttl_seconds=0,  # No TTL
        )

        # Fill cache
        cache_service.set("small_cache", "a", "value_a")
        cache_service.set("small_cache", "b", "value_b")
        cache_service.set("small_cache", "c", "value_c")

        stats = cache_service.get_stats("small_cache")
        assert stats.size == 3
        assert stats.evictions == 0

        # Add one more - should evict oldest (a)
        cache_service.set("small_cache", "d", "value_d")

        stats = cache_service.get_stats("small_cache")
        assert stats.size == 3  # Still at max
        assert stats.evictions == 1  # One eviction

        # 'a' should be gone
        value_a = cache_service.get("small_cache", "a")
        assert value_a is None

        # But b, c, d should exist
        assert cache_service.get("small_cache", "b") == "value_b"
        assert cache_service.get("small_cache", "c") == "value_c"
        assert cache_service.get("small_cache", "d") == "value_d"

    def test_cache_clear_and_delete(self, temp_container):
        """Test clearing and deleting caches."""
        cache_service = temp_container.cache_service

        # Create cache with data
        cache_service.create_cache("temp_cache")
        cache_service.set("temp_cache", "k1", "v1")
        cache_service.set("temp_cache", "k2", "v2")

        # Clear items
        count = cache_service.clear("temp_cache")
        assert count == 2

        stats = cache_service.get_stats("temp_cache")
        assert stats.size == 0

        # Delete cache entirely
        success = cache_service.delete_cache("temp_cache")
        assert success is True

        # Verify it's gone
        assert not cache_service.cache_exists("temp_cache")


class TestEventBusIntegration:
    """Test event bus integration across services."""

    def test_events_emitted_on_idea_operations(self, temp_container):
        """Test that events are properly emitted."""
        event_bus = temp_container.event_bus
        idea_service = temp_container.idea_service

        # Track events
        events_received = []

        def event_handler(data):
            events_received.append(data)

        # Subscribe to all idea events
        event_bus.subscribe("idea.created", event_handler)
        event_bus.subscribe("idea.updated", event_handler)
        event_bus.subscribe("idea.deleted", event_handler)

        # Perform operations
        idea = idea_service.create_idea(title="Event Test")
        idea_service.update_idea(idea.id, status="done")
        idea_service.delete_idea(idea.id)

        # Should have received 3 events
        assert len(events_received) == 3
        assert events_received[0]["idea_id"] == idea.id
        assert "updates" in events_received[1]
        assert events_received[2]["idea_id"] == idea.id

    def test_event_handler_failure_doesnt_break_workflow(self, temp_container):
        """Test that failing event handlers don't break operations."""
        event_bus = temp_container.event_bus
        idea_service = temp_container.idea_service

        # Add a handler that always fails
        def bad_handler(data):
            raise Exception("I always fail!")

        event_bus.subscribe("idea.created", bad_handler)

        # Operation should still succeed
        idea = idea_service.create_idea(title="Resilient Test")
        assert idea.id is not None

        # Idea should be in database
        retrieved = idea_service.get_idea(idea.id)
        assert retrieved is not None


class TestMultiServiceIntegration:
    """Test interactions between multiple services."""

    def test_idea_and_cache_together(self, temp_container):
        """Test using idea service with cache service."""
        idea_service = temp_container.idea_service
        cache_service = temp_container.cache_service

        # Create cache for idea results
        cache_service.create_cache("idea_cache", max_size=100, ttl_seconds=300)

        # Create idea
        idea = idea_service.create_idea(title="Cached Idea")

        # Cache the idea
        cache_service.set("idea_cache", f"idea:{idea.id}", idea.to_dict())

        # Retrieve from cache
        cached_data = cache_service.get("idea_cache", f"idea:{idea.id}")
        assert cached_data is not None
        assert cached_data["title"] == "Cached Idea"

        # Verify stats
        cache_stats = cache_service.get_stats("idea_cache")
        assert cache_stats.hits == 1

    def test_container_health_check(self, temp_container):
        """Test container health check with all services."""
        health = temp_container.health_check()

        assert health["status"] == "healthy"
        assert health["repositories"]["idea"]["status"] == "healthy"

        # Event bus should be enabled
        assert health["event_bus"]["enabled"] is True
        assert health["event_bus"]["handler_count"] >= 0


class TestStressTest:
    """Stress tests for performance."""

    def test_create_many_ideas(self, temp_container):
        """Test creating many ideas."""
        service = temp_container.idea_service

        # Create 100 ideas
        for i in range(100):
            service.create_idea(
                title=f"Idea {i}",
                description=f"Description {i}",
                priority="high" if i % 3 == 0 else "medium",
            )

        # Verify count
        stats = service.get_stats()
        assert stats.total == 100

        # Search should work
        results = service.search_ideas("Idea")
        assert len(results) >= 50  # FTS5 limit is 50

        # Filtering should work
        high_priority = service.list_ideas(priority="high", limit=100)
        assert len(high_priority) == 34  # 100 / 3 + 1

    def test_cache_heavy_usage(self, temp_container):
        """Test cache under heavy load."""
        cache_service = temp_container.cache_service

        cache_service.create_cache("stress_cache", max_size=50, ttl_seconds=0)

        # Insert 100 items (will trigger evictions)
        for i in range(100):
            cache_service.set("stress_cache", f"key{i}", f"value{i}")

        # Check stats
        stats = cache_service.get_stats("stress_cache")
        assert stats.size == 50  # Max size maintained
        assert stats.evictions == 50  # 50 items evicted

        # Recent items should still be there
        for i in range(50, 100):
            value = cache_service.get("stress_cache", f"key{i}")
            assert value == f"value{i}"
