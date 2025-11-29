#!/usr/bin/env python3
"""
Tests for Protocol 5: Documentation Manager

Tests the doc_manager.py module which handles intelligent batch
documentation at end of sessions.

Author: ClaudeCodeChampion Team
Date: 2025-11-13
"""

import pytest
import tempfile
import shutil
from pathlib import Path
from datetime import datetime, timedelta
import sys

# Add parent to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from core.protocols.doc_manager import (
    DocumentationManager,
    SessionSummary,
    FileChange,
    TodoItem,
    CommitInfo,
    ChangelogEntry
)


# =============================================================================
# Fixtures
# =============================================================================

@pytest.fixture
def temp_ccc_root(tmp_path):
    """Create temporary CCC root with git repo"""
    ccc_root = tmp_path / "ClaudeCodeChampion"
    ccc_root.mkdir()

    # Initialize git repo
    import subprocess
    subprocess.run(['git', 'init'], cwd=ccc_root, capture_output=True)
    subprocess.run(['git', 'config', 'user.email', 'test@example.com'], cwd=ccc_root, capture_output=True)
    subprocess.run(['git', 'config', 'user.name', 'Test User'], cwd=ccc_root, capture_output=True)

    # Create some files
    (ccc_root / "test_file.py").write_text("# Test file\n")
    subprocess.run(['git', 'add', '.'], cwd=ccc_root, capture_output=True)
    subprocess.run(['git', 'commit', '-m', 'Initial commit'], cwd=ccc_root, capture_output=True)

    # Create protocol dirs
    (ccc_root / ".protocols" / "global").mkdir(parents=True)
    (ccc_root / "session-summaries").mkdir()

    return ccc_root


@pytest.fixture
def doc_manager(temp_ccc_root):
    """Create DocumentationManager instance"""
    return DocumentationManager(ccc_root=temp_ccc_root)


# =============================================================================
# Test Session Analysis
# =============================================================================

def test_analyze_session_basic(doc_manager):
    """Test basic session analysis"""
    summary = doc_manager.analyze_session()

    assert isinstance(summary, SessionSummary)
    assert isinstance(summary.date, str)
    assert isinstance(summary.duration, timedelta)
    assert isinstance(summary.files_changed, list)
    assert isinstance(summary.commits, list)
    assert isinstance(summary.has_unstaged_changes, bool)


def test_analyze_session_with_changes(temp_ccc_root, doc_manager):
    """Test session analysis with file changes"""
    import subprocess

    # Create a new file
    new_file = temp_ccc_root / "new_feature.py"
    new_file.write_text("def new_feature():\n    pass\n")

    subprocess.run(['git', 'add', '.'], cwd=temp_ccc_root, capture_output=True)
    subprocess.run(['git', 'commit', '-m', 'feat: Add new feature'], cwd=temp_ccc_root, capture_output=True)

    # Analyze
    summary = doc_manager.analyze_session()

    assert len(summary.commits) >= 1
    assert summary.commits[0].message == 'feat: Add new feature'


def test_get_total_lines_changed():
    """Test total lines calculation"""
    summary = SessionSummary(
        date="2025-11-13",
        duration=timedelta(hours=2),
        files_changed=[
            FileChange("file1.py", 10, 5, "modified"),
            FileChange("file2.py", 20, 3, "modified")
        ],
        todos_completed=[],
        commits=[],
        has_unstaged_changes=False
    )

    assert summary.get_total_lines_changed() == 38  # 10+5+20+3


def test_get_files_by_category():
    """Test files grouped by category"""
    summary = SessionSummary(
        date="2025-11-13",
        duration=timedelta(hours=2),
        files_changed=[
            FileChange("file1.py", 10, 5, "modified", category="Added"),
            FileChange("file2.py", 20, 3, "modified", category="Added"),
            FileChange("file3.py", 5, 10, "modified", category="Fixed")
        ],
        todos_completed=[],
        commits=[],
        has_unstaged_changes=False
    )

    by_category = summary.get_files_by_category()
    assert len(by_category["Added"]) == 2
    assert len(by_category["Fixed"]) == 1


# =============================================================================
# Test File Change Categorization
# =============================================================================

def test_categorize_change_added(doc_manager):
    """Test categorization of added files"""
    file_change = FileChange("new_file.py", 100, 0, "added")
    category = doc_manager._categorize_change(file_change)

    assert category == "Added"


def test_categorize_change_deleted(doc_manager):
    """Test categorization of deleted files"""
    file_change = FileChange("old_file.py", 0, 50, "deleted")
    category = doc_manager._categorize_change(file_change)

    assert category == "Removed"


def test_categorize_change_test_file(doc_manager):
    """Test categorization of test files"""
    file_change = FileChange("test_feature.py", 30, 10, "modified")
    category = doc_manager._categorize_change(file_change)

    assert category in ["Added", "Fixed"]  # Depends on ratio


def test_categorize_change_fix(doc_manager):
    """Test categorization of fix files"""
    file_change = FileChange("bugfix.py", 5, 5, "modified")
    category = doc_manager._categorize_change(file_change)

    assert category == "Fixed"


# =============================================================================
# Test CHANGELOG Generation
# =============================================================================

def test_generate_changelog_entry(doc_manager):
    """Test CHANGELOG entry generation"""
    summary = SessionSummary(
        date="2025-11-13",
        duration=timedelta(hours=2, minutes=30),
        files_changed=[
            FileChange("new_feature.py", 50, 0, "added", category="Added")
        ],
        todos_completed=[],
        commits=[
            CommitInfo("abc1234", "feat: Add feature", "Test User", "2025-11-13", 1)
        ],
        has_unstaged_changes=False
    )

    entry = doc_manager.generate_changelog_entry(summary)

    assert isinstance(entry, ChangelogEntry)
    assert entry.date == "2025-11-13"
    assert "Added" in entry.sections
    assert entry.commits_count == 1


def test_format_changelog_entry(doc_manager):
    """Test CHANGELOG entry formatting"""
    entry = ChangelogEntry(
        date="2025-11-13",
        sections={"Added": ["New feature"], "Fixed": ["Bug fix"]},
        session_duration="2h 30m",
        commits_count=2
    )

    formatted = doc_manager._format_changelog_entry(entry)

    assert "## [2025-11-13]" in formatted
    assert "Added" in formatted
    assert "Fixed" in formatted
    assert "2h 30m" in formatted


def test_write_changelog_entry(doc_manager, temp_ccc_root):
    """Test writing CHANGELOG entry to file"""
    entry = ChangelogEntry(
        date="2025-11-13",
        sections={"Added": ["Test feature"]},
        session_duration="1h",
        commits_count=1
    )

    changelog_path = doc_manager.write_changelog_entry(entry)

    assert changelog_path.exists()
    content = changelog_path.read_text()
    assert "2025-11-13" in content
    assert "Test feature" in content


# =============================================================================
# Test Session Summary
# =============================================================================

def test_create_session_summary(doc_manager, temp_ccc_root):
    """Test session summary creation"""
    summary = SessionSummary(
        date="2025-11-13",
        duration=timedelta(hours=3),
        files_changed=[FileChange("test.py", 10, 5, "modified", category="Changed")],
        todos_completed=[TodoItem("Complete task")],
        commits=[CommitInfo("abc123", "Test commit", "User", "2025-11-13", 1)],
        has_unstaged_changes=False
    )

    summary_path = doc_manager.create_session_summary(summary, topic="testing")

    assert summary_path.exists()
    content = summary_path.read_text()
    assert "Session Summary: 2025-11-13 - testing" in content
    assert "**Duration:** 3h 0m" in content


def test_format_session_summary(doc_manager):
    """Test session summary formatting"""
    summary = SessionSummary(
        date="2025-11-13",
        duration=timedelta(hours=2),
        files_changed=[FileChange("test.py", 10, 5, "modified", category="Changed")],
        todos_completed=[TodoItem("Task 1"), TodoItem("Task 2")],
        commits=[],
        has_unstaged_changes=False,
        strategic_changes=["New protocol"]
    )

    formatted = doc_manager._format_session_summary(summary, "test-topic")

    assert "Session Summary: 2025-11-13 - test-topic" in formatted
    assert "**Duration:** 2h 0m" in formatted
    assert "Strategic Changes" in formatted
    assert "New protocol" in formatted


# =============================================================================
# Test Commit Message Suggestion
# =============================================================================

def test_suggest_commit_message(doc_manager):
    """Test commit message suggestion"""
    summary = SessionSummary(
        date="2025-11-13",
        duration=timedelta(hours=1),
        files_changed=[
            FileChange("feature.py", 50, 10, "modified", category="Added")
        ],
        todos_completed=[],
        commits=[],
        has_unstaged_changes=True
    )

    message = doc_manager.suggest_commit_message(summary)

    assert isinstance(message, str)
    assert "feat:" in message or "fix:" in message or "chore:" in message
    assert "Claude Code" in message


def test_determine_commit_type_feat(doc_manager):
    """Test commit type determination - feat"""
    summary = SessionSummary(
        date="2025-11-13",
        duration=timedelta(hours=1),
        files_changed=[FileChange("new.py", 100, 0, "added", category="Added")],
        todos_completed=[],
        commits=[],
        has_unstaged_changes=False
    )

    commit_type = doc_manager._determine_commit_type(summary)
    assert commit_type == "feat"


def test_determine_commit_type_fix(doc_manager):
    """Test commit type determination - fix"""
    summary = SessionSummary(
        date="2025-11-13",
        duration=timedelta(hours=1),
        files_changed=[FileChange("bugfix.py", 10, 5, "modified", category="Fixed")],
        todos_completed=[],
        commits=[],
        has_unstaged_changes=False
    )

    commit_type = doc_manager._determine_commit_type(summary)
    assert commit_type == "fix"


# =============================================================================
# Test Triggers
# =============================================================================

def test_should_create_summary_many_files(doc_manager):
    """Test summary trigger - many files"""
    summary = SessionSummary(
        date="2025-11-13",
        duration=timedelta(hours=1),
        files_changed=[FileChange(f"file{i}.py", 10, 5, "modified") for i in range(6)],
        todos_completed=[],
        commits=[],
        has_unstaged_changes=False
    )

    assert doc_manager.should_create_session_summary(summary) is True


def test_should_create_summary_strategic(doc_manager):
    """Test summary trigger - strategic changes"""
    summary = SessionSummary(
        date="2025-11-13",
        duration=timedelta(minutes=30),
        files_changed=[],
        todos_completed=[],
        commits=[],
        has_unstaged_changes=False,
        strategic_changes=["New protocol implemented"]
    )

    assert doc_manager.should_create_session_summary(summary) is True


def test_should_create_summary_many_commits(doc_manager):
    """Test summary trigger - many commits"""
    summary = SessionSummary(
        date="2025-11-13",
        duration=timedelta(hours=1),
        files_changed=[],
        todos_completed=[],
        commits=[
            CommitInfo("abc", "msg1", "user", "date", 1),
            CommitInfo("def", "msg2", "user", "date", 1),
            CommitInfo("ghi", "msg3", "user", "date", 1)
        ],
        has_unstaged_changes=False
    )

    assert doc_manager.should_create_session_summary(summary) is True


def test_should_not_create_summary_small(doc_manager):
    """Test summary trigger - small session"""
    summary = SessionSummary(
        date="2025-11-13",
        duration=timedelta(minutes=30),
        files_changed=[FileChange("file.py", 5, 2, "modified")],
        todos_completed=[],
        commits=[],
        has_unstaged_changes=False
    )

    assert doc_manager.should_create_session_summary(summary) is False


# =============================================================================
# Test Utilities
# =============================================================================

def test_format_duration_hours(doc_manager):
    """Test duration formatting with hours"""
    duration = timedelta(hours=3, minutes=45)
    formatted = doc_manager._format_duration(duration)

    assert formatted == "3h 45m"


def test_format_duration_minutes_only(doc_manager):
    """Test duration formatting minutes only"""
    duration = timedelta(minutes=30)
    formatted = doc_manager._format_duration(duration)

    assert formatted == "30m"


def test_categorize_commit_message_feat(doc_manager):
    """Test commit message categorization - feat"""
    category = doc_manager._categorize_commit_message("feat: Add new feature")
    assert category == "Added"


def test_categorize_commit_message_fix(doc_manager):
    """Test commit message categorization - fix"""
    category = doc_manager._categorize_commit_message("fix: Bug in parser")
    assert category == "Fixed"


def test_categorize_commit_message_refactor(doc_manager):
    """Test commit message categorization - refactor"""
    category = doc_manager._categorize_commit_message("refactor: Update code structure")
    assert category == "Changed"


# =============================================================================
# Test mem0 Integration (mocked)
# =============================================================================

def test_log_documentation_event_no_mem0(doc_manager):
    """Test logging when mem0 not available"""
    summary = SessionSummary(
        date="2025-11-13",
        duration=timedelta(hours=1),
        files_changed=[],
        todos_completed=[],
        commits=[],
        has_unstaged_changes=False
    )

    # Temporarily disable mem0
    original_mem0 = doc_manager.mem0
    doc_manager.mem0 = None

    # Should return False when mem0 not available
    result = doc_manager.log_documentation_event("test_event", summary)
    assert result is False

    # Restore mem0
    doc_manager.mem0 = original_mem0


# =============================================================================
# Run Tests
# =============================================================================

if __name__ == "__main__":
    pytest.main([__file__, "-v"])
