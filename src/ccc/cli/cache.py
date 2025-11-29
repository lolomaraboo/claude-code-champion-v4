"""
CLI commands for cache management.

Simple, user-friendly cache commands.
"""

import click
from rich.console import Console
from rich.table import Table
from rich.panel import Panel

console = Console()


@click.group()
def cache():
    """Manage caches."""
    pass


@cache.command("create")
@click.argument("name")
@click.option("--size", default=100, help="Max cache size", type=int)
@click.option("--ttl", default=300, help="TTL in seconds (0=no expiry)", type=int)
@click.option("-d", "--description", default="", help="Cache description")
@click.pass_obj
def cache_create(container, name, size, ttl, description):
    """Create a new cache."""
    try:
        container.cache_service.create_cache(
            cache_name=name,
            max_size=size,
            ttl_seconds=ttl,
            description=description,
        )

        console.print(f"\n[green]✓[/green] Created cache: {name}")
        console.print(f"  Max size: {size}")
        console.print(f"  TTL: {ttl}s")
        if description:
            console.print(f"  Description: {description}")

    except ValueError as e:
        console.print(f"[red]Error: {e}[/red]")
        raise click.Abort()


@cache.command("list")
@click.pass_obj
def cache_list(container):
    """List all caches."""
    caches = container.cache_service.list_caches()

    if not caches:
        console.print("\nNo caches found.")
        return

    # Get stats for each
    all_stats = container.cache_service.get_all_stats()

    # Create table
    table = Table(title=f"\nCaches ({len(caches)} total)")
    table.add_column("Name", style="cyan")
    table.add_column("Size", justify="right", style="yellow")
    table.add_column("Max", justify="right", style="dim")
    table.add_column("Hit Rate", justify="right", style="green")
    table.add_column("Hits", justify="right", style="dim")
    table.add_column("Misses", justify="right", style="dim")
    table.add_column("Evictions", justify="right", style="magenta")

    for cache_name in sorted(caches):
        stats = all_stats.get(cache_name)
        if stats:
            table.add_row(
                cache_name,
                str(stats.size),
                str(stats.max_size),
                f"{stats.hit_rate:.1f}%",
                str(stats.hits),
                str(stats.misses),
                str(stats.evictions),
            )

    console.print(table)


@cache.command("stats")
@click.argument("name")
@click.pass_obj
def cache_stats(container, name):
    """Show cache statistics."""
    if not container.cache_service.cache_exists(name):
        console.print(f"[red]Cache '{name}' not found[/red]")
        raise click.Abort()

    stats = container.cache_service.get_stats(name)

    if not stats:
        console.print(f"[red]No stats available for cache '{name}'[/red]")
        return

    # Show stats in panel
    content = f"""
[bold]Cache:[/bold] {name}

[bold]Current State:[/bold]
  Size: {stats.size} / {stats.max_size} ({stats.utilization:.1f}% full)
  Enabled: {'Yes' if stats.enabled else 'No'}
  TTL: {stats.ttl_seconds}s

[bold]Performance:[/bold]
  Hits: {stats.hits}
  Misses: {stats.misses}
  Hit Rate: {stats.hit_rate:.2f}%
  Total Requests: {stats.total_requests}

[bold]Evictions:[/bold]
  Total: {stats.evictions}
  Eviction Rate: {stats.evictions / max(stats.total_requests, 1) * 100:.1f}%
"""

    console.print(Panel(content.strip(), title=f"Cache Stats: {name}"))


@cache.command("get")
@click.argument("cache_name")
@click.argument("key")
@click.pass_obj
def cache_get(container, cache_name, key):
    """Get value from cache."""
    if not container.cache_service.cache_exists(cache_name):
        console.print(f"[red]Cache '{cache_name}' not found[/red]")
        raise click.Abort()

    value = container.cache_service.get(cache_name, key)

    if value is None:
        console.print(f"[yellow]Cache miss[/yellow] - Key '{key}' not found")
    else:
        console.print(f"[green]Cache hit![/green]")
        console.print(f"Value: {value}")


@cache.command("set")
@click.argument("cache_name")
@click.argument("key")
@click.argument("value")
@click.option("--ttl", type=int, help="Override TTL (seconds)")
@click.pass_obj
def cache_set(container, cache_name, key, value, ttl):
    """Set value in cache."""
    if not container.cache_service.cache_exists(cache_name):
        console.print(f"[red]Cache '{cache_name}' not found[/red]")
        raise click.Abort()

    try:
        container.cache_service.set(cache_name, key, value, ttl_override=ttl)
        console.print(f"[green]✓[/green] Cached: {key} = {value}")
        if ttl:
            console.print(f"  TTL: {ttl}s")
    except ValueError as e:
        console.print(f"[red]Error: {e}[/red]")
        raise click.Abort()


@cache.command("delete")
@click.argument("cache_name")
@click.argument("key")
@click.pass_obj
def cache_delete(container, cache_name, key):
    """Delete key from cache."""
    if not container.cache_service.cache_exists(cache_name):
        console.print(f"[red]Cache '{cache_name}' not found[/red]")
        raise click.Abort()

    success = container.cache_service.delete(cache_name, key)

    if success:
        console.print(f"[green]✓[/green] Deleted key: {key}")
    else:
        console.print(f"[yellow]Key '{key}' not found[/yellow]")


@cache.command("clear")
@click.argument("name")
@click.confirmation_option(prompt="Clear all items from cache?")
@click.pass_obj
def cache_clear(container, name):
    """Clear all items from cache."""
    if not container.cache_service.cache_exists(name):
        console.print(f"[red]Cache '{name}' not found[/red]")
        raise click.Abort()

    count = container.cache_service.clear(name)
    console.print(f"\n[green]✓[/green] Cleared {count} items from cache: {name}")


@cache.command("health")
@click.pass_obj
def cache_health(container):
    """Check cache system health."""
    health = container.cache_service.health_check()

    # Overall status
    status_color = {
        "healthy": "green",
        "warning": "yellow",
        "critical": "red",
    }.get(health.status, "yellow")

    console.print(f"\n[{status_color}]Status: {health.status}[/{status_color}]")

    # Global stats
    if health.stats:
        console.print(f"\nGlobal Statistics:")
        console.print(f"  Total caches: {len(health.stats.caches)}")
        console.print(f"  Total items: {health.stats.total_cached_items}")
        console.print(f"  Global hit rate: {health.stats.global_hit_rate:.1f}%")
        console.print(f"  Total hits: {health.stats.total_hits}")
        console.print(f"  Total misses: {health.stats.total_misses}")
        console.print(f"  Total evictions: {health.stats.total_evictions}")

    # Warnings
    if health.warnings:
        console.print(f"\n[bold]Warnings ({len(health.warnings)}):[/bold]")
        for warning in health.warnings:
            severity_color = {
                "info": "blue",
                "warning": "yellow",
                "critical": "red",
            }.get(warning.severity, "white")

            console.print(f"  [{severity_color}]•[/{severity_color}] {warning.message}")
            console.print(f"    Cache: {warning.cache_name}")
            if warning.value is not None:
                console.print(f"    Value: {warning.value:.1f} (threshold: {warning.threshold:.1f})")
    else:
        console.print("\n[green]No warnings - all caches healthy![/green]")


@cache.command("remove")
@click.argument("name")
@click.confirmation_option(prompt="Delete this cache?")
@click.pass_obj
def cache_remove(container, name):
    """Delete a cache entirely."""
    success = container.cache_service.delete_cache(name)

    if success:
        console.print(f"\n[green]✓[/green] Deleted cache: {name}")
    else:
        console.print(f"[red]Cache '{name}' not found[/red]")
