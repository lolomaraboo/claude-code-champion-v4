#!/usr/bin/env python3
"""
Tag Manager Event Handlers

Event listeners and emitters for tag-manager module.

Listens to:
- memory.added → Auto-tag if configured
- memory.deleted → Cleanup tags
- cache.invalidated → Sync state (future)

Emits:
- tag.added → When tags are added
- tag.removed → When tags are removed
- tag.updated → When tags are updated
- tag.searched → When search is performed
- tag.stats_updated → Periodic statistics

Author: ClaudeCodeChampion Team
Date: 2025-11-14
Version: 2.0.0
"""

import json
import logging
import sys
from pathlib import Path
from typing import Any, Dict

from .manager import get_tag_manager

# Setup logging
logger = logging.getLogger(__name__)

# Get Event Bus path
PROJECT_ROOT = Path(__file__).parent.parent.parent
EVENT_BUS_PATH = PROJECT_ROOT / "core" / "event_bus.py"


class TagEventHandler:
    """
    Event handler for tag-manager module.

    Handles events from Event Bus and performs tag operations.
    Emits events back to Event Bus for observability.
    """

    def __init__(self):
        """Initialize event handler."""
        self.tag_mgr = get_tag_manager()
        self.event_bus = self._get_event_bus()

    def _get_event_bus(self):
        """Get Event Bus instance."""
        try:
            sys.path.insert(0, str(PROJECT_ROOT))
            from core.event_bus import get_event_bus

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
        if event_type == "memory.added":
            self._handle_memory_added(event)
        elif event_type == "memory.deleted":
            self._handle_memory_deleted(event)
        elif event_type == "cache.invalidated":
            self._handle_cache_invalidated(event)
        else:
            logger.warning(f"Unknown event type: {event_type}")

    def _handle_memory_added(self, event: Dict[str, Any]) -> None:
        """
        Handle memory.added event.

        Auto-tag if configured in config.yaml.
        """
        event_data = json.loads(event.get("data", "{}"))
        memory_id = event_data.get("memory_id")
        content = event_data.get("content", "")
        existing_tags = event_data.get("tags", [])

        logger.debug(f"Memory added: {memory_id}")

        # Check if auto-tagging is enabled
        auto_tag_config = self.tag_mgr.config.get("auto_tag", {})
        if not auto_tag_config.get("enabled", False):
            logger.debug("Auto-tagging disabled, skipping")
            return

        # Auto-tag based on rules (future feature)
        # For now, just log
        logger.info(f"Auto-tagging for {memory_id} (feature not yet implemented)")

        # If tags were provided in the event, ensure they're stored
        if existing_tags:
            self.tag_mgr.add_tags(memory_id, existing_tags, content[:100])
            logger.info(f"Stored tags for {memory_id}: {existing_tags}")

    def _handle_memory_deleted(self, event: Dict[str, Any]) -> None:
        """
        Handle memory.deleted event.

        Remove all tags for the deleted memory.
        """
        event_data = json.loads(event.get("data", "{}"))
        memory_id = event_data.get("memory_id")

        logger.debug(f"Memory deleted: {memory_id}")

        # Check if memory has tags
        existing_tags = self.tag_mgr.get_tags(memory_id)

        if existing_tags:
            # Remove all tags
            self.tag_mgr.remove_tags(memory_id, None)
            logger.info(f"Removed tags for deleted memory: {memory_id}")

            # Emit tag.removed event
            self._emit_tag_event(
                "tag.removed",
                {
                    "memory_id": memory_id,
                    "tags": existing_tags,
                    "reason": "memory_deleted",
                },
            )
        else:
            logger.debug(f"No tags to remove for {memory_id}")

    def _handle_cache_invalidated(self, event: Dict[str, Any]) -> None:
        """
        Handle cache.invalidated event.

        Sync state with cache-manager (future feature).
        """
        event_data = json.loads(event.get("data", "{}"))
        caches_invalidated = event_data.get("caches_invalidated", [])

        logger.debug(f"Cache invalidated: {caches_invalidated}")

        # Future: Sync state with cache-manager
        # For now, just log
        if "tags" in caches_invalidated or "batch_tags" in caches_invalidated:
            logger.info("Tag caches invalidated, state may need sync")

    def _emit_tag_event(self, event_type: str, data: Dict[str, Any]) -> None:
        """
        Emit tag.* event to Event Bus.

        Args:
            event_type: Event type (tag.added, tag.removed, etc.)
            data: Event data
        """
        if not self.event_bus:
            return

        try:
            self.event_bus.emit(
                event_type=event_type,
                data=json.dumps(data),
                project="tag-manager",
            )
            logger.debug(f"Emitted {event_type} event")
        except Exception as e:
            logger.error(f"Failed to emit {event_type} event: {e}")

    def emit_tag_added(self, memory_id: str, tags: list, replace: bool = False):
        """Emit tag.added event."""
        self._emit_tag_event(
            "tag.added",
            {"memory_id": memory_id, "tags": tags, "replace": replace},
        )

    def emit_tag_removed(self, memory_id: str, tags: list):
        """Emit tag.removed event."""
        self._emit_tag_event(
            "tag.removed",
            {"memory_id": memory_id, "tags": tags},
        )

    def emit_tag_updated(self, memory_id: str, tags: list):
        """Emit tag.updated event."""
        self._emit_tag_event(
            "tag.updated",
            {"memory_id": memory_id, "tags": tags},
        )

    def emit_tag_searched(self, query_tags: list, results: list, match_all: bool):
        """Emit tag.searched event."""
        self._emit_tag_event(
            "tag.searched",
            {
                "query_tags": query_tags,
                "result_count": len(results),
                "match_all": match_all,
            },
        )

    def emit_tag_stats_updated(self, stats: dict):
        """Emit tag.stats_updated event."""
        self._emit_tag_event("tag.stats_updated", stats)


def handle_event_cli(event_json: str) -> None:
    """
    CLI entry point for handling events from EventRouter.

    Args:
        event_json: JSON string containing event data
    """
    try:
        event = json.loads(event_json)
        handler = TagEventHandler()
        handler.handle_event(event)
    except Exception as e:
        logger.error(f"Error handling event: {e}")
        sys.exit(1)
