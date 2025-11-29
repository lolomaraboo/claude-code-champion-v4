"""
MemoryGuard CLI Commands

Provides interactive commands for memory attribution verification:
- verify: Verify and correct project attribution
- check: Read-only project detection
- status: Show current configuration
"""

import click
from pathlib import Path
from typing import Optional
import sys

try:
    from rich.console import Console
    from rich.table import Table
    from rich.panel import Panel
    from rich import box
    RICH_AVAILABLE = True
except ImportError:
    RICH_AVAILABLE = False

from memory_guard.core.types import VerificationMode
from memory_guard.core.verification.guardian import MemoryGuardian
from memory_guard.core.config_manager import ConfigManager


console = Console() if RICH_AVAILABLE else None


@click.group()
@click.version_option(version="0.4.0-phase4", prog_name="memoryguard")
def cli():
    """MemoryGuard - Memory Attribution Verification Tool"""
    pass


@cli.command()
@click.option(
    "--project",
    "-p",
    help="Expected project for verification (required for correction)",
    type=str,
)
@click.option(
    "--mode",
    "-m",
    type=click.Choice(["MANUAL", "SEMI_AUTO", "AUTO"], case_sensitive=False),
    help="Verification mode (default: from config or MANUAL)",
)
@click.option(
    "--threshold",
    "-t",
    type=float,
    help="Confidence threshold for SEMI_AUTO mode (0.0-1.0)",
)
@click.option(
    "--config",
    "-c",
    type=click.Path(exists=True),
    help="Path to .memoryguardrc config file",
)
def verify(
    project: Optional[str],
    mode: Optional[str],
    threshold: Optional[float],
    config: Optional[str],
):
    """
    Verify project attribution for current work session.

    Examples:
      memoryguard verify --project MemoryGuard
      memoryguard verify --project MemoryGuard --mode SEMI_AUTO
      memoryguard verify --mode AUTO --threshold 0.8
    """
    try:
        # Load configuration
        config_path = Path(config) if config else None
        config_manager = ConfigManager(config_path=config_path)
        config_data = config_manager.load_config()

        # Determine mode
        if mode:
            verification_mode = VerificationMode(mode.lower())
        elif config_data.get("mode"):
            verification_mode = VerificationMode(config_data["mode"])
        else:
            verification_mode = VerificationMode.MANUAL

        # Determine threshold
        if threshold is not None:
            confidence_threshold = threshold
        elif config_data.get("confidence_threshold") is not None:
            confidence_threshold = config_data["confidence_threshold"]
        else:
            confidence_threshold = 0.7

        # Initialize guardian
        guardian = MemoryGuardian(
            mode=verification_mode,
            confidence_threshold=confidence_threshold,
        )

        # Display configuration
        if RICH_AVAILABLE:
            console.print(
                Panel(
                    f"[cyan]Mode:[/cyan] {verification_mode.value.upper()}\n"
                    f"[cyan]Threshold:[/cyan] {confidence_threshold:.2f}",
                    title="MemoryGuard Configuration",
                    box=box.ROUNDED,
                )
            )
        else:
            click.echo(f"\n=== MemoryGuard Configuration ===")
            click.echo(f"Mode: {verification_mode.value.upper()}")
            click.echo(f"Threshold: {confidence_threshold:.2f}\n")

        # Run verification
        if project:
            # Verification with correction
            final_project, was_corrected = guardian.verify_and_prompt(
                expected_project=project
            )

            if RICH_AVAILABLE:
                if was_corrected:
                    console.print(
                        f"\n[green]✓[/green] Project corrected: "
                        f"[yellow]{project}[/yellow] → [green]{final_project}[/green]"
                    )
                else:
                    console.print(
                        f"\n[green]✓[/green] Project attribution verified: "
                        f"[green]{final_project}[/green]"
                    )
            else:
                if was_corrected:
                    click.echo(f"\n✓ Project corrected: {project} → {final_project}")
                else:
                    click.echo(f"\n✓ Project attribution verified: {final_project}")
        else:
            # Read-only detection
            project_id, confidence, evidence = guardian.get_best_project()

            if RICH_AVAILABLE:
                console.print(
                    Panel(
                        f"[cyan]Project:[/cyan] {project_id or 'None'}\n"
                        f"[cyan]Confidence:[/cyan] {confidence:.1%}",
                        title="Detected Project",
                        box=box.ROUNDED,
                    )
                )

                if evidence:
                    table = Table(title="Evidence", box=box.SIMPLE)
                    table.add_column("Evidence", style="cyan")
                    for e in evidence[:5]:
                        table.add_row(e)
                    console.print(table)
            else:
                click.echo(f"\n=== Detected Project ===")
                click.echo(f"Project: {project_id or 'None'}")
                click.echo(f"Confidence: {confidence:.1%}\n")

                if evidence:
                    click.echo("Evidence:")
                    for i, e in enumerate(evidence[:5], 1):
                        click.echo(f"  {i}. {e}")

            click.echo(
                "\nTip: Use --project <name> to verify against expected project"
            )

        sys.exit(0)

    except Exception as e:
        if RICH_AVAILABLE:
            console.print(f"[red]Error:[/red] {e}", style="bold")
        else:
            click.echo(f"Error: {e}", err=True)
        sys.exit(1)


@cli.command()
@click.option(
    "--format",
    "-f",
    type=click.Choice(["detailed", "summary"], case_sensitive=False),
    default="detailed",
    help="Output format",
)
@click.option(
    "--config",
    "-c",
    type=click.Path(exists=True),
    help="Path to .memoryguardrc config file",
)
def check(format: str, config: Optional[str]):
    """
    Check current project without verification (read-only).

    Analyzes your current work context and displays the detected project
    with confidence score and evidence, without performing any corrections.

    Examples:
      memoryguard check
      memoryguard check --format summary
    """
    try:
        # Load configuration (optional)
        config_path = Path(config) if config else None
        config_manager = ConfigManager(config_path=config_path)
        config_data = config_manager.load_config()

        # Initialize guardian
        guardian = MemoryGuardian()

        # Get best project
        project_id, confidence, evidence = guardian.get_best_project()

        if format == "summary":
            # Summary output
            if RICH_AVAILABLE:
                console.print(f"[cyan]Project:[/cyan] {project_id or 'None'}")
                console.print(f"[cyan]Confidence:[/cyan] {confidence:.1%}")
            else:
                click.echo(f"Project: {project_id or 'None'}")
                click.echo(f"Confidence: {confidence:.1%}")
        else:
            # Detailed output
            if RICH_AVAILABLE:
                # Main panel
                console.print(
                    Panel(
                        f"[cyan]Project:[/cyan] {project_id or 'None'}\n"
                        f"[cyan]Confidence:[/cyan] {confidence:.1%}",
                        title="Detected Project",
                        box=box.ROUNDED,
                    )
                )

                # Evidence table
                if evidence:
                    table = Table(title="Evidence", box=box.SIMPLE)
                    table.add_column("#", style="dim", width=3)
                    table.add_column("Evidence", style="cyan")
                    for i, e in enumerate(evidence[:10], 1):
                        table.add_row(str(i), e)
                    console.print(table)

                # Available projects
                projects = guardian.get_available_projects()
                if projects:
                    console.print(
                        f"\n[dim]Available projects:[/dim] {', '.join(projects)}"
                    )
            else:
                click.echo("\n=== Detected Project ===")
                click.echo(f"Project: {project_id or 'None'}")
                click.echo(f"Confidence: {confidence:.1%}\n")

                if evidence:
                    click.echo("Evidence:")
                    for i, e in enumerate(evidence[:10], 1):
                        click.echo(f"  {i}. {e}")

                projects = guardian.get_available_projects()
                if projects:
                    click.echo(f"\nAvailable projects: {', '.join(projects)}")

        sys.exit(0)

    except Exception as e:
        if RICH_AVAILABLE:
            console.print(f"[red]Error:[/red] {e}", style="bold")
        else:
            click.echo(f"Error: {e}", err=True)
        sys.exit(1)


@cli.command()
@click.option(
    "--config",
    "-c",
    type=click.Path(exists=True),
    help="Path to .memoryguardrc config file",
)
def status(config: Optional[str]):
    """
    Show MemoryGuard configuration and status.

    Displays current configuration, available projects, and system status.

    Examples:
      memoryguard status
      memoryguard status --config .memoryguardrc
    """
    try:
        # Load configuration
        config_path = Path(config) if config else None
        config_manager = ConfigManager(config_path=config_path)
        config_data = config_manager.load_config()

        # Get mode and threshold
        mode = config_data.get("mode", "manual")
        threshold = config_data.get("confidence_threshold", 0.7)

        # Initialize guardian
        guardian = MemoryGuardian(
            mode=VerificationMode(mode),
            confidence_threshold=threshold,
        )

        # Get available projects
        projects = guardian.get_available_projects()

        if RICH_AVAILABLE:
            # Configuration panel
            console.print(
                Panel(
                    f"[cyan]Mode:[/cyan] {mode.upper()}\n"
                    f"[cyan]Confidence Threshold:[/cyan] {threshold:.2f}\n"
                    f"[cyan]Config File:[/cyan] {config_path or 'default (none)'}",
                    title="Configuration",
                    box=box.ROUNDED,
                )
            )

            # Projects table
            if projects:
                table = Table(title="Available Projects", box=box.SIMPLE)
                table.add_column("#", style="dim", width=3)
                table.add_column("Project", style="cyan")
                for i, proj in enumerate(projects, 1):
                    table.add_row(str(i), proj)
                console.print(table)

            # Mode descriptions
            console.print("\n[bold]Verification Modes:[/bold]")
            console.print(
                "  [cyan]MANUAL[/cyan]     - Always ask for confirmation (safe default)"
            )
            console.print(
                "  [cyan]SEMI_AUTO[/cyan]  - Auto-correct if confidence >= threshold"
            )
            console.print(
                "  [cyan]AUTO[/cyan]       - Always auto-correct with logging"
            )

            # Tips
            console.print(
                "\n[dim]Tip: Create .memoryguardrc in your home or project directory "
                "to customize settings[/dim]"
            )
        else:
            click.echo("\n=== MemoryGuard Status ===")
            click.echo(f"\nConfiguration:")
            click.echo(f"  Mode: {mode.upper()}")
            click.echo(f"  Confidence Threshold: {threshold:.2f}")
            click.echo(f"  Config File: {config_path or 'default (none)'}")

            if projects:
                click.echo(f"\nAvailable Projects:")
                for i, proj in enumerate(projects, 1):
                    click.echo(f"  {i}. {proj}")

            click.echo("\nVerification Modes:")
            click.echo("  MANUAL     - Always ask for confirmation (safe default)")
            click.echo("  SEMI_AUTO  - Auto-correct if confidence >= threshold")
            click.echo("  AUTO       - Always auto-correct with logging")

            click.echo(
                "\nTip: Create .memoryguardrc in your home or project directory "
                "to customize settings"
            )

        sys.exit(0)

    except Exception as e:
        if RICH_AVAILABLE:
            console.print(f"[red]Error:[/red] {e}", style="bold")
        else:
            click.echo(f"Error: {e}", err=True)
        sys.exit(1)


if __name__ == "__main__":
    cli()
