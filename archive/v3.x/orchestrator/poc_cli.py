#!/usr/bin/env python3
"""
CCC v3 Phase 0 POC - Dynamic Module Loading CLI

Proof-of-concept CLI demonstrating:
1. Dynamic module discovery from .ccc-module manifests
2. Dynamic command generation from module metadata
3. Module execution via orchestrator

This is a simplified POC. Phase 2 will integrate into main ccc CLI.

Usage:
    ./poc_cli.py                    # Show available modules
    ./poc_cli.py ideas add "Test"   # Execute module command
    ./poc_cli.py ideas list         # List ideas
    ./poc_cli.py stats              # Show orchestrator stats
"""

import sys
import click
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from orchestrator.registry import ModuleRegistry
from orchestrator.module_loader import ModuleLoader


# Initialize orchestrator
print("🔧 Initializing CCC v3 Orchestrator (POC)...")
registry = ModuleRegistry()
discovered = registry.discover_modules("projects/")
loader = ModuleLoader(registry)

print(f"✅ Discovered {len(discovered)} module(s)")
for module in discovered:
    print(f"   - {module.name} v{module.version} ({len(module.commands)} commands)")
print()


@click.group()
@click.version_option(version='0.1.0-poc', prog_name='ccc-v3-poc')
def cli():
    """CCC v3 POC - Dynamic Module Loading Demonstration"""
    pass


@cli.command('stats')
def orchestrator_stats():
    """Show orchestrator statistics."""
    stats = registry.get_stats()

    click.echo("\n📊 Orchestrator Statistics\n")
    click.echo(f"{'='*60}")
    click.echo(f"Total Modules:  {stats['total_modules']}")
    click.echo(f"Total Commands: {stats['total_commands']}")
    click.echo(f"Total Events (emit): {stats['total_events_emit']}")
    click.echo(f"Total Events (listen): {stats['total_events_listen']}")
    click.echo()

    click.echo("Registered Modules:")
    for module_name in stats['modules']:
        module = registry.get(module_name)
        click.echo(f"  📦 {module.name} v{module.version}")
        click.echo(f"     {module.description}")
        click.echo(f"     Commands: {len(module.commands)}")
        click.echo(f"     Path: {module.path}")
        click.echo()

    click.echo(f"{'='*60}\n")


@cli.command('modules')
def list_modules():
    """List all discovered modules."""
    modules = registry.list_modules()

    if not modules:
        click.echo("❌ No modules found")
        return

    click.echo(f"\n📦 Discovered Modules ({len(modules)})\n")

    for module in modules:
        click.echo(f"🔹 {module.name} v{module.version}")
        click.echo(f"   {module.description}")
        click.echo(f"   Commands: {', '.join(module.commands)}")
        click.echo(f"   Location: {module.path}")
        click.echo()


# Dynamically create module groups
# For each registered module, create a Click group with its commands

for module in registry.list_modules():
    # Create module group (e.g., "ideas")
    @cli.group(name=module.name, help=f"{module.description} (v{module.version})")
    @click.pass_context
    def module_group(ctx):
        # Store module name in context for command execution
        ctx.ensure_object(dict)
        # Find module name from command path
        # This is a bit hacky but works for POC
        pass

    # For POC, we'll use execute_raw to pass through to module CLI
    # This preserves formatting, colors, and interactive features

    @module_group.command(
        name='_execute',
        context_settings=dict(ignore_unknown_options=True, allow_extra_args=True)
    )
    @click.pass_context
    def execute_passthrough(ctx):
        """Execute module command (passthrough)."""
        # Get module name from parent group
        module_name = ctx.parent.info_name

        # Get command and args from ctx.args
        if not ctx.args:
            click.echo(f"Usage: {ctx.parent.command_path} <command> [args]")
            click.echo(f"\nAvailable commands: {', '.join(module.commands)}")
            sys.exit(1)

        command = ctx.args[0]
        args = ctx.args[1:] if len(ctx.args) > 1 else []

        # Execute via loader (raw = direct stdout/stderr)
        try:
            loader.execute_raw(module_name, command, args)
        except Exception as e:
            click.echo(f"❌ Error: {e}", err=True)
            sys.exit(1)


# Simpler approach: Create dedicated commands for known modules
# This is cleaner and avoids Click dynamic generation issues

@cli.group('ideas')
def ideas_group():
    """Rapid idea capture with AI classification"""
    pass


@ideas_group.command(
    context_settings=dict(ignore_unknown_options=True, allow_extra_args=True, allow_interspersed_args=False)
)
@click.argument('command')
@click.argument('args', nargs=-1)
def execute(command, args):
    """Execute idea-capture command."""
    try:
        loader.execute_raw('ideas', command, list(args))
    except Exception as e:
        click.echo(f"❌ Error: {e}", err=True)
        sys.exit(1)


# Create convenience aliases for common commands
@ideas_group.command('add')
@click.argument('title')
@click.option('-d', '--description', default='', help='Idea description')
@click.option('-p', '--priority', type=click.Choice(['high', 'medium', 'low']), default='medium')
@click.option('--tags', help='Comma-separated tags')
def ideas_add(title, description, priority, tags):
    """Quick add idea (convenience wrapper)."""
    args = [title]
    if description:
        args.extend(['-d', description])
    if priority:
        args.extend(['-p', priority])
    if tags:
        args.extend(['--tags', tags])

    result = loader.execute('ideas', 'add', args)
    if result.success:
        click.echo(result.stdout)
    else:
        click.echo(result.stderr, err=True)
        sys.exit(result.returncode)


@ideas_group.command('list')
@click.option('-s', '--status', help='Filter by status')
@click.option('-p', '--priority', help='Filter by priority')
@click.option('-l', '--limit', type=int, default=20, help='Max results')
def ideas_list(status, priority, limit):
    """List ideas (convenience wrapper)."""
    args = []
    if status:
        args.extend(['--status', status])
    if priority:
        args.extend(['--priority', priority])
    args.extend(['--limit', str(limit)])

    result = loader.execute('ideas', 'list', args)
    if result.success:
        click.echo(result.stdout)
    else:
        click.echo(result.stderr, err=True)
        sys.exit(result.returncode)


@ideas_group.command('stats')
def ideas_stats():
    """Show idea statistics (convenience wrapper)."""
    result = loader.execute('ideas', 'stats', [])
    if result.success:
        click.echo(result.stdout)
    else:
        click.echo(result.stderr, err=True)
        sys.exit(result.returncode)


if __name__ == '__main__':
    cli()
