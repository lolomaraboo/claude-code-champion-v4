#!/usr/bin/env python3
"""
Cache Manager CLI

Command-line interface for cache management operations.

Commands:
- stats: View cache statistics
- clear: Clear caches (all, specific, pattern)
- config: View/update configuration
- health: Health check
- benchmark: Performance testing
- handle-event: EventRouter integration

Author: ClaudeCodeChampion Team
Date: 2025-11-14
Version: 2.0.0
"""

import json
import sys
import time
from pathlib import Path
from typing import Optional

import click
import yaml

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).resolve().parent))

# Support both relative and absolute imports
try:
    from .manager import get_cache_manager
    from .models import BenchmarkResult
except ImportError:
    from manager import get_cache_manager
    from models import BenchmarkResult


@click.group()
@click.version_option(version="2.0.0")
def cli():
    """Cache Manager - CCC v3 Module for intelligent caching."""
    pass


@cli.command()
@click.option("--format", type=click.Choice(["text", "json"]), default="text", help="Output format")
@click.option("--cache", help="Show stats for specific cache only")
def stats(format: str, cache: Optional[str]):
    """View cache statistics."""
    try:
        cache_mgr = get_cache_manager()
        stats_data = cache_mgr.get_stats()

        if cache:
            # Show specific cache stats
            if cache not in stats_data["caches"]:
                click.echo(f"Error: Unknown cache '{cache}'", err=True)
                click.echo(f"Available caches: {', '.join(stats_data['caches'].keys())}")
                sys.exit(1)

            cache_stats = stats_data["caches"][cache]

            if format == "json":
                click.echo(json.dumps({cache: cache_stats}, indent=2))
            else:
                _print_cache_stats(cache, cache_stats)
        else:
            # Show all stats
            if format == "json":
                click.echo(json.dumps(stats_data, indent=2))
            else:
                _print_all_stats(stats_data)

    except Exception as e:
        click.echo(f"Error: {e}", err=True)
        sys.exit(1)


def _print_cache_stats(name: str, stats: dict):
    """Print statistics for a single cache."""
    enabled_str = "✅" if stats["enabled"] else "❌"
    click.echo(f"\n📦 {name.upper()} Cache {enabled_str}")
    click.echo(f"   Size: {stats['size']}/{stats['max_size']} ({_calc_utilization(stats)}%)")
    click.echo(f"   Hit rate: {stats['hit_rate']}%")
    click.echo(f"   Hits: {stats['hits']}")
    click.echo(f"   Misses: {stats['misses']}")
    click.echo(f"   Evictions: {stats['evictions']}")
    click.echo(f"   TTL: {stats['ttl_seconds']}s")


def _print_all_stats(stats: dict):
    """Print statistics for all caches."""
    click.echo("\n" + "=" * 70)
    click.echo("📊 CACHE STATISTICS")
    click.echo("=" * 70)
    click.echo(f"Version: {stats['cache_version']}")
    click.echo(f"Created: {stats['created_at']}")
    click.echo(f"Config: {stats['config_path']}")
    click.echo(f"Global enabled: {stats['global_enabled']}")
    click.echo(f"Total cached items: {stats['total_cached_items']}")
    click.echo()

    for cache_name, cache_stats in stats["caches"].items():
        _print_cache_stats(cache_name, cache_stats)
        click.echo()

    click.echo("=" * 70)


def _calc_utilization(stats: dict) -> float:
    """Calculate cache utilization percentage."""
    if stats["max_size"] == 0:
        return 0.0
    return round((stats["size"] / stats["max_size"]) * 100, 2)


@cli.command()
@click.argument("target", required=False, default="all")
@click.option("--pattern", help="Clear keys matching pattern (supports * wildcard)")
@click.option("--yes", "-y", is_flag=True, help="Skip confirmation")
def clear(target: str, pattern: Optional[str], yes: bool):
    """
    Clear caches.

    TARGET can be 'all' or a specific cache name (memories, search, tags, batch_tags, metadata).
    """
    try:
        cache_mgr = get_cache_manager()

        # Confirmation
        if not yes:
            if target == "all":
                msg = "Clear ALL caches?"
            elif pattern:
                msg = f"Clear keys matching '{pattern}' in {target} cache?"
            else:
                msg = f"Clear {target} cache?"

            if not click.confirm(msg):
                click.echo("Cancelled.")
                return

        # Clear caches
        if target == "all":
            result = cache_mgr.clear_all()
            click.echo("\n✅ Cleared all caches:")
            for cache_name, count in result.items():
                click.echo(f"   {cache_name}: {count} items")
        else:
            # Validate cache name
            valid_caches = ["memories", "search", "tags", "batch_tags", "metadata"]
            if target not in valid_caches:
                click.echo(f"Error: Unknown cache '{target}'", err=True)
                click.echo(f"Valid caches: {', '.join(valid_caches)}")
                sys.exit(1)

            if pattern:
                # Clear with pattern
                cache = getattr(cache_mgr, f"{target}_cache")
                count = cache.invalidate_pattern(pattern)
                click.echo(f"\n✅ Cleared {count} keys matching '{pattern}' in {target} cache")
            else:
                # Clear entire cache
                count = cache_mgr.clear_cache(target)
                click.echo(f"\n✅ Cleared {target} cache ({count} items)")

    except Exception as e:
        click.echo(f"Error: {e}", err=True)
        sys.exit(1)


@cli.command()
@click.option("--format", type=click.Choice(["text", "yaml", "json"]), default="yaml", help="Output format")
def config(format: str):
    """View cache configuration."""
    try:
        cache_mgr = get_cache_manager()
        config_data = cache_mgr.config

        if format == "json":
            click.echo(json.dumps(config_data, indent=2))
        elif format == "yaml":
            click.echo(yaml.dump(config_data, default_flow_style=False))
        else:
            # Text format
            click.echo("\n📋 CACHE CONFIGURATION")
            click.echo("=" * 70)
            click.echo(f"Config file: {cache_mgr.config_path}")
            click.echo()
            click.echo("Global settings:")
            for key, value in config_data.get("global", {}).items():
                click.echo(f"  {key}: {value}")
            click.echo()
            click.echo("Cache configurations:")
            for cache_name, cache_config in config_data.get("caches", {}).items():
                click.echo(f"\n  {cache_name}:")
                for key, value in cache_config.items():
                    click.echo(f"    {key}: {value}")

    except Exception as e:
        click.echo(f"Error: {e}", err=True)
        sys.exit(1)


@cli.command()
@click.option("--format", type=click.Choice(["text", "json"]), default="text", help="Output format")
def health(format: str):
    """Check cache health and display warnings."""
    try:
        cache_mgr = get_cache_manager()
        health_data = cache_mgr.get_health()

        if format == "json":
            click.echo(json.dumps(health_data, indent=2))
        else:
            # Text format
            status = health_data["status"]
            warnings = health_data["warnings"]

            if status == "healthy":
                click.echo("\n✅ Cache health: HEALTHY")
            else:
                click.echo(f"\n⚠️  Cache health: {status.upper()}")

            if warnings:
                click.echo(f"\n⚠️  {len(warnings)} warning(s):")
                for warning in warnings:
                    click.echo(f"   • {warning}")
            else:
                click.echo("\n✅ No warnings")

            # Show summary stats
            click.echo("\n📊 Summary:")
            stats = health_data["stats"]
            total_hits = sum(c["hits"] for c in stats["caches"].values())
            total_misses = sum(c["misses"] for c in stats["caches"].values())
            total_requests = total_hits + total_misses
            global_hit_rate = (total_hits / total_requests * 100) if total_requests > 0 else 0

            click.echo(f"   Total cached items: {stats['total_cached_items']}")
            click.echo(f"   Global hit rate: {global_hit_rate:.2f}%")
            click.echo(f"   Total requests: {total_requests}")

    except Exception as e:
        click.echo(f"Error: {e}", err=True)
        sys.exit(1)


@cli.command()
@click.option("--operations", "-n", default=10000, help="Number of operations to perform")
@click.option("--cache", default="memories", help="Cache to benchmark")
def benchmark(operations: int, cache: str):
    """Run performance benchmark on cache."""
    try:
        cache_mgr = get_cache_manager()

        # Validate cache name
        valid_caches = ["memories", "search", "tags", "batch_tags", "metadata"]
        if cache not in valid_caches:
            click.echo(f"Error: Unknown cache '{cache}'", err=True)
            click.echo(f"Valid caches: {', '.join(valid_caches)}")
            sys.exit(1)

        cache_obj = getattr(cache_mgr, f"{cache}_cache")

        click.echo(f"\n🏃 Running benchmark on {cache} cache...")
        click.echo(f"   Operations: {operations:,}")
        click.echo()

        # Benchmark PUT operations
        click.echo("1️⃣  Benchmarking PUT operations...")
        start = time.time()
        for i in range(operations):
            cache_obj.put(f"bench_key_{i}", {"data": f"value_{i}"})
        put_duration = time.time() - start
        put_ops_per_sec = operations / put_duration
        put_avg_latency = (put_duration / operations) * 1000

        click.echo(f"   ✅ Duration: {put_duration:.3f}s")
        click.echo(f"   ✅ Ops/sec: {put_ops_per_sec:,.2f}")
        click.echo(f"   ✅ Avg latency: {put_avg_latency:.3f}ms")
        click.echo()

        # Benchmark GET operations (hits)
        click.echo("2️⃣  Benchmarking GET operations (hits)...")
        start = time.time()
        for i in range(operations):
            cache_obj.get(f"bench_key_{i % 1000}")  # Cycle through 1000 keys for hits
        get_duration = time.time() - start
        get_ops_per_sec = operations / get_duration
        get_avg_latency = (get_duration / operations) * 1000

        click.echo(f"   ✅ Duration: {get_duration:.3f}s")
        click.echo(f"   ✅ Ops/sec: {get_ops_per_sec:,.2f}")
        click.echo(f"   ✅ Avg latency: {get_avg_latency:.3f}ms")
        click.echo()

        # Benchmark INVALIDATE operations
        click.echo("3️⃣  Benchmarking INVALIDATE operations...")
        start = time.time()
        for i in range(min(operations, 1000)):  # Limit to 1000
            cache_obj.invalidate(f"bench_key_{i}")
        invalidate_duration = time.time() - start
        invalidate_ops = min(operations, 1000)
        invalidate_ops_per_sec = invalidate_ops / invalidate_duration
        invalidate_avg_latency = (invalidate_duration / invalidate_ops) * 1000

        click.echo(f"   ✅ Duration: {invalidate_duration:.3f}s")
        click.echo(f"   ✅ Ops/sec: {invalidate_ops_per_sec:,.2f}")
        click.echo(f"   ✅ Avg latency: {invalidate_avg_latency:.3f}ms")
        click.echo()

        # Summary
        click.echo("=" * 70)
        click.echo("📊 BENCHMARK SUMMARY")
        click.echo("=" * 70)
        click.echo(f"PUT:        {put_ops_per_sec:>12,.2f} ops/sec  ({put_avg_latency:.3f}ms avg)")
        click.echo(f"GET:        {get_ops_per_sec:>12,.2f} ops/sec  ({get_avg_latency:.3f}ms avg)")
        click.echo(f"INVALIDATE: {invalidate_ops_per_sec:>12,.2f} ops/sec  ({invalidate_avg_latency:.3f}ms avg)")
        click.echo("=" * 70)

        # Cleanup
        cache_obj.clear()

    except Exception as e:
        click.echo(f"Error: {e}", err=True)
        sys.exit(1)


@cli.command("handle-event")
@click.argument("event_json")
def handle_event(event_json: str):
    """
    Handle event from EventRouter.

    EVENT_JSON: JSON string containing event data.

    This command is called by EventRouter when a relevant event is emitted.
    """
    try:
        # Parse event
        event = json.loads(event_json)
        event_type = event.get("type")
        event_data = json.loads(event.get("data", "{}"))

        click.echo(f"📥 Received event: {event_type}", err=True)

        # Import here to avoid circular dependency
        from .event_handlers import CacheEventHandler

        # Handle event
        handler = CacheEventHandler()
        handler.handle_event(event)

        click.echo(f"✅ Event handled successfully", err=True)

    except json.JSONDecodeError as e:
        click.echo(f"Error: Invalid JSON: {e}", err=True)
        sys.exit(1)
    except Exception as e:
        click.echo(f"Error handling event: {e}", err=True)
        sys.exit(1)


if __name__ == "__main__":
    cli()
