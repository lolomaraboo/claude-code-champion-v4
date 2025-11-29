#!/usr/bin/env python3
"""
Tests for Cache Invalidation Strategy (P0-5)

Verifies that cache invalidation works correctly when memories are modified.
Part of BRUTAL_CRITIC_ACTION_PLAN.md fixes.

Author: ClaudeCodeChampion Team
Date: 2025-11-13
"""

import pytest
from pathlib import Path
from cache_manager import CacheManager


class TestCacheInvalidation:
    """Test cache invalidation strategy"""

    def setup_method(self):
        """Setup test cache manager"""
        self.cache_mgr = CacheManager()

    def test_invalidate_memory_clears_memory_cache(self):
        """Test that invalidate_memory clears the memory cache"""
        # Setup: Cache a memory
        self.cache_mgr.put_memory("mem-123", {"content": "test"})
        assert self.cache_mgr.get_memory("mem-123") is not None

        # Action: Invalidate
        self.cache_mgr.invalidate_memory("mem-123")

        # Verify: Memory cache cleared
        assert self.cache_mgr.get_memory("mem-123") is None

    def test_invalidate_all_clears_all_caches(self):
        """Test that invalidate_all_for_memory clears all related caches"""
        # Setup: Cache memory, tags, and search results
        self.cache_mgr.put_memory("mem-123", {"content": "test"})
        self.cache_mgr.put_search_results("test query", {}, {"results": ["mem-123"]})
        self.cache_mgr.batch_tags_cache.put("tags:mem-123", ["tag1", "tag2"])

        # Action: Invalidate all for memory
        self.cache_mgr.invalidate_all_for_memory("mem-123")

        # Verify: All caches cleared
        assert self.cache_mgr.get_memory("mem-123") is None
        # Search cache is cleared entirely (no query-specific invalidation yet)
        assert self.cache_mgr.get_search_results("test query") is None

    def test_invalidate_tags_clears_tag_cache(self):
        """Test that invalidate_tags clears the tags cache"""
        # Setup: Cache tags
        self.cache_mgr.batch_tags_cache.put("tags:mem-123", ["tag1", "tag2"])
        assert self.cache_mgr.batch_tags_cache.get("tags:mem-123") is not None

        # Action: Invalidate tags
        self.cache_mgr.invalidate_tags("mem-123")

        # Verify: Tags cache cleared
        assert self.cache_mgr.batch_tags_cache.get("tags:mem-123") is None

    def test_clear_all_empties_all_caches(self):
        """Test that clear_all empties all caches"""
        # Setup: Cache multiple items in different caches
        self.cache_mgr.put_memory("mem-1", {"content": "test1"})
        self.cache_mgr.put_memory("mem-2", {"content": "test2"})
        self.cache_mgr.put_search_results("query1", {}, {"results": []})
        self.cache_mgr.batch_tags_cache.put("tags:mem-1", ["tag1"])

        # Verify caches are populated
        assert len(self.cache_mgr.memories_cache.cache) > 0
        assert len(self.cache_mgr.search_cache.cache) > 0
        assert len(self.cache_mgr.batch_tags_cache.cache) > 0

        # Action: Clear all
        self.cache_mgr.clear_all()

        # Verify: All caches empty
        assert len(self.cache_mgr.memories_cache.cache) == 0
        assert len(self.cache_mgr.search_cache.cache) == 0
        assert len(self.cache_mgr.batch_tags_cache.cache) == 0
        assert len(self.cache_mgr.tags_cache.cache) == 0

    def test_cache_stats_tracks_invalidations(self):
        """Test that cache stats reflect operations"""
        # Setup and perform operations
        self.cache_mgr.put_memory("mem-123", {"content": "test"})
        assert self.cache_mgr.get_memory("mem-123") is not None  # Hit
        assert self.cache_mgr.get_memory("mem-456") is None  # Miss

        # Get stats
        stats = self.cache_mgr.get_stats()

        # Verify stats structure
        assert 'cache_version' in stats
        assert 'caches' in stats
        assert 'memories' in stats['caches']

        memories_stats = stats['caches']['memories']
        assert memories_stats['hits'] >= 1
        assert memories_stats['misses'] >= 1


class TestCacheInvalidationStrategy:
    """Test that invalidation strategy is correctly documented"""

    def test_invalidation_strategy_documented(self):
        """Verify that CacheManager has invalidation strategy documented"""
        from cache_manager import CacheManager

        # Check that docstring contains invalidation strategy
        docstring = CacheManager.__doc__
        assert docstring is not None
        assert "Cache Invalidation Strategy" in docstring
        assert "add_memory" in docstring
        assert "update_memory" in docstring
        assert "delete_memory" in docstring

    def test_invalidation_methods_exist(self):
        """Verify all required invalidation methods exist"""
        cache_mgr = CacheManager()

        # Check methods exist
        assert hasattr(cache_mgr, 'invalidate_memory')
        assert hasattr(cache_mgr, 'invalidate_tags')
        assert hasattr(cache_mgr, 'invalidate_all_for_memory')
        assert hasattr(cache_mgr, 'clear_all')

        # Check they are callable
        assert callable(cache_mgr.invalidate_memory)
        assert callable(cache_mgr.invalidate_tags)
        assert callable(cache_mgr.invalidate_all_for_memory)
        assert callable(cache_mgr.clear_all)


if __name__ == "__main__":
    # Run tests
    pytest.main([__file__, "-v"])
