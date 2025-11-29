#!/usr/bin/env python3
"""
Cache Manager Data Models

Data classes for cache configuration, statistics, and health monitoring.

Author: ClaudeCodeChampion Team
Date: 2025-11-14
Version: 2.0.0
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, List, Optional


@dataclass
class CacheConfig:
    """
    Configuration for a single cache.

    Attributes:
        max_size: Maximum number of items in cache
        ttl_seconds: Time-to-live in seconds (0 = no expiration)
        enabled: Whether cache is enabled
        description: Human-readable description
    """

    max_size: int = 100
    ttl_seconds: int = 300
    enabled: bool = True
    description: str = ""

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "max_size": self.max_size,
            "ttl_seconds": self.ttl_seconds,
            "enabled": self.enabled,
            "description": self.description,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "CacheConfig":
        """Create from dictionary."""
        return cls(
            max_size=data.get("max_size", 100),
            ttl_seconds=data.get("ttl_seconds", 300),
            enabled=data.get("enabled", True),
            description=data.get("description", ""),
        )


@dataclass
class CacheStats:
    """
    Statistics for a single cache.

    Attributes:
        size: Current number of items in cache
        max_size: Maximum number of items
        hits: Number of cache hits
        misses: Number of cache misses
        hit_rate: Hit rate percentage (0-100)
        evictions: Number of evictions
        ttl_seconds: Time-to-live in seconds
        enabled: Whether cache is enabled
    """

    size: int = 0
    max_size: int = 100
    hits: int = 0
    misses: int = 0
    hit_rate: float = 0.0
    evictions: int = 0
    ttl_seconds: int = 300
    enabled: bool = True

    @property
    def total_requests(self) -> int:
        """Total number of requests (hits + misses)."""
        return self.hits + self.misses

    @property
    def utilization(self) -> float:
        """Cache utilization percentage (0-100)."""
        if self.max_size == 0:
            return 0.0
        return round((self.size / self.max_size) * 100, 2)

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "size": self.size,
            "max_size": self.max_size,
            "hits": self.hits,
            "misses": self.misses,
            "hit_rate": self.hit_rate,
            "evictions": self.evictions,
            "ttl_seconds": self.ttl_seconds,
            "enabled": self.enabled,
            "total_requests": self.total_requests,
            "utilization": self.utilization,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "CacheStats":
        """Create from dictionary."""
        return cls(
            size=data.get("size", 0),
            max_size=data.get("max_size", 100),
            hits=data.get("hits", 0),
            misses=data.get("misses", 0),
            hit_rate=data.get("hit_rate", 0.0),
            evictions=data.get("evictions", 0),
            ttl_seconds=data.get("ttl_seconds", 300),
            enabled=data.get("enabled", True),
        )


@dataclass
class GlobalCacheStats:
    """
    Global statistics for all caches.

    Attributes:
        cache_version: Cache manager version
        created_at: Creation timestamp
        config_path: Path to configuration file
        global_enabled: Whether caching is globally enabled
        caches: Per-cache statistics
        total_cached_items: Total items across all caches
    """

    cache_version: str = "2.0.0"
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())
    config_path: str = ""
    global_enabled: bool = True
    caches: Dict[str, CacheStats] = field(default_factory=dict)
    total_cached_items: int = 0

    @property
    def total_hits(self) -> int:
        """Total hits across all caches."""
        return sum(cache.hits for cache in self.caches.values())

    @property
    def total_misses(self) -> int:
        """Total misses across all caches."""
        return sum(cache.misses for cache in self.caches.values())

    @property
    def global_hit_rate(self) -> float:
        """Global hit rate across all caches."""
        total_requests = self.total_hits + self.total_misses
        if total_requests == 0:
            return 0.0
        return round((self.total_hits / total_requests) * 100, 2)

    @property
    def total_evictions(self) -> int:
        """Total evictions across all caches."""
        return sum(cache.evictions for cache in self.caches.values())

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "cache_version": self.cache_version,
            "created_at": self.created_at,
            "config_path": self.config_path,
            "global_enabled": self.global_enabled,
            "caches": {name: stats.to_dict() for name, stats in self.caches.items()},
            "total_cached_items": self.total_cached_items,
            "total_hits": self.total_hits,
            "total_misses": self.total_misses,
            "global_hit_rate": self.global_hit_rate,
            "total_evictions": self.total_evictions,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "GlobalCacheStats":
        """Create from dictionary."""
        caches = {}
        for name, stats_data in data.get("caches", {}).items():
            caches[name] = CacheStats.from_dict(stats_data)

        return cls(
            cache_version=data.get("cache_version", "2.0.0"),
            created_at=data.get("created_at", datetime.now().isoformat()),
            config_path=data.get("config_path", ""),
            global_enabled=data.get("global_enabled", True),
            caches=caches,
            total_cached_items=data.get("total_cached_items", 0),
        )


@dataclass
class CacheWarning:
    """
    Warning about cache health.

    Attributes:
        cache_name: Name of cache with warning
        warning_type: Type of warning (low_hit_rate, high_evictions, etc.)
        message: Human-readable warning message
        severity: Warning severity (info, warning, critical)
        value: Current value that triggered warning
        threshold: Threshold value
    """

    cache_name: str
    warning_type: str
    message: str
    severity: str = "warning"
    value: Optional[float] = None
    threshold: Optional[float] = None

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "cache_name": self.cache_name,
            "warning_type": self.warning_type,
            "message": self.message,
            "severity": self.severity,
            "value": self.value,
            "threshold": self.threshold,
        }


@dataclass
class CacheHealth:
    """
    Health status for cache manager.

    Attributes:
        status: Overall health status (healthy, warning, critical)
        warnings: List of warnings
        stats: Global cache statistics
        timestamp: Health check timestamp
    """

    status: str = "healthy"
    warnings: List[CacheWarning] = field(default_factory=list)
    stats: Optional[GlobalCacheStats] = None
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())

    @property
    def is_healthy(self) -> bool:
        """Check if cache is healthy (no warnings)."""
        return self.status == "healthy"

    @property
    def warning_count(self) -> int:
        """Number of warnings."""
        return len(self.warnings)

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "status": self.status,
            "warnings": [w.to_dict() for w in self.warnings],
            "stats": self.stats.to_dict() if self.stats else None,
            "timestamp": self.timestamp,
            "is_healthy": self.is_healthy,
            "warning_count": self.warning_count,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "CacheHealth":
        """Create from dictionary."""
        warnings = [CacheWarning(**w) for w in data.get("warnings", [])]
        stats = None
        if data.get("stats"):
            stats = GlobalCacheStats.from_dict(data["stats"])

        return cls(
            status=data.get("status", "healthy"),
            warnings=warnings,
            stats=stats,
            timestamp=data.get("timestamp", datetime.now().isoformat()),
        )


@dataclass
class CacheInvalidationEvent:
    """
    Event for cache invalidation.

    Attributes:
        event_type: Type of event (memory.added, memory.updated, etc.)
        caches_invalidated: List of cache names invalidated
        items_cleared: Dict mapping cache name to number of items cleared
        timestamp: Event timestamp
    """

    event_type: str
    caches_invalidated: List[str] = field(default_factory=list)
    items_cleared: Dict[str, int] = field(default_factory=dict)
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())

    @property
    def total_items_cleared(self) -> int:
        """Total number of items cleared across all caches."""
        return sum(self.items_cleared.values())

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "event_type": self.event_type,
            "caches_invalidated": self.caches_invalidated,
            "items_cleared": self.items_cleared,
            "total_items_cleared": self.total_items_cleared,
            "timestamp": self.timestamp,
        }


@dataclass
class BenchmarkResult:
    """
    Result from cache benchmark.

    Attributes:
        operation: Operation benchmarked (get, put, invalidate)
        total_operations: Total number of operations
        duration_seconds: Duration in seconds
        ops_per_second: Operations per second
        avg_latency_ms: Average latency in milliseconds
        cache_name: Name of cache benchmarked
    """

    operation: str
    total_operations: int
    duration_seconds: float
    ops_per_second: float
    avg_latency_ms: float
    cache_name: str = "all"

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "operation": self.operation,
            "total_operations": self.total_operations,
            "duration_seconds": round(self.duration_seconds, 3),
            "ops_per_second": round(self.ops_per_second, 2),
            "avg_latency_ms": round(self.avg_latency_ms, 3),
            "cache_name": self.cache_name,
        }


@dataclass
class CacheEvent:
    """
    Generic cache event for Event Bus.

    Attributes:
        event_type: Type of event (cache.hit, cache.miss, cache.invalidated, etc.)
        cache_name: Name of cache
        key: Cache key (optional)
        value: Event value (optional)
        metadata: Additional metadata
        timestamp: Event timestamp
    """

    event_type: str
    cache_name: str
    key: Optional[str] = None
    value: Optional[Any] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for Event Bus."""
        return {
            "event_type": self.event_type,
            "cache_name": self.cache_name,
            "key": self.key,
            "value": self.value,
            "metadata": self.metadata,
            "timestamp": self.timestamp,
        }
