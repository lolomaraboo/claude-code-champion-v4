#!/usr/bin/env python3
"""
Tests for Data Models

Tests data classes including:
- CacheConfig
- CacheStats
- GlobalCacheStats
- CacheWarning
- CacheHealth
"""

import pytest

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from models import (
    CacheConfig,
    CacheStats,
    GlobalCacheStats,
    CacheWarning,
    CacheHealth,
    CacheInvalidationEvent,
    BenchmarkResult,
)


class TestCacheConfig:
    """Test CacheConfig data class."""

    def test_create_with_defaults(self):
        """Test creating CacheConfig with defaults."""
        config = CacheConfig()

        assert config.max_size == 100
        assert config.ttl_seconds == 300
        assert config.enabled is True
        assert config.description == ""

    def test_create_with_values(self):
        """Test creating CacheConfig with values."""
        config = CacheConfig(
            max_size=500, ttl_seconds=600, enabled=False, description="Test cache"
        )

        assert config.max_size == 500
        assert config.ttl_seconds == 600
        assert config.enabled is False
        assert config.description == "Test cache"

    def test_to_dict(self):
        """Test converting to dictionary."""
        config = CacheConfig(max_size=200)
        data = config.to_dict()

        assert data["max_size"] == 200
        assert "ttl_seconds" in data
        assert "enabled" in data

    def test_from_dict(self):
        """Test creating from dictionary."""
        data = {"max_size": 300, "ttl_seconds": 120, "enabled": True}
        config = CacheConfig.from_dict(data)

        assert config.max_size == 300
        assert config.ttl_seconds == 120


class TestCacheStats:
    """Test CacheStats data class."""

    def test_create_with_defaults(self):
        """Test creating CacheStats with defaults."""
        stats = CacheStats()

        assert stats.size == 0
        assert stats.hits == 0
        assert stats.misses == 0
        assert stats.hit_rate == 0.0

    def test_total_requests(self):
        """Test total_requests property."""
        stats = CacheStats(hits=10, misses=5)

        assert stats.total_requests == 15

    def test_utilization(self):
        """Test utilization property."""
        stats = CacheStats(size=50, max_size=100)

        assert stats.utilization == 50.0

    def test_utilization_zero_max_size(self):
        """Test utilization with zero max_size."""
        stats = CacheStats(size=10, max_size=0)

        assert stats.utilization == 0.0

    def test_to_dict(self):
        """Test converting to dictionary."""
        stats = CacheStats(hits=10, misses=5)
        data = stats.to_dict()

        assert data["hits"] == 10
        assert data["misses"] == 5
        assert "total_requests" in data
        assert "utilization" in data


class TestGlobalCacheStats:
    """Test GlobalCacheStats data class."""

    def test_create_with_defaults(self):
        """Test creating GlobalCacheStats with defaults."""
        stats = GlobalCacheStats()

        assert stats.cache_version == "2.0.0"
        assert stats.global_enabled is True
        assert stats.total_cached_items == 0

    def test_total_hits(self):
        """Test total_hits property."""
        stats = GlobalCacheStats(
            caches={
                "cache1": CacheStats(hits=10),
                "cache2": CacheStats(hits=5),
            }
        )

        assert stats.total_hits == 15

    def test_total_misses(self):
        """Test total_misses property."""
        stats = GlobalCacheStats(
            caches={
                "cache1": CacheStats(misses=8),
                "cache2": CacheStats(misses=2),
            }
        )

        assert stats.total_misses == 10

    def test_global_hit_rate(self):
        """Test global_hit_rate property."""
        stats = GlobalCacheStats(
            caches={
                "cache1": CacheStats(hits=8, misses=2),
                "cache2": CacheStats(hits=6, misses=4),
            }
        )

        # (8 + 6) / (8 + 6 + 2 + 4) * 100 = 70%
        assert stats.global_hit_rate == 70.0

    def test_total_evictions(self):
        """Test total_evictions property."""
        stats = GlobalCacheStats(
            caches={
                "cache1": CacheStats(evictions=5),
                "cache2": CacheStats(evictions=3),
            }
        )

        assert stats.total_evictions == 8


class TestCacheWarning:
    """Test CacheWarning data class."""

    def test_create(self):
        """Test creating CacheWarning."""
        warning = CacheWarning(
            cache_name="memories",
            warning_type="low_hit_rate",
            message="Hit rate below threshold",
            severity="warning",
            value=0.3,
            threshold=0.5,
        )

        assert warning.cache_name == "memories"
        assert warning.warning_type == "low_hit_rate"
        assert warning.value == 0.3

    def test_to_dict(self):
        """Test converting to dictionary."""
        warning = CacheWarning(
            cache_name="search", warning_type="high_evictions", message="Too many evictions"
        )
        data = warning.to_dict()

        assert data["cache_name"] == "search"
        assert data["warning_type"] == "high_evictions"


class TestCacheHealth:
    """Test CacheHealth data class."""

    def test_create_healthy(self):
        """Test creating healthy CacheHealth."""
        health = CacheHealth(status="healthy")

        assert health.status == "healthy"
        assert health.is_healthy is True
        assert health.warning_count == 0

    def test_create_with_warnings(self):
        """Test creating CacheHealth with warnings."""
        warnings = [
            CacheWarning(cache_name="memories", warning_type="low_hit_rate", message="Low hit rate")
        ]
        health = CacheHealth(status="warning", warnings=warnings)

        assert health.status == "warning"
        assert health.is_healthy is False
        assert health.warning_count == 1

    def test_to_dict(self):
        """Test converting to dictionary."""
        health = CacheHealth(status="healthy")
        data = health.to_dict()

        assert data["status"] == "healthy"
        assert data["is_healthy"] is True
        assert "warnings" in data
        assert "timestamp" in data


class TestCacheInvalidationEvent:
    """Test CacheInvalidationEvent data class."""

    def test_create(self):
        """Test creating CacheInvalidationEvent."""
        event = CacheInvalidationEvent(
            event_type="memory.added",
            caches_invalidated=["search", "tags"],
            items_cleared={"search": 10, "tags": 5},
        )

        assert event.event_type == "memory.added"
        assert event.total_items_cleared == 15

    def test_to_dict(self):
        """Test converting to dictionary."""
        event = CacheInvalidationEvent(event_type="memory.deleted", items_cleared={"all": 100})
        data = event.to_dict()

        assert data["event_type"] == "memory.deleted"
        assert "total_items_cleared" in data


class TestBenchmarkResult:
    """Test BenchmarkResult data class."""

    def test_create(self):
        """Test creating BenchmarkResult."""
        result = BenchmarkResult(
            operation="GET",
            total_operations=10000,
            duration_seconds=1.5,
            ops_per_second=6666.67,
            avg_latency_ms=0.15,
            cache_name="memories",
        )

        assert result.operation == "GET"
        assert result.total_operations == 10000
        assert result.cache_name == "memories"

    def test_to_dict(self):
        """Test converting to dictionary."""
        result = BenchmarkResult(
            operation="PUT",
            total_operations=5000,
            duration_seconds=0.8,
            ops_per_second=6250.0,
            avg_latency_ms=0.16,
        )
        data = result.to_dict()

        assert data["operation"] == "PUT"
        assert data["total_operations"] == 5000
        # Check rounding
        assert isinstance(data["duration_seconds"], float)
        assert isinstance(data["ops_per_second"], float)
