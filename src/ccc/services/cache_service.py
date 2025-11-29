"""
Cache Service - In-memory caching with LRU eviction.

This is a SIMPLE cache implementation. No over-engineering.
"""

import logging
from collections import OrderedDict
from datetime import datetime, timedelta
from typing import Any, Dict, Optional, Tuple

from ccc.models.cache import CacheConfig, CacheStats, CacheHealth, CacheWarning
from ccc.repositories.cache_repo import CacheRepository

logger = logging.getLogger(__name__)


class CacheService:
    """
    In-memory cache service with LRU eviction and TTL support.

    Simple, clean implementation. No 960-line engines here!
    """

    def __init__(
        self,
        repository: CacheRepository,
        event_bus: Optional[Any] = None,
    ):
        """
        Initialize cache service.

        Args:
            repository: CacheRepository for metadata persistence
            event_bus: Optional EventBus for events
        """
        self.repo = repository
        self.event_bus = event_bus

        # In-memory cache storage: cache_name -> OrderedDict[key, (value, expiry)]
        self._caches: Dict[str, OrderedDict] = {}

        # Statistics: cache_name -> stats
        self._stats: Dict[str, CacheStats] = {}

        # Load configs from database
        self._load_configs()

    # ============================================================
    # INITIALIZATION
    # ============================================================

    def _load_configs(self) -> None:
        """Load cache configurations from repository."""
        configs = self.repo.list_configs()

        for cache_name, config in configs.items():
            self._initialize_cache(cache_name, config)

        logger.info(f"Loaded {len(configs)} cache configurations")

    def _initialize_cache(self, cache_name: str, config: CacheConfig) -> None:
        """
        Initialize a cache with configuration.

        Args:
            cache_name: Name of cache
            config: Cache configuration
        """
        self._caches[cache_name] = OrderedDict()
        self._stats[cache_name] = CacheStats(
            max_size=config.max_size,
            ttl_seconds=config.ttl_seconds,
            enabled=config.enabled,
        )

        logger.debug(f"Initialized cache: {cache_name}")

    # ============================================================
    # CACHE operations
    # ============================================================

    def create_cache(
        self,
        cache_name: str,
        max_size: int = 100,
        ttl_seconds: int = 300,
        description: str = "",
    ) -> None:
        """
        Create new cache.

        Args:
            cache_name: Name of cache
            max_size: Maximum number of items
            ttl_seconds: Time-to-live in seconds (0 = no expiration)
            description: Human-readable description

        Raises:
            ValueError: If cache already exists
        """
        if cache_name in self._caches:
            raise ValueError(f"Cache '{cache_name}' already exists")

        # Validation
        if max_size < 1:
            raise ValueError("max_size must be >= 1")
        if ttl_seconds < 0:
            raise ValueError("ttl_seconds must be >= 0")

        # Create config
        config = CacheConfig(
            max_size=max_size,
            ttl_seconds=ttl_seconds,
            enabled=True,
            description=description,
        )

        # Save to repository
        self.repo.save_config(cache_name, config)

        # Initialize in-memory
        self._initialize_cache(cache_name, config)

        # Emit event
        self._emit_event("cache.created", {
            "cache_name": cache_name,
            "max_size": max_size,
            "ttl_seconds": ttl_seconds,
        })

        logger.info(f"Created cache: {cache_name}")

    def delete_cache(self, cache_name: str) -> bool:
        """
        Delete cache and all its data.

        Args:
            cache_name: Name of cache

        Returns:
            True if deleted, False if not found
        """
        if cache_name not in self._caches:
            return False

        # Delete from memory
        del self._caches[cache_name]
        del self._stats[cache_name]

        # Delete from repository
        self.repo.delete_config(cache_name)

        # Emit event
        self._emit_event("cache.deleted", {"cache_name": cache_name})

        logger.info(f"Deleted cache: {cache_name}")
        return True

    # ============================================================
    # GET/SET operations
    # ============================================================

    def get(self, cache_name: str, key: str) -> Optional[Any]:
        """
        Get value from cache.

        Args:
            cache_name: Name of cache
            key: Cache key

        Returns:
            Cached value or None if not found/expired
        """
        if cache_name not in self._caches:
            return None

        cache = self._caches[cache_name]
        stats = self._stats[cache_name]

        # Check if key exists
        if key not in cache:
            stats.misses += 1
            self._update_hit_rate(stats)
            return None

        # Get value and expiry
        value, expiry = cache[key]

        # Check if expired
        if expiry and datetime.now() > expiry:
            # Expired - remove it
            del cache[key]
            stats.misses += 1
            stats.size = len(cache)
            self._update_hit_rate(stats)
            return None

        # Cache hit!
        stats.hits += 1
        self._update_hit_rate(stats)

        # Move to end (LRU)
        cache.move_to_end(key)

        return value

    def set(
        self,
        cache_name: str,
        key: str,
        value: Any,
        ttl_override: Optional[int] = None,
    ) -> None:
        """
        Set value in cache.

        Args:
            cache_name: Name of cache
            key: Cache key
            value: Value to cache
            ttl_override: Override default TTL (seconds)

        Raises:
            ValueError: If cache doesn't exist
        """
        if cache_name not in self._caches:
            raise ValueError(f"Cache '{cache_name}' does not exist")

        cache = self._caches[cache_name]
        stats = self._stats[cache_name]

        # Calculate expiry
        ttl = ttl_override if ttl_override is not None else stats.ttl_seconds
        expiry = None
        if ttl > 0:
            expiry = datetime.now() + timedelta(seconds=ttl)

        # Check if we need to evict (LRU)
        if key not in cache and len(cache) >= stats.max_size:
            # Evict oldest (first item in OrderedDict)
            evicted_key = next(iter(cache))
            del cache[evicted_key]
            stats.evictions += 1
            logger.debug(f"Evicted key '{evicted_key}' from {cache_name}")

        # Set value
        cache[key] = (value, expiry)

        # Move to end (most recently used)
        cache.move_to_end(key)

        # Update stats
        stats.size = len(cache)

    def delete(self, cache_name: str, key: str) -> bool:
        """
        Delete specific key from cache.

        Args:
            cache_name: Name of cache
            key: Cache key

        Returns:
            True if deleted, False if not found
        """
        if cache_name not in self._caches:
            return False

        cache = self._caches[cache_name]
        stats = self._stats[cache_name]

        if key in cache:
            del cache[key]
            stats.size = len(cache)
            return True

        return False

    def clear(self, cache_name: str) -> int:
        """
        Clear all items from cache.

        Args:
            cache_name: Name of cache

        Returns:
            Number of items cleared
        """
        if cache_name not in self._caches:
            return 0

        cache = self._caches[cache_name]
        stats = self._stats[cache_name]

        count = len(cache)
        cache.clear()
        stats.size = 0

        # Emit event
        self._emit_event("cache.cleared", {
            "cache_name": cache_name,
            "items_cleared": count,
        })

        logger.info(f"Cleared {count} items from cache: {cache_name}")
        return count

    # ============================================================
    # STATS operations
    # ============================================================

    def get_stats(self, cache_name: str) -> Optional[CacheStats]:
        """
        Get current statistics for cache.

        Args:
            cache_name: Name of cache

        Returns:
            CacheStats or None if cache doesn't exist
        """
        if cache_name not in self._stats:
            return None

        # Record to repository for history
        stats = self._stats[cache_name]
        self.repo.record_stats(cache_name, stats)

        return stats

    def get_all_stats(self) -> Dict[str, CacheStats]:
        """
        Get statistics for all caches.

        Returns:
            Dict mapping cache name to stats
        """
        return dict(self._stats)

    def health_check(self) -> CacheHealth:
        """
        Check cache system health.

        Returns:
            CacheHealth with warnings
        """
        warnings = []
        global_stats = self.repo.get_global_stats()

        # Check each cache for issues
        for cache_name, stats in self._stats.items():
            # Low hit rate warning
            if stats.total_requests > 100 and stats.hit_rate < 50.0:
                warnings.append(CacheWarning(
                    cache_name=cache_name,
                    warning_type="low_hit_rate",
                    message=f"Low hit rate: {stats.hit_rate:.1f}%",
                    severity="warning",
                    value=stats.hit_rate,
                    threshold=50.0,
                ))

            # High evictions warning
            if stats.evictions > stats.max_size * 2:
                warnings.append(CacheWarning(
                    cache_name=cache_name,
                    warning_type="high_evictions",
                    message=f"High eviction rate: {stats.evictions} evictions",
                    severity="warning",
                    value=float(stats.evictions),
                    threshold=float(stats.max_size * 2),
                ))

            # Full cache warning
            if stats.utilization > 90.0:
                warnings.append(CacheWarning(
                    cache_name=cache_name,
                    warning_type="high_utilization",
                    message=f"Cache nearly full: {stats.utilization:.1f}%",
                    severity="info",
                    value=stats.utilization,
                    threshold=90.0,
                ))

        # Determine overall status
        status = "healthy"
        if any(w.severity == "critical" for w in warnings):
            status = "critical"
        elif any(w.severity == "warning" for w in warnings):
            status = "warning"

        return CacheHealth(
            status=status,
            warnings=warnings,
            stats=global_stats,
        )

    # ============================================================
    # HELPER methods
    # ============================================================

    def _update_hit_rate(self, stats: CacheStats) -> None:
        """Update hit rate calculation."""
        total = stats.hits + stats.misses
        if total > 0:
            stats.hit_rate = (stats.hits / total) * 100

    def _emit_event(self, event_type: str, data: dict) -> None:
        """Emit event if event bus available."""
        if self.event_bus:
            try:
                self.event_bus.emit(event_type, data)
            except Exception as e:
                logger.warning(f"Failed to emit event {event_type}: {e}")

    def list_caches(self) -> list[str]:
        """Get list of all cache names."""
        return list(self._caches.keys())

    def cache_exists(self, cache_name: str) -> bool:
        """Check if cache exists."""
        return cache_name in self._caches
