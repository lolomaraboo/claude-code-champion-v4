"""
Base repository with connection pooling and common operations.

All repositories inherit from this. DRY principle in action.
"""

import logging
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Dict, Generator, List, Optional, Tuple

logger = logging.getLogger(__name__)


class BaseRepository:
    """
    Base class for all repositories.

    Provides:
    - Connection management
    - Common database operations
    - Transaction support
    - Proper error handling

    NO business logic here - only data access!
    """

    def __init__(self, db_path: Path, enable_wal: bool = True, enable_fk: bool = True):
        """
        Initialize repository.

        Args:
            db_path: Path to SQLite database
            enable_wal: Enable Write-Ahead Logging for better concurrency
            enable_fk: Enable foreign key constraints
        """
        self.db_path = db_path
        self.enable_wal = enable_wal
        self.enable_fk = enable_fk

        # Ensure database directory exists
        self.db_path.parent.mkdir(parents=True, exist_ok=True)

        # Initialize database
        self._init_database()

    def _init_database(self) -> None:
        """
        Initialize database with proper settings.

        Sets up:
        - WAL mode for better concurrency
        - Foreign key enforcement
        """
        with self._get_connection() as conn:
            if self.enable_wal:
                conn.execute("PRAGMA journal_mode=WAL")

            if self.enable_fk:
                conn.execute("PRAGMA foreign_keys=ON")

            logger.debug(f"Initialized database: {self.db_path}")

    @contextmanager
    def _get_connection(self) -> Generator[sqlite3.Connection, None, None]:
        """
        Get database connection with proper context management.

        Yields:
            sqlite3.Connection

        Note:
            Connection is automatically closed after use.
            In v5, we'll add connection pooling here.
        """
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row  # Return rows as dict-like objects

        # Enable foreign keys on THIS connection (required per-connection in SQLite)
        if self.enable_fk:
            conn.execute("PRAGMA foreign_keys=ON")

        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def _execute(
        self,
        query: str,
        params: Optional[Tuple[Any, ...]] = None,
    ) -> sqlite3.Cursor:
        """
        Execute a query and return cursor.

        Args:
            query: SQL query
            params: Query parameters (for safety against SQL injection)

        Returns:
            Cursor with results

        Note:
            Use context manager for automatic connection handling
        """
        with self._get_connection() as conn:
            if params:
                cursor = conn.execute(query, params)
            else:
                cursor = conn.execute(query)
            return cursor

    def _fetchone(
        self,
        query: str,
        params: Optional[Tuple[Any, ...]] = None,
    ) -> Optional[sqlite3.Row]:
        """
        Execute query and fetch one result.

        Args:
            query: SQL query
            params: Query parameters

        Returns:
            Single row or None
        """
        with self._get_connection() as conn:
            if params:
                cursor = conn.execute(query, params)
            else:
                cursor = conn.execute(query)
            return cursor.fetchone()

    def _fetchall(
        self,
        query: str,
        params: Optional[Tuple[Any, ...]] = None,
    ) -> List[sqlite3.Row]:
        """
        Execute query and fetch all results.

        Args:
            query: SQL query
            params: Query parameters

        Returns:
            List of rows (empty list if no results)
        """
        with self._get_connection() as conn:
            if params:
                cursor = conn.execute(query, params)
            else:
                cursor = conn.execute(query)
            return cursor.fetchall()

    def _executemany(
        self,
        query: str,
        params_list: List[Tuple[Any, ...]],
    ) -> sqlite3.Cursor:
        """
        Execute query multiple times with different parameters.

        Useful for batch operations.

        Args:
            query: SQL query
            params_list: List of parameter tuples

        Returns:
            Cursor
        """
        with self._get_connection() as conn:
            cursor = conn.executemany(query, params_list)
            return cursor

    def _table_exists(self, table_name: str) -> bool:
        """
        Check if table exists in database.

        Args:
            table_name: Name of table

        Returns:
            True if table exists
        """
        query = """
            SELECT name FROM sqlite_master
            WHERE type='table' AND name=?
        """
        row = self._fetchone(query, (table_name,))
        return row is not None

    def _get_table_info(self, table_name: str) -> List[Dict[str, Any]]:
        """
        Get table schema information.

        Args:
            table_name: Name of table

        Returns:
            List of column definitions
        """
        query = f"PRAGMA table_info({table_name})"
        rows = self._fetchall(query)
        return [dict(row) for row in rows]

    def _begin_transaction(self) -> sqlite3.Connection:
        """
        Begin explicit transaction.

        Returns:
            Connection (must be closed manually)

        Note:
            Use this only when you need multi-statement transactions.
            For single queries, use _execute() which handles transactions automatically.
        """
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("BEGIN")
        return conn

    def health_check(self) -> Dict[str, Any]:
        """
        Check repository health.

        Returns:
            Health status dict
        """
        try:
            # Try a simple query
            row = self._fetchone("SELECT 1 as test")

            # Check WAL mode
            wal_row = self._fetchone("PRAGMA journal_mode")
            journal_mode = dict(wal_row)["journal_mode"] if wal_row else "unknown"

            # Check FK enforcement
            fk_row = self._fetchone("PRAGMA foreign_keys")
            fk_enabled = dict(fk_row)["foreign_keys"] == 1 if fk_row else False

            return {
                "status": "healthy",
                "db_path": str(self.db_path),
                "db_exists": self.db_path.exists(),
                "journal_mode": journal_mode,
                "foreign_keys_enabled": fk_enabled,
                "can_query": row is not None,
            }
        except Exception as e:
            logger.error(f"Health check failed: {e}")
            return {
                "status": "unhealthy",
                "error": str(e),
                "db_path": str(self.db_path),
            }
