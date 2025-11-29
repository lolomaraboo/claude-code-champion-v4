"""
Idea Repository - Data access for ideas.

Clean, focused repository. ONLY database operations, NO business logic.
"""

import json
import logging
from datetime import datetime
from pathlib import Path
from typing import List, Optional

from ccc.models.idea import Idea, IdeaComment, IdeaStats
from ccc.repositories.base import BaseRepository

logger = logging.getLogger(__name__)


class IdeaRepository(BaseRepository):
    """
    Repository for idea data access.

    Responsibilities:
    - CRUD operations for ideas
    - Full-text search (FTS5)
    - Comment management
    - Statistics gathering

    NO business logic - just data access!
    """

    def __init__(self, db_path: Path, **kwargs):
        super().__init__(db_path, **kwargs)
        self._create_tables()

    def _create_tables(self) -> None:
        """Create ideas tables if they don't exist."""
        # Main ideas table
        create_ideas_sql = """
            CREATE TABLE IF NOT EXISTS ideas (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                description TEXT DEFAULT '',
                status TEXT DEFAULT 'inbox',
                priority TEXT DEFAULT 'medium',
                type TEXT,
                complexity TEXT,
                tags TEXT DEFAULT '[]',
                context TEXT DEFAULT '',
                project TEXT,
                related_ideas TEXT DEFAULT '[]',
                duplicate_of INTEGER,
                votes INTEGER DEFAULT 0,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                completed_at TEXT,
                FOREIGN KEY (duplicate_of) REFERENCES ideas(id)
            )
        """

        # FTS5 virtual table for full-text search
        create_fts_sql = """
            CREATE VIRTUAL TABLE IF NOT EXISTS ideas_fts USING fts5(
                title,
                description,
                context,
                content='ideas',
                content_rowid='id'
            )
        """

        # Triggers to keep FTS5 in sync
        create_insert_trigger_sql = """
            CREATE TRIGGER IF NOT EXISTS ideas_fts_insert
            AFTER INSERT ON ideas BEGIN
                INSERT INTO ideas_fts(rowid, title, description, context)
                VALUES (new.id, new.title, new.description, new.context);
            END
        """

        create_update_trigger_sql = """
            CREATE TRIGGER IF NOT EXISTS ideas_fts_update
            AFTER UPDATE ON ideas BEGIN
                UPDATE ideas_fts
                SET title = new.title,
                    description = new.description,
                    context = new.context
                WHERE rowid = new.id;
            END
        """

        create_delete_trigger_sql = """
            CREATE TRIGGER IF NOT EXISTS ideas_fts_delete
            AFTER DELETE ON ideas BEGIN
                DELETE FROM ideas_fts WHERE rowid = old.id;
            END
        """

        # Comments table
        create_comments_sql = """
            CREATE TABLE IF NOT EXISTS idea_comments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                idea_id INTEGER NOT NULL,
                content TEXT NOT NULL,
                author TEXT DEFAULT 'user',
                created_at TEXT NOT NULL,
                FOREIGN KEY (idea_id) REFERENCES ideas(id) ON DELETE CASCADE
            )
        """

        # Create indexes
        create_indexes_sql = [
            "CREATE INDEX IF NOT EXISTS idx_ideas_status ON ideas(status)",
            "CREATE INDEX IF NOT EXISTS idx_ideas_priority ON ideas(priority)",
            "CREATE INDEX IF NOT EXISTS idx_ideas_project ON ideas(project)",
            "CREATE INDEX IF NOT EXISTS idx_ideas_created_at ON ideas(created_at)",
            "CREATE INDEX IF NOT EXISTS idx_comments_idea_id ON idea_comments(idea_id)",
        ]

        # Execute all schema creation
        with self._get_connection() as conn:
            conn.execute(create_ideas_sql)
            conn.execute(create_fts_sql)
            conn.execute(create_insert_trigger_sql)
            conn.execute(create_update_trigger_sql)
            conn.execute(create_delete_trigger_sql)
            conn.execute(create_comments_sql)
            for index_sql in create_indexes_sql:
                conn.execute(index_sql)

        logger.debug("Ideas tables created/verified")

    # ============================================================
    # CREATE operations
    # ============================================================

    def create(self, idea: Idea) -> int:
        """
        Create new idea in database.

        Args:
            idea: Idea object to create

        Returns:
            ID of created idea
        """
        query = """
            INSERT INTO ideas (
                title, description, status, priority,
                type, complexity, tags, context, project,
                related_ideas, duplicate_of, votes,
                created_at, updated_at, completed_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """

        params = (
            idea.title,
            idea.description,
            idea.status,
            idea.priority,
            idea.type,
            idea.complexity,
            json.dumps(idea.tags),
            idea.context,
            idea.project,
            json.dumps(idea.related_ideas),
            idea.duplicate_of,
            idea.votes,
            idea.created_at,
            idea.updated_at,
            idea.completed_at,
        )

        with self._get_connection() as conn:
            cursor = conn.execute(query, params)
            idea_id = cursor.lastrowid

        logger.info(f"Created idea #{idea_id}: {idea.title}")
        return idea_id

    # ============================================================
    # READ operations
    # ============================================================

    def get(self, idea_id: int) -> Optional[Idea]:
        """
        Get idea by ID.

        Args:
            idea_id: Idea ID

        Returns:
            Idea object or None if not found
        """
        query = "SELECT * FROM ideas WHERE id = ?"
        row = self._fetchone(query, (idea_id,))

        if not row:
            return None

        return self._row_to_idea(row)

    def list_ideas(
        self,
        status: Optional[str] = None,
        priority: Optional[str] = None,
        project: Optional[str] = None,
        limit: int = 100,
        offset: int = 0,
    ) -> List[Idea]:
        """
        List ideas with optional filters.

        Args:
            status: Filter by status
            priority: Filter by priority
            project: Filter by project
            limit: Max results
            offset: Pagination offset

        Returns:
            List of ideas
        """
        query = "SELECT * FROM ideas WHERE 1=1"
        params = []

        if status:
            query += " AND status = ?"
            params.append(status)

        if priority:
            query += " AND priority = ?"
            params.append(priority)

        if project:
            query += " AND project = ?"
            params.append(project)

        query += " ORDER BY created_at DESC LIMIT ? OFFSET ?"
        params.extend([limit, offset])

        rows = self._fetchall(query, tuple(params))
        return [self._row_to_idea(row) for row in rows]

    def search(self, query_text: str, limit: int = 50) -> List[Idea]:
        """
        Full-text search using FTS5.

        Args:
            query_text: Search query
            limit: Max results

        Returns:
            List of matching ideas
        """
        # FTS5 query
        query = """
            SELECT ideas.*
            FROM ideas
            JOIN ideas_fts ON ideas.id = ideas_fts.rowid
            WHERE ideas_fts MATCH ?
            ORDER BY rank
            LIMIT ?
        """

        rows = self._fetchall(query, (query_text, limit))
        return [self._row_to_idea(row) for row in rows]

    def count(
        self,
        status: Optional[str] = None,
        priority: Optional[str] = None,
        project: Optional[str] = None,
    ) -> int:
        """
        Count ideas with optional filters.

        Args:
            status: Filter by status
            priority: Filter by priority
            project: Filter by project

        Returns:
            Count of matching ideas
        """
        query = "SELECT COUNT(*) as count FROM ideas WHERE 1=1"
        params = []

        if status:
            query += " AND status = ?"
            params.append(status)

        if priority:
            query += " AND priority = ?"
            params.append(priority)

        if project:
            query += " AND project = ?"
            params.append(project)

        row = self._fetchone(query, tuple(params))
        return dict(row)["count"] if row else 0

    # ============================================================
    # UPDATE operations
    # ============================================================

    def update(self, idea: Idea) -> bool:
        """
        Update existing idea.

        Args:
            idea: Idea with updated fields (must have id)

        Returns:
            True if updated, False if not found
        """
        if not idea.id:
            raise ValueError("Cannot update idea without ID")

        # Update timestamp
        idea.updated_at = datetime.now().isoformat()

        query = """
            UPDATE ideas SET
                title = ?,
                description = ?,
                status = ?,
                priority = ?,
                type = ?,
                complexity = ?,
                tags = ?,
                context = ?,
                project = ?,
                related_ideas = ?,
                duplicate_of = ?,
                votes = ?,
                updated_at = ?,
                completed_at = ?
            WHERE id = ?
        """

        params = (
            idea.title,
            idea.description,
            idea.status,
            idea.priority,
            idea.type,
            idea.complexity,
            json.dumps(idea.tags),
            idea.context,
            idea.project,
            json.dumps(idea.related_ideas),
            idea.duplicate_of,
            idea.votes,
            idea.updated_at,
            idea.completed_at,
            idea.id,
        )

        with self._get_connection() as conn:
            cursor = conn.execute(query, params)
            updated = cursor.rowcount > 0

        if updated:
            logger.info(f"Updated idea #{idea.id}")

        return updated

    # ============================================================
    # DELETE operations
    # ============================================================

    def delete(self, idea_id: int) -> bool:
        """
        Delete idea by ID.

        Args:
            idea_id: Idea ID

        Returns:
            True if deleted, False if not found
        """
        query = "DELETE FROM ideas WHERE id = ?"

        with self._get_connection() as conn:
            cursor = conn.execute(query, (idea_id,))
            deleted = cursor.rowcount > 0

        if deleted:
            logger.info(f"Deleted idea #{idea_id}")

        return deleted

    # ============================================================
    # COMMENT operations
    # ============================================================

    def add_comment(self, comment: IdeaComment) -> int:
        """
        Add comment to idea.

        Args:
            comment: Comment to add

        Returns:
            Comment ID
        """
        query = """
            INSERT INTO idea_comments (idea_id, content, author, created_at)
            VALUES (?, ?, ?, ?)
        """

        params = (
            comment.idea_id,
            comment.content,
            comment.author,
            comment.created_at,
        )

        with self._get_connection() as conn:
            cursor = conn.execute(query, params)
            comment_id = cursor.lastrowid

        logger.debug(f"Added comment #{comment_id} to idea #{comment.idea_id}")
        return comment_id

    def get_comments(self, idea_id: int) -> List[IdeaComment]:
        """
        Get all comments for an idea.

        Args:
            idea_id: Idea ID

        Returns:
            List of comments
        """
        query = """
            SELECT * FROM idea_comments
            WHERE idea_id = ?
            ORDER BY created_at ASC
        """

        rows = self._fetchall(query, (idea_id,))
        return [IdeaComment(**dict(row)) for row in rows]

    # ============================================================
    # STATISTICS operations
    # ============================================================

    def get_stats(self) -> IdeaStats:
        """
        Get statistics about ideas.

        Returns:
            IdeaStats object with aggregated data
        """
        # Total count
        total_row = self._fetchone("SELECT COUNT(*) as total FROM ideas")
        total = dict(total_row)["total"] if total_row else 0

        # By status
        status_query = "SELECT status, COUNT(*) as count FROM ideas GROUP BY status"
        status_rows = self._fetchall(status_query)
        by_status = {dict(row)["status"]: dict(row)["count"] for row in status_rows}

        # By priority
        priority_query = "SELECT priority, COUNT(*) as count FROM ideas GROUP BY priority"
        priority_rows = self._fetchall(priority_query)
        by_priority = {dict(row)["priority"]: dict(row)["count"] for row in priority_rows}

        # By type
        type_query = """
            SELECT type, COUNT(*) as count
            FROM ideas
            WHERE type IS NOT NULL
            GROUP BY type
        """
        type_rows = self._fetchall(type_query)
        by_type = {dict(row)["type"]: dict(row)["count"] for row in type_rows}

        # Completion rate
        done_count = by_status.get("done", 0)
        active_count = (
            by_status.get("todo", 0) + by_status.get("in-progress", 0) + done_count
        )
        completion_rate = (done_count / active_count * 100) if active_count > 0 else 0.0

        # Votes
        votes_query = "SELECT SUM(votes) as total_votes, AVG(votes) as avg_votes FROM ideas"
        votes_row = self._fetchone(votes_query)
        votes_data = dict(votes_row) if votes_row else {}

        return IdeaStats(
            total=total,
            by_status=by_status,
            by_priority=by_priority,
            by_type=by_type,
            completion_rate=completion_rate,
            total_votes=votes_data.get("total_votes", 0) or 0,
            avg_votes=votes_data.get("avg_votes", 0.0) or 0.0,
        )

    # ============================================================
    # HELPER methods
    # ============================================================

    def _row_to_idea(self, row: dict) -> Idea:
        """Convert database row to Idea object."""
        data = dict(row)

        # Parse JSON fields
        if isinstance(data.get("tags"), str):
            data["tags"] = json.loads(data["tags"]) if data["tags"] else []
        if isinstance(data.get("related_ideas"), str):
            data["related_ideas"] = (
                json.loads(data["related_ideas"]) if data["related_ideas"] else []
            )

        return Idea(**data)
