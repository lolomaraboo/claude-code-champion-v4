#!/usr/bin/env python3
"""
Tag Manager CLI

Command-line interface for tag management operations.

Commands:
- list: List all tags with counts
- add: Add tags to memory
- remove: Remove tags from memory
- search: Search memories by tags
- stats: View tag statistics
- export: Export tags to JSON
- import: Import tags from JSON
- handle-event: EventRouter integration

Author: ClaudeCodeChampion Team
Date: 2025-11-14
Version: 2.0.0
"""

import json
import sys
import time
from pathlib import Path
from typing import List, Optional

import click

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).resolve().parent))

# Support both relative and absolute imports
try:
    from .manager import get_tag_manager
    from .models import TagSearchResult, TagExportResult, TagImportResult
except ImportError:
    from manager import get_tag_manager
    from models import TagSearchResult, TagExportResult, TagImportResult


@click.group()
@click.version_option(version="2.0.0")
def cli():
    """Tag Manager - Local tag storage and management."""
    pass


@cli.command()
@click.option("--format", type=click.Choice(["text", "json"]), default="text", help="Output format")
@click.option("--min-count", type=int, default=1, help="Minimum tag count to display")
@click.option("--limit", type=int, help="Limit number of tags to display")
def list(format: str, min_count: int, limit: Optional[int]):
    """List all tags with usage counts."""
    try:
        tag_mgr = get_tag_manager()
        all_tags = tag_mgr.list_all_tags()

        # Filter by min count
        filtered_tags = {tag: count for tag, count in all_tags.items() if count >= min_count}

        # Apply limit
        if limit:
            filtered_tags = dict(list(filtered_tags.items())[:limit])

        if format == "json":
            click.echo(json.dumps(filtered_tags, indent=2))
        else:
            # Text format
            click.echo(f"\n🏷️  Tags ({len(filtered_tags)} total):")
            click.echo("=" * 50)

            for tag, count in filtered_tags.items():
                bar = "█" * min(count, 20)
                click.echo(f"{tag:20} {bar} {count}")

            click.echo("=" * 50)
            total_assignments = sum(filtered_tags.values())
            click.echo(f"Total assignments: {total_assignments}")

    except Exception as e:
        click.echo(f"Error: {e}", err=True)
        sys.exit(1)


@cli.command()
@click.argument("memory_id")
@click.argument("tags", nargs=-1, required=True)
@click.option("--replace", is_flag=True, help="Replace existing tags instead of merging")
@click.option("--preview", help="Content preview for the memory")
def add(memory_id: str, tags: tuple, replace: bool, preview: Optional[str]):
    """Add tags to a memory."""
    try:
        tag_mgr = get_tag_manager()

        # Convert tuple to list
        tags_list = list(tags)

        # Add tags
        tag_mgr.add_tags(
            memory_id=memory_id,
            tags=tags_list,
            content_preview=preview or "",
            replace=replace,
        )

        # Get final tags
        final_tags = tag_mgr.get_tags(memory_id)

        mode = "Replaced" if replace else "Added"
        click.echo(f"\n✅ {mode} tags for {memory_id}")
        click.echo(f"Final tags: {', '.join(final_tags)}")

    except Exception as e:
        click.echo(f"Error: {e}", err=True)
        sys.exit(1)


@cli.command()
@click.argument("memory_id")
@click.argument("tags", nargs=-1)
@click.option("--all", "remove_all", is_flag=True, help="Remove all tags from memory")
def remove(memory_id: str, tags: tuple, remove_all: bool):
    """Remove tags from a memory."""
    try:
        tag_mgr = get_tag_manager()

        if remove_all:
            # Remove all tags
            tag_mgr.remove_tags(memory_id, None)
            click.echo(f"\n✅ Removed all tags from {memory_id}")
        else:
            if not tags:
                click.echo("Error: Specify tags to remove or use --all", err=True)
                sys.exit(1)

            # Remove specific tags
            tags_list = list(tags)
            tag_mgr.remove_tags(memory_id, tags_list)
            click.echo(f"\n✅ Removed tags from {memory_id}: {', '.join(tags_list)}")

            # Show remaining tags
            remaining = tag_mgr.get_tags(memory_id)
            if remaining:
                click.echo(f"Remaining tags: {', '.join(remaining)}")
            else:
                click.echo("No tags remaining")

    except Exception as e:
        click.echo(f"Error: {e}", err=True)
        sys.exit(1)


@cli.command()
@click.argument("tags", nargs=-1, required=True)
@click.option("--match-all", is_flag=True, help="Match ALL tags (AND logic)")
@click.option("--match-any", is_flag=True, help="Match ANY tag (OR logic)")
@click.option("--format", type=click.Choice(["text", "json"]), default="text")
def search(tags: tuple, match_all: bool, match_any: bool, format: str):
    """Search memories by tags."""
    try:
        tag_mgr = get_tag_manager()
        tags_list = list(tags)

        # Determine match mode
        if match_all and match_any:
            click.echo("Error: Cannot use both --match-all and --match-any", err=True)
            sys.exit(1)

        match_all_mode = match_all or not match_any  # Default to AND

        # Perform search with timing
        start = time.time()
        results = tag_mgr.search_by_tags(tags_list, match_all=match_all_mode)
        elapsed_ms = (time.time() - start) * 1000

        # Create result object
        search_result = TagSearchResult(
            query_tags=tags_list,
            match_all=match_all_mode,
            memory_ids=results,
            execution_time_ms=elapsed_ms,
        )

        if format == "json":
            click.echo(json.dumps(search_result.to_dict(), indent=2))
        else:
            # Text format
            mode = "AND" if match_all_mode else "OR"
            click.echo(f"\n🔍 Search: {' {mode} '.join(tags_list)} ({mode})")
            click.echo("=" * 60)

            if results:
                click.echo(f"Found {len(results)} result(s):\n")
                for memory_id in results:
                    memory_tags = tag_mgr.get_tags(memory_id)
                    click.echo(f"  {memory_id}")
                    click.echo(f"    Tags: {', '.join(memory_tags)}")
            else:
                click.echo("No results found")

            click.echo(f"\n⏱️  Execution time: {elapsed_ms:.2f}ms")

    except Exception as e:
        click.echo(f"Error: {e}", err=True)
        sys.exit(1)


@cli.command()
@click.option("--format", type=click.Choice(["text", "json"]), default="text")
def stats(format: str):
    """View tag statistics."""
    try:
        tag_mgr = get_tag_manager()
        stats_data = tag_mgr.get_stats()

        if format == "json":
            click.echo(json.dumps(stats_data, indent=2))
        else:
            # Text format
            click.echo("\n" + "=" * 60)
            click.echo("📊 TAG STATISTICS")
            click.echo("=" * 60)

            click.echo(f"Total memories tagged: {stats_data['total_memories_tagged']}")
            click.echo(f"Total unique tags: {stats_data['total_unique_tags']}")
            click.echo(f"Total assignments: {stats_data['total_tag_assignments']}")
            click.echo(
                f"Average tags/memory: {stats_data['average_tags_per_memory']:.2f}"
            )

            if stats_data['top_tags']:
                click.echo(f"\n🏆 Top {len(stats_data['top_tags'])} Tags:")
                for tag, count in stats_data['top_tags'].items():
                    click.echo(f"  {tag:20} {count:3} uses")

            click.echo("=" * 60)

    except Exception as e:
        click.echo(f"Error: {e}", err=True)
        sys.exit(1)


@cli.command()
@click.argument("output_file", type=click.Path())
@click.option("--pretty", is_flag=True, help="Pretty print JSON output")
def export(output_file: str, pretty: bool):
    """Export tags to JSON file."""
    try:
        tag_mgr = get_tag_manager()
        data = tag_mgr.export_to_dict()

        # Write to file
        output_path = Path(output_file)
        with open(output_path, "w") as f:
            if pretty:
                json.dump(data, f, indent=2)
            else:
                json.dump(data, f)

        # Get file size
        file_size = output_path.stat().st_size

        # Count tags
        total_tags = sum(len(v.get("tags", [])) for v in data.values())

        # Create result
        result = TagExportResult(
            total_exported=len(data),
            tags_exported=total_tags,
            file_path=str(output_path),
            file_size_bytes=file_size,
        )

        click.echo(f"\n✅ Exported tags to {output_file}")
        click.echo(f"   Memories: {result.total_exported}")
        click.echo(f"   Tags: {result.tags_exported}")
        click.echo(f"   Size: {result.file_size_kb} KB")

    except Exception as e:
        click.echo(f"Error: {e}", err=True)
        sys.exit(1)


@cli.command("import")
@click.argument("input_file", type=click.Path(exists=True))
@click.option("--merge", is_flag=True, help="Merge with existing tags (default: replace)")
@click.option("--yes", "-y", is_flag=True, help="Skip confirmation")
def import_tags(input_file: str, merge: bool, yes: bool):
    """Import tags from JSON file."""
    try:
        tag_mgr = get_tag_manager()

        # Load data
        with open(input_file, "r") as f:
            data = json.load(f)

        # Confirmation
        if not yes:
            current_count = len(tag_mgr.tags_data)
            import_count = len(data)

            mode = "merge with" if merge else "replace"
            click.echo(f"\nThis will {mode} {current_count} existing entries with {import_count} entries.")

            if not click.confirm("Continue?"):
                click.echo("Cancelled.")
                return

        # Import
        if merge:
            # Merge mode: keep existing tags, add new ones
            errors = []
            imported = 0
            tags_imported = 0

            for memory_id, tag_data in data.items():
                try:
                    existing_tags = tag_mgr.get_tags(memory_id)
                    new_tags = tag_data.get("tags", [])

                    # Merge tags
                    merged_tags = list(set(existing_tags + new_tags))

                    tag_mgr.add_tags(
                        memory_id,
                        merged_tags,
                        tag_data.get("content_preview", ""),
                        replace=True,
                    )

                    imported += 1
                    tags_imported += len(merged_tags)
                except Exception as e:
                    errors.append(f"{memory_id}: {str(e)}")
        else:
            # Replace mode
            tag_mgr.import_from_dict(data)
            imported = len(data)
            tags_imported = sum(len(v.get("tags", [])) for v in data.values())
            errors = []

        # Create result
        result = TagImportResult(
            total_imported=imported,
            tags_imported=tags_imported,
            errors=errors,
            skipped=len(errors),
        )

        click.echo(f"\n✅ Imported tags from {input_file}")
        click.echo(f"   Memories: {result.total_imported}")
        click.echo(f"   Tags: {result.tags_imported}")

        if result.errors:
            click.echo(f"\n⚠️  {len(result.errors)} error(s):")
            for error in result.errors[:5]:
                click.echo(f"   {error}")
            if len(result.errors) > 5:
                click.echo(f"   ... and {len(result.errors) - 5} more")

    except Exception as e:
        click.echo(f"Error: {e}", err=True)
        sys.exit(1)


@cli.command("handle-event")
@click.argument("event_json")
def handle_event(event_json: str):
    """
    Handle event from EventRouter.

    EVENT_JSON: JSON string containing event data.
    """
    try:
        # Parse event
        event = json.loads(event_json)
        event_type = event.get("type")

        click.echo(f"📥 Received event: {event_type}", err=True)

        # Import event handler
        try:
            from .event_handlers import TagEventHandler
        except ImportError:
            from event_handlers import TagEventHandler

        # Handle event
        handler = TagEventHandler()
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
