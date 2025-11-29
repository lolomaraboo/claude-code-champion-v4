#!/usr/bin/env python3
"""
Tests for LRUCache

Tests LRU cache functionality including:
- Get/Put operations
- TTL expiration
- LRU eviction
- Pattern invalidation
- Statistics tracking
"""

import time

import pytest

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from manager import LRUCache


class TestLRUCacheBasics:
    """Test basic cache operations."""

    def test_put_and_get(self):
        """Test basic put and get operations."""
        cache = LRUCache(max_size=10, ttl_seconds=60)

        cache.put("key1", "value1")
        assert cache.get("key1") == "value1"
        assert cache.hits == 1
        assert cache.misses == 0

    def test_get_miss(self):
        """Test cache miss."""
        cache = LRUCache(max_size=10)

        assert cache.get("nonexistent") is None
        assert cache.hits == 0
        assert cache.misses == 1

    def test_update_existing_key(self):
        """Test updating an existing key."""
        cache = LRUCache(max_size=10)

        cache.put("key1", "value1")
        cache.put("key1", "value2")

        assert cache.get("key1") == "value2"
        assert cache.size() == 1


class TestLRUEviction:
    """Test LRU eviction behavior."""

    def test_eviction_on_overflow(self):
        """Test that oldest item is evicted when cache is full."""
        cache = LRUCache(max_size=3)

        cache.put("key1", "value1")
        cache.put("key2", "value2")
        cache.put("key3", "value3")
        cache.put("key4", "value4")  # Should evict key1

        assert cache.get("key1") is None
        assert cache.get("key4") == "value4"
        assert cache.evictions == 1

    def test_lru_order(self):
        """Test that LRU order is maintained."""
        cache = LRUCache(max_size=3)

        cache.put("key1", "value1")
        cache.put("key2", "value2")
        cache.put("key3", "value3")

        # Access key1 to make it most recent
        cache.get("key1")

        # Add new key - should evict key2 (oldest)
        cache.put("key4", "value4")

        assert cache.get("key2") is None
        assert cache.get("key1") == "value1"


class TestTTLExpiration:
    """Test TTL expiration."""

    def test_ttl_expiration(self):
        """Test that items expire after TTL."""
        cache = LRUCache(max_size=10, ttl_seconds=1)

        cache.put("key1", "value1")
        assert cache.get("key1") == "value1"

        # Wait for expiration
        time.sleep(1.1)

        assert cache.get("key1") is None
        assert cache.misses == 1  # Expired access counts as miss

    def test_ttl_disabled(self):
        """Test that TTL=0 disables expiration."""
        cache = LRUCache(max_size=10, ttl_seconds=0)

        cache.put("key1", "value1")
        time.sleep(0.5)

        assert cache.get("key1") == "value1"


class TestInvalidation:
    """Test cache invalidation."""

    def test_invalidate_single_key(self):
        """Test invalidating a single key."""
        cache = LRUCache(max_size=10)

        cache.put("key1", "value1")
        cache.invalidate("key1")

        assert cache.get("key1") is None
        assert cache.size() == 0

    def test_invalidate_pattern(self):
        """Test pattern-based invalidation."""
        cache = LRUCache(max_size=10)

        cache.put("user:1", "data1")
        cache.put("user:2", "data2")
        cache.put("post:1", "post1")

        count = cache.invalidate_pattern("user:*")

        assert count == 2
        assert cache.get("user:1") is None
        assert cache.get("post:1") == "post1"

    def test_clear(self):
        """Test clearing entire cache."""
        cache = LRUCache(max_size=10)

        cache.put("key1", "value1")
        cache.put("key2", "value2")

        count = cache.clear()

        assert count == 2
        assert cache.size() == 0


class TestCacheEnabled:
    """Test cache enable/disable."""

    def test_disabled_cache_get(self):
        """Test that disabled cache always returns None."""
        cache = LRUCache(max_size=10, enabled=False)

        cache.put("key1", "value1")
        assert cache.get("key1") is None
        assert cache.misses == 1

    def test_disabled_cache_put(self):
        """Test that disabled cache doesn't store items."""
        cache = LRUCache(max_size=10, enabled=False)

        cache.put("key1", "value1")
        assert cache.size() == 0


class TestStatistics:
    """Test cache statistics."""

    def test_hit_rate_calculation(self):
        """Test hit rate calculation."""
        cache = LRUCache(max_size=10)

        cache.put("key1", "value1")

        cache.get("key1")  # Hit
        cache.get("key1")  # Hit
        cache.get("key2")  # Miss

        stats = cache.get_stats()

        assert stats["hits"] == 2
        assert stats["misses"] == 1
        assert stats["hit_rate"] == 66.67

    def test_stats_structure(self):
        """Test that stats have correct structure."""
        cache = LRUCache(max_size=10, ttl_seconds=300)

        stats = cache.get_stats()

        assert "size" in stats
        assert "max_size" in stats
        assert "hits" in stats
        assert "misses" in stats
        assert "hit_rate" in stats
        assert "evictions" in stats
        assert "ttl_seconds" in stats
        assert "enabled" in stats
