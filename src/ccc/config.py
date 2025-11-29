"""
Centralized configuration for CCC.

This is the ONLY place where configuration is loaded and managed.
"""

import logging
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, Optional

import yaml

from ccc.paths import Paths

logger = logging.getLogger(__name__)


@dataclass
class EventConfig:
    """Event system configuration."""

    enabled: bool = True
    persist_events: bool = True
    max_event_age_days: int = 30


@dataclass
class CacheConfig:
    """Cache configuration."""

    enabled: bool = True
    max_size: int = 1000
    ttl_seconds: int = 300
    memory_cache_size: int = 100
    search_cache_size: int = 50
    tag_cache_size: int = 200


@dataclass
class DatabaseConfig:
    """Database configuration."""

    path: Optional[Path] = None  # If None, uses default from Paths
    connection_pool_size: int = 5
    enable_wal_mode: bool = True  # Write-Ahead Logging for better concurrency
    enable_foreign_keys: bool = True


@dataclass
class Config:
    """
    Main configuration for CCC.

    Single source of truth for all configuration values.
    No more scattered config loading!
    """

    # Project info
    project_id: str = "ClaudeCodeChampion"
    version: str = "4.0.0"

    # Paths (resolved via Paths class)
    root_dir: Path = field(default_factory=Paths.get_project_root)
    data_dir: Path = field(default_factory=Paths.get_data_dir)

    # Sub-configurations
    events: EventConfig = field(default_factory=EventConfig)
    cache: CacheConfig = field(default_factory=CacheConfig)
    database: DatabaseConfig = field(default_factory=DatabaseConfig)

    # Features
    enable_notifications: bool = False
    enable_auto_backup: bool = True
    auto_backup_threshold: int = 10  # operations

    # Logging
    log_level: str = "INFO"
    log_file: Optional[Path] = None

    @classmethod
    def load(cls, config_path: Optional[Path] = None) -> "Config":
        """
        Load configuration from YAML file.

        Args:
            config_path: Path to config file. If None, uses default location.

        Returns:
            Config instance

        Raises:
            FileNotFoundError: If config file doesn't exist
            yaml.YAMLError: If config file is malformed
        """
        if config_path is None:
            config_path = Paths.get_config_path()

        if not config_path.exists():
            logger.warning(f"Config file not found: {config_path}, using defaults")
            return cls()

        try:
            with open(config_path, "r") as f:
                data = yaml.safe_load(f) or {}

            return cls.from_dict(data)

        except yaml.YAMLError as e:
            logger.error(f"Failed to parse config file: {e}")
            raise
        except Exception as e:
            logger.error(f"Failed to load config: {e}")
            raise

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Config":
        """
        Create Config from dictionary.

        Handles nested configurations (events, cache, database).
        """
        # Extract nested configs
        events_data = data.pop("events", {})
        cache_data = data.pop("cache", {})
        database_data = data.pop("database", {})

        # Convert path strings to Path objects
        if "root_dir" in data:
            data["root_dir"] = Path(data["root_dir"])
        if "data_dir" in data:
            data["data_dir"] = Path(data["data_dir"])
        if "log_file" in data and data["log_file"]:
            data["log_file"] = Path(data["log_file"])

        # Convert database path
        if "path" in database_data and database_data["path"]:
            database_data["path"] = Path(database_data["path"])

        # Create nested config objects
        events = EventConfig(**events_data)
        cache = CacheConfig(**cache_data)
        database = DatabaseConfig(**database_data)

        return cls(
            **data,
            events=events,
            cache=cache,
            database=database,
        )

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization."""
        return {
            "project_id": self.project_id,
            "version": self.version,
            "root_dir": str(self.root_dir),
            "data_dir": str(self.data_dir),
            "events": {
                "enabled": self.events.enabled,
                "persist_events": self.events.persist_events,
                "max_event_age_days": self.events.max_event_age_days,
            },
            "cache": {
                "enabled": self.cache.enabled,
                "max_size": self.cache.max_size,
                "ttl_seconds": self.cache.ttl_seconds,
                "memory_cache_size": self.cache.memory_cache_size,
                "search_cache_size": self.cache.search_cache_size,
                "tag_cache_size": self.cache.tag_cache_size,
            },
            "database": {
                "path": str(self.database.path) if self.database.path else None,
                "connection_pool_size": self.database.connection_pool_size,
                "enable_wal_mode": self.database.enable_wal_mode,
                "enable_foreign_keys": self.database.enable_foreign_keys,
            },
            "enable_notifications": self.enable_notifications,
            "enable_auto_backup": self.enable_auto_backup,
            "auto_backup_threshold": self.auto_backup_threshold,
            "log_level": self.log_level,
            "log_file": str(self.log_file) if self.log_file else None,
        }

    def save(self, config_path: Optional[Path] = None) -> None:
        """
        Save configuration to YAML file.

        Args:
            config_path: Path to save config. If None, uses default location.
        """
        if config_path is None:
            config_path = Paths.get_config_path()

        # Ensure directory exists
        config_path.parent.mkdir(parents=True, exist_ok=True)

        with open(config_path, "w") as f:
            yaml.dump(self.to_dict(), f, default_flow_style=False, indent=2)

        logger.info(f"Configuration saved to {config_path}")

    def get_db_path(self) -> Path:
        """
        Get database path.

        Uses custom path if set, otherwise uses default from Paths.
        """
        if self.database.path:
            return self.database.path
        return Paths.get_db_path()

    def validate(self) -> None:
        """
        Validate configuration values.

        Raises:
            ValueError: If configuration is invalid
        """
        if self.cache.max_size < 1:
            raise ValueError("cache.max_size must be >= 1")

        if self.cache.ttl_seconds < 0:
            raise ValueError("cache.ttl_seconds must be >= 0")

        if self.database.connection_pool_size < 1:
            raise ValueError("database.connection_pool_size must be >= 1")

        if self.auto_backup_threshold < 1:
            raise ValueError("auto_backup_threshold must be >= 1")

        if self.log_level not in ["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]:
            raise ValueError(f"Invalid log_level: {self.log_level}")

        logger.debug("Configuration validated successfully")
