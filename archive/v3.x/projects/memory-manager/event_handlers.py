#!/usr/bin/env python3
"""
Memory Manager Event Handlers

Event listeners for memory-manager module.

Listens to:
- cache.invalidated → Update internal cache stats
- tag.updated → Refresh tag associations

Emits:
- memory.created → When memory is created
- memory.updated → When memory is updated
- memory.deleted → When memory is deleted
- memory.batch_created → When batch create completes
- memory.batch_deleted → When batch delete completes
- memory.tag_added → When tags are added to memory
- memory.tag_removed → When tags are removed from memory

Author: ClaudeCodeChampion Team
Date: 2025-11-14
Version: 1.0.0
"""

import json
import logging
import sys
from pathlib import Path
from typing import Any, Dict

# Support both relative and absolute imports
try:
    from .manager import get_memory_manager
except ImportError:
    from manager import get_memory_manager

# Setup logging
logger = logging.getLogger(__name__)

# Get Event Bus path
PROJECT_ROOT = Path(__file__).parent.parent.parent
EVENT_BUS_PATH = PROJECT_ROOT / "organisator" / "event_bus.py"


class MemoryEventHandler:
    """
    Event handler for memory-manager module.

    Handles events from Event Bus related to memory operations.
    """

    def __init__(self):
        """Initialize event handler"""
        self.memory_mgr = get_memory_manager()
        self.event_bus = self._get_event_bus()

    def _get_event_bus(self):
        """Get Event Bus instance"""
        try:
            sys.path.insert(0, str(PROJECT_ROOT))
            from organisator.event_bus import get_event_bus
            return get_event_bus()
        except ImportError as e:
            logger.error(f"Failed to import Event Bus: {e}")
            return None

    def handle_event(self, event: Dict[str, Any]) -> None:
        """
        Handle incoming event.

        Args:
            event: Event dict with keys: id, type, data, project, timestamp
        """
        event_type = event.get("type")
        event_id = event.get("id")

        logger.info(f"Handling event {event_type} (ID: {event_id})")

        # Route to appropriate handler
        if event_type == "cache.invalidated":
            self._handle_cache_invalidated(event)
        elif event_type == "tag.updated":
            self._handle_tag_updated(event)
        else:
            logger.warning(f"Unknown event type: {event_type}")

    def _handle_cache_invalidated(self, event: Dict[str, Any]) -> None:
        """
        Handle cache.invalidated event.

        When cache is invalidated, we might want to update internal stats
        or refresh cached data.

        Args:
            event: Event data
        """
        event_data = json.loads(event.get("data", "{}"))
        caches_invalidated = event_data.get("caches_invalidated", [])

        logger.debug(f"Cache invalidated: {caches_invalidated}")

        # Currently no action needed - cache-manager handles invalidation
        # This is here for future extensibility

    def _handle_tag_updated(self, event: Dict[str, Any]) -> None:
        """
        Handle tag.updated event.

        When tags are updated externally, we might want to refresh
        tag associations for memories.

        Args:
            event: Event data
        """
        event_data = json.loads(event.get("data", "{}"))
        memory_id = event_data.get("memory_id")
        updated_tags = event_data.get("tags", [])

        logger.debug(f"Tags updated for memory {memory_id}: {updated_tags}")

        # Currently no action needed - tag-manager handles updates
        # This is here for future extensibility


def handle_event_cli(event_json: str) -> None:
    """
    CLI entry point for handling events from EventRouter.

    Args:
        event_json: JSON string containing event data
    """
    try:
        event = json.loads(event_json)
        handler = MemoryEventHandler()
        handler.handle_event(event)
    except Exception as e:
        logger.error(f"Error handling event: {e}")
        sys.exit(1)
