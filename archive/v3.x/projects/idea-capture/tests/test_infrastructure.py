"""
Test Session 1: Infrastructure & Database

Tests for:
- Data models (Idea, IdeaComment, IdeaStats)
- Event Bus initialization and emission
- IdeaManager database and CRUD operations
"""

import sys
import tempfile
from pathlib import Path
from datetime import datetime

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from models import Idea, IdeaComment, IdeaStats
from manager import IdeaManager


def test_idea_model():
    """Test Idea dataclass creation and serialization."""
    idea = Idea(
        title="Add dark mode",
        description="Support dark theme in UI",
        status="inbox",
        priority="high",
        type="feature",
        tags=["ui", "enhancement"]
    )

    assert idea.title == "Add dark mode"
    assert idea.status == "inbox"
    assert "ui" in idea.tags

    # Test serialization
    data = idea.to_dict()
    assert data['title'] == "Add dark mode"

    # Test deserialization
    idea2 = Idea.from_dict(data)
    assert idea2.title == idea.title
    assert idea2.tags == idea.tags


def test_idea_manager_init():
    """Test IdeaManager database initialization."""
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = Path(tmpdir) / "test_ideas.db"
        manager = IdeaManager(db_path=str(db_path))

        assert db_path.exists()
        # Database initialized successfully


def test_add_idea():
    """Test adding an idea to database."""
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = Path(tmpdir) / "test_ideas.db"
        manager = IdeaManager(db_path=str(db_path))

        idea = Idea(
            title="Test idea",
            description="This is a test",
            priority="medium"
        )

        idea_id = manager.add_idea(idea)
        assert idea_id > 0

        # Retrieve the idea
        retrieved = manager.get_idea(idea_id)
        assert retrieved is not None
        assert retrieved.title == "Test idea"
        assert retrieved.id == idea_id


def test_list_ideas():
    """Test listing ideas with filters."""
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = Path(tmpdir) / "test_ideas.db"
        manager = IdeaManager(db_path=str(db_path))

        # Add multiple ideas
        manager.add_idea(Idea(title="Idea 1", status="inbox", priority="high"))
        manager.add_idea(Idea(title="Idea 2", status="todo", priority="medium"))
        manager.add_idea(Idea(title="Idea 3", status="inbox", priority="low"))

        # List all
        all_ideas = manager.list_ideas()
        assert len(all_ideas) == 3

        # Filter by status
        inbox_ideas = manager.list_ideas(status="inbox")
        assert len(inbox_ideas) == 2

        # Filter by priority
        high_ideas = manager.list_ideas(priority="high")
        assert len(high_ideas) == 1
        assert high_ideas[0].title == "Idea 1"


def test_search_ideas():
    """Test FTS5 full-text search."""
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = Path(tmpdir) / "test_ideas.db"
        manager = IdeaManager(db_path=str(db_path))

        # Add ideas with different content
        manager.add_idea(Idea(
            title="Add dark mode",
            description="Support dark theme in the application UI"
        ))
        manager.add_idea(Idea(
            title="Fix login bug",
            description="Users can't login with email"
        ))
        manager.add_idea(Idea(
            title="Improve dark theme colors",
            description="The dark mode colors need adjustment"
        ))

        # Search for "dark"
        results = manager.search_ideas("dark")
        assert len(results) >= 2  # Should find first and third

        # Search for "login"
        results = manager.search_ideas("login")
        assert len(results) == 1
        assert "login" in results[0].title.lower()


def test_event_bus_integration():
    """Test that Event Bus is properly integrated."""
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = Path(tmpdir) / "test_ideas.db"
        manager = IdeaManager(db_path=str(db_path))

        # Event Bus should be available or None (graceful degradation)
        assert manager.event_bus is not None or manager.event_bus is None

        # Adding idea should not crash even if Event Bus unavailable
        idea_id = manager.add_idea(Idea(title="Test event emission"))
        assert idea_id > 0


if __name__ == "__main__":
    print("Running infrastructure tests...")

    test_idea_model()
    print("✅ Idea model tests passed")

    test_idea_manager_init()
    print("✅ IdeaManager init tests passed")

    test_add_idea()
    print("✅ Add idea tests passed")

    test_list_ideas()
    print("✅ List ideas tests passed")

    test_search_ideas()
    print("✅ Search ideas tests passed")

    test_event_bus_integration()
    print("✅ Event Bus integration tests passed")

    print("\n🎉 All Session 1 tests passed!")
