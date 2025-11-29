"""
Simple Event Bus - Clean pub/sub implementation.

No complexity. No magic. Just events.
"""

import logging
from typing import Any, Callable, Dict, List, Optional

logger = logging.getLogger(__name__)


class EventBus:
    """
    Simple publish-subscribe event bus.

    Clean, testable, straightforward implementation.
    No database persistence (can be added later if needed).
    """

    def __init__(self):
        """Initialize event bus with empty handlers."""
        self._handlers: Dict[str, List[Callable[[Dict[str, Any]], None]]] = {}
        self._event_count = 0

    def subscribe(
        self,
        event_type: str,
        handler: Callable[[Dict[str, Any]], None],
    ) -> None:
        """
        Subscribe to event type.

        Args:
            event_type: Type of event (e.g., "idea.created")
            handler: Callback function receiving event data
        """
        if event_type not in self._handlers:
            self._handlers[event_type] = []

        self._handlers[event_type].append(handler)
        logger.debug(f"Subscribed handler to {event_type}")

    def unsubscribe(
        self,
        event_type: str,
        handler: Callable[[Dict[str, Any]], None],
    ) -> bool:
        """
        Unsubscribe from event type.

        Args:
            event_type: Type of event
            handler: Handler to remove

        Returns:
            True if handler was found and removed
        """
        if event_type in self._handlers:
            try:
                self._handlers[event_type].remove(handler)
                logger.debug(f"Unsubscribed handler from {event_type}")
                return True
            except ValueError:
                pass

        return False

    def emit(self, event_type: str, data: Dict[str, Any]) -> None:
        """
        Emit event to all subscribers.

        Args:
            event_type: Type of event
            data: Event data dictionary

        Note:
            Handler failures are logged but don't stop other handlers.
            This is intentional - events are fire-and-forget.
        """
        self._event_count += 1

        handlers = self._handlers.get(event_type, [])

        logger.debug(
            f"Emitting event {event_type} to {len(handlers)} handlers (#{self._event_count})"
        )

        for handler in handlers:
            try:
                handler(data)
            except Exception as e:
                # Log error but continue with other handlers
                logger.error(
                    f"Handler {handler.__name__} failed for {event_type}: {e}",
                    exc_info=True,
                )

    def clear_handlers(self, event_type: Optional[str] = None) -> None:
        """
        Clear event handlers.

        Args:
            event_type: Specific event type to clear, or None for all
        """
        if event_type:
            self._handlers.pop(event_type, None)
            logger.debug(f"Cleared handlers for {event_type}")
        else:
            self._handlers.clear()
            logger.debug("Cleared all event handlers")

    def get_handler_count(self, event_type: Optional[str] = None) -> int:
        """
        Get count of registered handlers.

        Args:
            event_type: Specific event type, or None for total

        Returns:
            Number of handlers
        """
        if event_type:
            return len(self._handlers.get(event_type, []))
        else:
            return sum(len(handlers) for handlers in self._handlers.values())

    def get_event_types(self) -> List[str]:
        """
        Get list of all registered event types.

        Returns:
            List of event type names
        """
        return list(self._handlers.keys())

    @property
    def event_count(self) -> int:
        """Total number of events emitted since creation."""
        return self._event_count
