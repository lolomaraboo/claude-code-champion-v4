"""
Test Session 2: Core Logic & CLI

Tests for:
- Complete IdeaManager methods (update, delete, stats, comments, vote)
- Standalone CLI functionality
"""

import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from models import Idea
from manager import IdeaManager


def test_update_idea():
    """Test updating an idea."""
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = Path(tmpdir) / "test_ideas.db"
        manager = IdeaManager(db_path=str(db_path))

        # Create idea
        idea_id = manager.add_idea(Idea(title="Original title", priority="low"))

        # Update it
        success = manager.update_idea(idea_id, title="Updated title", priority="high")
        assert success

        # Verify update
        updated = manager.get_idea(idea_id)
        assert updated.title == "Updated title"
        assert updated.priority == "high"


def test_delete_idea_soft():
    """Test soft delete (archive)."""
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = Path(tmpdir) / "test_ideas.db"
        manager = IdeaManager(db_path=str(db_path))

        idea_id = manager.add_idea(Idea(title="To delete"))

        # Soft delete
        success = manager.delete_idea(idea_id, hard=False)
        assert success

        # Still exists but archived
        idea = manager.get_idea(idea_id)
        assert idea is not None
        assert idea.status == "archived"


def test_get_stats():
    """Test statistics generation."""
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = Path(tmpdir) / "test_ideas.db"
        manager = IdeaManager(db_path=str(db_path))

        # Add multiple ideas
        manager.add_idea(Idea(title="Idea 1", status="inbox", priority="high"))
        manager.add_idea(Idea(title="Idea 2", status="todo", priority="medium"))
        manager.add_idea(Idea(title="Idea 3", status="done", priority="low"))

        stats = manager.get_stats()

        assert stats.total == 3
        assert stats.by_status["inbox"] == 1
        assert stats.by_status["todo"] == 1
        assert stats.by_status["done"] == 1
        assert stats.by_priority["high"] == 1


def test_add_comment():
    """Test adding comments to ideas."""
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = Path(tmpdir) / "test_ideas.db"
        manager = IdeaManager(db_path=str(db_path))

        idea_id = manager.add_idea(Idea(title="Idea with comments"))

        # Add comment
        comment_id = manager.add_comment(idea_id, "This is a great idea!")
        assert comment_id > 0

        # Get comments
        comments = manager.get_comments(idea_id)
        assert len(comments) == 1
        assert comments[0].content == "This is a great idea!"


def test_vote():
    """Test voting on ideas."""
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = Path(tmpdir) / "test_ideas.db"
        manager = IdeaManager(db_path=str(db_path))

        idea_id = manager.add_idea(Idea(title="Votable idea"))

        # Upvote
        new_votes = manager.vote(idea_id, delta=1)
        assert new_votes == 1

        # Upvote again
        new_votes = manager.vote(idea_id, delta=1)
        assert new_votes == 2

        # Downvote
        new_votes = manager.vote(idea_id, delta=-1)
        assert new_votes == 1


def test_completion_tracking():
    """Test that completed_at is set when status changes to done."""
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = Path(tmpdir) / "test_ideas.db"
        manager = IdeaManager(db_path=str(db_path))

        idea_id = manager.add_idea(Idea(title="To complete", status="todo"))

        # Initially no completed_at
        idea = manager.get_idea(idea_id)
        assert idea.completed_at is None

        # Mark as done
        manager.update_idea(idea_id, status="done")

        # Now has completed_at
        idea = manager.get_idea(idea_id)
        assert idea.completed_at is not None


if __name__ == "__main__":
    print("Running Session 2 tests...")

    test_update_idea()
    print("✅ Update idea tests passed")

    test_delete_idea_soft()
    print("✅ Soft delete tests passed")

    test_get_stats()
    print("✅ Stats tests passed")

    test_add_comment()
    print("✅ Comment tests passed")

    test_vote()
    print("✅ Vote tests passed")

    test_completion_tracking()
    print("✅ Completion tracking tests passed")

    print("\n🎉 All Session 2 tests passed!")
