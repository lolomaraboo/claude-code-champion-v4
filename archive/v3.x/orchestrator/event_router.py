"""
Event Router - Routes Event Bus events to modules based on manifest declarations.

Architecture:
- Reads .ccc-module manifests to discover event listeners
- Polls Event Bus for new events (via watermark/last_event_id)
- Routes events to appropriate modules via ModuleLoader
- Tracks delivery status and failures

This enables cross-module communication via the Event Bus without tight coupling.
"""

import time
import logging
from typing import Dict, List, Set, Optional, Any
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from orchestrator.registry import ModuleRegistry
from orchestrator.module_loader import ModuleLoader, ExecutionResult
from core.event_bus import get_event_bus, EventBus


logger = logging.getLogger(__name__)


@dataclass
class EventDelivery:
    """Represents a delivery of an event to a module."""
    event_id: int
    event_type: str
    module_name: str
    timestamp: str
    success: bool
    duration_ms: float
    error: Optional[str] = None


class EventRouter:
    """Routes Event Bus events to modules based on manifest subscriptions."""

    def __init__(
        self,
        registry: ModuleRegistry,
        loader: ModuleLoader,
        event_bus: Optional[EventBus] = None
    ):
        """
        Initialize EventRouter.

        Args:
            registry: ModuleRegistry for accessing module manifests
            loader: ModuleLoader for executing module event handlers
            event_bus: EventBus instance (uses global if None)
        """
        self.registry = registry
        self.loader = loader
        self.event_bus = event_bus or get_event_bus()

        # Subscription map: event_type -> set of module names
        self.subscriptions: Dict[str, Set[str]] = {}

        # Event watermark for polling (last processed event ID)
        self.last_event_id: int = 0

        # Delivery tracking
        self.deliveries: List[EventDelivery] = []

        # Router state
        self.running = False

        # Build subscriptions from manifests
        self._build_subscriptions()

    def _build_subscriptions(self):
        """Build subscription map from module manifests."""
        self.subscriptions.clear()

        for module in self.registry.list_modules():
            # Get events_listen from module (not from manifest dict)
            listen_events = module.events_listen

            if not listen_events:
                continue

            if not isinstance(listen_events, list):
                logger.warning(
                    f"Module {module.name}: events_listen is not a list, skipping"
                )
                continue

            # Register module for each event type it listens to
            for event_type in listen_events:
                if event_type not in self.subscriptions:
                    self.subscriptions[event_type] = set()

                self.subscriptions[event_type].add(module.name)
                logger.debug(
                    f"Registered {module.name} to listen for {event_type}"
                )

        logger.info(
            f"Built subscriptions: {len(self.subscriptions)} event types, "
            f"{sum(len(modules) for modules in self.subscriptions.values())} total subscriptions"
        )

    def get_listening_modules(self, event_type: str) -> Set[str]:
        """
        Get modules that listen for a specific event type.

        Args:
            event_type: Event type (e.g., 'idea.created')

        Returns:
            Set of module names listening to this event
        """
        return self.subscriptions.get(event_type, set())

    def route_event(self, event: Dict[str, Any]) -> List[EventDelivery]:
        """
        Route a single event to all listening modules.

        Args:
            event: Event dict from Event Bus (id, type, data, timestamp, etc.)

        Returns:
            List of EventDelivery results
        """
        event_id = event['id']
        event_type = event['type']
        event_data = event['data']

        # Get modules listening to this event
        listeners = self.get_listening_modules(event_type)

        if not listeners:
            logger.debug(f"No listeners for event {event_type} (ID: {event_id})")
            return []

        logger.info(
            f"Routing event {event_type} (ID: {event_id}) to {len(listeners)} module(s)"
        )

        deliveries = []

        for module_name in listeners:
            delivery = self._deliver_to_module(event, module_name)
            deliveries.append(delivery)
            self.deliveries.append(delivery)

        return deliveries

    def _deliver_to_module(
        self,
        event: Dict[str, Any],
        module_name: str
    ) -> EventDelivery:
        """
        Deliver an event to a specific module.

        The event is passed as JSON to the module's event handler.
        Modules can implement custom handlers or use a default handler.

        Args:
            event: Event dict from Event Bus
            module_name: Name of module to deliver to

        Returns:
            EventDelivery result
        """
        event_id = event['id']
        event_type = event['type']
        timestamp = datetime.now().isoformat()

        try:
            # Execute module's event handler
            # Convention: modules should have a "handle-event" command
            # that accepts event type and JSON data as arguments

            import json
            event_json = json.dumps(event)

            start_time = time.time()
            result = self.loader.execute(
                module_name,
                'handle-event',
                [event_type, event_json]
            )
            duration_ms = result.execution_time_ms

            if result.success:
                logger.info(
                    f"Event {event_type} (ID: {event_id}) delivered to {module_name} "
                    f"in {duration_ms:.2f}ms"
                )
                return EventDelivery(
                    event_id=event_id,
                    event_type=event_type,
                    module_name=module_name,
                    timestamp=timestamp,
                    success=True,
                    duration_ms=duration_ms
                )
            else:
                error_msg = result.stderr.strip() if result.stderr else "Unknown error"
                logger.error(
                    f"Event {event_type} (ID: {event_id}) delivery to {module_name} failed: "
                    f"{error_msg}"
                )
                return EventDelivery(
                    event_id=event_id,
                    event_type=event_type,
                    module_name=module_name,
                    timestamp=timestamp,
                    success=False,
                    duration_ms=duration_ms,
                    error=error_msg
                )

        except Exception as e:
            duration_ms = (time.time() - start_time) * 1000 if 'start_time' in locals() else 0
            logger.exception(
                f"Exception delivering event {event_type} (ID: {event_id}) to {module_name}"
            )
            return EventDelivery(
                event_id=event_id,
                event_type=event_type,
                module_name=module_name,
                timestamp=timestamp,
                success=False,
                duration_ms=duration_ms,
                error=str(e)
            )

    def poll_and_route(self) -> List[EventDelivery]:
        """
        Poll Event Bus for new events and route them.

        Uses watermark (last_event_id) to only process new events.

        Returns:
            List of EventDelivery results for all routed events
        """
        # Query Event Bus for events newer than watermark
        # Event Bus stores events with auto-increment IDs

        import sqlite3
        with sqlite3.connect(self.event_bus.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.execute("""
                SELECT * FROM events
                WHERE id > ?
                ORDER BY id ASC
            """, (self.last_event_id,))

            rows = cursor.fetchall()

        if not rows:
            logger.debug(f"No new events since ID {self.last_event_id}")
            return []

        logger.info(f"Found {len(rows)} new event(s) to route")

        import json
        all_deliveries = []

        for row in rows:
            event = {
                'id': row['id'],
                'type': row['type'],
                'project': row['project'],
                'data': json.loads(row['data']),
                'timestamp': row['timestamp'],
                'caller': row['caller']
            }

            # Route event to listeners
            deliveries = self.route_event(event)
            all_deliveries.extend(deliveries)

            # Update watermark
            self.last_event_id = event['id']

        logger.info(
            f"Routed {len(rows)} event(s), {len(all_deliveries)} total deliveries"
        )

        return all_deliveries

    def start(self, poll_interval: float = 1.0):
        """
        Start event router in polling mode.

        Args:
            poll_interval: Seconds between polls (default: 1.0)
        """
        logger.info(f"Starting EventRouter with {poll_interval}s poll interval")
        self.running = True

        try:
            while self.running:
                self.poll_and_route()
                time.sleep(poll_interval)
        except KeyboardInterrupt:
            logger.info("EventRouter stopped by user")
            self.running = False
        except Exception as e:
            logger.exception("EventRouter crashed")
            self.running = False
            raise

    def stop(self):
        """Stop event router."""
        logger.info("Stopping EventRouter")
        self.running = False

    def get_stats(self) -> Dict[str, Any]:
        """
        Get event routing statistics.

        Returns:
            Dictionary with routing stats
        """
        total_deliveries = len(self.deliveries)
        successful = sum(1 for d in self.deliveries if d.success)
        failed = total_deliveries - successful

        # Average delivery time
        if total_deliveries > 0:
            avg_duration = sum(d.duration_ms for d in self.deliveries) / total_deliveries
        else:
            avg_duration = 0.0

        # Deliveries by module
        by_module = {}
        for delivery in self.deliveries:
            module = delivery.module_name
            if module not in by_module:
                by_module[module] = {'total': 0, 'success': 0, 'failed': 0}

            by_module[module]['total'] += 1
            if delivery.success:
                by_module[module]['success'] += 1
            else:
                by_module[module]['failed'] += 1

        # Deliveries by event type
        by_event_type = {}
        for delivery in self.deliveries:
            event_type = delivery.event_type
            if event_type not in by_event_type:
                by_event_type[event_type] = {'total': 0, 'success': 0, 'failed': 0}

            by_event_type[event_type]['total'] += 1
            if delivery.success:
                by_event_type[event_type]['success'] += 1
            else:
                by_event_type[event_type]['failed'] += 1

        return {
            'total_deliveries': total_deliveries,
            'successful': successful,
            'failed': failed,
            'success_rate': successful / total_deliveries if total_deliveries > 0 else 0.0,
            'avg_duration_ms': round(avg_duration, 2),
            'last_event_id': self.last_event_id,
            'subscriptions': len(self.subscriptions),
            'by_module': by_module,
            'by_event_type': by_event_type
        }
