#!/usr/bin/env python3
"""
Memory Manager CLI

Command-line interface for memory management operations.

Commands:
- create: Create new memory
- get: Get memory by ID
- list: List all memories
- update: Update memory
- delete: Delete memory
- search: Search memories
- batch-create: Create multiple memories
- batch-delete: Delete multiple memories
- export: Export memories to file
- import: Import memories from file
- stats: View memory statistics
- handle-event: EventRouter integration

Author: ClaudeCodeChampion Team
Date: 2025-11-14
Version: 1.0.0
"""

import json
import sys
from pathlib import Path
from typing import List, Optional

import click

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).resolve().parent))

# Support both relative and absolute imports
try:
    from .manager import get_memory_manager
    from .models import MemoryFilter, MemoryType
except ImportError:
    from manager import get_memory_manager
    from models import MemoryFilter, MemoryType


@click.group()
@click.version_option(version="1.0.0")
def cli():
    """Memory Manager - Centralized CRUD for CCC memories."""
    pass


@cli.command()
@click.argument("content")
@click.option("--type", "-t", type=click.Choice(["general", "decision", "pattern", "context", "issue"]), default="general", help="Memory type")
@click.option("--tags", help="Comma-separated tags")
@click.option("--metadata", help="JSON metadata")
def create(content: str, type: str, tags: Optional[str], metadata: Optional[str]):
    """Create a new memory."""
    try:
        memory_mgr = get_memory_manager()

        # Parse tags
        tag_list = [t.strip() for t in tags.split(",")] if tags else []

        # Parse metadata
        metadata_dict = json.loads(metadata) if metadata else {}

        # Create memory
        memory = memory_mgr.create(
            content=content,
            memory_type=MemoryType(type),
            tags=tag_list,
            metadata=metadata_dict,
        )

        if memory:
            click.echo(f"✅ Memory created: {memory.id}")
            click.echo(f"   Content: {memory.content[:100]}{'...' if len(memory.content) > 100 else ''}")
            click.echo(f"   Type: {memory.memory_type.value}")
            click.echo(f"   Tags: {', '.join(memory.tags)}")
        else:
            click.echo("❌ Failed to create memory", err=True)
            sys.exit(1)

    except Exception as e:
        click.echo(f"Error: {e}", err=True)
        sys.exit(1)


@cli.command()
@click.argument("memory_id")
@click.option("--format", type=click.Choice(["text", "json"]), default="text", help="Output format")
def get(memory_id: str, format: str):
    """Get a memory by ID."""
    try:
        memory_mgr = get_memory_manager()
        memory = memory_mgr.get(memory_id)

        if not memory:
            click.echo(f"❌ Memory not found: {memory_id}", err=True)
            sys.exit(1)

        if format == "json":
            click.echo(json.dumps(memory.to_dict(), indent=2))
        else:
            click.echo(f"\n📝 Memory: {memory.id}")
            click.echo(f"   Type: {memory.memory_type.value}")
            click.echo(f"   Tags: {', '.join(memory.tags) if memory.tags else 'None'}")
            click.echo(f"   Created: {memory.created_at.isoformat() if memory.created_at else 'N/A'}")
            click.echo(f"   Project: {memory.project or 'N/A'}")
            click.echo(f"\n   Content:")
            click.echo(f"   {memory.content}\n")

    except Exception as e:
        click.echo(f"Error: {e}", err=True)
        sys.exit(1)


@cli.command("list")
@click.option("--type", "-t", type=click.Choice(["general", "decision", "pattern", "context", "issue"]), help="Filter by type")
@click.option("--tags", help="Filter by tags (comma-separated)")
@click.option("--since", help="Filter by start date (YYYY-MM-DD)")
@click.option("--until", help="Filter by end date (YYYY-MM-DD)")
@click.option("--limit", "-l", type=int, default=50, help="Maximum results")
@click.option("--format", type=click.Choice(["text", "json"]), default="text", help="Output format")
def list_memories(type: Optional[str], tags: Optional[str], since: Optional[str], until: Optional[str], limit: int, format: str):
    """List all memories with optional filters."""
    try:
        memory_mgr = get_memory_manager()

        # Build filter
        memory_filter = MemoryFilter(
            memory_type=MemoryType(type) if type else None,
            tags=[t.strip() for t in tags.split(",")] if tags else None,
            since=since,
            until=until,
            limit=limit,
        )

        # Get memories
        memories = memory_mgr.get_all(filter=memory_filter)

        if format == "json":
            click.echo(json.dumps([m.to_dict() for m in memories], indent=2))
        else:
            click.echo(f"\n📚 Found {len(memories)} memories")
            click.echo("=" * 70)

            for mem in memories:
                click.echo(f"\n{mem.id}")
                click.echo(f"  Type: {mem.memory_type.value}")
                click.echo(f"  Tags: {', '.join(mem.tags) if mem.tags else 'None'}")
                click.echo(f"  Created: {mem.created_at.isoformat() if mem.created_at else 'N/A'}")
                click.echo(f"  Content: {mem.content[:100]}{'...' if len(mem.content) > 100 else ''}")

            click.echo("\n" + "=" * 70)

    except Exception as e:
        click.echo(f"Error: {e}", err=True)
        sys.exit(1)


@cli.command()
@click.argument("memory_id")
@click.option("--content", "-c", help="New content")
@click.option("--tags", "-t", help="New tags (comma-separated, replaces existing)")
def update(memory_id: str, content: Optional[str], tags: Optional[str]):
    """Update a memory."""
    try:
        memory_mgr = get_memory_manager()

        # Parse tags
        tag_list = [t.strip() for t in tags.split(",")] if tags else None

        # Update memory
        success = memory_mgr.update(
            memory_id=memory_id,
            content=content,
            tags=tag_list,
        )

        if success:
            click.echo(f"✅ Memory updated: {memory_id}")
        else:
            click.echo(f"❌ Failed to update memory: {memory_id}", err=True)
            sys.exit(1)

    except Exception as e:
        click.echo(f"Error: {e}", err=True)
        sys.exit(1)


@cli.command()
@click.argument("memory_id")
@click.option("--yes", "-y", is_flag=True, help="Skip confirmation")
def delete(memory_id: str, yes: bool):
    """Delete a memory."""
    try:
        if not yes:
            if not click.confirm(f"Delete memory {memory_id}?"):
                click.echo("Cancelled.")
                return

        memory_mgr = get_memory_manager()
        success = memory_mgr.delete(memory_id)

        if success:
            click.echo(f"✅ Memory deleted: {memory_id}")
        else:
            click.echo(f"❌ Failed to delete memory: {memory_id}", err=True)
            sys.exit(1)

    except Exception as e:
        click.echo(f"Error: {e}", err=True)
        sys.exit(1)


@cli.command()
@click.argument("query")
@click.option("--type", "-t", type=click.Choice(["general", "decision", "pattern", "context", "issue"]), help="Filter by type")
@click.option("--tags", help="Filter by tags (comma-separated)")
@click.option("--limit", "-l", type=int, default=10, help="Maximum results")
@click.option("--format", type=click.Choice(["text", "json"]), default="text", help="Output format")
def search(query: str, type: Optional[str], tags: Optional[str], limit: int, format: str):
    """Search memories by query."""
    try:
        memory_mgr = get_memory_manager()

        # Build filter
        memory_filter = MemoryFilter(
            memory_type=MemoryType(type) if type else None,
            tags=[t.strip() for t in tags.split(",")] if tags else None,
            limit=limit,
        )

        # Search
        result = memory_mgr.search(query, filter=memory_filter)

        if format == "json":
            click.echo(json.dumps(result.to_dict(), indent=2))
        else:
            click.echo(f"\n🔍 Search: '{query}'")
            click.echo(f"   Found: {result.total} memories")
            click.echo("=" * 70)

            for mem in result.memories:
                click.echo(f"\n{mem.id}")
                click.echo(f"  Type: {mem.memory_type.value}")
                click.echo(f"  Tags: {', '.join(mem.tags) if mem.tags else 'None'}")
                click.echo(f"  Content: {mem.content[:150]}{'...' if len(mem.content) > 150 else ''}")

            click.echo("\n" + "=" * 70)

    except Exception as e:
        click.echo(f"Error: {e}", err=True)
        sys.exit(1)


@cli.command("batch-create")
@click.argument("file_path", type=click.Path(exists=True))
def batch_create(file_path: str):
    """Create multiple memories from JSON file."""
    try:
        memory_mgr = get_memory_manager()

        # Load memories from file
        with open(file_path, "r") as f:
            memories = json.load(f)

        if not isinstance(memories, list):
            click.echo("Error: File must contain a JSON array of memories", err=True)
            sys.exit(1)

        # Batch create
        result = memory_mgr.batch_create(memories)

        click.echo(f"\n📦 Batch Create Results:")
        click.echo(f"   Total: {result.total}")
        click.echo(f"   Succeeded: {result.succeeded}")
        click.echo(f"   Failed: {result.failed}")

        if result.errors:
            click.echo(f"\n❌ Errors:")
            for error in result.errors[:10]:  # Show first 10 errors
                click.echo(f"   • {error}")

        if result.success:
            click.echo(f"\n✅ All memories created successfully")
        else:
            click.echo(f"\n⚠️  Some memories failed to create", err=True)

    except Exception as e:
        click.echo(f"Error: {e}", err=True)
        sys.exit(1)


@cli.command("batch-delete")
@click.argument("memory_ids", nargs=-1, required=True)
@click.option("--yes", "-y", is_flag=True, help="Skip confirmation")
def batch_delete(memory_ids: List[str], yes: bool):
    """Delete multiple memories."""
    try:
        if not yes:
            if not click.confirm(f"Delete {len(memory_ids)} memories?"):
                click.echo("Cancelled.")
                return

        memory_mgr = get_memory_manager()
        result = memory_mgr.batch_delete(list(memory_ids))

        click.echo(f"\n🗑️  Batch Delete Results:")
        click.echo(f"   Total: {result.total}")
        click.echo(f"   Succeeded: {result.succeeded}")
        click.echo(f"   Failed: {result.failed}")

        if result.errors:
            click.echo(f"\n❌ Errors:")
            for error in result.errors[:10]:
                click.echo(f"   • {error}")

        if result.success:
            click.echo(f"\n✅ All memories deleted successfully")
        else:
            click.echo(f"\n⚠️  Some memories failed to delete", err=True)

    except Exception as e:
        click.echo(f"Error: {e}", err=True)
        sys.exit(1)


@cli.command()
@click.argument("file_path")
@click.option("--format", "-f", type=click.Choice(["json", "csv", "markdown"]), default="json", help="Export format")
@click.option("--type", "-t", type=click.Choice(["general", "decision", "pattern", "context", "issue"]), help="Filter by type")
@click.option("--tags", help="Filter by tags (comma-separated)")
@click.option("--since", help="Filter by start date (YYYY-MM-DD)")
@click.option("--until", help="Filter by end date (YYYY-MM-DD)")
def export(file_path: str, format: str, type: Optional[str], tags: Optional[str], since: Optional[str], until: Optional[str]):
    """Export memories to file."""
    try:
        memory_mgr = get_memory_manager()

        # Build filter
        memory_filter = MemoryFilter(
            memory_type=MemoryType(type) if type else None,
            tags=[t.strip() for t in tags.split(",")] if tags else None,
            since=since,
            until=until,
        )

        # Export
        result = memory_mgr.export(file_path, format=format, filter=memory_filter)

        if result.success:
            click.echo(f"✅ Exported {result.count} memories to {result.file_path}")
            click.echo(f"   Format: {result.format}")
            click.echo(f"   Timestamp: {result.timestamp}")
        else:
            click.echo(f"❌ Export failed", err=True)
            sys.exit(1)

    except Exception as e:
        click.echo(f"Error: {e}", err=True)
        sys.exit(1)


@cli.command("import")
@click.argument("file_path", type=click.Path(exists=True))
@click.option("--format", "-f", type=click.Choice(["json", "csv"]), default="json", help="Import format")
@click.option("--skip-duplicates/--no-skip-duplicates", default=True, help="Skip duplicate content")
def import_memories(file_path: str, format: str, skip_duplicates: bool):
    """Import memories from file."""
    try:
        memory_mgr = get_memory_manager()

        # Import
        result = memory_mgr.import_from_file(file_path, format=format, skip_duplicates=skip_duplicates)

        click.echo(f"\n📥 Import Results:")
        click.echo(f"   Total: {result.total}")
        click.echo(f"   Imported: {result.imported}")
        click.echo(f"   Skipped: {result.skipped}")
        click.echo(f"   Failed: {result.failed}")

        if result.errors:
            click.echo(f"\n❌ Errors:")
            for error in result.errors[:10]:
                click.echo(f"   • {error}")

        if result.success:
            click.echo(f"\n✅ Import completed successfully")
        else:
            click.echo(f"\n⚠️  Some memories failed to import", err=True)

    except Exception as e:
        click.echo(f"Error: {e}", err=True)
        sys.exit(1)


@cli.command()
@click.option("--format", type=click.Choice(["text", "json"]), default="text", help="Output format")
def stats(format: str):
    """View memory statistics."""
    try:
        memory_mgr = get_memory_manager()

        # Get all memories
        memories = memory_mgr.get_all(filter=MemoryFilter(limit=10000))

        # Calculate stats
        total = len(memories)
        by_type = {}
        total_tags = 0
        unique_tags = set()

        for mem in memories:
            mem_type = mem.memory_type.value if isinstance(mem.memory_type, MemoryType) else mem.memory_type
            by_type[mem_type] = by_type.get(mem_type, 0) + 1
            total_tags += len(mem.tags)
            unique_tags.update(mem.tags)

        stats_data = {
            "total_memories": total,
            "by_type": by_type,
            "total_tags": total_tags,
            "unique_tags": len(unique_tags),
            "avg_tags_per_memory": total_tags / total if total > 0 else 0,
            "project": memory_mgr.project_id,
        }

        if format == "json":
            click.echo(json.dumps(stats_data, indent=2))
        else:
            click.echo("\n📊 MEMORY STATISTICS")
            click.echo("=" * 70)
            click.echo(f"Project: {stats_data['project']}")
            click.echo(f"Total memories: {stats_data['total_memories']}")
            click.echo()
            click.echo("By type:")
            for mem_type, count in sorted(stats_data["by_type"].items()):
                pct = (count / total * 100) if total > 0 else 0
                click.echo(f"  {mem_type:12s}: {count:5d} ({pct:5.1f}%)")
            click.echo()
            click.echo(f"Total tags: {stats_data['total_tags']}")
            click.echo(f"Unique tags: {stats_data['unique_tags']}")
            click.echo(f"Avg tags/memory: {stats_data['avg_tags_per_memory']:.2f}")
            click.echo("=" * 70)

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

        # Import here to avoid circular dependency
        from event_handlers import MemoryEventHandler

        # Handle event
        handler = MemoryEventHandler()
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
