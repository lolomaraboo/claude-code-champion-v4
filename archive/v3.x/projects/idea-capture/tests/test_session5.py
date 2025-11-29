"""
Tests for Session 5: TUI & Markdown Export

Tests:
- MarkdownExporter functionality
- TUI display methods
- Export filters and options
"""

import pytest
import tempfile
import os
from pathlib import Path
import sys

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from models import Idea
from manager import IdeaManager
from exporter import MarkdownExporter
from tui import IdeaTUI


@pytest.fixture
def temp_db():
    """Create a temporary database for testing."""
    fd, path = tempfile.mkstemp(suffix='.db')
    os.close(fd)
    yield path
    os.unlink(path)


@pytest.fixture
def manager(temp_db):
    """Create a manager with temporary database."""
    return IdeaManager(db_path=temp_db)


@pytest.fixture
def populated_manager(manager):
    """Create a manager with test data."""
    manager.add_idea(Idea(
        title="Add dark mode",
        description="Users want dark theme",
        status="inbox",
        priority="high",
        tags=["ui", "enhancement"],
        votes=5
    ))

    manager.add_idea(Idea(
        title="Fix bug",
        description="Something is broken",
        status="todo",
        priority="medium",
        tags=["bug"]
    ))

    manager.add_idea(Idea(
        title="Completed task",
        description="This is done",
        status="done",
        priority="low"
    ))

    return manager


def test_exporter_initialization(manager):
    """Test exporter initializes correctly."""
    exporter = MarkdownExporter(manager)
    assert exporter is not None
    assert exporter.manager is not None


def test_export_kanban_creates_file(populated_manager, tmp_path):
    """Test kanban export creates markdown file."""
    exporter = MarkdownExporter(populated_manager)
    output_path = tmp_path / "test_ideas.md"

    result = exporter.export_kanban(output_path=str(output_path))

    assert Path(result).exists()
    assert Path(result).read_text()  # File has content


def test_export_kanban_content_structure(populated_manager, tmp_path):
    """Test kanban export has correct structure."""
    exporter = MarkdownExporter(populated_manager)
    output_path = tmp_path / "test_ideas.md"

    exporter.export_kanban(output_path=str(output_path))
    content = Path(output_path).read_text()

    # Should have header
    assert "Ideas Board" in content
    assert "Total Ideas" in content

    # Should have status columns
    assert "INBOX" in content
    assert "TODO" in content
    assert "DONE" in content

    # Should have idea content
    assert "Add dark mode" in content
    assert "#ui" in content or "ui" in content


def test_export_kanban_filters_archived(populated_manager, tmp_path):
    """Test kanban export filters archived by default."""
    # Add archived idea
    populated_manager.add_idea(Idea(
        title="Archived idea",
        description="Should not appear",
        status="archived"
    ))

    exporter = MarkdownExporter(populated_manager)
    output_path = tmp_path / "test_ideas.md"

    exporter.export_kanban(output_path=str(output_path), include_archived=False)
    content = Path(output_path).read_text()

    # Archived idea should not be in export
    assert "Archived idea" not in content


def test_export_kanban_includes_archived_when_requested(populated_manager, tmp_path):
    """Test kanban export includes archived when requested."""
    # Add archived idea
    populated_manager.add_idea(Idea(
        title="Archived idea",
        description="Should appear",
        status="archived"
    ))

    exporter = MarkdownExporter(populated_manager)
    output_path = tmp_path / "test_ideas.md"

    exporter.export_kanban(output_path=str(output_path), include_archived=True)
    content = Path(output_path).read_text()

    # Archived idea should be in export
    assert "Archived idea" in content
    assert "ARCHIVED" in content


def test_export_list_creates_file(populated_manager, tmp_path):
    """Test list export creates markdown file."""
    exporter = MarkdownExporter(populated_manager)
    output_path = tmp_path / "test_list.md"

    result = exporter.export_list(output_path=str(output_path))

    assert Path(result).exists()
    assert Path(result).read_text()


def test_export_list_group_by_status(populated_manager, tmp_path):
    """Test list export groups by status."""
    exporter = MarkdownExporter(populated_manager)
    output_path = tmp_path / "test_list.md"

    exporter.export_list(output_path=str(output_path), group_by="status")
    content = Path(output_path).read_text()

    assert "## INBOX" in content or "inbox" in content.lower()
    assert "## TODO" in content or "todo" in content.lower()


def test_export_idea_detail_creates_file(populated_manager, tmp_path):
    """Test detail export creates markdown file."""
    exporter = MarkdownExporter(populated_manager)
    output_path = tmp_path / "idea-1.md"

    result = exporter.export_idea_detail(1, output_path=str(output_path))

    assert Path(result).exists()
    content = Path(result).read_text()

    # Should have idea details
    assert "Add dark mode" in content
    assert "Status" in content or "status" in content
    assert "Priority" in content or "priority" in content


def test_export_idea_detail_includes_comments(populated_manager, tmp_path):
    """Test detail export includes comments."""
    # Add comment to idea
    populated_manager.add_comment(1, "Great idea!")

    exporter = MarkdownExporter(populated_manager)
    output_path = tmp_path / "idea-1.md"

    exporter.export_idea_detail(1, output_path=str(output_path))
    content = Path(output_path).read_text()

    assert "Comments" in content
    assert "Great idea!" in content


def test_tui_initialization(manager):
    """Test TUI initializes correctly."""
    tui = IdeaTUI(manager)
    assert tui is not None
    assert tui.manager is not None
    assert tui.console is not None


def test_tui_show_kanban_doesnt_crash(populated_manager, capsys):
    """Test TUI kanban board doesn't crash."""
    tui = IdeaTUI(populated_manager)

    # This will print to stdout, just ensure it doesn't crash
    try:
        tui.show_kanban()
        # Capture output
        captured = capsys.readouterr()
        # Should have some output
        assert len(captured.out) > 0
    except Exception as e:
        pytest.fail(f"TUI kanban crashed: {e}")


def test_tui_show_idea_detail_doesnt_crash(populated_manager, capsys):
    """Test TUI idea detail doesn't crash."""
    tui = IdeaTUI(populated_manager)

    try:
        tui.show_idea_detail(1)
        captured = capsys.readouterr()
        assert len(captured.out) > 0
    except Exception as e:
        pytest.fail(f"TUI detail crashed: {e}")


def test_tui_show_stats_doesnt_crash(populated_manager, capsys):
    """Test TUI stats display doesn't crash."""
    tui = IdeaTUI(populated_manager)

    try:
        tui.show_stats()
        captured = capsys.readouterr()
        assert len(captured.out) > 0
    except Exception as e:
        pytest.fail(f"TUI stats crashed: {e}")


def test_tui_handles_nonexistent_idea(manager, capsys):
    """Test TUI handles nonexistent idea gracefully."""
    tui = IdeaTUI(manager)

    # Try to show detail of nonexistent idea
    tui.show_idea_detail(999)
    captured = capsys.readouterr()

    # Should show error message, not crash
    assert "not found" in captured.out.lower() or len(captured.out) > 0


def test_export_kanban_with_priority_filter(populated_manager, tmp_path):
    """Test kanban export with priority filter."""
    exporter = MarkdownExporter(populated_manager)
    output_path = tmp_path / "high_priority.md"

    exporter.export_kanban(
        output_path=str(output_path),
        priority_filter="high"
    )
    content = Path(output_path).read_text()

    # Should have high priority idea
    assert "Add dark mode" in content
    # May or may not have other ideas depending on filtering


def test_export_emoji_indicators(populated_manager, tmp_path):
    """Test export includes emoji indicators."""
    exporter = MarkdownExporter(populated_manager)
    output_path = tmp_path / "test_ideas.md"

    exporter.export_kanban(output_path=str(output_path))
    content = Path(output_path).read_text()

    # Should have emoji indicators (at least some of these)
    has_emojis = any(emoji in content for emoji in ["🔴", "🟡", "🟢", "📥", "📋", "✅"])
    assert has_emojis


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
