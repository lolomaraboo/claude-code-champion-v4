#!/usr/bin/env python3
"""
CCC CLI - Main entry point.

Clean, modern CLI using Click and Rich.
"""

import sys
from pathlib import Path

import click
from rich.console import Console
from rich.table import Table

# Add src to path for development
src_path = Path(__file__).parent.parent.parent
if src_path not in sys.path:
    sys.path.insert(0, str(src_path))

from ccc import ServiceContainer, Config, __version__

console = Console()


@click.group()
@click.version_option(version=__version__, prog_name="ccc")
@click.pass_context
def cli(ctx):
    """
    ClaudeCodeChampion (CCC) - Intelligent workflow management.

    Clean, simple, maintainable. v4.0 rebuild.
    """
    # Initialize container and store in context
    try:
        config = Config.load()
        container = ServiceContainer(config)
        ctx.obj = container
    except Exception as e:
        console.print(f"[red]Error initializing CCC: {e}[/red]")
        sys.exit(1)


@cli.command()
@click.pass_obj
def health(container: ServiceContainer):
    """Check system health."""
    health_status = container.health_check()

    # Overall status
    status_color = "green" if health_status["status"] == "healthy" else "yellow"
    console.print(f"\n[{status_color}]Status: {health_status['status']}[/{status_color}]")

    # Config info
    console.print(f"\nProject: {health_status['config']['project_id']}")
    console.print(f"Version: {health_status['config']['version']}")
    console.print(f"Events: {'enabled' if health_status['config']['events_enabled'] else 'disabled'}")

    # Event bus
    if health_status['event_bus']['enabled']:
        console.print(f"\nEvent Bus:")
        console.print(f"  Handlers: {health_status['event_bus']['handler_count']}")
        console.print(f"  Events emitted: {health_status['event_bus']['event_count']}")

    # Repositories
    console.print(f"\nRepositories:")
    for repo_name, repo_health in health_status['repositories'].items():
        status = repo_health.get('status', 'unknown')
        color = "green" if status == "healthy" else "red"
        console.print(f"  [{color}]{repo_name}: {status}[/{color}]")


@cli.command()
@click.pass_obj
def info(container: ServiceContainer):
    """Show system information."""
    from ccc.paths import Paths

    console.print("\n[bold]ClaudeCodeChampion v4.0[/bold]")
    console.print("\nPaths:")
    console.print(f"  Root: {Paths.get_project_root()}")
    console.print(f"  Data: {Paths.get_data_dir()}")
    console.print(f"  Config: {Paths.get_config_path()}")

    console.print("\nServices:")
    console.print("  ✓ IdeaService")
    console.print("  ✓ CacheService")

    console.print("\nRepositories:")
    console.print("  ✓ IdeaRepository")
    console.print("  ✓ CacheRepository")


# Import and register subcommands (after cli is defined)
from ccc.cli.ideas import idea  # noqa: E402
from ccc.cli.cache import cache  # noqa: E402

cli.add_command(idea)
cli.add_command(cache)


if __name__ == "__main__":
    cli()
