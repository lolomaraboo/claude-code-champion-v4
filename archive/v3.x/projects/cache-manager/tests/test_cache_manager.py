#!/usr/bin/env python3
"""
Tests for CacheManager

Tests cache manager functionality including:
- Memory caching
- Search caching
- Tags caching
- Event-driven invalidation
- Configuration loading
- Health monitoring
"""

import json
import tempfile
from pathlib import Path

import pytest
import yaml

import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from manager import CacheManager, get_cache_manager


class TestCacheManagerInit:
    """Test CacheManager initialization."""

    def test_init_with_defaults(self):
        """Test initialization with default config."""
        cache_mgr = CacheManager()

        assert cache_mgr.cache_version == "2.0.0"
        assert cache_mgr.memories_cache is not None
        assert cache_mgr.search_cache is not None

    def test_init_with_config_file(self):
        """Test initialization with config file."""
        # Create temp config
        config = {
            "global": {"enabled": True},
            "caches": {
                "memories": {"max_size": 100, "ttl_seconds": 60, "enabled": True},
            },
        }

        with tempfile.NamedTemporaryFile(mode="w", suffix=".yaml", delete=False) as f:
            yaml.dump(config, f)
            config_path = Path(f.name)

        try:
            cache_mgr = CacheManager(config_path=config_path)
            assert cache_mgr.memories_cache.max_size == 100
            assert cache_mgr.memories_cache.ttl_seconds == 60
        finally:
            config_path.unlink()


class TestMemoryCache:
    """Test memory caching operations."""

    def test_put_and_get_memory(self):
        """Test putting and getting memory."""
        cache_mgr = CacheManager()

        memory = {"id": "mem-123", "content": "Test memory"}
        cache_mgr.put_memory("mem-123", memory)

        cached = cache_mgr.get_memory("mem-123")
        assert cached == memory

    def test_invalidate_memory(self):
        """Test invalidating memory."""
        cache_mgr = CacheManager()

        memory = {"id": "mem-123", "content": "Test memory"}
        cache_mgr.put_memory("mem-123", memory)
        cache_mgr.invalidate_memory("mem-123")

        assert cache_mgr.get_memory("mem-123") is None


class TestSearchCache:
    """Test search caching operations."""

    def test_put_and_get_search_results(self):
        """Test caching search results."""
        cache_mgr = CacheManager()

        results = {"results": [{"id": "1"}, {"id": "2"}], "count": 2}
        cache_mgr.put_search_results("test query", {"type": "context"}, results)

        cached = cache_mgr.get_search_results("test query", {"type": "context"})
        assert cached == results

    def test_search_key_consistency(self):
        """Test that search keys are consistent for same query+filters."""
        cache_mgr = CacheManager()

        results = {"results": [], "count": 0}
        cache_mgr.put_search_results("query", {"a": 1, "b": 2}, results)

        # Same filters, different order should work
        cached = cache_mgr.get_search_results("query", {"b": 2, "a": 1})
        assert cached == results


class TestTagsCache:
    """Test tags caching operations."""

    def test_put_and_get_tags(self):
        """Test caching tags."""
        cache_mgr = CacheManager()

        tags = ["tag1", "tag2", "tag3"]
        cache_mgr.put_tags("mem-123", tags)

        cached = cache_mgr.get_tags("mem-123")
        assert cached == tags

    def test_batch_tags(self):
        """Test batch tags operations."""
        cache_mgr = CacheManager()

        tags_dict = {
            "mem-1": ["tag1", "tag2"],
            "mem-2": ["tag3"],
        }
        cache_mgr.put_tags_batch(tags_dict)

        cached = cache_mgr.get_tags_batch(["mem-1", "mem-2"])
        assert cached == tags_dict

    def test_invalidate_tags(self):
        """Test invalidating tags."""
        cache_mgr = CacheManager()

        cache_mgr.put_tags("mem-123", ["tag1"])
        cache_mgr.invalidate_tags("mem-123")

        assert cache_mgr.get_tags("mem-123") is None


class TestEventDrivenInvalidation:
    """Test event-driven cache invalidation."""

    def test_invalidate_for_memory_added(self):
        """Test invalidation for memory.added event."""
        cache_mgr = CacheManager()

        # Populate caches
        cache_mgr.put_search_results("query", {}, {"results": []})
        cache_mgr.put_tags("mem-123", ["tag1"])

        # Invalidate
        result = cache_mgr.invalidate_for_event("memory.added")

        assert "search" in result
        assert "tags" in result or "batch_tags" in result

    def test_invalidate_for_memory_updated(self):
        """Test invalidation for memory.updated event."""
        cache_mgr = CacheManager()

        # Populate caches
        cache_mgr.put_memory("mem-123", {"content": "test"})
        cache_mgr.put_search_results("query", {}, {"results": []})

        # Invalidate
        result = cache_mgr.invalidate_for_event("memory.updated")

        assert "memories" in result
        assert "search" in result

    def test_invalidate_for_memory_deleted(self):
        """Test invalidation for memory.deleted event (all caches)."""
        cache_mgr = CacheManager()

        # Populate all caches
        cache_mgr.put_memory("mem-123", {"content": "test"})
        cache_mgr.put_search_results("query", {}, {"results": []})
        cache_mgr.put_tags("mem-123", ["tag1"])

        # Invalidate all
        result = cache_mgr.invalidate_for_event("memory.deleted")

        # All caches should be cleared
        assert "memories" in result
        assert "search" in result
        assert "tags" in result


class TestGlobalOperations:
    """Test global cache operations."""

    def test_clear_all(self):
        """Test clearing all caches."""
        cache_mgr = CacheManager()

        # Populate all caches
        cache_mgr.put_memory("mem-123", {"content": "test"})
        cache_mgr.put_search_results("query", {}, {"results": []})
        cache_mgr.put_tags("mem-123", ["tag1"])

        # Clear all
        result = cache_mgr.clear_all()

        assert result["memories"] >= 1
        assert result["search"] >= 1
        assert result["tags"] >= 1 or result["batch_tags"] >= 1

    def test_clear_specific_cache(self):
        """Test clearing specific cache."""
        cache_mgr = CacheManager()

        cache_mgr.put_memory("mem-123", {"content": "test"})
        cache_mgr.put_search_results("query", {}, {"results": []})

        count = cache_mgr.clear_cache("memories")

        assert count >= 1
        assert cache_mgr.get_memory("mem-123") is None
        # Search cache should still have data
        assert cache_mgr.get_search_results("query", {}) is not None


class TestStatisticsAndHealth:
    """Test statistics and health monitoring."""

    def test_get_stats(self):
        """Test getting cache statistics."""
        cache_mgr = CacheManager()

        stats = cache_mgr.get_stats()

        assert "cache_version" in stats
        assert "caches" in stats
        assert "memories" in stats["caches"]
        assert "total_cached_items" in stats

    def test_get_health_healthy(self):
        """Test health check when healthy."""
        cache_mgr = CacheManager()

        health = cache_mgr.get_health()

        assert health["status"] in ["healthy", "warning"]
        assert "warnings" in health
        assert "stats" in health

    def test_get_health_with_low_hit_rate(self):
        """Test health check detects low hit rate."""
        # Create config with strict thresholds
        config = {
            "global": {"enabled": True},
            "caches": {
                "memories": {"max_size": 100, "ttl_seconds": 60, "enabled": True},
            },
            "monitoring": {
                "enabled": True,
                "warn_on_low_hit_rate": 0.9,  # Very high threshold
                "warn_on_high_evictions": 10,
            },
        }

        with tempfile.NamedTemporaryFile(mode="w", suffix=".yaml", delete=False) as f:
            yaml.dump(config, f)
            config_path = Path(f.name)

        try:
            cache_mgr = CacheManager(config_path=config_path)

            # Generate low hit rate
            for i in range(20):
                cache_mgr.get_memory(f"mem-{i}")  # All misses

            health = cache_mgr.get_health()

            # Should have warnings
            assert len(health["warnings"]) > 0 or health["status"] == "warning"
        finally:
            config_path.unlink()


class TestSingletonPattern:
    """Test singleton pattern."""

    def test_get_cache_manager_singleton(self):
        """Test that get_cache_manager returns same instance."""
        mgr1 = get_cache_manager()
        mgr2 = get_cache_manager()

        assert mgr1 is mgr2

    def test_force_reload(self):
        """Test force reload creates new instance."""
        mgr1 = get_cache_manager()
        mgr2 = get_cache_manager(force_reload=True)

        # They should be different instances
        assert mgr1 is not mgr2
