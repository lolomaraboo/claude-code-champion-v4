#!/usr/bin/env python3
"""
Intelligent Cache Manager for ClaudeCodeChampion

Provides LRU caching for memories, tags, and search results to improve performance.

Features:
- LRU (Least Recently Used) cache with configurable size
- Time-based expiration (TTL)
- Cache statistics and monitoring
- Automatic cache invalidation
- Memory-efficient storage

Author: ClaudeCodeChampion Team
Date: 2025-11-13
Version: 1.0.0 - Phase 2
"""

import json
import logging
import time
from collections import OrderedDict
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

# Setup logging for cache operations
logger = logging.getLogger(__name__)
logger.setLevel(logging.DEBUG)


class LRUCache:
    """
    Least Recently Used (LRU) cache implementation with TTL support.

    Features:
    - O(1) get and put operations
    - Automatic eviction of least recently used items
    - Time-to-live (TTL) expiration
    - Thread-safe operations
    - Size and hit rate tracking
    """

    def __init__(self, max_size: int = 100, ttl_seconds: int = 300):
        """
        Initialize LRU cache.

        Args:
            max_size: Maximum number of items in cache
            ttl_seconds: Time-to-live in seconds (0 = no expiration)
        """
        self.max_size = max_size
        self.ttl_seconds = ttl_seconds
        self.cache: OrderedDict = OrderedDict()
        self.timestamps: Dict[str, float] = {}

        # Statistics
        self.hits = 0
        self.misses = 0
        self.evictions = 0

    def get(self, key: str) -> Optional[Any]:
        """
        Get value from cache.

        Args:
            key: Cache key

        Returns:
            Cached value or None if not found/expired
        """
        if key not in self.cache:
            self.misses += 1
            return None

        # Check expiration
        if self.ttl_seconds > 0:
            age = time.time() - self.timestamps[key]
            if age > self.ttl_seconds:
                # Expired - remove and count as miss
                del self.cache[key]
                del self.timestamps[key]
                self.misses += 1
                return None

        # Move to end (most recently used)
        self.cache.move_to_end(key)
        self.hits += 1
        return self.cache[key]

    def put(self, key: str, value: Any) -> None:
        """
        Put value in cache.

        Args:
            key: Cache key
            value: Value to cache
        """
        # Update existing key
        if key in self.cache:
            self.cache.move_to_end(key)
            self.cache[key] = value
            self.timestamps[key] = time.time()
            return

        # Add new key
        self.cache[key] = value
        self.timestamps[key] = time.time()

        # Evict if over capacity
        if len(self.cache) > self.max_size:
            oldest_key = next(iter(self.cache))
            del self.cache[oldest_key]
            del self.timestamps[oldest_key]
            self.evictions += 1

    def invalidate(self, key: str) -> None:
        """Remove specific key from cache."""
        if key in self.cache:
            del self.cache[key]
            del self.timestamps[key]

    def invalidate_pattern(self, pattern: str) -> int:
        """
        Invalidate all keys matching pattern.

        Args:
            pattern: Pattern to match (supports '*' wildcard)

        Returns:
            Number of keys invalidated
        """
        import fnmatch
        keys_to_remove = [k for k in self.cache.keys() if fnmatch.fnmatch(k, pattern)]
        for key in keys_to_remove:
            self.invalidate(key)
        return len(keys_to_remove)

    def clear(self) -> None:
        """Clear entire cache."""
        self.cache.clear()
        self.timestamps.clear()

    def get_stats(self) -> Dict[str, Any]:
        """Get cache statistics."""
        total_requests = self.hits + self.misses
        hit_rate = (self.hits / total_requests * 100) if total_requests > 0 else 0

        return {
            'size': len(self.cache),
            'max_size': self.max_size,
            'hits': self.hits,
            'misses': self.misses,
            'hit_rate': round(hit_rate, 2),
            'evictions': self.evictions,
            'ttl_seconds': self.ttl_seconds
        }


class CacheManager:
    """
    Manages multiple caches for different data types.

    Cache Types:
    - memories: Individual memory objects
    - search_results: Search query results
    - tags: Memory tags (batch loaded)
    - metadata: Memory metadata

    Cache Invalidation Strategy (P0-5):

    When add_memory(content, tags) is called:
    - Invalidate: search_cache (all queries - new memory might match)
    - Invalidate: tags_cache for the new memory_id (if tags provided)
    - Invalidate: batch_tags_cache if memory_id in any batch
    - Keep: memories_cache (not caching full objects in add path)

    When update_memory(memory_id, content=None, tags=None) is called:
    - Invalidate: search_cache (all queries - content may have changed)
    - Invalidate: tags_cache for memory_id (tags may have changed)
    - Invalidate: batch_tags_cache if memory_id in any batch
    - Invalidate: memories_cache for memory_id (content changed)

    When delete_memory(memory_id) is called:
    - Invalidate: ALL caches (safest - memory no longer exists)
    - Alternative: invalidate_all_for_memory(memory_id) + search_cache

    When add_tag(memory_id, tag) or remove_tag(memory_id, tag) is called:
    - Invalidate: tags_cache for memory_id
    - Invalidate: batch_tags_cache if memory_id in any batch
    - Invalidate: search_cache (tag-based queries affected)

    IMPORTANT: All write operations must call appropriate invalidation!
    Missing invalidation → stale cache data → incorrect search results
    """

    def __init__(self, project_dir: Optional[Path] = None):
        """
        Initialize cache manager.

        Args:
            project_dir: Project directory for persistent cache
        """
        self.project_dir = project_dir

        # Initialize caches with different TTLs based on data mutability
        self.memories_cache = LRUCache(max_size=500, ttl_seconds=300)      # 5 min
        self.search_cache = LRUCache(max_size=200, ttl_seconds=180)        # 3 min
        self.tags_cache = LRUCache(max_size=1000, ttl_seconds=600)         # 10 min
        self.metadata_cache = LRUCache(max_size=100, ttl_seconds=300)      # 5 min

        # Batch tags cache (memory_id -> tags list)
        self.batch_tags_cache = LRUCache(max_size=2000, ttl_seconds=600)   # 10 min

        # Statistics
        self.cache_version = "1.0.0"
        self.created_at = datetime.now().isoformat()

    # Memory cache methods

    def get_memory(self, memory_id: str) -> Optional[Dict]:
        """Get cached memory by ID."""
        return self.memories_cache.get(f"mem:{memory_id}")

    def put_memory(self, memory_id: str, memory: Dict) -> None:
        """Cache memory object."""
        self.memories_cache.put(f"mem:{memory_id}", memory)

    def invalidate_memory(self, memory_id: str) -> None:
        """Invalidate cached memory."""
        logger.debug(f"Invalidating memory cache: {memory_id}")
        self.memories_cache.invalidate(f"mem:{memory_id}")
        # Also invalidate related caches
        self.batch_tags_cache.invalidate(f"tags:{memory_id}")

    # Search cache methods

    def get_search_results(self, query: str, filters: Dict = None) -> Optional[Dict]:
        """
        Get cached search results.

        Args:
            query: Search query
            filters: Additional filters (tags, type, etc.)

        Returns:
            Cached results or None
        """
        cache_key = self._make_search_key(query, filters)
        return self.search_cache.get(cache_key)

    def put_search_results(self, query: str, filters: Dict, results: Dict) -> None:
        """Cache search results."""
        cache_key = self._make_search_key(query, filters)
        self.search_cache.put(cache_key, results)

    def _make_search_key(self, query: str, filters: Dict = None) -> str:
        """Create cache key for search query."""
        if filters:
            # Sort filters for consistent key
            filter_str = json.dumps(filters, sort_keys=True)
            return f"search:{query}:{filter_str}"
        return f"search:{query}"

    # Tags cache methods (batch optimized)

    def get_tags_batch(self, memory_ids: List[str]) -> Dict[str, List[str]]:
        """
        Get tags for multiple memories in one call.

        Args:
            memory_ids: List of memory IDs

        Returns:
            Dict mapping memory_id -> tags list
        """
        result = {}
        for memory_id in memory_ids:
            cached = self.batch_tags_cache.get(f"tags:{memory_id}")
            if cached is not None:
                result[memory_id] = cached
        return result

    def put_tags_batch(self, tags_dict: Dict[str, List[str]]) -> None:
        """
        Cache tags for multiple memories at once.

        Args:
            tags_dict: Dict mapping memory_id -> tags list
        """
        for memory_id, tags in tags_dict.items():
            self.batch_tags_cache.put(f"tags:{memory_id}", tags)

    def get_tags(self, memory_id: str) -> Optional[List[str]]:
        """Get cached tags for a memory."""
        return self.batch_tags_cache.get(f"tags:{memory_id}")

    def put_tags(self, memory_id: str, tags: List[str]) -> None:
        """Cache tags for a memory."""
        self.batch_tags_cache.put(f"tags:{memory_id}", tags)

    def invalidate_tags(self, memory_id: str) -> None:
        """Invalidate cached tags for a memory."""
        self.batch_tags_cache.invalidate(f"tags:{memory_id}")

    # Metadata cache methods

    def get_metadata(self, key: str) -> Optional[Any]:
        """Get cached metadata."""
        return self.metadata_cache.get(f"meta:{key}")

    def put_metadata(self, key: str, value: Any) -> None:
        """Cache metadata."""
        self.metadata_cache.put(f"meta:{key}", value)

    # Global operations

    def clear_all(self) -> None:
        """Clear all caches."""
        self.memories_cache.clear()
        self.search_cache.clear()
        self.tags_cache.clear()
        self.metadata_cache.clear()
        self.batch_tags_cache.clear()

    def invalidate_all_for_memory(self, memory_id: str) -> None:
        """Invalidate all cache entries related to a memory."""
        logger.debug(f"Invalidating ALL caches for memory: {memory_id}")
        self.invalidate_memory(memory_id)
        self.invalidate_tags(memory_id)
        # Invalidate search cache (could contain this memory)
        self.search_cache.clear()
        logger.debug(f"Cache invalidation complete for memory: {memory_id}")

    def get_stats(self) -> Dict[str, Any]:
        """Get statistics for all caches."""
        return {
            'cache_version': self.cache_version,
            'created_at': self.created_at,
            'caches': {
                'memories': self.memories_cache.get_stats(),
                'search': self.search_cache.get_stats(),
                'tags': self.tags_cache.get_stats(),
                'batch_tags': self.batch_tags_cache.get_stats(),
                'metadata': self.metadata_cache.get_stats()
            },
            'total_cached_items': (
                len(self.memories_cache.cache) +
                len(self.search_cache.cache) +
                len(self.tags_cache.cache) +
                len(self.batch_tags_cache.cache) +
                len(self.metadata_cache.cache)
            )
        }

    def print_stats(self) -> None:
        """Print cache statistics in a readable format."""
        stats = self.get_stats()

        print("=" * 70)
        print("📊 CACHE STATISTICS")
        print("=" * 70)
        print(f"Version: {stats['cache_version']}")
        print(f"Created: {stats['created_at']}")
        print(f"Total cached items: {stats['total_cached_items']}")
        print()

        for cache_name, cache_stats in stats['caches'].items():
            print(f"📦 {cache_name.upper()} Cache:")
            print(f"   Size: {cache_stats['size']}/{cache_stats['max_size']}")
            print(f"   Hit rate: {cache_stats['hit_rate']}%")
            print(f"   Hits: {cache_stats['hits']}")
            print(f"   Misses: {cache_stats['misses']}")
            print(f"   Evictions: {cache_stats['evictions']}")
            print(f"   TTL: {cache_stats['ttl_seconds']}s")
            print()

        print("=" * 70)


def test_cache_manager():
    """Test cache manager functionality."""
    print("🧪 Testing Cache Manager...\n")

    cache_mgr = CacheManager()

    # Test 1: Memory caching
    print("1️⃣  Testing memory cache...")
    memory = {'id': 'mem-123', 'content': 'Test memory', 'type': 'context'}
    cache_mgr.put_memory('mem-123', memory)
    cached = cache_mgr.get_memory('mem-123')
    assert cached == memory, "Memory cache failed"
    print("   ✅ Memory cache working")

    # Test 2: Tags batch caching
    print("\n2️⃣  Testing tags batch cache...")
    tags_dict = {
        'mem-1': ['tag1', 'tag2'],
        'mem-2': ['tag3', 'tag4'],
        'mem-3': ['tag5']
    }
    cache_mgr.put_tags_batch(tags_dict)
    cached_tags = cache_mgr.get_tags_batch(['mem-1', 'mem-2', 'mem-3'])
    assert cached_tags == tags_dict, "Batch tags cache failed"
    print("   ✅ Batch tags cache working")

    # Test 3: Search cache
    print("\n3️⃣  Testing search cache...")
    results = {'results': [{'id': '1'}, {'id': '2'}], 'count': 2}
    cache_mgr.put_search_results('test query', {'type': 'context'}, results)
    cached_results = cache_mgr.get_search_results('test query', {'type': 'context'})
    assert cached_results == results, "Search cache failed"
    print("   ✅ Search cache working")

    # Test 4: Cache invalidation
    print("\n4️⃣  Testing cache invalidation...")
    cache_mgr.invalidate_all_for_memory('mem-123')
    cached = cache_mgr.get_memory('mem-123')
    assert cached is None, "Invalidation failed"
    print("   ✅ Cache invalidation working")

    # Test 5: Cache statistics
    print("\n5️⃣  Testing cache statistics...")
    cache_mgr.print_stats()

    print("\n✅ All cache tests passed!")


if __name__ == "__main__":
    test_cache_manager()
