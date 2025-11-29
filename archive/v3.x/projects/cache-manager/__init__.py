"""
Cache Manager - Intelligent LRU caching for ClaudeCodeChampion.

Provides high-performance caching for memories, tags, and search results
with TTL expiration, pattern-based invalidation, and event-driven updates.

Usage:
    from cache_manager import get_cache_manager

    cache = get_cache_manager()
    cache.put_memory(memory_id, memory_data)
    memory = cache.get_memory(memory_id)
"""

__version__ = "1.0.0"
__author__ = "ClaudeCodeChampion Team"

# Support both relative and absolute imports
try:
    from .manager import CacheManager, LRUCache, get_cache_manager
except ImportError:
    from manager import CacheManager, LRUCache, get_cache_manager

__all__ = ['CacheManager', 'LRUCache', 'get_cache_manager']
