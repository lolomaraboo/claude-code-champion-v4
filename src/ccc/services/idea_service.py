"""
Idea Service - Business logic for ideas.

Clean service layer with dependency injection.
NO database access directly - uses repository.
"""

import logging
from datetime import datetime
from typing import List, Optional

from ccc.models.idea import Idea, IdeaComment, IdeaStats, VALID_STATUSES, VALID_PRIORITIES
from ccc.repositories.idea_repo import IdeaRepository

logger = logging.getLogger(__name__)


class IdeaService:
    """
    Business logic for idea management.

    Responsibilities:
    - Validation
    - Business rules
    - Orchestration
    - Event emission (optional)

    NO database access - delegates to repository!
    """

    def __init__(
        self,
        repository: IdeaRepository,
        event_bus: Optional[any] = None,  # EventBus, will type properly later
    ):
        """
        Initialize service with dependencies.

        Args:
            repository: IdeaRepository for data access
            event_bus: Optional EventBus for events
        """
        self.repo = repository
        self.event_bus = event_bus

    # ============================================================
    # CREATE operations
    # ============================================================

    def create_idea(
        self,
        title: str,
        description: str = "",
        status: str = "inbox",
        priority: str = "medium",
        **kwargs,
    ) -> Idea:
        """
        Create new idea with validation.

        Args:
            title: Idea title (required)
            description: Idea description
            status: Status (default: inbox)
            priority: Priority (default: medium)
            **kwargs: Additional Idea fields

        Returns:
            Created Idea with ID

        Raises:
            ValueError: If validation fails
        """
        # Validation
        if not title or len(title.strip()) < 3:
            raise ValueError("Title must be at least 3 characters")

        if status not in VALID_STATUSES:
            raise ValueError(f"Invalid status. Must be one of: {VALID_STATUSES}")

        if priority not in VALID_PRIORITIES:
            raise ValueError(f"Invalid priority. Must be one of: {VALID_PRIORITIES}")

        # Create Idea object
        idea = Idea(
            title=title.strip(),
            description=description.strip(),
            status=status,
            priority=priority,
            **kwargs,
        )

        # Save to database
        idea.id = self.repo.create(idea)

        # Emit event (if event bus available)
        self._emit_event("idea.created", {
            "idea_id": idea.id,
            "title": idea.title,
            "status": idea.status,
            "priority": idea.priority,
        })

        logger.info(f"Created idea #{idea.id}: {idea.title}")
        return idea

    # ============================================================
    # READ operations
    # ============================================================

    def get_idea(self, idea_id: int) -> Optional[Idea]:
        """
        Get idea by ID.

        Args:
            idea_id: Idea ID

        Returns:
            Idea or None if not found
        """
        return self.repo.get(idea_id)

    def list_ideas(
        self,
        status: Optional[str] = None,
        priority: Optional[str] = None,
        project: Optional[str] = None,
        limit: int = 100,
        offset: int = 0,
    ) -> List[Idea]:
        """
        List ideas with filters.

        Args:
            status: Filter by status
            priority: Filter by priority
            project: Filter by project
            limit: Max results
            offset: Pagination offset

        Returns:
            List of ideas
        """
        # Validation
        if status and status not in VALID_STATUSES:
            raise ValueError(f"Invalid status: {status}")

        if priority and priority not in VALID_PRIORITIES:
            raise ValueError(f"Invalid priority: {priority}")

        return self.repo.list_ideas(
            status=status,
            priority=priority,
            project=project,
            limit=limit,
            offset=offset,
        )

    def search_ideas(self, query: str, limit: int = 50) -> List[Idea]:
        """
        Search ideas using full-text search.

        Args:
            query: Search query
            limit: Max results

        Returns:
            List of matching ideas

        Raises:
            ValueError: If query is empty
        """
        if not query or len(query.strip()) < 2:
            raise ValueError("Search query must be at least 2 characters")

        return self.repo.search(query.strip(), limit=limit)

    def get_stats(self) -> IdeaStats:
        """Get idea statistics."""
        return self.repo.get_stats()

    # ============================================================
    # UPDATE operations
    # ============================================================

    def update_idea(
        self,
        idea_id: int,
        **updates,
    ) -> Optional[Idea]:
        """
        Update idea with validation.

        Args:
            idea_id: Idea ID
            **updates: Fields to update

        Returns:
            Updated Idea or None if not found

        Raises:
            ValueError: If validation fails
        """
        # Get existing idea
        idea = self.repo.get(idea_id)
        if not idea:
            return None

        # Validate updates
        if "status" in updates and updates["status"] not in VALID_STATUSES:
            raise ValueError(f"Invalid status: {updates['status']}")

        if "priority" in updates and updates["priority"] not in VALID_PRIORITIES:
            raise ValueError(f"Invalid priority: {updates['priority']}")

        if "title" in updates:
            title = updates["title"].strip()
            if not title or len(title) < 3:
                raise ValueError("Title must be at least 3 characters")
            updates["title"] = title

        # Apply updates
        for key, value in updates.items():
            if hasattr(idea, key):
                setattr(idea, key, value)

        # Mark as completed if status changed to done
        if updates.get("status") == "done" and not idea.completed_at:
            idea.completed_at = datetime.now().isoformat()

        # Save
        success = self.repo.update(idea)

        if success:
            # Emit event
            self._emit_event("idea.updated", {
                "idea_id": idea.id,
                "updates": list(updates.keys()),
            })

            logger.info(f"Updated idea #{idea.id}")
            return idea

        return None

    def change_status(self, idea_id: int, new_status: str) -> Optional[Idea]:
        """
        Change idea status.

        Args:
            idea_id: Idea ID
            new_status: New status

        Returns:
            Updated Idea or None if not found
        """
        return self.update_idea(idea_id, status=new_status)

    def change_priority(self, idea_id: int, new_priority: str) -> Optional[Idea]:
        """
        Change idea priority.

        Args:
            idea_id: Idea ID
            new_priority: New priority

        Returns:
            Updated Idea or None if not found
        """
        return self.update_idea(idea_id, priority=new_priority)

    def vote_idea(self, idea_id: int) -> Optional[Idea]:
        """
        Increment idea vote count.

        Args:
            idea_id: Idea ID

        Returns:
            Updated Idea or None if not found
        """
        idea = self.repo.get(idea_id)
        if not idea:
            return None

        idea.votes += 1
        self.repo.update(idea)

        self._emit_event("idea.voted", {"idea_id": idea.id, "votes": idea.votes})

        return idea

    # ============================================================
    # DELETE operations
    # ============================================================

    def delete_idea(self, idea_id: int) -> bool:
        """
        Delete idea.

        Args:
            idea_id: Idea ID

        Returns:
            True if deleted, False if not found
        """
        # Get idea before deletion (for event)
        idea = self.repo.get(idea_id)
        if not idea:
            return False

        # Delete
        success = self.repo.delete(idea_id)

        if success:
            self._emit_event("idea.deleted", {
                "idea_id": idea_id,
                "title": idea.title,
            })

            logger.info(f"Deleted idea #{idea_id}")

        return success

    # ============================================================
    # COMMENT operations
    # ============================================================

    def add_comment(
        self,
        idea_id: int,
        content: str,
        author: str = "user",
    ) -> Optional[IdeaComment]:
        """
        Add comment to idea.

        Args:
            idea_id: Idea ID
            content: Comment content
            author: Comment author

        Returns:
            Created comment or None if idea not found

        Raises:
            ValueError: If content is empty
        """
        # Validation
        if not content or len(content.strip()) < 1:
            raise ValueError("Comment content cannot be empty")

        # Check idea exists
        idea = self.repo.get(idea_id)
        if not idea:
            return None

        # Create comment
        comment = IdeaComment(
            idea_id=idea_id,
            content=content.strip(),
            author=author,
        )

        comment.id = self.repo.add_comment(comment)

        self._emit_event("comment.created", {
            "idea_id": idea_id,
            "comment_id": comment.id,
        })

        return comment

    def get_comments(self, idea_id: int) -> List[IdeaComment]:
        """
        Get all comments for an idea.

        Args:
            idea_id: Idea ID

        Returns:
            List of comments (empty if idea not found)
        """
        return self.repo.get_comments(idea_id)

    # ============================================================
    # BULK operations
    # ============================================================

    def bulk_update_status(self, idea_ids: List[int], new_status: str) -> int:
        """
        Update status for multiple ideas.

        Args:
            idea_ids: List of idea IDs
            new_status: New status

        Returns:
            Count of updated ideas

        Raises:
            ValueError: If status is invalid
        """
        if new_status not in VALID_STATUSES:
            raise ValueError(f"Invalid status: {new_status}")

        count = 0
        for idea_id in idea_ids:
            if self.change_status(idea_id, new_status):
                count += 1

        logger.info(f"Bulk updated {count}/{len(idea_ids)} ideas to status: {new_status}")
        return count

    def archive_completed(self) -> int:
        """
        Archive all completed ideas.

        Returns:
            Count of archived ideas
        """
        done_ideas = self.list_ideas(status="done", limit=1000)
        return self.bulk_update_status(
            [idea.id for idea in done_ideas if idea.id],
            "archived",
        )

    # ============================================================
    # HELPER methods
    # ============================================================

    def _emit_event(self, event_type: str, data: dict) -> None:
        """
        Emit event if event bus is available.

        Args:
            event_type: Type of event
            data: Event data
        """
        if self.event_bus:
            try:
                self.event_bus.emit(event_type, data)
            except Exception as e:
                # Log but don't fail - events are nice-to-have
                logger.warning(f"Failed to emit event {event_type}: {e}")
