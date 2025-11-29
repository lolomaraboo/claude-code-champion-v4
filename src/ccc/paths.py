"""
Centralized path resolution for CCC.

This is the ONLY place where paths are resolved. No more scattered path logic.
"""

import os
from pathlib import Path
from typing import Optional


class Paths:
    """
    Centralized path resolution.

    The ONE and ONLY way to find project paths in CCC.
    No more sys.path manipulation, no more _find_ccc_root(), no more chaos.
    """

    _cached_root: Optional[Path] = None

    @classmethod
    def get_project_root(cls) -> Path:
        """
        Find the project root directory.

        Looks for pyproject.toml as the marker file.
        Caches result for performance.

        Returns:
            Path to project root

        Raises:
            RuntimeError: If project root cannot be found
        """
        if cls._cached_root is not None:
            return cls._cached_root

        # Check environment variable first
        if "CCC_ROOT" in os.environ:
            root = Path(os.environ["CCC_ROOT"])
            if root.exists() and (root / "pyproject.toml").exists():
                cls._cached_root = root
                return root

        # Start from this file's location
        current = Path(__file__).resolve().parent

        # Walk up until we find pyproject.toml
        marker = "pyproject.toml"
        max_depth = 10  # Prevent infinite loop

        for _ in range(max_depth):
            if (current / marker).exists():
                cls._cached_root = current
                return current

            if current == current.parent:
                # Reached filesystem root
                break

            current = current.parent

        raise RuntimeError(
            f"Cannot find project root. Looking for {marker}. "
            "Set CCC_ROOT environment variable if needed."
        )

    @classmethod
    def get_config_path(cls) -> Path:
        """Get path to main configuration file."""
        return cls.get_project_root() / "config.yaml"

    @classmethod
    def get_data_dir(cls) -> Path:
        """Get path to data directory (.mem0/)."""
        return cls.get_project_root() / ".mem0"

    @classmethod
    def get_db_path(cls, db_name: str = "ccc.db") -> Path:
        """Get path to database file."""
        return cls.get_data_dir() / db_name

    @classmethod
    def get_backups_dir(cls) -> Path:
        """Get path to backups directory."""
        return cls.get_data_dir() / "backups"

    @classmethod
    def get_migrations_dir(cls) -> Path:
        """Get path to database migrations directory."""
        return cls.get_project_root() / "migrations"

    @classmethod
    def ensure_data_dirs(cls) -> None:
        """
        Ensure all required data directories exist.

        Creates:
        - .mem0/
        - .mem0/backups/
        """
        cls.get_data_dir().mkdir(parents=True, exist_ok=True)
        cls.get_backups_dir().mkdir(parents=True, exist_ok=True)

    @classmethod
    def reset_cache(cls) -> None:
        """
        Reset cached paths.

        Useful for testing or when project structure changes.
        """
        cls._cached_root = None
