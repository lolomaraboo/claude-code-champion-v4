#!/usr/bin/env python3
"""
Tests for Event Handlers

Tests event handler functionality including:
- Event routing
- Cache invalidation on events
- Event emission
"""

import json
from unittest.mock import Mock, patch

import pytest

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from event_handlers import CacheEventHandler
from manager import get_cache_manager


class TestEventHandling:
    """Test event handling."""

    def setup_method(self):
        """Setup before each test."""
        # Reset cache manager
        get_cache_manager(force_reload=True)

    @patch("event_handlers.CacheEventHandler._get_event_bus")
    def test_handle_memory_added(self, mock_get_bus):
        """Test handling memory.added event."""
        mock_bus = Mock()
        mock_get_bus.return_value = mock_bus

        handler = CacheEventHandler()
        cache_mgr = handler.cache_mgr

        # Populate caches
        cache_mgr.put_search_results("query", {}, {"results": []})

        # Create event
        event = {
            "id": 123,
            "type": "memory.added",
            "data": json.dumps({"memory_id": "mem-123"}),
            "project": "test",
            "timestamp": "2025-11-14T00:00:00",
        }

        # Handle event
        handler.handle_event(event)

        # Search cache should be invalidated
        assert cache_mgr.get_search_results("query", {}) is None

    @patch("event_handlers.CacheEventHandler._get_event_bus")
    def test_handle_memory_updated(self, mock_get_bus):
        """Test handling memory.updated event."""
        mock_bus = Mock()
        mock_get_bus.return_value = mock_bus

        handler = CacheEventHandler()
        cache_mgr = handler.cache_mgr

        # Populate caches
        cache_mgr.put_memory("mem-123", {"content": "test"})
        cache_mgr.put_search_results("query", {}, {"results": []})

        # Create event
        event = {
            "id": 124,
            "type": "memory.updated",
            "data": json.dumps({"memory_id": "mem-123"}),
            "project": "test",
            "timestamp": "2025-11-14T00:00:00",
        }

        # Handle event
        handler.handle_event(event)

        # Memory and search caches should be invalidated
        assert cache_mgr.get_memory("mem-123") is None
        assert cache_mgr.get_search_results("query", {}) is None

    @patch("event_handlers.CacheEventHandler._get_event_bus")
    def test_handle_memory_deleted(self, mock_get_bus):
        """Test handling memory.deleted event (clears all caches)."""
        mock_bus = Mock()
        mock_get_bus.return_value = mock_bus

        handler = CacheEventHandler()
        cache_mgr = handler.cache_mgr

        # Populate all caches
        cache_mgr.put_memory("mem-123", {"content": "test"})
        cache_mgr.put_search_results("query", {}, {"results": []})
        cache_mgr.put_tags("mem-123", ["tag1"])

        # Create event
        event = {
            "id": 125,
            "type": "memory.deleted",
            "data": json.dumps({"memory_id": "mem-123"}),
            "project": "test",
            "timestamp": "2025-11-14T00:00:00",
        }

        # Handle event
        handler.handle_event(event)

        # All caches should be invalidated
        assert cache_mgr.get_memory("mem-123") is None
        assert cache_mgr.get_search_results("query", {}) is None
        assert cache_mgr.get_tags("mem-123") is None

    @patch("event_handlers.CacheEventHandler._get_event_bus")
    def test_handle_memory_tag_added(self, mock_get_bus):
        """Test handling memory.tag_added event."""
        mock_bus = Mock()
        mock_get_bus.return_value = mock_bus

        handler = CacheEventHandler()
        cache_mgr = handler.cache_mgr

        # Populate caches
        cache_mgr.put_tags("mem-123", ["tag1"])
        cache_mgr.put_search_results("query", {}, {"results": []})

        # Create event
        event = {
            "id": 126,
            "type": "memory.tag_added",
            "data": json.dumps({"memory_id": "mem-123", "tag": "new_tag"}),
            "project": "test",
            "timestamp": "2025-11-14T00:00:00",
        }

        # Handle event
        handler.handle_event(event)

        # Tags and search caches should be invalidated
        assert cache_mgr.get_tags("mem-123") is None or cache_mgr.get_search_results("query", {}) is None


class TestEventEmission:
    """Test event emission."""

    @patch("event_handlers.CacheEventHandler._get_event_bus")
    def test_emit_invalidation_event(self, mock_get_bus):
        """Test emitting cache.invalidated event."""
        mock_bus = Mock()
        mock_get_bus.return_value = mock_bus

        handler = CacheEventHandler()

        # Emit invalidation event
        invalidation_result = {"search": 5, "tags": 3}
        handler._emit_invalidation_event("memory.added", invalidation_result)

        # Check that event was emitted
        mock_bus.emit.assert_called_once()
        call_args = mock_bus.emit.call_args

        assert call_args[1]["event_type"] == "cache.invalidated"
        assert call_args[1]["project"] == "cache-manager"

        # Parse data
        data = json.loads(call_args[1]["data"])
        assert data["event_type"] == "memory.added"
        assert data["items_cleared"] == invalidation_result

    @patch("event_handlers.CacheEventHandler._get_event_bus")
    def test_emit_cache_cleared(self, mock_get_bus):
        """Test emitting cache.cleared event."""
        mock_bus = Mock()
        mock_get_bus.return_value = mock_bus

        handler = CacheEventHandler()

        # Emit cleared event
        handler.emit_cache_cleared("memories", 10)

        # Check that event was emitted
        mock_bus.emit.assert_called_once()
        call_args = mock_bus.emit.call_args

        assert call_args[1]["event_type"] == "cache.cleared"
        data = json.loads(call_args[1]["data"])
        assert data["cache_name"] == "memories"
        assert data["items_cleared"] == 10

    @patch("event_handlers.CacheEventHandler._get_event_bus")
    def test_emit_cache_stats(self, mock_get_bus):
        """Test emitting cache.stats_updated event."""
        mock_bus = Mock()
        mock_get_bus.return_value = mock_bus

        handler = CacheEventHandler()

        # Emit stats event
        handler.emit_cache_stats()

        # Check that event was emitted
        mock_bus.emit.assert_called_once()
        call_args = mock_bus.emit.call_args

        assert call_args[1]["event_type"] == "cache.stats_updated"
        assert call_args[1]["project"] == "cache-manager"


class TestEventConfiguration:
    """Test event emission configuration."""

    @patch("event_handlers.CacheEventHandler._get_event_bus")
    def test_emit_on_invalidate_disabled(self, mock_get_bus):
        """Test that emit_on_invalidate config is respected."""
        mock_bus = Mock()
        mock_get_bus.return_value = mock_bus

        # Get cache manager and modify config
        cache_mgr = get_cache_manager(force_reload=True)
        cache_mgr.config["events"] = {"emit_on_invalidate": False}

        handler = CacheEventHandler()
        handler.cache_mgr = cache_mgr

        # Try to emit
        handler._emit_invalidation_event("memory.added", {"search": 5})

        # Should not emit
        mock_bus.emit.assert_not_called()

    @patch("event_handlers.CacheEventHandler._get_event_bus")
    def test_emit_on_clear_disabled(self, mock_get_bus):
        """Test that emit_on_clear config is respected."""
        mock_bus = Mock()
        mock_get_bus.return_value = mock_bus

        # Get cache manager and modify config
        cache_mgr = get_cache_manager(force_reload=True)
        cache_mgr.config["events"] = {"emit_on_clear": False}

        handler = CacheEventHandler()
        handler.cache_mgr = cache_mgr

        # Try to emit
        handler.emit_cache_cleared("memories", 10)

        # Should not emit
        mock_bus.emit.assert_not_called()
