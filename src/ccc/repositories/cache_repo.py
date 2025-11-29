"""
Cache Repository - Data access for cache management.

Manages cache metadata and statistics in SQLite.
The actual cached data is stored in-memory (Python dict).
"""

import json
import logging
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Dict, List, Optional, Set

from ccc.models.cache import CacheConfig, CacheStats, GlobalCacheStats
from ccc.repositories.base import BaseRepository

logger = logging.getLogger(__name__)


class CacheRepository(BaseRepository):
    """
    Repository for cache metadata and statistics.

    Note: This stores METADATA about caches, not the actual cached data.
    Actual cache data is stored in-memory by CacheService.
    """

    def __init__(self, db_path: Path, **kwargs):
        super().__init__(db_path, **kwargs)
        self._create_tables()

    def _create_tables(self) -> None:
        """Create cache metadata tables."""
        # Cache configurations
        create_config_sql = """
            CREATE TABLE IF NOT EXISTS cache_configs (
                cache_name TEXT PRIMARY KEY,
                max_size INTEGER NOT NULL,
                ttl_seconds INTEGER NOT NULL,
                enabled BOOLEAN NOT NULL DEFAULT 1,
                description TEXT DEFAULT '',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
        """

        # Cache statistics (historical)
        create_stats_sql = """
            CREATE TABLE IF NOT EXISTS cache_stats_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                cache_name TEXT NOT NULL,
                size INTEGER NOT NULL,
                hits INTEGER NOT NULL,
                misses INTEGER NOT NULL,
                evictions INTEGER NOT NULL,
                hit_rate REAL NOT NULL,
                recorded_at TEXT NOT NULL,
                FOREIGN KEY (cache_name) REFERENCES cache_configs(cache_name) ON DELETE CASCADE
            )
        """

        # Indexes
        create_indexes_sql = [
            "CREATE INDEX IF NOT EXISTS idx_stats_cache_name ON cache_stats_history(cache_name)",
            "CREATE INDEX IF NOT EXISTS idx_stats_recorded_at ON cache_stats_history(recorded_at)",
        ]

        with self._get_connection() as conn:
            conn.execute(create_config_sql)
            conn.execute(create_stats_sql)
            for index_sql in create_indexes_sql:
                conn.execute(index_sql)

        logger.debug("Cache metadata tables created/verified")

    # ============================================================
    # CONFIG operations
    # ============================================================

    def save_config(self, cache_name: str, config: CacheConfig) -> None:
        """
        Save or update cache configuration.

        Args:
            cache_name: Name of cache
            config: Cache configuration
        """
        now = datetime.now().isoformat()

        query = """
            INSERT INTO cache_configs (
                cache_name, max_size, ttl_seconds, enabled, description,
                created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(cache_name) DO UPDATE SET
                max_size = excluded.max_size,
                ttl_seconds = excluded.ttl_seconds,
                enabled = excluded.enabled,
                description = excluded.description,
                updated_at = excluded.updated_at
        """

        params = (
            cache_name,
            config.max_size,
            config.ttl_seconds,
            config.enabled,
            config.description,
            now,
            now,
        )

        with self._get_connection() as conn:
            conn.execute(query, params)

        logger.debug(f"Saved config for cache: {cache_name}")

    def get_config(self, cache_name: str) -> Optional[CacheConfig]:
        """
        Get cache configuration.

        Args:
            cache_name: Name of cache

        Returns:
            CacheConfig or None if not found
        """
        query = "SELECT * FROM cache_configs WHERE cache_name = ?"
        row = self._fetchone(query, (cache_name,))

        if not row:
            return None

        data = dict(row)
        return CacheConfig(
            max_size=data["max_size"],
            ttl_seconds=data["ttl_seconds"],
            enabled=bool(data["enabled"]),
            description=data.get("description", ""),
        )

    def list_configs(self) -> Dict[str, CacheConfig]:
        """
        List all cache configurations.

        Returns:
            Dict mapping cache name to config
        """
        query = "SELECT * FROM cache_configs ORDER BY cache_name"
        rows = self._fetchall(query)

        configs = {}
        for row in rows:
            data = dict(row)
            configs[data["cache_name"]] = CacheConfig(
                max_size=data["max_size"],
                ttl_seconds=data["ttl_seconds"],
                enabled=bool(data["enabled"]),
                description=data.get("description", ""),
            )

        return configs

    def delete_config(self, cache_name: str) -> bool:
        """
        Delete cache configuration.

        Args:
            cache_name: Name of cache

        Returns:
            True if deleted, False if not found
        """
        query = "DELETE FROM cache_configs WHERE cache_name = ?"

        with self._get_connection() as conn:
            cursor = conn.execute(query, (cache_name,))
            deleted = cursor.rowcount > 0

        if deleted:
            logger.info(f"Deleted config for cache: {cache_name}")

        return deleted

    # ============================================================
    # STATS operations
    # ============================================================

    def record_stats(self, cache_name: str, stats: CacheStats) -> None:
        """
        Record cache statistics snapshot.

        Args:
            cache_name: Name of cache
            stats: Current statistics
        """
        query = """
            INSERT INTO cache_stats_history (
                cache_name, size, hits, misses, evictions, hit_rate, recorded_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
        """

        params = (
            cache_name,
            stats.size,
            stats.hits,
            stats.misses,
            stats.evictions,
            stats.hit_rate,
            datetime.now().isoformat(),
        )

        with self._get_connection() as conn:
            conn.execute(query, params)

        logger.debug(f"Recorded stats for cache: {cache_name}")

    def get_latest_stats(self, cache_name: str) -> Optional[CacheStats]:
        """
        Get latest statistics for cache.

        Args:
            cache_name: Name of cache

        Returns:
            Latest CacheStats or None
        """
        query = """
            SELECT * FROM cache_stats_history
            WHERE cache_name = ?
            ORDER BY recorded_at DESC
            LIMIT 1
        """

        row = self._fetchone(query, (cache_name,))

        if not row:
            return None

        data = dict(row)
        config = self.get_config(cache_name)

        return CacheStats(
            size=data["size"],
            max_size=config.max_size if config else 100,
            hits=data["hits"],
            misses=data["misses"],
            hit_rate=data["hit_rate"],
            evictions=data["evictions"],
            ttl_seconds=config.ttl_seconds if config else 300,
            enabled=config.enabled if config else True,
        )

    def get_stats_history(
        self,
        cache_name: str,
        hours: int = 24,
        limit: int = 100,
    ) -> List[Dict[str, Any]]:
        """
        Get statistics history for cache.

        Args:
            cache_name: Name of cache
            hours: How many hours back to look
            limit: Max number of records

        Returns:
            List of stats snapshots
        """
        since = datetime.now() - timedelta(hours=hours)
        since_iso = since.isoformat()

        query = """
            SELECT * FROM cache_stats_history
            WHERE cache_name = ? AND recorded_at >= ?
            ORDER BY recorded_at DESC
            LIMIT ?
        """

        rows = self._fetchall(query, (cache_name, since_iso, limit))
        return [dict(row) for row in rows]

    def cleanup_old_stats(self, days: int = 7) -> int:
        """
        Delete old statistics records.

        Args:
            days: Delete records older than this many days

        Returns:
            Number of deleted records
        """
        cutoff = datetime.now() - timedelta(days=days)
        cutoff_iso = cutoff.isoformat()

        query = "DELETE FROM cache_stats_history WHERE recorded_at < ?"

        with self._get_connection() as conn:
            cursor = conn.execute(query, (cutoff_iso,))
            deleted = cursor.rowcount

        logger.info(f"Cleaned up {deleted} old stats records")
        return deleted

    # ============================================================
    # GLOBAL operations
    # ============================================================

    def get_global_stats(self) -> GlobalCacheStats:
        """
        Get aggregated statistics across all caches.

        Returns:
            GlobalCacheStats with current snapshot
        """
        # Get all cache names
        cache_names_query = "SELECT cache_name FROM cache_configs"
        rows = self._fetchall(cache_names_query)
        cache_names = [dict(row)["cache_name"] for row in rows]

        # Get latest stats for each cache
        caches = {}
        total_items = 0

        for cache_name in cache_names:
            stats = self.get_latest_stats(cache_name)
            if stats:
                caches[cache_name] = stats
                total_items += stats.size

        return GlobalCacheStats(
            cache_version="4.0.0",
            config_path=str(self.db_path),
            global_enabled=True,  # TODO: Make configurable
            caches=caches,
            total_cached_items=total_items,
        )

    def get_cache_names(self) -> List[str]:
        """
        Get list of all cache names.

        Returns:
            List of cache names
        """
        query = "SELECT cache_name FROM cache_configs ORDER BY cache_name"
        rows = self._fetchall(query)
        return [dict(row)["cache_name"] for row in rows]
