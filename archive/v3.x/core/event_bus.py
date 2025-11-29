"""
Event Bus - Central event system for cross-project observability.

This allows Protocol 6 (Adaptive) to observe activity across all projects
without tight coupling. Projects emit events, P6 consumes and analyzes them.

Architecture:
- Projects emit events (idea created, file modified, etc.)
- Events stored in SQLite with structured data
- P6 queries events to detect patterns
- Zero coupling: projects can emit even if P6 doesn't exist yet
"""

import sqlite3
import json
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Any
import inspect


class EventBus:
    """Central event dispatcher and logger for system-wide observability."""

    def __init__(self, db_path: Optional[str] = None):
        """
        Initialize Event Bus.

        Args:
            db_path: Path to events database. If None, uses default .mem0/events.db
        """
        if db_path is None:
            # Auto-detect CCC root
            script_dir = Path(__file__).resolve().parent.parent
            db_path = script_dir / ".mem0" / "events.db"

        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _init_db(self):
        """Initialize events database with schema."""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    type TEXT NOT NULL,
                    project TEXT,
                    data TEXT NOT NULL,
                    timestamp TEXT NOT NULL,
                    caller TEXT
                )
            """)

            # Index for fast queries
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_events_type
                ON events(type)
            """)
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_events_project
                ON events(project)
            """)
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_events_timestamp
                ON events(timestamp)
            """)

            conn.commit()

    def emit(
        self,
        event_type: str,
        data: Dict[str, Any],
        project: Optional[str] = None
    ) -> int:
        """
        Emit an event for observation.

        Args:
            event_type: Type of event (e.g., 'idea.created', 'file.modified')
            data: Event payload as dictionary
            project: Project name (auto-detected if None)

        Returns:
            Event ID

        Example:
            bus.emit('idea.created', {'id': 42, 'title': 'My idea'}, 'idea-capture')
        """
        # Auto-detect project from caller if not specified
        if project is None:
            frame = inspect.currentframe().f_back
            caller_file = frame.f_code.co_filename
            # Extract project name from path
            if '/projects/' in caller_file:
                parts = caller_file.split('/projects/')
                if len(parts) > 1:
                    project = parts[1].split('/')[0]
            else:
                project = 'core'

        # Get caller info for debugging
        frame = inspect.currentframe().f_back
        caller = f"{frame.f_code.co_filename}:{frame.f_lineno}"

        timestamp = datetime.now().isoformat()

        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute("""
                INSERT INTO events (type, project, data, timestamp, caller)
                VALUES (?, ?, ?, ?, ?)
            """, (event_type, project, json.dumps(data), timestamp, caller))

            conn.commit()
            return cursor.lastrowid

    def query(
        self,
        event_type: Optional[str] = None,
        project: Optional[str] = None,
        since: Optional[datetime] = None,
        limit: int = 100
    ) -> List[Dict[str, Any]]:
        """
        Query events with filters.

        Args:
            event_type: Filter by event type
            project: Filter by project
            since: Only events after this datetime
            limit: Maximum number of results

        Returns:
            List of event dictionaries
        """
        query = "SELECT * FROM events WHERE 1=1"
        params = []

        if event_type:
            query += " AND type = ?"
            params.append(event_type)

        if project:
            query += " AND project = ?"
            params.append(project)

        if since:
            query += " AND timestamp >= ?"
            params.append(since.isoformat())

        query += " ORDER BY timestamp DESC LIMIT ?"
        params.append(limit)

        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.execute(query, params)
            rows = cursor.fetchall()

            return [
                {
                    'id': row['id'],
                    'type': row['type'],
                    'project': row['project'],
                    'data': json.loads(row['data']),
                    'timestamp': row['timestamp'],
                    'caller': row['caller']
                }
                for row in rows
            ]

    def stats(self, since: Optional[datetime] = None) -> Dict[str, Any]:
        """
        Get event statistics.

        Args:
            since: Only count events after this datetime

        Returns:
            Dictionary with statistics
        """
        query = "SELECT * FROM events WHERE 1=1"
        params = []

        if since:
            query += " AND timestamp >= ?"
            params.append(since.isoformat())

        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.execute(query, params)
            rows = cursor.fetchall()

            # Count by type
            by_type = {}
            by_project = {}
            for row in rows:
                event_type = row['type']
                project = row['project']

                by_type[event_type] = by_type.get(event_type, 0) + 1
                if project:
                    by_project[project] = by_project.get(project, 0) + 1

            return {
                'total': len(rows),
                'by_type': by_type,
                'by_project': by_project,
                'since': since.isoformat() if since else None
            }

    def recent(self, hours: int = 24) -> List[Dict[str, Any]]:
        """Get recent events from the last N hours."""
        since = datetime.now() - timedelta(hours=hours)
        return self.query(since=since)

    def clear_old(self, days: int = 90):
        """
        Delete events older than N days to prevent database bloat.

        WARNING: This permanently deletes events. Use archive_old_events() instead
        to preserve historical data.
        """
        cutoff = datetime.now() - timedelta(days=days)

        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute("""
                DELETE FROM events WHERE timestamp < ?
            """, (cutoff.isoformat(),))

            deleted = cursor.rowcount
            conn.commit()

            return deleted

    def archive_old_events(self, days: int = 30, dry_run: bool = False) -> Dict[str, Any]:
        """
        Archive events older than N days to monthly archive databases.

        This preserves historical data while keeping the main database small.
        Archived events are moved to .mem0/events_archive/YYYY-MM.db files.

        Args:
            days: Archive events older than this many days (default: 30)
            dry_run: If True, only report what would be archived without doing it

        Returns:
            Dictionary with archival statistics:
            {
                'archived_count': int,
                'archive_files': List[str],
                'space_freed_kb': float,
                'dry_run': bool
            }
        """
        cutoff = datetime.now() - timedelta(days=days)
        archive_dir = self.db_path.parent / "events_archive"

        if not dry_run:
            archive_dir.mkdir(exist_ok=True)

        # Get events to archive
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.execute("""
                SELECT * FROM events
                WHERE timestamp < ?
                ORDER BY timestamp
            """, (cutoff.isoformat(),))

            old_events = cursor.fetchall()

        if not old_events:
            return {
                'archived_count': 0,
                'archive_files': [],
                'space_freed_kb': 0.0,
                'dry_run': dry_run
            }

        # Group events by month for efficient archival
        events_by_month = {}
        for event in old_events:
            # Extract YYYY-MM from timestamp
            timestamp = event['timestamp']
            month_key = timestamp[:7]  # "2025-11" from "2025-11-14T12:34:56"

            if month_key not in events_by_month:
                events_by_month[month_key] = []
            events_by_month[month_key].append(event)

        archive_files = []
        archived_count = 0

        if not dry_run:
            # Archive events to monthly databases
            for month_key, events in events_by_month.items():
                archive_path = archive_dir / f"{month_key}.db"
                archive_files.append(str(archive_path))

                # Create/open archive database
                with sqlite3.connect(archive_path) as archive_conn:
                    # Ensure archive has same schema
                    archive_conn.execute("""
                        CREATE TABLE IF NOT EXISTS events (
                            id INTEGER PRIMARY KEY,
                            type TEXT NOT NULL,
                            project TEXT,
                            data TEXT NOT NULL,
                            timestamp TEXT NOT NULL,
                            caller TEXT
                        )
                    """)

                    # Create indexes for archived data
                    archive_conn.execute("""
                        CREATE INDEX IF NOT EXISTS idx_events_type
                        ON events(type)
                    """)
                    archive_conn.execute("""
                        CREATE INDEX IF NOT EXISTS idx_events_timestamp
                        ON events(timestamp)
                    """)

                    # Insert events into archive
                    for event in events:
                        archive_conn.execute("""
                            INSERT OR REPLACE INTO events
                            (id, type, project, data, timestamp, caller)
                            VALUES (?, ?, ?, ?, ?, ?)
                        """, (
                            event['id'],
                            event['type'],
                            event['project'],
                            event['data'],
                            event['timestamp'],
                            event['caller']
                        ))

                    archive_conn.commit()
                    archived_count += len(events)

            # Delete archived events from main database
            with sqlite3.connect(self.db_path) as conn:
                conn.execute("""
                    DELETE FROM events WHERE timestamp < ?
                """, (cutoff.isoformat(),))
                conn.commit()

                # VACUUM to reclaim space
                conn.execute("VACUUM")
        else:
            # Dry run - just count what would be archived
            archived_count = len(old_events)
            archive_files = [
                str(archive_dir / f"{month}.db")
                for month in events_by_month.keys()
            ]

        # Estimate space freed (rough calculation)
        # Each event ~400 bytes based on current data
        space_freed_kb = (archived_count * 400) / 1024

        return {
            'archived_count': archived_count,
            'archive_files': archive_files,
            'space_freed_kb': round(space_freed_kb, 2),
            'dry_run': dry_run,
            'cutoff_date': cutoff.isoformat(),
            'archived_months': list(events_by_month.keys()) if events_by_month else []
        }


# Global singleton for easy access
_event_bus = None


def get_event_bus() -> EventBus:
    """Get the global EventBus instance."""
    global _event_bus
    if _event_bus is None:
        _event_bus = EventBus()
    return _event_bus
