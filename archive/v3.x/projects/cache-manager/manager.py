#!/usr/bin/env python3
"""
Cache Manager - CCC v3 Module

Provides LRU caching for memories, tags, and search results to improve performance.

Features:
- LRU (Least Recently Used) cache with configurable size
- Time-based expiration (TTL)
- Cache statistics and monitoring
- Event-driven invalidation
- YAML configuration
- Singleton pattern

Module Architecture:
- manager.py: Core cache logic (this file)
- models.py: Data models (CacheStats, CacheConfig)
- cli.py: CLI commands
- event_handlers.py: Event listeners and emitters
- config.yaml: Configuration

Author: ClaudeCodeChampion Team
Date: 2025-11-14
Version: 2.0.0 - CCC v3 Module
"""

import json
import logging
import time
from collections import OrderedDict
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

import yaml

# Setup logging for cache operations
logger = logging.getLogger(__name__)


class LRUCache:
    """
    Least Recently Used (LRU) cache implementation with TTL support.

    Features:
    - O(1) get and put operations
    - Automatic eviction of least recently used items
    - Time-to-live (TTL) expiration
    - Size and hit rate tracking
    - Pattern-based invalidation
    """

    def __init__(self, max_size: int = 100, ttl_seconds: int = 300, enabled: bool = True):
        """
        Initialize LRU cache.

        Args:
            max_size: Maximum number of items in cache
            ttl_seconds: Time-to-live in seconds (0 = no expiration)
            enabled: Whether cache is enabled
        """
        self.max_size = max_size
        self.ttl_seconds = ttl_seconds
        self.enabled = enabled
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
            Cached value or None if not found/expired/disabled
        """
        if not self.enabled:
            self.misses += 1
            return None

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
        if not self.enabled:
            return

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
        count = len(self.cache)
        self.cache.clear()
        self.timestamps.clear()
        return count

    def size(self) -> int:
        """Get current cache size."""
        return len(self.cache)

    def get_stats(self) -> Dict[str, Any]:
        """Get cache statistics."""
        total_requests = self.hits + self.misses
        hit_rate = (self.hits / total_requests * 100) if total_requests > 0 else 0

        return {
            "size": len(self.cache),
            "max_size": self.max_size,
            "hits": self.hits,
            "misses": self.misses,
            "hit_rate": round(hit_rate, 2),
            "evictions": self.evictions,
            "ttl_seconds": self.ttl_seconds,
            "enabled": self.enabled,
        }


class CacheManager:
    """
    Manages multiple caches for different data types.

    Cache Types:
    - memories: Individual memory objects
    - search: Search query results
    - tags: Memory tags
    - batch_tags: Batch tag operations
    - metadata: Memory metadata

    Event-Driven Invalidation:
    - Listens to memory.* events via EventRouter
    - Auto-invalidates caches based on event_mapping in config.yaml
    - Emits cache.* events for observability (P6)

    Configuration:
    - Loads settings from config.yaml
    - Supports dynamic cache enable/disable
    - Configurable TTLs and sizes per cache
    """

    def __init__(self, config_path: Optional[Path] = None, project_dir: Optional[Path] = None):
        """
        Initialize cache manager.

        Args:
            config_path: Path to config.yaml (default: ./config.yaml)
            project_dir: Project directory for context
        """
        self.project_dir = project_dir or Path.cwd()
        self.config_path = config_path or (Path(__file__).parent / "config.yaml")

        # Load configuration
        self.config = self._load_config()

        # Initialize caches from config
        self._init_caches()

        # Statistics
        self.cache_version = "2.0.0"
        self.created_at = datetime.now().isoformat()

        logger.info(f"CacheManager initialized (version {self.cache_version})")

    def _load_config(self) -> Dict[str, Any]:
        """Load configuration from YAML file."""
        if not self.config_path.exists():
            logger.warning(f"Config file not found: {self.config_path}, using defaults")
            return self._get_default_config()

        try:
            with open(self.config_path, "r") as f:
                config = yaml.safe_load(f)
            logger.info(f"Loaded config from {self.config_path}")
            return config
        except Exception as e:
            logger.error(f"Failed to load config: {e}, using defaults")
            return self._get_default_config()

    def _get_default_config(self) -> Dict[str, Any]:
        """Get default configuration if config.yaml is missing."""
        return {
            "global": {"enabled": True, "stats_emit_interval": 60, "log_level": "INFO"},
            "caches": {
                "memories": {"max_size": 500, "ttl_seconds": 300, "enabled": True},
                "search": {"max_size": 200, "ttl_seconds": 180, "enabled": True},
                "tags": {"max_size": 1000, "ttl_seconds": 600, "enabled": True},
                "batch_tags": {"max_size": 2000, "ttl_seconds": 600, "enabled": True},
                "metadata": {"max_size": 100, "ttl_seconds": 300, "enabled": True},
            },
            "invalidation": {
                "auto_invalidate": True,
                "event_mapping": {
                    "memory.added": ["search", "tags", "batch_tags"],
                    "memory.updated": ["search", "tags", "batch_tags", "memories"],
                    "memory.deleted": ["all"],
                    "memory.tag_added": ["tags", "batch_tags", "search"],
                    "memory.tag_removed": ["tags", "batch_tags", "search"],
                },
            },
            "monitoring": {
                "enabled": True,
                "warn_on_low_hit_rate": 0.5,
                "warn_on_high_evictions": 100,
            },
            "events": {
                "emit_on_hit": False,
                "emit_on_miss": False,
                "emit_on_invalidate": True,
                "emit_on_clear": True,
                "emit_stats_interval": 60,
            },
        }

    def _init_caches(self) -> None:
        """Initialize caches from configuration."""
        cache_configs = self.config.get("caches", {})

        # Initialize each cache with config
        memories_cfg = cache_configs.get("memories", {})
        self.memories_cache = LRUCache(
            max_size=memories_cfg.get("max_size", 500),
            ttl_seconds=memories_cfg.get("ttl_seconds", 300),
            enabled=memories_cfg.get("enabled", True),
        )

        search_cfg = cache_configs.get("search", {})
        self.search_cache = LRUCache(
            max_size=search_cfg.get("max_size", 200),
            ttl_seconds=search_cfg.get("ttl_seconds", 180),
            enabled=search_cfg.get("enabled", True),
        )

        tags_cfg = cache_configs.get("tags", {})
        self.tags_cache = LRUCache(
            max_size=tags_cfg.get("max_size", 1000),
            ttl_seconds=tags_cfg.get("ttl_seconds", 600),
            enabled=tags_cfg.get("enabled", True),
        )

        batch_tags_cfg = cache_configs.get("batch_tags", {})
        self.batch_tags_cache = LRUCache(
            max_size=batch_tags_cfg.get("max_size", 2000),
            ttl_seconds=batch_tags_cfg.get("ttl_seconds", 600),
            enabled=batch_tags_cfg.get("enabled", True),
        )

        metadata_cfg = cache_configs.get("metadata", {})
        self.metadata_cache = LRUCache(
            max_size=metadata_cfg.get("max_size", 100),
            ttl_seconds=metadata_cfg.get("ttl_seconds", 300),
            enabled=metadata_cfg.get("enabled", True),
        )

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

    # Event-driven invalidation

    def invalidate_for_event(self, event_type: str) -> Dict[str, int]:
        """
        Invalidate caches based on event type.

        Args:
            event_type: Event type (e.g., "memory.added")

        Returns:
            Dict with cache names and number of items invalidated
        """
        event_mapping = self.config.get("invalidation", {}).get("event_mapping", {})
        caches_to_invalidate = event_mapping.get(event_type, [])

        result = {}

        if "all" in caches_to_invalidate:
            # Invalidate all caches
            result["memories"] = self.memories_cache.clear()
            result["search"] = self.search_cache.clear()
            result["tags"] = self.tags_cache.clear()
            result["batch_tags"] = self.batch_tags_cache.clear()
            result["metadata"] = self.metadata_cache.clear()
            logger.info(f"Invalidated ALL caches for event: {event_type}")
            return result

        # Invalidate specific caches
        for cache_name in caches_to_invalidate:
            if cache_name == "memories":
                result["memories"] = self.memories_cache.clear()
            elif cache_name == "search":
                result["search"] = self.search_cache.clear()
            elif cache_name == "tags":
                result["tags"] = self.tags_cache.clear()
            elif cache_name == "batch_tags":
                result["batch_tags"] = self.batch_tags_cache.clear()
            elif cache_name == "metadata":
                result["metadata"] = self.metadata_cache.clear()

        logger.info(f"Invalidated caches {caches_to_invalidate} for event: {event_type}")
        return result

    # Global operations

    def clear_all(self) -> Dict[str, int]:
        """
        Clear all caches.

        Returns:
            Dict with cache names and number of items cleared
        """
        result = {
            "memories": self.memories_cache.clear(),
            "search": self.search_cache.clear(),
            "tags": self.tags_cache.clear(),
            "batch_tags": self.batch_tags_cache.clear(),
            "metadata": self.metadata_cache.clear(),
        }
        logger.info("Cleared all caches")
        return result

    def clear_cache(self, cache_name: str) -> int:
        """
        Clear specific cache.

        Args:
            cache_name: Name of cache to clear (memories, search, tags, batch_tags, metadata)

        Returns:
            Number of items cleared
        """
        if cache_name == "memories":
            count = self.memories_cache.clear()
        elif cache_name == "search":
            count = self.search_cache.clear()
        elif cache_name == "tags":
            count = self.tags_cache.clear()
        elif cache_name == "batch_tags":
            count = self.batch_tags_cache.clear()
        elif cache_name == "metadata":
            count = self.metadata_cache.clear()
        else:
            logger.warning(f"Unknown cache: {cache_name}")
            return 0

        logger.info(f"Cleared {cache_name} cache ({count} items)")
        return count

    def invalidate_all_for_memory(self, memory_id: str) -> None:
        """Invalidate all cache entries related to a memory."""
        logger.debug(f"Invalidating ALL caches for memory: {memory_id}")
        self.invalidate_memory(memory_id)
        self.invalidate_tags(memory_id)
        # Invalidate search cache (could contain this memory)
        self.search_cache.clear()
        logger.debug(f"Cache invalidation complete for memory: {memory_id}")

    # Statistics and monitoring

    def get_stats(self) -> Dict[str, Any]:
        """Get statistics for all caches."""
        return {
            "cache_version": self.cache_version,
            "created_at": self.created_at,
            "config_path": str(self.config_path),
            "global_enabled": self.config.get("global", {}).get("enabled", True),
            "caches": {
                "memories": self.memories_cache.get_stats(),
                "search": self.search_cache.get_stats(),
                "tags": self.tags_cache.get_stats(),
                "batch_tags": self.batch_tags_cache.get_stats(),
                "metadata": self.metadata_cache.get_stats(),
            },
            "total_cached_items": (
                len(self.memories_cache.cache)
                + len(self.search_cache.cache)
                + len(self.tags_cache.cache)
                + len(self.batch_tags_cache.cache)
                + len(self.metadata_cache.cache)
            ),
        }

    def get_health(self) -> Dict[str, Any]:
        """
        Get cache health status.

        Returns:
            Dict with health status and warnings
        """
        stats = self.get_stats()
        warnings = []

        # Check hit rates
        warn_threshold = self.config.get("monitoring", {}).get("warn_on_low_hit_rate", 0.5)
        for cache_name, cache_stats in stats["caches"].items():
            hit_rate = cache_stats["hit_rate"] / 100
            if cache_stats["hits"] + cache_stats["misses"] > 10 and hit_rate < warn_threshold:
                warnings.append(
                    f"Low hit rate in {cache_name}: {cache_stats['hit_rate']}% (threshold: {warn_threshold * 100}%)"
                )

        # Check evictions
        warn_evictions = self.config.get("monitoring", {}).get("warn_on_high_evictions", 100)
        for cache_name, cache_stats in stats["caches"].items():
            if cache_stats["evictions"] > warn_evictions:
                warnings.append(
                    f"High evictions in {cache_name}: {cache_stats['evictions']} (threshold: {warn_evictions})"
                )

        return {
            "status": "healthy" if not warnings else "warning",
            "warnings": warnings,
            "stats": stats,
        }

    def print_stats(self) -> None:
        """Print cache statistics in a readable format."""
        stats = self.get_stats()

        print("=" * 70)
        print("📊 CACHE STATISTICS")
        print("=" * 70)
        print(f"Version: {stats['cache_version']}")
        print(f"Created: {stats['created_at']}")
        print(f"Config: {stats['config_path']}")
        print(f"Global enabled: {stats['global_enabled']}")
        print(f"Total cached items: {stats['total_cached_items']}")
        print()

        for cache_name, cache_stats in stats["caches"].items():
            enabled_str = "✅" if cache_stats["enabled"] else "❌"
            print(f"📦 {cache_name.upper()} Cache {enabled_str}:")
            print(f"   Size: {cache_stats['size']}/{cache_stats['max_size']}")
            print(f"   Hit rate: {cache_stats['hit_rate']}%")
            print(f"   Hits: {cache_stats['hits']}")
            print(f"   Misses: {cache_stats['misses']}")
            print(f"   Evictions: {cache_stats['evictions']}")
            print(f"   TTL: {cache_stats['ttl_seconds']}s")
            print()

        print("=" * 70)


# Singleton pattern
_cache_manager_instance: Optional[CacheManager] = None


def get_cache_manager(
    config_path: Optional[Path] = None,
    project_dir: Optional[Path] = None,
    force_reload: bool = False,
) -> CacheManager:
    """
    Get singleton CacheManager instance.

    Args:
        config_path: Path to config.yaml (default: ./config.yaml)
        project_dir: Project directory
        force_reload: Force reload of configuration

    Returns:
        CacheManager singleton instance
    """
    global _cache_manager_instance

    if _cache_manager_instance is None or force_reload:
        _cache_manager_instance = CacheManager(config_path=config_path, project_dir=project_dir)

    return _cache_manager_instance
