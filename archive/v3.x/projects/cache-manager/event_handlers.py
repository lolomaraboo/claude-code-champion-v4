#!/usr/bin/env python3
"""
Cache Manager Event Handlers

Event listeners and emitters for cache-manager module.

Listens to:
- memory.added → Invalidate search + tags
- memory.updated → Invalidate search + tags + memories
- memory.deleted → Invalidate ALL
- memory.tag_added → Invalidate tags + search
- memory.tag_removed → Invalidate tags + search

Emits:
- cache.invalidated → When cache is invalidated
- cache.cleared → When cache is cleared
- cache.stats_updated → When stats are updated (periodic)
- cache.hit → When cache hit occurs (if configured)
- cache.miss → When cache miss occurs (if configured)

Author: ClaudeCodeChampion Team
Date: 2025-11-14
Version: 2.0.0
"""

import json
import logging
import sys
from pathlib import Path
from typing import Any, Dict

# Support both relative and absolute imports
try:
    from .manager import get_cache_manager
    from .models import CacheInvalidationEvent
except ImportError:
    from manager import get_cache_manager
    from models import CacheInvalidationEvent

# Setup logging
logger = logging.getLogger(__name__)

# Get Event Bus path
PROJECT_ROOT = Path(__file__).parent.parent.parent
EVENT_BUS_PATH = PROJECT_ROOT / "organisator" / "event_bus.py"


class CacheEventHandler:
    """
    Event handler for cache-manager module.

    Handles events from Event Bus and performs cache invalidation.
    Emits events back to Event Bus for observability.
    """

    def __init__(self):
        """Initialize event handler."""
        self.cache_mgr = get_cache_manager()
        self.event_bus = self._get_event_bus()

    def _get_event_bus(self):
        """Get Event Bus instance."""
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
        if event_type == "memory.added":
            self._handle_memory_added(event)
        elif event_type == "memory.updated":
            self._handle_memory_updated(event)
        elif event_type == "memory.deleted":
            self._handle_memory_deleted(event)
        elif event_type == "memory.tag_added":
            self._handle_memory_tag_added(event)
        elif event_type == "memory.tag_removed":
            self._handle_memory_tag_removed(event)
        else:
            logger.warning(f"Unknown event type: {event_type}")

    def _handle_memory_added(self, event: Dict[str, Any]) -> None:
        """
        Handle memory.added event.

        Invalidate: search, tags, batch_tags
        """
        event_data = json.loads(event.get("data", "{}"))
        memory_id = event_data.get("memory_id")

        logger.debug(f"Memory added: {memory_id}")

        # Invalidate caches
        result = self.cache_mgr.invalidate_for_event("memory.added")

        # Emit cache.invalidated event
        self._emit_invalidation_event("memory.added", result)

        logger.info(f"Invalidated caches for memory.added: {result}")

    def _handle_memory_updated(self, event: Dict[str, Any]) -> None:
        """
        Handle memory.updated event.

        Invalidate: search, tags, batch_tags, memories
        """
        event_data = json.loads(event.get("data", "{}"))
        memory_id = event_data.get("memory_id")

        logger.debug(f"Memory updated: {memory_id}")

        # Invalidate caches
        result = self.cache_mgr.invalidate_for_event("memory.updated")

        # Emit cache.invalidated event
        self._emit_invalidation_event("memory.updated", result)

        logger.info(f"Invalidated caches for memory.updated: {result}")

    def _handle_memory_deleted(self, event: Dict[str, Any]) -> None:
        """
        Handle memory.deleted event.

        Invalidate: ALL caches
        """
        event_data = json.loads(event.get("data", "{}"))
        memory_id = event_data.get("memory_id")

        logger.debug(f"Memory deleted: {memory_id}")

        # Invalidate ALL caches
        result = self.cache_mgr.invalidate_for_event("memory.deleted")

        # Emit cache.invalidated event
        self._emit_invalidation_event("memory.deleted", result)

        logger.info(f"Invalidated ALL caches for memory.deleted: {result}")

    def _handle_memory_tag_added(self, event: Dict[str, Any]) -> None:
        """
        Handle memory.tag_added event.

        Invalidate: tags, batch_tags, search
        """
        event_data = json.loads(event.get("data", "{}"))
        memory_id = event_data.get("memory_id")
        tag = event_data.get("tag")

        logger.debug(f"Tag added to memory {memory_id}: {tag}")

        # Invalidate caches
        result = self.cache_mgr.invalidate_for_event("memory.tag_added")

        # Emit cache.invalidated event
        self._emit_invalidation_event("memory.tag_added", result)

        logger.info(f"Invalidated caches for memory.tag_added: {result}")

    def _handle_memory_tag_removed(self, event: Dict[str, Any]) -> None:
        """
        Handle memory.tag_removed event.

        Invalidate: tags, batch_tags, search
        """
        event_data = json.loads(event.get("data", "{}"))
        memory_id = event_data.get("memory_id")
        tag = event_data.get("tag")

        logger.debug(f"Tag removed from memory {memory_id}: {tag}")

        # Invalidate caches
        result = self.cache_mgr.invalidate_for_event("memory.tag_removed")

        # Emit cache.invalidated event
        self._emit_invalidation_event("memory.tag_removed", result)

        logger.info(f"Invalidated caches for memory.tag_removed: {result}")

    def _emit_invalidation_event(self, event_type: str, invalidation_result: Dict[str, int]) -> None:
        """
        Emit cache.invalidated event to Event Bus.

        Args:
            event_type: Original event type that triggered invalidation
            invalidation_result: Dict mapping cache name to items cleared
        """
        if not self.event_bus:
            return

        # Check if emission is enabled
        emit_on_invalidate = self.cache_mgr.config.get("events", {}).get("emit_on_invalidate", True)
        if not emit_on_invalidate:
            return

        # Create invalidation event
        invalidation_event = CacheInvalidationEvent(
            event_type=event_type,
            caches_invalidated=list(invalidation_result.keys()),
            items_cleared=invalidation_result,
        )

        # Emit to Event Bus
        try:
            self.event_bus.emit(
                event_type="cache.invalidated",
                data=json.dumps(invalidation_event.to_dict()),
                project="cache-manager",
            )
            logger.debug(f"Emitted cache.invalidated event for {event_type}")
        except Exception as e:
            logger.error(f"Failed to emit cache.invalidated event: {e}")

    def emit_cache_cleared(self, cache_name: str, items_cleared: int) -> None:
        """
        Emit cache.cleared event.

        Args:
            cache_name: Name of cache cleared
            items_cleared: Number of items cleared
        """
        if not self.event_bus:
            return

        # Check if emission is enabled
        emit_on_clear = self.cache_mgr.config.get("events", {}).get("emit_on_clear", True)
        if not emit_on_clear:
            return

        try:
            self.event_bus.emit(
                event_type="cache.cleared",
                data=json.dumps({"cache_name": cache_name, "items_cleared": items_cleared}),
                project="cache-manager",
            )
            logger.debug(f"Emitted cache.cleared event for {cache_name}")
        except Exception as e:
            logger.error(f"Failed to emit cache.cleared event: {e}")

    def emit_cache_stats(self) -> None:
        """
        Emit cache.stats_updated event with current statistics.

        This should be called periodically (e.g., every 60 seconds).
        """
        if not self.event_bus:
            return

        try:
            stats = self.cache_mgr.get_stats()
            self.event_bus.emit(
                event_type="cache.stats_updated",
                data=json.dumps(stats),
                project="cache-manager",
            )
            logger.debug("Emitted cache.stats_updated event")
        except Exception as e:
            logger.error(f"Failed to emit cache.stats_updated event: {e}")

    def emit_cache_hit(self, cache_name: str, key: str) -> None:
        """
        Emit cache.hit event (if configured).

        Args:
            cache_name: Name of cache
            key: Cache key that hit
        """
        if not self.event_bus:
            return

        # Check if emission is enabled
        emit_on_hit = self.cache_mgr.config.get("events", {}).get("emit_on_hit", False)
        if not emit_on_hit:
            return

        try:
            self.event_bus.emit(
                event_type="cache.hit",
                data=json.dumps({"cache_name": cache_name, "key": key}),
                project="cache-manager",
            )
        except Exception as e:
            logger.error(f"Failed to emit cache.hit event: {e}")

    def emit_cache_miss(self, cache_name: str, key: str) -> None:
        """
        Emit cache.miss event (if configured).

        Args:
            cache_name: Name of cache
            key: Cache key that missed
        """
        if not self.event_bus:
            return

        # Check if emission is enabled
        emit_on_miss = self.cache_mgr.config.get("events", {}).get("emit_on_miss", False)
        if not emit_on_miss:
            return

        try:
            self.event_bus.emit(
                event_type="cache.miss",
                data=json.dumps({"cache_name": cache_name, "key": key}),
                project="cache-manager",
            )
        except Exception as e:
            logger.error(f"Failed to emit cache.miss event: {e}")


def handle_event_cli(event_json: str) -> None:
    """
    CLI entry point for handling events from EventRouter.

    Args:
        event_json: JSON string containing event data
    """
    try:
        event = json.loads(event_json)
        handler = CacheEventHandler()
        handler.handle_event(event)
    except Exception as e:
        logger.error(f"Error handling event: {e}")
        sys.exit(1)
