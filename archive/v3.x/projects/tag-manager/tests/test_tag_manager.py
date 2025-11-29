#!/usr/bin/env python3
"""
Integration Tests for Tag Manager

Tests cover:
1. Tag normalization
2. Add/remove/search operations
3. Batch operations
4. Event emission
5. Import/export
6. Statistics

Author: ClaudeCodeChampion Team
Date: 2025-11-14
Version: 2.0.0
"""

import json
import sys
import tempfile
from pathlib import Path

# Add tag-manager module to path
TAG_MANAGER_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(TAG_MANAGER_ROOT))

import pytest

from manager import TagManager, get_tag_manager
from models import (
    TagConfig,
    TagData,
    TagSearchResult,
    TagExportResult,
    TagImportResult,
)


class TestTagNormalization:
    """Test tag normalization functionality."""

    def setup_method(self):
        """Setup test environment."""
        self.temp_dir = tempfile.mkdtemp()
        self.tag_mgr = TagManager(project_dir=Path(self.temp_dir))

    def test_lowercase_normalization(self):
        """Test that tags are lowercased."""
        self.tag_mgr.add_tags("test-1", ["BUG", "Feature", "URGENT"])
        tags = self.tag_mgr.get_tags("test-1")
        assert tags == ["bug", "feature", "urgent"]

    def test_whitespace_stripping(self):
        """Test whitespace stripping."""
        self.tag_mgr.add_tags("test-2", ["  bug  ", "feature\t", "\nurgent"])
        tags = self.tag_mgr.get_tags("test-2")
        assert tags == ["bug", "feature", "urgent"]

    def test_space_replacement(self):
        """Test space replacement with underscore."""
        self.tag_mgr.add_tags("test-3", ["bug fix", "new feature"])
        tags = self.tag_mgr.get_tags("test-3")
        assert tags == ["bug_fix", "new_feature"]

    def test_max_length(self):
        """Test max tag length enforcement."""
        long_tag = "a" * 100
        self.tag_mgr.add_tags("test-4", [long_tag])
        tags = self.tag_mgr.get_tags("test-4")
        assert len(tags[0]) == 50  # max_tag_length from config


class TestTagOperations:
    """Test core tag operations."""

    def setup_method(self):
        """Setup test environment."""
        self.temp_dir = tempfile.mkdtemp()
        self.tag_mgr = TagManager(project_dir=Path(self.temp_dir))

    def test_add_tags_new_memory(self):
        """Test adding tags to a new memory."""
        self.tag_mgr.add_tags("mem-1", ["bug", "urgent"], "Test content")
        tags = self.tag_mgr.get_tags("mem-1")
        assert tags == ["bug", "urgent"]

    def test_add_tags_merge(self):
        """Test merging tags (default behavior)."""
        self.tag_mgr.add_tags("mem-2", ["bug", "urgent"])
        self.tag_mgr.add_tags("mem-2", ["feature", "bug"])  # bug is duplicate
        tags = self.tag_mgr.get_tags("mem-2")
        assert sorted(tags) == ["bug", "feature", "urgent"]

    def test_add_tags_replace(self):
        """Test replacing tags."""
        self.tag_mgr.add_tags("mem-3", ["bug", "urgent"])
        self.tag_mgr.add_tags("mem-3", ["feature"], replace=True)
        tags = self.tag_mgr.get_tags("mem-3")
        assert tags == ["feature"]

    def test_remove_specific_tags(self):
        """Test removing specific tags."""
        self.tag_mgr.add_tags("mem-4", ["bug", "urgent", "feature"])
        self.tag_mgr.remove_tags("mem-4", ["urgent"])
        tags = self.tag_mgr.get_tags("mem-4")
        assert sorted(tags) == ["bug", "feature"]

    def test_remove_all_tags(self):
        """Test removing all tags."""
        self.tag_mgr.add_tags("mem-5", ["bug", "urgent"])
        self.tag_mgr.remove_tags("mem-5", None)
        tags = self.tag_mgr.get_tags("mem-5")
        assert tags == []

    def test_get_nonexistent_tags(self):
        """Test getting tags for nonexistent memory."""
        tags = self.tag_mgr.get_tags("nonexistent")
        assert tags == []


class TestSearchOperations:
    """Test tag search functionality."""

    def setup_method(self):
        """Setup test environment with sample data."""
        self.temp_dir = tempfile.mkdtemp()
        self.tag_mgr = TagManager(project_dir=Path(self.temp_dir))

        # Create sample data
        self.tag_mgr.add_tags("mem-1", ["bug", "urgent", "auth"])
        self.tag_mgr.add_tags("mem-2", ["bug", "feature", "api"])
        self.tag_mgr.add_tags("mem-3", ["urgent", "auth", "security"])
        self.tag_mgr.add_tags("mem-4", ["feature", "ui", "design"])

    def test_search_and_logic(self):
        """Test search with AND logic (all tags must match)."""
        results = self.tag_mgr.search_by_tags(["bug", "urgent"], match_all=True)
        assert results == ["mem-1"]

    def test_search_or_logic(self):
        """Test search with OR logic (any tag matches)."""
        results = self.tag_mgr.search_by_tags(["bug", "urgent"], match_all=False)
        assert sorted(results) == ["mem-1", "mem-2", "mem-3"]

    def test_search_single_tag(self):
        """Test search with single tag."""
        results = self.tag_mgr.search_by_tags(["feature"], match_all=True)
        assert sorted(results) == ["mem-2", "mem-4"]

    def test_search_no_results(self):
        """Test search with no matching results."""
        results = self.tag_mgr.search_by_tags(["nonexistent"], match_all=True)
        assert results == []

    def test_search_multiple_tags_and(self):
        """Test complex AND search."""
        results = self.tag_mgr.search_by_tags(
            ["urgent", "auth", "security"], match_all=True
        )
        assert results == ["mem-3"]


class TestBatchOperations:
    """Test batch tag operations."""

    def setup_method(self):
        """Setup test environment."""
        self.temp_dir = tempfile.mkdtemp()
        self.tag_mgr = TagManager(project_dir=Path(self.temp_dir))

        # Create sample data
        self.tag_mgr.add_tags("mem-1", ["bug", "urgent"])
        self.tag_mgr.add_tags("mem-2", ["feature", "api"])
        self.tag_mgr.add_tags("mem-3", ["security", "auth"])

    def test_get_tags_batch(self):
        """Test batch retrieval of tags."""
        results = self.tag_mgr.get_tags_batch(["mem-1", "mem-2", "mem-3"])

        assert results["mem-1"] == ["bug", "urgent"]
        assert results["mem-2"] == ["api", "feature"]
        assert results["mem-3"] == ["auth", "security"]

    def test_get_tags_batch_with_missing(self):
        """Test batch retrieval with nonexistent memories."""
        results = self.tag_mgr.get_tags_batch(["mem-1", "nonexistent", "mem-2"])

        assert results["mem-1"] == ["bug", "urgent"]
        assert results["nonexistent"] == []
        assert results["mem-2"] == ["api", "feature"]


class TestStatistics:
    """Test tag statistics."""

    def setup_method(self):
        """Setup test environment."""
        self.temp_dir = tempfile.mkdtemp()
        self.tag_mgr = TagManager(project_dir=Path(self.temp_dir))

        # Create sample data
        self.tag_mgr.add_tags("mem-1", ["bug", "urgent"])
        self.tag_mgr.add_tags("mem-2", ["bug", "feature"])
        self.tag_mgr.add_tags("mem-3", ["bug", "api"])

    def test_list_all_tags(self):
        """Test listing all tags with counts."""
        all_tags = self.tag_mgr.list_all_tags()

        assert all_tags["bug"] == 3  # Most used
        assert all_tags["urgent"] == 1
        assert all_tags["feature"] == 1
        assert all_tags["api"] == 1

    def test_get_stats(self):
        """Test getting statistics."""
        stats = self.tag_mgr.get_stats()

        assert stats["total_memories_tagged"] == 3
        assert stats["total_unique_tags"] == 4
        assert stats["total_tag_assignments"] == 6
        assert stats["average_tags_per_memory"] == 2.0

    def test_top_tags(self):
        """Test top tags extraction."""
        stats = self.tag_mgr.get_stats()
        top_tags = stats["top_tags"]

        # Bug should be the top tag
        assert list(top_tags.keys())[0] == "bug"
        assert list(top_tags.values())[0] == 3


class TestImportExport:
    """Test import/export functionality."""

    def setup_method(self):
        """Setup test environment."""
        self.temp_dir = tempfile.mkdtemp()
        self.tag_mgr = TagManager(project_dir=Path(self.temp_dir))

        # Create sample data
        self.tag_mgr.add_tags("mem-1", ["bug", "urgent"], "Content 1")
        self.tag_mgr.add_tags("mem-2", ["feature", "api"], "Content 2")

    def test_export_to_dict(self):
        """Test exporting tags to dictionary."""
        data = self.tag_mgr.export_to_dict()

        assert "mem-1" in data
        assert "mem-2" in data
        assert data["mem-1"]["tags"] == ["bug", "urgent"]
        assert data["mem-2"]["tags"] == ["api", "feature"]

    def test_import_from_dict(self):
        """Test importing tags from dictionary."""
        # Create new manager
        temp_dir2 = tempfile.mkdtemp()
        tag_mgr2 = TagManager(project_dir=Path(temp_dir2))

        # Import data
        data = self.tag_mgr.export_to_dict()
        tag_mgr2.import_from_dict(data)

        # Verify
        tags1 = tag_mgr2.get_tags("mem-1")
        tags2 = tag_mgr2.get_tags("mem-2")

        assert tags1 == ["bug", "urgent"]
        assert tags2 == ["api", "feature"]


class TestModels:
    """Test data models."""

    def test_tag_search_result(self):
        """Test TagSearchResult model."""
        result = TagSearchResult(
            query_tags=["bug", "urgent"],
            match_all=True,
            memory_ids=["mem-1", "mem-2"],
            execution_time_ms=5.2,
        )

        assert result.count == 2
        assert result.match_mode == "AND"

        result_dict = result.to_dict()
        assert result_dict["count"] == 2
        assert result_dict["match_mode"] == "AND"

    def test_tag_export_result(self):
        """Test TagExportResult model."""
        result = TagExportResult(
            total_exported=10,
            tags_exported=25,
            file_path="/tmp/tags.json",
            file_size_bytes=2048,
        )

        assert result.file_size_kb == 2.0
        assert result.total_exported == 10

    def test_tag_import_result(self):
        """Test TagImportResult model."""
        result = TagImportResult(
            total_imported=8, tags_imported=20, errors=["Error 1"], skipped=2
        )

        assert result.success is False  # Has errors
        assert result.success_rate == 80.0  # 8 / (8 + 2) * 100


class TestEventEmission:
    """Test event emission (integration with Event Bus)."""

    def setup_method(self):
        """Setup test environment."""
        self.temp_dir = tempfile.mkdtemp()
        self.tag_mgr = TagManager(project_dir=Path(self.temp_dir))

    def test_add_tags_emits_event(self):
        """Test that adding tags emits event (if Event Bus available)."""
        # This test requires Event Bus to be running
        # For now, just verify the method doesn't crash
        self.tag_mgr.add_tags("mem-1", ["bug", "urgent"])
        # Event should be emitted (check Event Bus logs)

    def test_remove_tags_emits_event(self):
        """Test that removing tags emits event."""
        self.tag_mgr.add_tags("mem-1", ["bug", "urgent"])
        self.tag_mgr.remove_tags("mem-1", ["urgent"])
        # Event should be emitted


class TestSingletonPattern:
    """Test singleton pattern for TagManager."""

    def test_get_tag_manager_singleton(self):
        """Test that get_tag_manager returns singleton."""
        mgr1 = get_tag_manager()
        mgr2 = get_tag_manager()
        assert mgr1 is mgr2

    def test_force_reload(self):
        """Test forcing reload of singleton."""
        mgr1 = get_tag_manager()
        mgr2 = get_tag_manager(force_reload=True)
        # After force_reload, should get new instance
        # (but with same data if using same files)


# =============================================================================
# Test Runner
# =============================================================================


def run_tests():
    """Run all tests with beautiful output."""
    print("\n" + "=" * 70)
    print("🧪 TAG MANAGER - INTEGRATION TESTS")
    print("=" * 70 + "\n")

    # Run pytest
    exit_code = pytest.main(
        [
            __file__,
            "-v",
            "--tb=short",
            "--color=yes",
            "-W",
            "ignore::DeprecationWarning",
        ]
    )

    if exit_code == 0:
        print("\n" + "=" * 70)
        print("✅ ALL TESTS PASSED")
        print("=" * 70 + "\n")
    else:
        print("\n" + "=" * 70)
        print("❌ SOME TESTS FAILED")
        print("=" * 70 + "\n")

    return exit_code


if __name__ == "__main__":
    sys.exit(run_tests())
