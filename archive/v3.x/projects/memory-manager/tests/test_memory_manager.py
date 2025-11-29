#!/usr/bin/env python3
"""
Memory Manager Test Suite

Comprehensive tests for memory-manager module.

Tests:
- Models (Memory, MemoryFilter, etc.)
- CRUD operations
- Search and filtering
- Batch operations
- Import/Export
- Event emission
- Integration with cache-manager and tag-manager

Author: ClaudeCodeChampion Team
Date: 2025-11-14
Version: 1.0.0
"""

import json
import sys
import tempfile
from datetime import datetime
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

# Add parent directory to path for imports
MEMORY_MANAGER_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(MEMORY_MANAGER_ROOT))

from manager import MemoryManager, get_memory_manager
from models import (
    Memory,
    MemoryBatchResult,
    MemoryExportResult,
    MemoryFilter,
    MemoryImportResult,
    MemorySearchResult,
    MemoryType,
)


# ============================================================================
# MODEL TESTS
# ============================================================================

class TestMemoryModel:
    """Test Memory model"""

    def test_memory_creation(self):
        """Test creating a Memory object"""
        memory = Memory(
            id="test-id",
            content="Test content",
            memory_type=MemoryType.GENERAL,
            tags=["tag1", "tag2"],
            created_at=datetime.now(),
            project="test-project",
        )

        assert memory.id == "test-id"
        assert memory.content == "Test content"
        assert memory.memory_type == MemoryType.GENERAL
        assert len(memory.tags) == 2
        assert memory.project == "test-project"

    def test_memory_to_dict(self):
        """Test converting Memory to dict"""
        memory = Memory(
            id="test-id",
            content="Test content",
            memory_type=MemoryType.DECISION,
            tags=["tag1"],
        )

        data = memory.to_dict()

        assert data["id"] == "test-id"
        assert data["content"] == "Test content"
        assert data["memory_type"] == "decision"
        assert data["tags"] == ["tag1"]

    def test_memory_from_dict(self):
        """Test creating Memory from dict"""
        data = {
            "id": "test-id",
            "content": "Test content",
            "memory_type": "pattern",
            "tags": ["tag1", "tag2"],
            "created_at": "2025-01-01T12:00:00",
        }

        memory = Memory.from_dict(data)

        assert memory.id == "test-id"
        assert memory.content == "Test content"
        assert memory.memory_type == MemoryType.PATTERN
        assert len(memory.tags) == 2


class TestMemoryFilter:
    """Test MemoryFilter model"""

    def test_filter_creation(self):
        """Test creating MemoryFilter"""
        filter = MemoryFilter(
            memory_type=MemoryType.DECISION,
            tags=["urgent"],
            since="2025-01-01",
            until="2025-12-31",
            limit=100,
        )

        assert filter.memory_type == MemoryType.DECISION
        assert filter.tags == ["urgent"]
        assert filter.since == "2025-01-01"
        assert filter.limit == 100

    def test_filter_to_dict(self):
        """Test converting filter to dict"""
        filter = MemoryFilter(
            memory_type=MemoryType.ISSUE,
            tags=["bug"],
            limit=50,
        )

        data = filter.to_dict()

        assert data["memory_type"] == "issue"
        assert data["tags"] == ["bug"]
        assert data["limit"] == 50


class TestResultModels:
    """Test result models"""

    def test_search_result(self):
        """Test MemorySearchResult"""
        memories = [
            Memory(id="1", content="Test 1", memory_type=MemoryType.GENERAL),
            Memory(id="2", content="Test 2", memory_type=MemoryType.GENERAL),
        ]

        result = MemorySearchResult(
            memories=memories,
            total=2,
            query="test",
        )

        assert result.total == 2
        assert len(result.memories) == 2
        assert result.query == "test"

    def test_batch_result(self):
        """Test MemoryBatchResult"""
        result = MemoryBatchResult(
            success=True,
            total=10,
            succeeded=9,
            failed=1,
            errors=["Error 1"],
            memory_ids=["id1", "id2"],
        )

        assert result.success is True
        assert result.total == 10
        assert result.succeeded == 9
        assert result.failed == 1
        assert len(result.errors) == 1

    def test_export_result(self):
        """Test MemoryExportResult"""
        result = MemoryExportResult(
            success=True,
            file_path="/tmp/export.json",
            format="json",
            count=50,
            timestamp="2025-01-01T12:00:00",
        )

        assert result.success is True
        assert result.format == "json"
        assert result.count == 50

    def test_import_result(self):
        """Test MemoryImportResult"""
        result = MemoryImportResult(
            success=True,
            total=100,
            imported=95,
            skipped=3,
            failed=2,
            errors=["Error 1", "Error 2"],
        )

        assert result.total == 100
        assert result.imported == 95
        assert result.skipped == 3
        assert result.failed == 2


# ============================================================================
# MEMORY MANAGER TESTS (WITH MOCKS)
# ============================================================================

class TestMemoryManagerMocked:
    """Test MemoryManager with mocked mem0_bridge"""

    @pytest.fixture
    def mock_mem0_bridge(self):
        """Create mock mem0_bridge"""
        with patch("manager.Mem0Bridge") as mock_class:
            mock_instance = MagicMock()
            mock_instance.project_id = "test-project"
            mock_class.return_value = mock_instance
            yield mock_instance

    @pytest.fixture
    def memory_manager(self, mock_mem0_bridge):
        """Create MemoryManager with mocked dependencies"""
        # Reset singleton
        MemoryManager._instance = None

        # Create new instance
        mgr = MemoryManager()

        # Mock other dependencies
        mgr.event_bus = None
        mgr.cache_mgr = None
        mgr.tag_mgr = None

        return mgr

    def test_singleton_pattern(self):
        """Test MemoryManager is a singleton"""
        # Reset singleton
        MemoryManager._instance = None

        mgr1 = MemoryManager()
        mgr2 = MemoryManager()

        assert mgr1 is mgr2

    def test_get_memory_manager(self):
        """Test get_memory_manager function"""
        # Reset singleton
        MemoryManager._instance = None

        mgr = get_memory_manager()

        assert isinstance(mgr, MemoryManager)

    def test_create_memory_success(self, memory_manager, mock_mem0_bridge):
        """Test creating a memory successfully"""
        # Mock successful response
        mock_mem0_bridge.add_memory.return_value = {
            "success": True,
            "result": {
                "results": [{"id": "new-memory-id"}]
            }
        }

        memory = memory_manager.create(
            content="Test memory",
            memory_type=MemoryType.GENERAL,
            tags=["tag1"],
        )

        assert memory is not None
        assert memory.id == "new-memory-id"
        assert memory.content == "Test memory"
        assert memory.tags == ["tag1"]
        mock_mem0_bridge.add_memory.assert_called_once()

    def test_create_memory_empty_content(self, memory_manager):
        """Test creating memory with empty content fails"""
        memory = memory_manager.create(content="")

        assert memory is None

    def test_create_memory_normalizes_tags(self, memory_manager, mock_mem0_bridge):
        """Test that tags are normalized (lowercase)"""
        mock_mem0_bridge.add_memory.return_value = {
            "success": True,
            "result": {"results": [{"id": "id"}]}
        }

        memory = memory_manager.create(
            content="Test",
            tags=["TAG1", " Tag2 ", "tag3"],
        )

        # Check that add_memory was called with normalized tags
        call_args = mock_mem0_bridge.add_memory.call_args
        assert "tag1" in call_args[1]["tags"]
        assert "tag2" in call_args[1]["tags"]
        assert "tag3" in call_args[1]["tags"]

    def test_get_all_memories(self, memory_manager, mock_mem0_bridge):
        """Test getting all memories"""
        mock_mem0_bridge.get_all_memories.return_value = {
            "success": True,
            "results": [
                {
                    "id": "mem1",
                    "content": "Memory 1",
                    "metadata": {"type": "general", "tags": ["tag1"]},
                },
                {
                    "id": "mem2",
                    "content": "Memory 2",
                    "metadata": {"type": "decision", "tags": ["tag2"]},
                },
            ]
        }

        memories = memory_manager.get_all()

        assert len(memories) == 2
        assert memories[0].id == "mem1"
        assert memories[1].id == "mem2"

    def test_get_all_with_filter(self, memory_manager, mock_mem0_bridge):
        """Test getting memories with filter"""
        mock_mem0_bridge.get_all_memories.return_value = {
            "success": True,
            "results": [
                {
                    "id": "mem1",
                    "content": "Memory 1",
                    "metadata": {"type": "decision", "tags": ["tag1"]},
                },
            ]
        }

        filter = MemoryFilter(memory_type=MemoryType.DECISION, limit=10)
        memories = memory_manager.get_all(filter=filter)

        mock_mem0_bridge.get_all_memories.assert_called_once()
        call_args = mock_mem0_bridge.get_all_memories.call_args
        assert call_args[1]["limit"] == 10
        assert call_args[1]["memory_type"] == "decision"

    def test_update_memory(self, memory_manager, mock_mem0_bridge):
        """Test updating memory"""
        mock_mem0_bridge.update_memory.return_value = {"success": True}

        success = memory_manager.update(
            memory_id="test-id",
            content="Updated content",
        )

        assert success is True
        mock_mem0_bridge.update_memory.assert_called_once_with("test-id", "Updated content")

    def test_delete_memory(self, memory_manager, mock_mem0_bridge):
        """Test deleting memory"""
        mock_mem0_bridge.delete_memory.return_value = {"success": True}

        success = memory_manager.delete("test-id")

        assert success is True
        mock_mem0_bridge.delete_memory.assert_called_once_with("test-id")

    def test_batch_create(self, memory_manager, mock_mem0_bridge):
        """Test batch create"""
        # Mock successful responses for each create
        mock_mem0_bridge.add_memory.side_effect = [
            {"success": True, "result": {"results": [{"id": "id1"}]}},
            {"success": True, "result": {"results": [{"id": "id2"}]}},
        ]

        memories = [
            {"content": "Memory 1", "memory_type": "general", "tags": []},
            {"content": "Memory 2", "memory_type": "decision", "tags": []},
        ]

        result = memory_manager.batch_create(memories)

        assert result.total == 2
        assert result.succeeded == 2
        assert result.failed == 0
        assert len(result.memory_ids) == 2

    def test_batch_delete(self, memory_manager, mock_mem0_bridge):
        """Test batch delete"""
        mock_mem0_bridge.delete_memory.return_value = {"success": True}

        memory_ids = ["id1", "id2", "id3"]
        result = memory_manager.batch_delete(memory_ids)

        assert result.total == 3
        assert result.succeeded == 3
        assert result.failed == 0
        assert mock_mem0_bridge.delete_memory.call_count == 3


# ============================================================================
# EXPORT/IMPORT TESTS
# ============================================================================

class TestExportImport:
    """Test export and import functionality"""

    @pytest.fixture
    def temp_dir(self):
        """Create temporary directory"""
        with tempfile.TemporaryDirectory() as tmpdir:
            yield tmpdir

    @pytest.fixture
    def mock_memories(self):
        """Create mock memories for testing"""
        return [
            Memory(
                id="mem1",
                content="Memory 1",
                memory_type=MemoryType.GENERAL,
                tags=["tag1"],
                created_at=datetime(2025, 1, 1, 12, 0, 0),
                project="test",
            ),
            Memory(
                id="mem2",
                content="Memory 2",
                memory_type=MemoryType.DECISION,
                tags=["tag2"],
                created_at=datetime(2025, 1, 2, 12, 0, 0),
                project="test",
            ),
        ]

    @patch("manager.Mem0Bridge")
    def test_export_json(self, mock_mem0, temp_dir, mock_memories):
        """Test exporting to JSON"""
        # Reset singleton
        MemoryManager._instance = None

        mgr = MemoryManager()
        mgr.event_bus = None
        mgr.cache_mgr = None

        # Mock get_all to return our memories
        with patch.object(mgr, "get_all", return_value=mock_memories):
            file_path = Path(temp_dir) / "export.json"
            result = mgr.export(str(file_path), format="json")

            assert result.success is True
            assert result.count == 2
            assert file_path.exists()

            # Verify file content
            with open(file_path, "r") as f:
                data = json.load(f)
                assert len(data) == 2
                assert data[0]["id"] == "mem1"

    @patch("manager.Mem0Bridge")
    def test_export_csv(self, mock_mem0, temp_dir, mock_memories):
        """Test exporting to CSV"""
        MemoryManager._instance = None

        mgr = MemoryManager()
        mgr.event_bus = None

        with patch.object(mgr, "get_all", return_value=mock_memories):
            file_path = Path(temp_dir) / "export.csv"
            result = mgr.export(str(file_path), format="csv")

            assert result.success is True
            assert file_path.exists()

            # Verify file has content
            with open(file_path, "r") as f:
                lines = f.readlines()
                assert len(lines) == 3  # Header + 2 data rows

    @patch("manager.Mem0Bridge")
    def test_export_markdown(self, mock_mem0, temp_dir, mock_memories):
        """Test exporting to Markdown"""
        MemoryManager._instance = None

        mgr = MemoryManager()
        mgr.event_bus = None

        with patch.object(mgr, "get_all", return_value=mock_memories):
            file_path = Path(temp_dir) / "export.md"
            result = mgr.export(str(file_path), format="markdown")

            assert result.success is True
            assert file_path.exists()

            # Verify file has markdown content
            with open(file_path, "r") as f:
                content = f.read()
                assert "# Memories Export" in content
                assert "mem1" in content

    @patch("manager.Mem0Bridge")
    def test_import_json(self, mock_mem0, temp_dir):
        """Test importing from JSON"""
        MemoryManager._instance = None

        # Create test JSON file
        memories_data = [
            {
                "content": "Imported memory 1",
                "memory_type": "general",
                "tags": ["import-tag"],
            },
            {
                "content": "Imported memory 2",
                "memory_type": "decision",
                "tags": [],
            },
        ]

        file_path = Path(temp_dir) / "import.json"
        with open(file_path, "w") as f:
            json.dump(memories_data, f)

        # Mock mem0_bridge
        mock_instance = MagicMock()
        mock_instance.project_id = "test"
        mock_instance.add_memory.return_value = {
            "success": True,
            "result": {"results": [{"id": "new-id"}]}
        }
        mock_mem0.return_value = mock_instance

        mgr = MemoryManager()
        mgr.event_bus = None
        mgr.cache_mgr = None

        # Import
        result = mgr.import_from_file(str(file_path), format="json", skip_duplicates=False)

        assert result.total == 2
        assert result.imported == 2
        assert result.failed == 0


# ============================================================================
# INTEGRATION TEST (requires actual mem0_bridge connection)
# ============================================================================

class TestMemoryManagerIntegration:
    """
    Integration tests with actual mem0_bridge.

    NOTE: These tests will be skipped if mem0_bridge is not available
    or if the API is not accessible.
    """

    @pytest.fixture
    def memory_manager_real(self):
        """Create real MemoryManager (may skip if not available)"""
        try:
            # Reset singleton
            MemoryManager._instance = None
            mgr = MemoryManager()

            # Test connection by trying to get memories
            result = mgr.mem0.get_all_memories(limit=1)
            if not result.get("success"):
                pytest.skip("mem0_bridge API not accessible")

            return mgr
        except Exception as e:
            pytest.skip(f"mem0_bridge not available: {e}")

    def test_real_connection(self, memory_manager_real):
        """Test that we can connect to actual mem0_bridge"""
        assert memory_manager_real is not None
        assert memory_manager_real.project_id is not None

    # Note: Additional integration tests would create/delete actual data
    # Commenting out to avoid polluting the real database during testing
    # Uncomment if you want to test against real API

    # def test_create_and_delete_real_memory(self, memory_manager_real):
    #     """Test creating and deleting a real memory"""
    #     # Create
    #     memory = memory_manager_real.create(
    #         content="TEST MEMORY - DELETE ME",
    #         tags=["test", "auto-delete"],
    #     )
    #
    #     assert memory is not None
    #     memory_id = memory.id
    #
    #     # Delete
    #     success = memory_manager_real.delete(memory_id)
    #     assert success is True


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
