"""
Dependency Injection Container.

The ONE place where all dependencies are wired together.
No singletons. No globals. Just clean dependency injection.
"""

import logging
from pathlib import Path
from typing import Optional

from ccc.config import Config
from ccc.events.bus import EventBus
from ccc.paths import Paths
from ccc.repositories.idea_repo import IdeaRepository
from ccc.repositories.cache_repo import CacheRepository
from ccc.services.idea_service import IdeaService
from ccc.services.cache_service import CacheService

logger = logging.getLogger(__name__)


class ServiceContainer:
    """
    Service container for dependency injection.

    This is the ONLY place where components are instantiated and wired together.
    No more global singletons!

    Usage:
        config = Config.load()
        container = ServiceContainer(config)
        idea_service = container.idea_service  # Ready to use!
    """

    def __init__(self, config: Optional[Config] = None):
        """
        Initialize container with configuration.

        Args:
            config: Configuration object. If None, loads default config.
        """
        # Load or use provided config
        self.config = config or Config.load()

        # Ensure data directories exist
        Paths.ensure_data_dirs()

        # Initialize event bus (optional based on config)
        self.event_bus: Optional[EventBus] = None
        if self.config.events.enabled:
            self.event_bus = EventBus()
            logger.debug("Event bus initialized")

        # Initialize repositories
        db_path = self.config.get_db_path()
        cache_db_path = self.config.data_dir / "cache.db"
        self.idea_repository = IdeaRepository(
            db_path=db_path,
            enable_wal=self.config.database.enable_wal_mode,
            enable_fk=self.config.database.enable_foreign_keys,
        )
        self.cache_repository = CacheRepository(
            db_path=cache_db_path,
            enable_wal=self.config.database.enable_wal_mode,
            enable_fk=self.config.database.enable_foreign_keys,
        )
        logger.debug(f"Repositories initialized (db: {db_path}, cache_db: {cache_db_path})")

        # Initialize services with dependencies
        self.idea_service = IdeaService(
            repository=self.idea_repository,
            event_bus=self.event_bus,
        )
        self.cache_service = CacheService(
            repository=self.cache_repository,
            event_bus=self.event_bus,
        )
        logger.debug("Services initialized")

        # Setup event handlers (if event bus enabled)
        if self.event_bus:
            self._setup_event_handlers()

        logger.info("ServiceContainer initialized successfully")

    def _setup_event_handlers(self) -> None:
        """
        Setup event handlers.

        This is where you'd wire up event listeners.
        For example:
        - Log events to file
        - Send notifications
        - Trigger automated workflows
        """
        if not self.event_bus:
            return

        # Example: Log all idea events
        def log_idea_event(data: dict) -> None:
            logger.info(f"Idea event: {data}")

        self.event_bus.subscribe("idea.created", log_idea_event)
        self.event_bus.subscribe("idea.updated", log_idea_event)
        self.event_bus.subscribe("idea.deleted", log_idea_event)

        logger.debug("Event handlers registered")

    def health_check(self) -> dict:
        """
        Check health of all components.

        Returns:
            Health status dictionary
        """
        health = {
            "container": "healthy",
            "config": {
                "project_id": self.config.project_id,
                "version": self.config.version,
                "events_enabled": self.config.events.enabled,
            },
            "event_bus": None,
            "repositories": {},
        }

        # Event bus health
        if self.event_bus:
            health["event_bus"] = {
                "enabled": True,
                "handler_count": self.event_bus.get_handler_count(),
                "event_count": self.event_bus.event_count,
            }
        else:
            health["event_bus"] = {"enabled": False}

        # Repository health
        try:
            idea_health = self.idea_repository.health_check()
            health["repositories"]["idea"] = idea_health
        except Exception as e:
            health["repositories"]["idea"] = {
                "status": "unhealthy",
                "error": str(e),
            }

        # Overall status
        if all(
            repo.get("status") == "healthy"
            for repo in health["repositories"].values()
        ):
            health["status"] = "healthy"
        else:
            health["status"] = "degraded"

        return health

    def shutdown(self) -> None:
        """
        Graceful shutdown.

        Clean up resources, close connections, etc.
        """
        logger.info("Shutting down ServiceContainer...")

        if self.event_bus:
            self.event_bus.clear_handlers()

        # Close any open database connections
        # (SQLite connections are closed automatically with context managers)

        logger.info("ServiceContainer shut down")

    def __enter__(self):
        """Context manager support."""
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager cleanup."""
        self.shutdown()
