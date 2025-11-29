"""
CLI commands for Organisator
"""

import asyncio
from pathlib import Path
import click
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.tree import Tree
from rich import box

from organisator.core.analyzer import ProjectAnalyzer
from organisator.core.types import IssueSeverity
from organisator.core.engine.suggestion_engine import SuggestionEngine
from organisator.core.automation import MigrationPlanner, MigrationExecutor


console = Console()


@click.group()
@click.version_option(version="0.1.0")
def main():
    """
    Organisator - Intelligent code organization tool

    Analyze, understand, and improve your codebase structure.
    """
    pass


@main.command()
@click.argument('project_path', type=click.Path(exists=True), default='.')
@click.option(
    '--format',
    type=click.Choice(['detailed', 'summary', 'json']),
    default='detailed',
    help='Output format'
)
@click.option(
    '--save',
    type=click.Path(),
    help='Save analysis results to file'
)
def analyze(project_path, format, save):
    """Analyze project structure and organization"""

    console.print("\n[bold blue]🔍 Analyzing project...[/bold blue]\n")

    # Run analysis
    analyzer = ProjectAnalyzer(Path(project_path))
    result = asyncio.run(analyzer.analyze())

    if format == 'detailed':
        _display_detailed_analysis(result)
    elif format == 'summary':
        _display_summary_analysis(result)
    elif format == 'json':
        _display_json_analysis(result)

    if save:
        _save_analysis(result, save)
        console.print(f"\n[green]✓[/green] Analysis saved to {save}")


def _display_detailed_analysis(result):
    """Display detailed analysis with Rich formatting"""

    # Header
    console.print(Panel(
        f"[bold]📊 Project Analysis: {result.project_path.name}[/bold]",
        style="blue"
    ))

    # Health Score
    score_color = _get_score_color(result.health_score.overall)
    console.print(f"\n[bold]Health Score:[/bold] [{score_color}]{result.health_score.overall:.1f}/100[/{score_color}]")

    # Metrics
    console.print("\n[bold]📈 Metrics:[/bold]")
    metrics_table = Table(show_header=False, box=box.SIMPLE)
    metrics_table.add_column("Metric", style="cyan")
    metrics_table.add_column("Value")

    metrics_to_show = [
        ("Total Files", result.structure.total_files),
        ("Total Lines", result.structure.total_lines),
        ("Max Directory Depth", result.structure.directory_depth),
        ("Module Cohesion", f"{result.metrics['module_cohesion']:.2f}"),
        ("Coupling", f"{result.metrics['coupling']:.2f}"),
        ("Circular Dependencies", len(result.circular_dependencies)),
        ("Orphan Files", len(result.orphan_files)),
    ]

    for metric, value in metrics_to_show:
        metrics_table.add_row(f"  • {metric}", str(value))

    console.print(metrics_table)

    # Score Breakdown
    console.print("\n[bold]📊 Score Breakdown:[/bold]")
    breakdown_table = Table(show_header=True, box=box.ROUNDED)
    breakdown_table.add_column("Component", style="cyan")
    breakdown_table.add_column("Score", justify="right")
    breakdown_table.add_column("Bar")

    for component, score in result.health_score.breakdown.items():
        bar = _create_bar(score, 100)
        color = _get_score_color(score)
        breakdown_table.add_row(
            component.capitalize(),
            f"[{color}]{score:.1f}[/{color}]",
            bar
        )

    console.print(breakdown_table)

    # Issues
    if result.issues:
        console.print(f"\n[bold]⚠️  Issues Found: {len(result.issues)}[/bold]")

        for issue in result.issues[:10]:  # Show first 10
            severity_emoji = _get_severity_emoji(issue.severity)
            severity_color = _get_severity_color(issue.severity)

            console.print(f"  {severity_emoji} [{severity_color}]{issue.severity.value.upper()}[/{severity_color}]: {issue.description}")

            if issue.suggested_fix:
                console.print(f"    [dim]💡 {issue.suggested_fix}[/dim]")

        if len(result.issues) > 10:
            console.print(f"\n  [dim]... and {len(result.issues) - 10} more issues[/dim]")
    else:
        console.print("\n[bold green]✓ No issues found![/bold green]")

    # Suggestions
    console.print("\n[bold cyan]💡 Next Steps:[/bold cyan]")
    console.print("  • Run [bold]organisator suggest[/bold] for improvement recommendations")
    console.print("  • Use [bold]--format json[/bold] to export analysis data")
    console.print("  • Check [bold]--help[/bold] for more options")


def _display_summary_analysis(result):
    """Display summary analysis"""
    score_color = _get_score_color(result.health_score.overall)

    console.print(f"\n[bold]{result.project_path.name}[/bold]")
    console.print(f"Health Score: [{score_color}]{result.health_score.overall:.1f}/100[/{score_color}]")
    console.print(f"Files: {result.structure.total_files}")
    console.print(f"Issues: {len(result.issues)}")
    console.print(f"Circular Dependencies: {len(result.circular_dependencies)}")


def _display_json_analysis(result):
    """Display JSON analysis"""
    import json

    data = {
        'project_path': str(result.project_path),
        'health_score': result.health_score.overall,
        'metrics': {
            'total_files': result.structure.total_files,
            'total_lines': result.structure.total_lines,
            'max_depth': result.structure.directory_depth,
            'module_cohesion': result.metrics['module_cohesion'],
            'coupling': result.metrics['coupling'],
        },
        'issues': [
            {
                'type': issue.type.value,
                'severity': issue.severity.value,
                'description': issue.description,
            }
            for issue in result.issues
        ],
        'circular_dependencies': len(result.circular_dependencies),
        'orphan_files': len(result.orphan_files),
        'timestamp': result.analysis_timestamp,
    }

    console.print_json(data=data)


def _save_analysis(result, output_path):
    """Save analysis to file"""
    import json

    data = {
        'project_path': str(result.project_path),
        'analysis_timestamp': result.analysis_timestamp,
        'health_score': {
            'overall': result.health_score.overall,
            'breakdown': result.health_score.breakdown,
        },
        'structure': {
            'total_files': result.structure.total_files,
            'total_lines': result.structure.total_lines,
            'directory_depth': result.structure.directory_depth,
            'main_language': result.structure.main_language.value,
        },
        'metrics': result.metrics,
        'issues': [
            {
                'type': issue.type.value,
                'severity': issue.severity.value,
                'file_path': str(issue.file_path),
                'description': issue.description,
                'suggested_fix': issue.suggested_fix,
            }
            for issue in result.issues
        ],
    }

    with open(output_path, 'w') as f:
        json.dump(data, f, indent=2, default=str)


def _get_score_color(score: float) -> str:
    """Get color based on score"""
    if score >= 80:
        return "green"
    elif score >= 60:
        return "yellow"
    elif score >= 40:
        return "orange"
    else:
        return "red"


def _get_severity_emoji(severity: IssueSeverity) -> str:
    """Get emoji for severity"""
    return {
        IssueSeverity.LOW: "ℹ️ ",
        IssueSeverity.MEDIUM: "⚠️ ",
        IssueSeverity.HIGH: "🔴",
        IssueSeverity.CRITICAL: "🚨",
    }[severity]


def _get_severity_color(severity: IssueSeverity) -> str:
    """Get color for severity"""
    return {
        IssueSeverity.LOW: "blue",
        IssueSeverity.MEDIUM: "yellow",
        IssueSeverity.HIGH: "orange",
        IssueSeverity.CRITICAL: "red",
    }[severity]


def _create_bar(value: float, max_value: float, width: int = 20) -> str:
    """Create a progress bar"""
    filled = int((value / max_value) * width)
    bar = "█" * filled + "░" * (width - filled)
    return f"[{_get_score_color(value)}]{bar}[/{_get_score_color(value)}]"


@main.command()
@click.argument('project_path', type=click.Path(exists=True), default='.')
def suggest(project_path):
    """Get suggestions for improving project organization"""
    console.print(Panel.fit(
        "[bold cyan]📊 Generating Improvement Suggestions[/bold cyan]",
        border_style="cyan"
    ))

    # Run analysis
    analyzer = ProjectAnalyzer(Path(project_path))
    result = asyncio.run(analyzer.analyze())

    # Display detected patterns
    console.print("\n[bold]🔍 Detected Architectural Patterns:[/bold]")

    if result.patterns:
        patterns_table = Table(box=box.ROUNDED, show_header=True, header_style="bold magenta")
        patterns_table.add_column("Pattern", style="cyan")
        patterns_table.add_column("Confidence", justify="center")
        patterns_table.add_column("Description")

        for pattern in result.patterns:
            confidence_pct = f"{pattern.confidence:.1%}"
            confidence_color = "green" if pattern.confidence >= 0.7 else "yellow" if pattern.confidence >= 0.4 else "red"

            patterns_table.add_row(
                pattern.pattern_name,
                f"[{confidence_color}]{confidence_pct}[/{confidence_color}]",
                pattern.description
            )

        console.print(patterns_table)
    else:
        console.print("  [dim]No clear patterns detected[/dim]")

    # Generate suggestions
    console.print("\n[bold]💡 Improvement Suggestions:[/bold]")

    suggestion_engine = SuggestionEngine()
    suggestions = suggestion_engine.generate_suggestions(result, result.patterns)

    if any(suggestions.values()):
        for category, items in suggestions.items():
            if items:
                emoji = {
                    'architecture': '🏗️ ',
                    'organization': '📁',
                    'refactoring': '🔧',
                    'best_practices': '✨'
                }.get(category, '•')

                console.print(f"\n[bold cyan]{emoji} {category.replace('_', ' ').title()}:[/bold cyan]")
                for suggestion in items:
                    console.print(f"  • {suggestion}")
    else:
        console.print("  [green]✓ No suggestions - your project looks great![/green]")

    # Summary
    console.print(f"\n[dim]Health Score: {result.health_score.overall:.1f}/100[/dim]")


@main.command()
@click.argument('project_path', type=click.Path(exists=True), default='.')
@click.option('--pattern', type=click.Choice(['MVC', 'Feature-Based', 'Clean Architecture']), required=True, help='Target architectural pattern')
@click.option('--dry-run', is_flag=True, default=True, help='Simulate without making changes (default)')
@click.option('--execute', is_flag=True, help='Actually execute the migration (dangerous!)')
def migrate(project_path, pattern, dry_run, execute):
    """Create and execute migration plan to adopt an architectural pattern"""
    project_path = Path(project_path)

    # Execute mode overrides dry_run
    if execute:
        dry_run = False

    console.print(Panel.fit(
        f"[bold cyan]🚀 Migration to {pattern}[/bold cyan]",
        border_style="cyan"
    ))

    # Run analysis
    console.print("\n[dim]Analyzing project...[/dim]")
    analyzer = ProjectAnalyzer(project_path)
    analysis = asyncio.run(analyzer.analyze())

    # Create migration plan
    console.print(f"[dim]Creating migration plan for {pattern}...[/dim]")
    planner = MigrationPlanner(project_path)

    try:
        plan = planner.create_plan(analysis, pattern)
    except ValueError as e:
        console.print(f"[red]Error: {e}[/red]")
        return

    # Display plan preview
    console.print(f"\n[bold]📋 Migration Plan: {plan.name}[/bold]")
    console.print(f"[dim]Plan ID: {plan.plan_id}[/dim]")
    console.print(f"[dim]Steps: {len(plan.steps)} | Affected files: {len(plan.affected_files)} | Est. duration: {plan.estimated_duration_minutes}min[/dim]")

    # Show steps
    console.print("\n[bold]Steps to execute:[/bold]")
    for i, step in enumerate(plan.steps[:10], 1):  # Show first 10
        console.print(f"  {i}. {step.description}")

    if len(plan.steps) > 10:
        console.print(f"  [dim]... and {len(plan.steps) - 10} more steps[/dim]")

    # Execute or dry-run
    console.print()
    if dry_run:
        console.print("[yellow]🔍 DRY RUN MODE - No changes will be made[/yellow]")
    else:
        console.print("[red]⚠️  EXECUTION MODE - Changes will be applied![/red]")
        if not click.confirm("Are you sure you want to proceed?"):
            console.print("[yellow]Migration cancelled[/yellow]")
            return

    executor = MigrationExecutor(project_path)
    result = executor.execute_plan(plan, dry_run=dry_run, backup=not dry_run)

    # Display results
    console.print(f"\n[bold]{'Simulation' if dry_run else 'Execution'} Results:[/bold]")
    console.print(f"  Steps executed: {result['steps_executed']}/{len(plan.steps)}")
    console.print(f"  Steps failed: {result['steps_failed']}")

    if result['backup_path']:
        console.print(f"  Backup created: {result['backup_path']}")

    if result['errors']:
        console.print("\n[red]Errors:[/red]")
        for error in result['errors'][:5]:
            console.print(f"  • Step {error['step']}: {error['error']}")

    if result['success']:
        if dry_run:
            console.print("\n[green]✓ Dry run completed successfully[/green]")
            console.print("[dim]Run with --execute to apply changes[/dim]")
        else:
            console.print("\n[green]✓ Migration completed successfully![/green]")
    else:
        console.print("\n[red]✗ Migration failed with errors[/red]")


if __name__ == '__main__':
    main()
