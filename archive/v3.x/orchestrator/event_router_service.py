"""
Event Router Service - Background service for routing events to modules.

Runs EventRouter as a daemon process that continuously polls Event Bus
and routes events to listening modules.

Architecture:
- Daemon process with PID file for process management
- Continuous polling with configurable interval
- Graceful shutdown on SIGTERM/SIGINT
- Status tracking and statistics persistence
"""

import os
import sys
import signal
import time
import logging
import json
from pathlib import Path
from typing import Optional
from datetime import datetime

from orchestrator.event_router import EventRouter
from orchestrator.registry import ModuleRegistry
from orchestrator.module_loader import ModuleLoader


logger = logging.getLogger(__name__)


class EventRouterService:
    """Background service for EventRouter."""

    def __init__(
        self,
        poll_interval: float = 1.0,
        pid_file: Optional[str] = None,
        stats_file: Optional[str] = None
    ):
        """
        Initialize EventRouter service.

        Args:
            poll_interval: Seconds between Event Bus polls (default: 1.0)
            pid_file: Path to PID file (default: .mem0/event_router.pid)
            stats_file: Path to stats file (default: .mem0/event_router_stats.json)
        """
        self.poll_interval = poll_interval

        # Default paths
        if pid_file is None:
            script_dir = Path(__file__).parent.parent
            pid_file = script_dir / ".mem0" / "event_router.pid"

        if stats_file is None:
            script_dir = Path(__file__).parent.parent
            stats_file = script_dir / ".mem0" / "event_router_stats.json"

        self.pid_file = Path(pid_file)
        self.stats_file = Path(stats_file)
        self.pid_file.parent.mkdir(parents=True, exist_ok=True)
        self.stats_file.parent.mkdir(parents=True, exist_ok=True)

        # Service state
        self.running = False
        self.router: Optional[EventRouter] = None
        self.start_time: Optional[datetime] = None

        # Setup signal handlers
        signal.signal(signal.SIGTERM, self._signal_handler)
        signal.signal(signal.SIGINT, self._signal_handler)

    def _signal_handler(self, signum, frame):
        """Handle shutdown signals gracefully."""
        logger.info(f"Received signal {signum}, shutting down...")
        self.stop()

    def is_running(self) -> bool:
        """
        Check if service is running.

        Returns:
            True if PID file exists and process is running
        """
        if not self.pid_file.exists():
            return False

        try:
            with open(self.pid_file, 'r') as f:
                pid = int(f.read().strip())

            # Check if process exists
            os.kill(pid, 0)
            return True
        except (ValueError, ProcessLookupError, OSError):
            # PID file exists but process is dead - clean up
            self.pid_file.unlink()
            return False

    def get_pid(self) -> Optional[int]:
        """Get PID of running service."""
        if not self.pid_file.exists():
            return None

        try:
            with open(self.pid_file, 'r') as f:
                return int(f.read().strip())
        except (ValueError, OSError):
            return None

    def start(self, daemonize: bool = False):
        """
        Start EventRouter service.

        Args:
            daemonize: If True, fork to background (Unix only)
        """
        # Check if already running
        if self.is_running():
            pid = self.get_pid()
            raise RuntimeError(f"EventRouter service already running (PID: {pid})")

        # Initialize EventRouter
        logger.info("Initializing EventRouter...")
        registry = ModuleRegistry()
        loader = ModuleLoader(registry)
        self.router = EventRouter(registry, loader)

        # Daemonize if requested
        if daemonize and hasattr(os, 'fork'):
            self._daemonize()

        # Write PID file
        with open(self.pid_file, 'w') as f:
            f.write(str(os.getpid()))

        logger.info(f"EventRouter service started (PID: {os.getpid()})")
        self.running = True
        self.start_time = datetime.now()

        # Run event loop
        self._run_loop()

    def _daemonize(self):
        """Fork process to background (Unix only)."""
        try:
            # First fork
            pid = os.fork()
            if pid > 0:
                # Parent process exits
                sys.exit(0)
        except OSError as e:
            sys.stderr.write(f"Fork #1 failed: {e}\n")
            sys.exit(1)

        # Decouple from parent environment
        os.chdir('/')
        os.setsid()
        os.umask(0)

        try:
            # Second fork
            pid = os.fork()
            if pid > 0:
                # Parent process exits
                sys.exit(0)
        except OSError as e:
            sys.stderr.write(f"Fork #2 failed: {e}\n")
            sys.exit(1)

        # Redirect standard file descriptors
        sys.stdout.flush()
        sys.stderr.flush()

        with open(os.devnull, 'r') as f:
            os.dup2(f.fileno(), sys.stdin.fileno())

        with open(os.devnull, 'a+') as f:
            os.dup2(f.fileno(), sys.stdout.fileno())

        with open(os.devnull, 'a+') as f:
            os.dup2(f.fileno(), sys.stderr.fileno())

    def _run_loop(self):
        """Main event loop."""
        logger.info(f"Starting event loop (poll interval: {self.poll_interval}s)")

        try:
            while self.running:
                # Poll and route events
                deliveries = self.router.poll_and_route()

                if deliveries:
                    logger.debug(f"Routed {len(deliveries)} events")

                # Save stats periodically
                self._save_stats()

                # Sleep until next poll
                time.sleep(self.poll_interval)

        except KeyboardInterrupt:
            logger.info("Interrupted by user")
        except Exception as e:
            logger.exception("Event loop crashed")
            raise
        finally:
            self.stop()

    def stop(self):
        """Stop EventRouter service."""
        if not self.running:
            return

        logger.info("Stopping EventRouter service...")
        self.running = False

        # Save final stats
        self._save_stats()

        # Remove PID file
        if self.pid_file.exists():
            self.pid_file.unlink()

        logger.info("EventRouter service stopped")

    def _save_stats(self):
        """Save routing statistics to file."""
        if not self.router:
            return

        stats = self.router.get_stats()

        # Add service metadata
        stats['service'] = {
            'pid': os.getpid(),
            'start_time': self.start_time.isoformat() if self.start_time else None,
            'uptime_seconds': (datetime.now() - self.start_time).total_seconds() if self.start_time else 0,
            'poll_interval': self.poll_interval
        }

        try:
            with open(self.stats_file, 'w') as f:
                json.dump(stats, f, indent=2)
        except Exception as e:
            logger.error(f"Failed to save stats: {e}")

    def get_stats(self) -> dict:
        """
        Get current statistics.

        Returns:
            Statistics dictionary (from file if service is not in this process)
        """
        if self.router:
            # Service running in this process
            return self.router.get_stats()

        # Load from stats file
        if self.stats_file.exists():
            try:
                with open(self.stats_file, 'r') as f:
                    return json.load(f)
            except Exception as e:
                logger.error(f"Failed to load stats: {e}")
                return {}

        return {}

    def get_status(self) -> dict:
        """
        Get service status.

        Returns:
            Status dictionary with service state
        """
        is_running = self.is_running()
        pid = self.get_pid()

        status = {
            'running': is_running,
            'pid': pid
        }

        if is_running and self.stats_file.exists():
            stats = self.get_stats()
            if 'service' in stats:
                status.update(stats['service'])

        return status


def main():
    """CLI entry point for running service."""
    import argparse

    parser = argparse.ArgumentParser(description='EventRouter Service')
    parser.add_argument('--poll-interval', type=float, default=1.0,
                        help='Poll interval in seconds (default: 1.0)')
    parser.add_argument('--daemon', action='store_true',
                        help='Run as daemon (background process)')
    parser.add_argument('--log-level', default='INFO',
                        choices=['DEBUG', 'INFO', 'WARNING', 'ERROR'],
                        help='Logging level')

    args = parser.parse_args()

    # Setup logging
    logging.basicConfig(
        level=getattr(logging, args.log_level),
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )

    # Create and start service
    service = EventRouterService(poll_interval=args.poll_interval)

    try:
        service.start(daemonize=args.daemon)
    except RuntimeError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        logging.exception("Service failed")
        sys.exit(1)


if __name__ == '__main__':
    main()
