"""
Idea Manager - Core database operations for idea-capture system.

Provides CRUD operations, full-text search (FTS5), and event emission
for Protocol 6 observability.

Architecture:
- SQLite database with FTS5 for semantic search
- Event Bus integration for P6 pattern detection
- Graceful degradation if Event Bus not available
- Simple API for CLI, TUI, and other interfaces
"""

import sqlite3
import json
import re
import yaml
from datetime import datetime, timedelta
from pathlib import Path
from typing import List, Optional, Dict, Any, Tuple

from models import Idea, IdeaComment, IdeaStats, VALID_STATUSES, VALID_PRIORITIES

# Try to import Event Bus - graceful degradation if not available
try:
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent / 'core'))
    from event_bus import get_event_bus
    EVENT_BUS_AVAILABLE = True
except ImportError:
    EVENT_BUS_AVAILABLE = False
    get_event_bus = None

# Try to import Classifier (P1) - graceful degradation
try:
    from classifier import get_classifier
    CLASSIFIER_AVAILABLE = True
except ImportError:
    CLASSIFIER_AVAILABLE = False
    get_classifier = None

# Try to import PROJECT-INDEX (P4) - graceful degradation
try:
    from core.protocols.project_index import ProjectIndex
    PROJECT_INDEX_AVAILABLE = True
except ImportError:
    PROJECT_INDEX_AVAILABLE = False
    ProjectIndex = None


class IdeaManager:
    """Manages idea storage, retrieval, and search."""

    def __init__(self, db_path: Optional[str] = None):
        """
        Initialize Idea Manager.

        Args:
            db_path: Path to ideas database. If None, uses default .mem0/ideas.db
        """
        if db_path is None:
            # Auto-detect CCC root
            script_dir = Path(__file__).resolve().parent.parent.parent
            db_path = script_dir / ".mem0" / "ideas.db"

        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)

        # Load configuration
        self.config = self._load_config()

        self._init_database()

        # Initialize Event Bus if available
        self.event_bus = get_event_bus() if EVENT_BUS_AVAILABLE else None

        # Initialize Classifier (P1) if available
        self.classifier = get_classifier() if CLASSIFIER_AVAILABLE else None

        # Initialize PROJECT-INDEX (P4) if available
        self.index = ProjectIndex() if PROJECT_INDEX_AVAILABLE else None

    def _load_config(self) -> Dict[str, Any]:
        """Load configuration from config.yaml."""
        config_path = Path(__file__).resolve().parent / "config.yaml"
        try:
            with open(config_path, 'r') as f:
                return yaml.safe_load(f)
        except Exception:
            # Return defaults if config not found
            return {
                'duplicate_detection': {
                    'threshold': 0.25,
                    'algorithm': 'jaccard'
                }
            }

    def _init_database(self):
        """Initialize SQLite database with FTS5 search."""
        with sqlite3.connect(self.db_path) as conn:
            # Main ideas table
            conn.execute("""
                CREATE TABLE IF NOT EXISTS ideas (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL,
                    description TEXT,
                    status TEXT DEFAULT 'inbox',
                    priority TEXT DEFAULT 'medium',
                    type TEXT,
                    complexity TEXT,
                    tags TEXT,
                    context TEXT,
                    project TEXT,
                    related_ideas TEXT,
                    duplicate_of INTEGER,
                    votes INTEGER DEFAULT 0,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    completed_at TEXT,
                    FOREIGN KEY (duplicate_of) REFERENCES ideas(id)
                )
            """)

            # FTS5 virtual table for full-text search
            conn.execute("""
                CREATE VIRTUAL TABLE IF NOT EXISTS ideas_fts USING fts5(
                    title, description, context, tags,
                    content='ideas',
                    content_rowid='id'
                )
            """)

            # Triggers to keep FTS5 in sync
            conn.execute("""
                CREATE TRIGGER IF NOT EXISTS ideas_ai AFTER INSERT ON ideas BEGIN
                    INSERT INTO ideas_fts(rowid, title, description, context, tags)
                    VALUES (new.id, new.title, new.description, new.context, new.tags);
                END
            """)

            conn.execute("""
                CREATE TRIGGER IF NOT EXISTS ideas_ad AFTER DELETE ON ideas BEGIN
                    DELETE FROM ideas_fts WHERE rowid = old.id;
                END
            """)

            conn.execute("""
                CREATE TRIGGER IF NOT EXISTS ideas_au AFTER UPDATE ON ideas BEGIN
                    UPDATE ideas_fts SET
                        title = new.title,
                        description = new.description,
                        context = new.context,
                        tags = new.tags
                    WHERE rowid = new.id;
                END
            """)

            # Comments table
            conn.execute("""
                CREATE TABLE IF NOT EXISTS idea_comments (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    idea_id INTEGER NOT NULL,
                    content TEXT NOT NULL,
                    author TEXT DEFAULT 'user',
                    created_at TEXT NOT NULL,
                    FOREIGN KEY (idea_id) REFERENCES ideas(id) ON DELETE CASCADE
                )
            """)

            # Indexes for performance
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_ideas_status ON ideas(status)
            """)
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_ideas_priority ON ideas(priority)
            """)
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_ideas_project ON ideas(project)
            """)
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_ideas_created ON ideas(created_at)
            """)

            conn.commit()

    def _emit_event(self, event_type: str, data: Dict[str, Any]):
        """Emit event to Event Bus if available."""
        if self.event_bus:
            try:
                self.event_bus.emit(event_type, data, project='idea-capture')
            except Exception:
                # Fail silently - events are nice-to-have, not critical
                pass

    def add_idea(self, idea: Idea) -> int:
        """
        Add a new idea to the database.

        Args:
            idea: Idea object to add

        Returns:
            ID of created idea

        Example:
            idea = Idea(title="Add dark mode", description="Support dark theme")
            idea_id = manager.add_idea(idea)
        """
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute("""
                INSERT INTO ideas (
                    title, description, status, priority, type, complexity,
                    tags, context, project, related_ideas, duplicate_of, votes,
                    created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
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
                idea.updated_at
            ))

            idea_id = cursor.lastrowid
            conn.commit()

            # Emit event for P6 observability
            self._emit_event('idea.created', {
                'id': idea_id,
                'title': idea.title,
                'status': idea.status,
                'priority': idea.priority,
                'type': idea.type
            })

            return idea_id

    def get_idea(self, idea_id: int) -> Optional[Idea]:
        """
        Get idea by ID.

        Args:
            idea_id: ID of idea to retrieve

        Returns:
            Idea object or None if not found
        """
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.execute("SELECT * FROM ideas WHERE id = ?", (idea_id,))
            row = cursor.fetchone()

            if not row:
                return None

            return Idea.from_dict(dict(row))

    def list_ideas(
        self,
        status: Optional[str] = None,
        priority: Optional[str] = None,
        project: Optional[str] = None,
        tags: Optional[List[str]] = None,
        limit: int = 50
    ) -> List[Idea]:
        """
        List ideas with optional filters.

        Args:
            status: Filter by status
            priority: Filter by priority
            project: Filter by project
            tags: Filter by tags (must have ALL tags)
            limit: Maximum number of results

        Returns:
            List of Idea objects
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

        # Tag filtering (must have ALL tags)
        if tags:
            for tag in tags:
                query += " AND tags LIKE ?"
                params.append(f'%"{tag}"%')

        query += " ORDER BY created_at DESC LIMIT ?"
        params.append(limit)

        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.execute(query, params)
            rows = cursor.fetchall()

            return [Idea.from_dict(dict(row)) for row in rows]

    def search_ideas(self, query: str, limit: int = 20) -> List[Idea]:
        """
        Full-text search ideas using FTS5.

        Args:
            query: Search query
            limit: Maximum number of results

        Returns:
            List of Idea objects ranked by relevance
        """
        # Clean query for FTS5 - remove special characters that cause syntax errors
        clean_query = re.sub(r'[^\w\s]', ' ', query)  # Keep only alphanumeric and spaces
        clean_query = ' '.join(clean_query.split())  # Normalize whitespace

        if not clean_query:
            return []

        # Convert to OR query for better recall
        # Filter out common stop words (very short words)
        words = [w for w in clean_query.split() if len(w) >= 3]

        if not words:
            # Fall back to original if no words >= 3 chars
            fts_query = clean_query
        else:
            # Build OR query: "word1 OR word2 OR word3"
            fts_query = ' OR '.join(words)

        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.execute("""
                SELECT ideas.* FROM ideas
                JOIN ideas_fts ON ideas.id = ideas_fts.rowid
                WHERE ideas_fts MATCH ?
                ORDER BY rank
                LIMIT ?
            """, (fts_query, limit))

            rows = cursor.fetchall()

            # Emit search event for P6 learning
            self._emit_event('idea.searched', {
                'query': query,
                'results': len(rows)
            })

            return [Idea.from_dict(dict(row)) for row in rows]

    def update_idea(self, idea_id: int, **updates) -> bool:
        """
        Update an idea's fields.

        Args:
            idea_id: ID of idea to update
            **updates: Fields to update (title, description, status, priority, etc.)

        Returns:
            True if updated, False if idea not found

        Example:
            manager.update_idea(42, status='in-progress', priority='high')
        """
        if not self.get_idea(idea_id):
            return False

        # Build update query dynamically
        valid_fields = [
            'title', 'description', 'status', 'priority', 'type', 'complexity',
            'tags', 'context', 'project', 'related_ideas', 'duplicate_of', 'votes'
        ]

        update_fields = []
        params = []

        for field, value in updates.items():
            if field in valid_fields:
                # JSON encode list fields
                if field in ['tags', 'related_ideas'] and isinstance(value, list):
                    value = json.dumps(value)

                update_fields.append(f"{field} = ?")
                params.append(value)

        if not update_fields:
            return False

        # Always update updated_at
        update_fields.append("updated_at = ?")
        params.append(datetime.now().isoformat())

        # Mark completed_at if status changed to done
        if 'status' in updates and updates['status'] == 'done':
            update_fields.append("completed_at = ?")
            params.append(datetime.now().isoformat())

        params.append(idea_id)

        query = f"UPDATE ideas SET {', '.join(update_fields)} WHERE id = ?"

        with sqlite3.connect(self.db_path) as conn:
            conn.execute(query, params)
            conn.commit()

        # Emit update event
        self._emit_event('idea.updated', {
            'id': idea_id,
            'updates': list(updates.keys())
        })

        return True

    def delete_idea(self, idea_id: int, hard: bool = False) -> bool:
        """
        Delete an idea (soft delete by default, archives it).

        Args:
            idea_id: ID of idea to delete
            hard: If True, permanently delete. If False (default), archive.

        Returns:
            True if deleted, False if idea not found
        """
        if not self.get_idea(idea_id):
            return False

        with sqlite3.connect(self.db_path) as conn:
            if hard:
                # Hard delete - permanent
                conn.execute("DELETE FROM ideas WHERE id = ?", (idea_id,))
                self._emit_event('idea.deleted', {'id': idea_id, 'hard': True})
            else:
                # Soft delete - archive
                conn.execute(
                    "UPDATE ideas SET status = 'archived', updated_at = ? WHERE id = ?",
                    (datetime.now().isoformat(), idea_id)
                )
                self._emit_event('idea.archived', {'id': idea_id})

            conn.commit()

        return True

    def get_stats(self) -> IdeaStats:
        """
        Get comprehensive statistics about ideas.

        Returns:
            IdeaStats object with all metrics
        """
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row

            # Total count
            total = conn.execute("SELECT COUNT(*) as count FROM ideas").fetchone()['count']

            # By status
            by_status = {}
            rows = conn.execute("SELECT status, COUNT(*) as count FROM ideas GROUP BY status").fetchall()
            for row in rows:
                by_status[row['status']] = row['count']

            # By priority
            by_priority = {}
            rows = conn.execute("SELECT priority, COUNT(*) as count FROM ideas GROUP BY priority").fetchall()
            for row in rows:
                by_priority[row['priority']] = row['count']

            # By type
            by_type = {}
            rows = conn.execute("SELECT type, COUNT(*) as count FROM ideas WHERE type IS NOT NULL GROUP BY type").fetchall()
            for row in rows:
                by_type[row['type']] = row['count']

            # By complexity
            by_complexity = {}
            rows = conn.execute("SELECT complexity, COUNT(*) as count FROM ideas WHERE complexity IS NOT NULL GROUP BY complexity").fetchall()
            for row in rows:
                by_complexity[row['complexity']] = row['count']

            # By project
            by_project = {}
            rows = conn.execute("SELECT project, COUNT(*) as count FROM ideas WHERE project IS NOT NULL GROUP BY project").fetchall()
            for row in rows:
                by_project[row['project']] = row['count']

            # Completion rate
            done_count = by_status.get('done', 0)
            active_count = by_status.get('todo', 0) + by_status.get('in-progress', 0) + done_count
            completion_rate = (done_count / active_count) if active_count > 0 else 0.0

            # Votes
            vote_stats = conn.execute("SELECT AVG(votes) as avg, SUM(votes) as total FROM ideas").fetchone()
            avg_votes = vote_stats['avg'] or 0.0
            total_votes = vote_stats['total'] or 0

            # Recent activity
            today = datetime.now().date().isoformat()
            week_ago = (datetime.now() - timedelta(days=7)).isoformat()

            created_today = conn.execute(
                "SELECT COUNT(*) as count FROM ideas WHERE DATE(created_at) = ?",
                (today,)
            ).fetchone()['count']

            created_this_week = conn.execute(
                "SELECT COUNT(*) as count FROM ideas WHERE created_at >= ?",
                (week_ago,)
            ).fetchone()['count']

            completed_today = conn.execute(
                "SELECT COUNT(*) as count FROM ideas WHERE DATE(completed_at) = ?",
                (today,)
            ).fetchone()['count']

            completed_this_week = conn.execute(
                "SELECT COUNT(*) as count FROM ideas WHERE completed_at >= ?",
                (week_ago,)
            ).fetchone()['count']

        return IdeaStats(
            total=total,
            by_status=by_status,
            by_priority=by_priority,
            by_type=by_type,
            by_complexity=by_complexity,
            by_project=by_project,
            completion_rate=completion_rate,
            avg_votes=avg_votes,
            total_votes=total_votes,
            created_today=created_today,
            created_this_week=created_this_week,
            completed_today=completed_today,
            completed_this_week=completed_this_week
        )

    def add_comment(self, idea_id: int, content: str, author: str = "user") -> int:
        """
        Add a comment to an idea.

        Args:
            idea_id: ID of idea to comment on
            content: Comment text
            author: Comment author (default: "user")

        Returns:
            Comment ID

        Raises:
            ValueError: If idea doesn't exist
        """
        if not self.get_idea(idea_id):
            raise ValueError(f"Idea {idea_id} not found")

        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute("""
                INSERT INTO idea_comments (idea_id, content, author, created_at)
                VALUES (?, ?, ?, ?)
            """, (idea_id, content, author, datetime.now().isoformat()))

            comment_id = cursor.lastrowid
            conn.commit()

        # Emit comment event
        self._emit_event('idea.commented', {
            'idea_id': idea_id,
            'comment_id': comment_id
        })

        return comment_id

    def get_comments(self, idea_id: int) -> List[IdeaComment]:
        """
        Get all comments for an idea.

        Args:
            idea_id: ID of idea

        Returns:
            List of IdeaComment objects
        """
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.execute("""
                SELECT * FROM idea_comments
                WHERE idea_id = ?
                ORDER BY created_at ASC
            """, (idea_id,))

            rows = cursor.fetchall()
            return [IdeaComment.from_dict(dict(row)) for row in rows]

    def vote(self, idea_id: int, delta: int = 1) -> int:
        """
        Vote on an idea (increment or decrement votes).

        Args:
            idea_id: ID of idea to vote on
            delta: Vote change (+1 for upvote, -1 for downvote)

        Returns:
            New vote count

        Raises:
            ValueError: If idea doesn't exist
        """
        idea = self.get_idea(idea_id)
        if not idea:
            raise ValueError(f"Idea {idea_id} not found")

        new_votes = max(0, idea.votes + delta)  # Don't go negative

        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                "UPDATE ideas SET votes = ?, updated_at = ? WHERE id = ?",
                (new_votes, datetime.now().isoformat(), idea_id)
            )
            conn.commit()

        # Emit vote event
        self._emit_event('idea.voted', {
            'idea_id': idea_id,
            'delta': delta,
            'new_votes': new_votes
        })

        return new_votes

    # =========================================================================
    # Session 3: P1 & P4 Integration
    # =========================================================================

    def add_idea_smart(
        self,
        title: str,
        description: str = "",
        context: str = "",
        status: str = "inbox",
        priority: str = "medium",
        type_val: Optional[str] = None,
        user_tags: Optional[List[str]] = None,
        project: Optional[str] = None,
        auto_classify: bool = True,
        check_duplicates: bool = True
    ) -> Tuple[int, Dict[str, Any]]:
        """
        Add idea with auto-classification (P1) and duplicate detection (P4).

        Args:
            title: Idea title
            description: Idea description
            context: Additional context
            status: Initial status (default: inbox)
            priority: Priority level (default: medium)
            type_val: Idea type (if None, will auto-classify)
            user_tags: User-provided tags (will merge with auto-suggested)
            project: Link to PROJECT-INDEX project
            auto_classify: Use P1 to auto-classify
            check_duplicates: Use P4 to check duplicates

        Returns:
            (idea_id, metadata) tuple where metadata contains:
            {
                'classification': {...},  # P1 results
                'duplicates': [...],      # P4 results
                'warnings': [...]         # Any warnings
            }
        """
        metadata = {
            'classification': None,
            'duplicates': [],
            'warnings': []
        }

        user_tags = user_tags or []

        # P4: Check for duplicates FIRST (doesn't need PROJECT-INDEX)
        if check_duplicates:
            duplicates = self.check_duplicates(title, description)
            metadata['duplicates'] = duplicates

            if duplicates:
                metadata['warnings'].append(
                    f"Found {len(duplicates)} similar idea(s)"
                )

        # P1: Auto-classify
        classification = None
        if auto_classify and self.classifier:
            classification = self.classifier.classify(title, description, context)
            metadata['classification'] = classification

        # Merge user-provided values with classification results
        # User values take precedence
        final_type = type_val if type_val else (classification.get('type') if classification else None)
        final_complexity = classification.get('complexity') if classification else None

        # Merge tags: user tags + auto-suggested tags (deduplicated)
        auto_tags = classification.get('tags', []) if classification else []
        final_tags = list(set(user_tags + auto_tags))  # Deduplicate

        # Use classification project if no user project specified
        final_project = project if project else (classification.get('project') if classification else None)

        # Create idea with merged values
        idea = Idea(
            title=title,
            description=description,
            context=context,
            status=status,
            priority=priority,
            type=final_type,
            complexity=final_complexity,
            tags=final_tags,
            project=final_project
        )

        # Add to database
        idea_id = self.add_idea(idea)

        return idea_id, metadata

    def check_duplicates(
        self,
        title: str,
        description: str = "",
        threshold: Optional[float] = None
    ) -> List[Dict[str, Any]]:
        """
        Check for duplicate/similar ideas using FTS5 search (P4).

        Args:
            title: Idea title to check
            description: Idea description
            threshold: Similarity threshold (0.0-1.0). If None, uses config.yaml threshold

        Returns:
            List of similar ideas with similarity scores
        """
        # Use config threshold if not specified
        if threshold is None:
            threshold = self.config.get('duplicate_detection', {}).get('threshold', 0.25)
        # Search for similar ideas
        query = f"{title} {description}".strip()
        similar_ideas = self.search_ideas(query, limit=5)

        duplicates = []
        for idea in similar_ideas:
            # Calculate simple similarity score
            # In production, would use proper semantic similarity
            score = self._calculate_similarity(
                query.lower(),
                f"{idea.title} {idea.description}".lower()
            )

            if score >= threshold:
                duplicates.append({
                    'id': idea.id,
                    'title': idea.title,
                    'similarity': score,
                    'status': idea.status
                })

        return duplicates

    def _calculate_similarity(self, text1: str, text2: str) -> float:
        """
        Calculate Jaccard similarity between two texts.

        Similar to P4's approach for PROJECT-INDEX.
        """
        # Tokenize
        words1 = set(text1.split())
        words2 = set(text2.split())

        # Jaccard similarity
        intersection = len(words1 & words2)
        union = len(words1 | words2)

        return intersection / union if union > 0 else 0.0

    def promote_to_project(self, idea_id: int) -> Optional[str]:
        """
        Promote an idea to a full CCC project (Session 3.3).

        This creates a new entry in PROJECT-INDEX and marks the idea as promoted.

        Args:
            idea_id: ID of idea to promote

        Returns:
            Project name if successful, None otherwise
        """
        if not self.index:
            raise RuntimeError("PROJECT-INDEX not available")

        idea = self.get_idea(idea_id)
        if not idea:
            raise ValueError(f"Idea {idea_id} not found")

        # Create project name from idea title
        project_name = idea.title.lower().replace(' ', '-')[:50]

        # Determine project type from idea type/complexity
        if idea.complexity in ['epic', 'large']:
            project_type = 'user_project'
        elif idea.type == 'feature':
            project_type = 'productivity_tool'
        elif idea.type == 'bug':
            project_type = 'core_module'  # Bug fixes often in core
        else:
            project_type = 'user_project'

        try:
            # Add to PROJECT-INDEX
            from core.protocols.project_index import System

            system = System(
                name=project_name,
                type=project_type,
                purpose=idea.description or idea.title,
                location=f"projects/{project_name}/",
                dependencies=[],
                status='active',
                created_date=datetime.now().strftime('%Y-%m-%d')
            )

            system_id = self.index.add_system(system)

            # Update idea to mark as promoted
            self.update_idea(
                idea_id,
                status='done',
                context=f"{idea.context}\n\nPromoted to project: {project_name}"
            )

            # Emit promotion event
            self._emit_event('idea.promoted', {
                'idea_id': idea_id,
                'project_name': project_name,
                'system_id': system_id
            })

            return project_name

        except Exception as e:
            raise RuntimeError(f"Failed to promote idea: {e}")

    def restore_from_backup(self, backup_file: str, clear_existing: bool = False) -> Dict[str, Any]:
        """
        Restore ideas database from markdown backup.

        Args:
            backup_file: Path to backup markdown file
            clear_existing: If True, clear existing ideas before restoring

        Returns:
            Dictionary with restore statistics:
            {
                'restored': int,      # Number of ideas restored
                'skipped': int,       # Number of ideas skipped (duplicates)
                'errors': List[str],  # Any errors encountered
                'cleared': bool       # Whether existing data was cleared
            }
        """
        backup_path = Path(backup_file)
        if not backup_path.exists():
            raise FileNotFoundError(f"Backup file not found: {backup_file}")

        stats = {
            'restored': 0,
            'skipped': 0,
            'errors': [],
            'cleared': clear_existing
        }

        # Read backup file
        try:
            content = backup_path.read_text(encoding='utf-8')
        except Exception as e:
            raise RuntimeError(f"Failed to read backup file: {e}")

        # Clear existing ideas if requested
        if clear_existing:
            with sqlite3.connect(self.db_path) as conn:
                conn.execute("DELETE FROM ideas")
                conn.execute("DELETE FROM idea_comments")
                conn.execute("DELETE FROM ideas_fts")
                conn.commit()

        # Parse ideas from backup (JSON blocks)
        import re
        json_pattern = r'## IDEA #\d+\s+```json\s+({.*?})\s+```'
        matches = re.finditer(json_pattern, content, re.DOTALL)

        for match in matches:
            try:
                idea_json = match.group(1)
                # Parse JSON (handle escaped characters)
                idea_data = json.loads(idea_json)

                # Check if idea already exists (by ID)
                existing = self.get_idea(idea_data['id'])
                if existing and not clear_existing:
                    stats['skipped'] += 1
                    continue

                # Insert idea directly into database (preserving ID and timestamps)
                with sqlite3.connect(self.db_path) as conn:
                    # Convert tags list to JSON string
                    tags_json = json.dumps(idea_data.get('tags', []))

                    conn.execute("""
                        INSERT OR REPLACE INTO ideas (
                            id, title, description, context, status, priority,
                            type, complexity, tags, project, votes,
                            created_at, updated_at, completed_at
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """, (
                        idea_data['id'],
                        idea_data['title'],
                        idea_data.get('description', ''),
                        idea_data.get('context', ''),
                        idea_data['status'],
                        idea_data['priority'],
                        idea_data.get('type') or None,
                        idea_data.get('complexity') or None,
                        tags_json,
                        idea_data.get('project') or None,
                        idea_data.get('votes', 0),
                        idea_data['created_at'],
                        idea_data['updated_at'],
                        idea_data.get('completed_at') or None
                    ))

                    # Update FTS index
                    conn.execute("""
                        INSERT OR REPLACE INTO ideas_fts (rowid, title, description, context, tags)
                        VALUES (?, ?, ?, ?, ?)
                    """, (
                        idea_data['id'],
                        idea_data['title'],
                        idea_data.get('description', ''),
                        idea_data.get('context', ''),
                        ' '.join(idea_data.get('tags', []))
                    ))

                    conn.commit()

                stats['restored'] += 1

            except Exception as e:
                error_msg = f"Failed to restore idea from backup: {str(e)}"
                stats['errors'].append(error_msg)
                continue

        # Emit restore event
        self._emit_event('ideas.restored', {
            'backup_file': str(backup_file),
            'restored': stats['restored'],
            'skipped': stats['skipped'],
            'errors_count': len(stats['errors']),
            'cleared_existing': clear_existing
        })

        return stats


# Singleton for easy access
_idea_manager = None


def get_idea_manager() -> IdeaManager:
    """Get the global IdeaManager instance."""
    global _idea_manager
    if _idea_manager is None:
        _idea_manager = IdeaManager()
    return _idea_manager
