#!/usr/bin/env python3
"""
Standalone CLI for idea-capture system.

Usage:
    ./cli.py add "Add dark mode" --priority high
    ./cli.py list --status inbox
    ./cli.py search "authentication"
    ./cli.py stats
"""

import click
from pathlib import Path
import sys

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).resolve().parent))

from models import Idea, VALID_STATUSES, VALID_PRIORITIES, VALID_TYPES, VALID_COMPLEXITIES
from manager import IdeaManager


@click.group()
@click.pass_context
def cli(ctx):
    """Idea-Capture: Rapid idea management system."""
    ctx.ensure_object(dict)
    ctx.obj['manager'] = IdeaManager()


@cli.command()
@click.argument('title')
@click.option('-d', '--description', default='', help='Idea description')
@click.option('-s', '--status', default='inbox', type=click.Choice(VALID_STATUSES), help='Status')
@click.option('-p', '--priority', default='medium', type=click.Choice(VALID_PRIORITIES), help='Priority')
@click.option('-t', '--type', type=click.Choice(VALID_TYPES), help='Idea type')
@click.option('--tags', help='Comma-separated tags')
@click.option('--context', default='', help='Context/reason for this idea')
@click.option('--project', help='Link to PROJECT-INDEX system')
@click.option('--no-classify', is_flag=True, help='Disable auto-classification (P1)')
@click.option('--no-check-duplicates', is_flag=True, help='Disable duplicate detection (P4)')
@click.option('--force', is_flag=True, help='Force creation even if duplicates found')
@click.pass_context
def add(ctx, title, description, status, priority, type, tags, context, project,
        no_classify, no_check_duplicates, force):
    """Add a new idea with smart classification and duplicate detection."""
    manager = ctx.obj['manager']

    # Parse tags if provided (will be merged with auto-suggested tags)
    user_tags = [t.strip() for t in tags.split(',')] if tags else []

    # Use add_idea_smart for P1 auto-classification and P4 duplicate detection
    idea_id, metadata = manager.add_idea_smart(
        title=title,
        description=description,
        context=context,
        status=status,
        priority=priority,
        type_val=type,
        user_tags=user_tags,
        project=project,
        auto_classify=not no_classify,
        check_duplicates=not no_check_duplicates
    )

    # Display creation confirmation
    click.echo(f"\n✅ Created idea #{idea_id}: {title}")

    # Display classification results (P1)
    if 'classification' in metadata and metadata['classification']:
        classification = metadata['classification']
        click.echo(f"\n📊 Auto-Classification (P1):")
        if classification.get('type'):
            click.echo(f"   Type: {classification['type']}")
        if classification.get('complexity'):
            click.echo(f"   Complexity: {classification['complexity']}")
        if classification.get('tags'):
            suggested_tags = [t for t in classification['tags'] if t not in user_tags]
            if suggested_tags:
                click.echo(f"   Suggested tags: {', '.join(suggested_tags)}")
        if classification.get('confidence'):
            click.echo(f"   Confidence: {classification['confidence']:.2f}")
        if classification.get('project'):
            click.echo(f"   Related project: {classification['project']}")

    # Display duplicate warnings (P4)
    if 'duplicates' in metadata and metadata['duplicates']:
        duplicates = metadata['duplicates']
        click.echo(f"\n⚠️  Similar Ideas Found (P4 Duplicate Detection):")
        for dup in duplicates[:3]:  # Show top 3
            similarity_pct = int(dup['similarity'] * 100)
            click.echo(f"   #{dup['id']}: {dup['title']} (similarity: {similarity_pct}%)")

        if len(duplicates) > 3:
            click.echo(f"   ... and {len(duplicates) - 3} more")

        if not force and duplicates and duplicates[0]['similarity'] > 0.7:
            click.echo(f"\n💡 Tip: Use --force to create anyway, or consider updating idea #{duplicates[0]['id']} instead")

    click.echo()  # Empty line for readability


@cli.command()
@click.option('-s', '--status', help='Filter by status')
@click.option('-p', '--priority', help='Filter by priority')
@click.option('--project', help='Filter by project')
@click.option('--tags', help='Filter by tags (comma-separated, must have ALL)')
@click.option('-l', '--limit', default=50, help='Maximum results')
@click.pass_context
def list(ctx, status, priority, project, tags, limit):
    """List ideas with optional filters."""
    manager = ctx.obj['manager']

    # Parse tags
    tag_list = [t.strip() for t in tags.split(',')] if tags else None

    ideas = manager.list_ideas(
        status=status,
        priority=priority,
        project=project,
        tags=tag_list,
        limit=limit
    )

    if not ideas:
        click.echo("No ideas found.")
        return

    click.echo(f"\n📋 Found {len(ideas)} idea(s):\n")
    for idea in ideas:
        tags_str = f" [{', '.join(idea.tags)}]" if idea.tags else ""
        click.echo(f"{idea}{tags_str}")
        if idea.description:
            click.echo(f"   {idea.description[:100]}...")
        click.echo()


@cli.command()
@click.argument('idea_id', type=int)
@click.pass_context
def show(ctx, idea_id):
    """Show detailed information about an idea."""
    manager = ctx.obj['manager']

    idea = manager.get_idea(idea_id)
    if not idea:
        click.echo(f"❌ Idea #{idea_id} not found", err=True)
        sys.exit(1)

    # Display idea
    click.echo(f"\n{idea}\n")
    click.echo(f"{'='*60}")
    click.echo(f"ID: {idea.id}")
    click.echo(f"Title: {idea.title}")
    click.echo(f"Description: {idea.description or '(none)'}")
    click.echo(f"Status: {idea.status}")
    click.echo(f"Priority: {idea.priority}")
    click.echo(f"Type: {idea.type or '(none)'}")
    click.echo(f"Complexity: {idea.complexity or '(none)'}")
    click.echo(f"Tags: {', '.join(idea.tags) if idea.tags else '(none)'}")
    click.echo(f"Project: {idea.project or '(none)'}")
    click.echo(f"Context: {idea.context or '(none)'}")
    click.echo(f"Votes: {idea.votes}")
    click.echo(f"Created: {idea.created_at}")
    click.echo(f"Updated: {idea.updated_at}")
    if idea.completed_at:
        click.echo(f"Completed: {idea.completed_at}")
    click.echo(f"{'='*60}\n")

    # Show comments
    comments = manager.get_comments(idea_id)
    if comments:
        click.echo(f"💬 Comments ({len(comments)}):\n")
        for comment in comments:
            click.echo(f"  [{comment.created_at}] {comment.author}: {comment.content}")
        click.echo()


@cli.command()
@click.argument('idea_id', type=int)
@click.option('-t', '--title', help='New title')
@click.option('-d', '--description', help='New description')
@click.option('-s', '--status', type=click.Choice(VALID_STATUSES), help='New status')
@click.option('-p', '--priority', type=click.Choice(VALID_PRIORITIES), help='New priority')
@click.option('--type', type=click.Choice(VALID_TYPES), help='New type')
@click.option('--tags', help='New tags (comma-separated)')
@click.option('--project', help='Link to project')
@click.pass_context
def update(ctx, idea_id, title, description, status, priority, type, tags, project):
    """Update an idea."""
    manager = ctx.obj['manager']

    updates = {}
    if title:
        updates['title'] = title
    if description:
        updates['description'] = description
    if status:
        updates['status'] = status
    if priority:
        updates['priority'] = priority
    if type:
        updates['type'] = type
    if tags:
        updates['tags'] = [t.strip() for t in tags.split(',')]
    if project:
        updates['project'] = project

    if not updates:
        click.echo("❌ No updates specified", err=True)
        sys.exit(1)

    success = manager.update_idea(idea_id, **updates)
    if success:
        click.echo(f"✅ Updated idea #{idea_id}")
    else:
        click.echo(f"❌ Idea #{idea_id} not found", err=True)
        sys.exit(1)


@cli.command()
@click.argument('idea_id', type=int)
@click.option('--hard', is_flag=True, help='Permanently delete (default: archive)')
@click.option('--yes', '-y', is_flag=True, help='Skip confirmation prompt')
@click.pass_context
def delete(ctx, idea_id, hard, yes):
    """Delete an idea (archives by default)."""
    manager = ctx.obj['manager']

    # Confirm deletion unless --yes flag is provided
    if not yes:
        action = "permanently delete" if hard else "archive"
        if not click.confirm(f"Are you sure you want to {action} idea #{idea_id}?"):
            click.echo("Aborted!")
            return

    success = manager.delete_idea(idea_id, hard=hard)
    if success:
        if hard:
            click.echo(f"✅ Permanently deleted idea #{idea_id}")
        else:
            click.echo(f"✅ Archived idea #{idea_id}")
    else:
        click.echo(f"❌ Idea #{idea_id} not found", err=True)
        sys.exit(1)


@cli.command()
@click.argument('query')
@click.option('-l', '--limit', default=20, help='Maximum results')
@click.pass_context
def search(ctx, query, limit):
    """Search ideas using full-text search."""
    manager = ctx.obj['manager']

    results = manager.search_ideas(query, limit=limit)

    if not results:
        click.echo(f"No ideas found matching '{query}'")
        return

    click.echo(f"\n🔍 Found {len(results)} result(s) for '{query}':\n")
    for idea in results:
        tags_str = f" [{', '.join(idea.tags)}]" if idea.tags else ""
        click.echo(f"{idea}{tags_str}")
        if idea.description:
            click.echo(f"   {idea.description[:100]}...")
        click.echo()


@cli.command()
@click.argument('idea_id', type=int)
@click.argument('content')
@click.pass_context
def comment(ctx, idea_id, content):
    """Add a comment to an idea."""
    manager = ctx.obj['manager']

    try:
        comment_id = manager.add_comment(idea_id, content)
        click.echo(f"✅ Added comment #{comment_id} to idea #{idea_id}")
    except ValueError as e:
        click.echo(f"❌ {e}", err=True)
        sys.exit(1)


@cli.command()
@click.argument('idea_id', type=int)
@click.option('--down', is_flag=True, help='Downvote (default: upvote)')
@click.pass_context
def vote(ctx, idea_id, down):
    """Vote on an idea."""
    manager = ctx.obj['manager']

    delta = -1 if down else 1

    try:
        new_votes = manager.vote(idea_id, delta=delta)
        action = "downvoted" if down else "upvoted"
        click.echo(f"✅ {action.capitalize()} idea #{idea_id} (now {new_votes} votes)")
    except ValueError as e:
        click.echo(f"❌ {e}", err=True)
        sys.exit(1)


@cli.command()
@click.pass_context
def stats(ctx):
    """Show statistics about ideas."""
    manager = ctx.obj['manager']

    stats = manager.get_stats()

    click.echo("\n📊 Idea Statistics\n")
    click.echo(f"{'='*60}")
    click.echo(f"Total Ideas: {stats.total}")
    click.echo(f"Completion Rate: {stats.completion_rate:.1%}")
    click.echo(f"Total Votes: {stats.total_votes} (avg: {stats.avg_votes:.1f})")
    click.echo()

    click.echo("By Status:")
    for status, count in stats.by_status.items():
        click.echo(f"  {status}: {count}")
    click.echo()

    click.echo("By Priority:")
    for priority, count in stats.by_priority.items():
        click.echo(f"  {priority}: {count}")
    click.echo()

    if stats.by_type:
        click.echo("By Type:")
        for type_, count in stats.by_type.items():
            click.echo(f"  {type_}: {count}")
        click.echo()

    if stats.by_project:
        click.echo("By Project:")
        for project, count in stats.by_project.items():
            click.echo(f"  {project}: {count}")
        click.echo()

    click.echo("Recent Activity:")
    click.echo(f"  Created today: {stats.created_today}")
    click.echo(f"  Created this week: {stats.created_this_week}")
    click.echo(f"  Completed today: {stats.completed_today}")
    click.echo(f"  Completed this week: {stats.completed_this_week}")
    click.echo(f"{'='*60}\n")


@cli.command()
@click.argument('idea_id', type=int)
@click.pass_context
def promote(ctx, idea_id):
    """Promote a high-value idea to PROJECT-INDEX as a full project."""
    manager = ctx.obj['manager']

    # Get the idea first
    idea = manager.get_idea(idea_id)
    if not idea:
        click.echo(f"❌ Idea #{idea_id} not found", err=True)
        sys.exit(1)

    # Show idea details
    click.echo(f"\n📋 Promoting idea #{idea_id}: {idea.title}")
    click.echo(f"Description: {idea.description}")
    click.echo(f"Priority: {idea.priority}, Votes: {idea.votes}")

    # Confirm promotion
    if not click.confirm("\nAre you sure you want to promote this idea to a full project?"):
        click.echo("❌ Promotion cancelled")
        sys.exit(0)

    # Attempt promotion
    try:
        project_id = manager.promote_to_project(idea_id)
        if project_id:
            click.echo(f"\n✅ Successfully promoted idea #{idea_id} to project: {project_id}")
            click.echo(f"💡 The original idea has been archived")
            click.echo(f"📂 You can now find it in PROJECT-INDEX")
        else:
            click.echo(f"\n❌ Failed to promote idea #{idea_id}")
            click.echo(f"💡 PROJECT-INDEX may not be available or idea doesn't qualify")
    except Exception as e:
        click.echo(f"\n❌ Error promoting idea: {e}", err=True)
        sys.exit(1)


@cli.command()
@click.option('--days', default=30, help='Number of days to analyze')
@click.pass_context
def analyze(ctx, days):
    """Analyze idea patterns and generate insights (P6)."""
    from idea_analyzer import IdeaAnalyzer

    analyzer = IdeaAnalyzer()
    analysis = analyzer.analyze_patterns(days=days)

    summary = analysis['summary']
    patterns = analysis['patterns']
    insights = analysis['insights']
    suggestions = analysis['suggestions']

    click.echo(f"\n🔍 Idea Analysis (last {days} days)\n")
    click.echo(f"{'='*60}")

    # Summary
    click.echo(f"\n📊 Summary:")
    click.echo(f"  Total ideas: {summary.get('total', 0)}")
    click.echo(f"  Completed: {summary.get('completed', 0)}")
    click.echo(f"  In progress: {summary.get('in_progress', 0)}")
    click.echo(f"  Abandoned: {summary.get('abandoned', 0)}")
    click.echo(f"  Completion rate: {summary.get('completion_rate', 0):.0%}")

    if summary.get('top_tags'):
        click.echo(f"\n  Top tags:")
        for tag, count in summary['top_tags'][:3]:
            click.echo(f"    - {tag}: {count}")

    # Patterns
    if patterns:
        click.echo(f"\n🔎 Patterns Detected ({len(patterns)}):")
        for pattern in patterns:
            emoji = "⚠️" if pattern['severity'] == 'warning' else "ℹ️"
            click.echo(f"  {emoji} [{pattern['severity'].upper()}] {pattern['description']}")
            click.echo(f"     Impact: {pattern['impact']}")

    # Insights
    if insights:
        click.echo(f"\n💡 Insights ({len(insights)}):")
        for insight in insights:
            click.echo(f"  - {insight['title']}")
            click.echo(f"    {insight['description']}")
            click.echo(f"    → {insight['recommendation']}")

    # Suggestions
    if suggestions:
        click.echo(f"\n✅ Suggested Actions ({len(suggestions)}):")
        for i, suggestion in enumerate(suggestions[:5], 1):
            click.echo(f"  {i}. {suggestion['action']}")
            if 'command' in suggestion:
                click.echo(f"     $ {suggestion['command']}")

    click.echo(f"\n{'='*60}\n")


@cli.command()
@click.option('--days', default=7, help='Number of days to analyze')
@click.pass_context
def trends(ctx, days):
    """Show trending topics and themes (P6)."""
    from idea_analyzer import IdeaAnalyzer

    analyzer = IdeaAnalyzer()
    trends = analyzer.get_trending_topics(days=days)

    click.echo(f"\n📈 Trending Topics (last {days} days)\n")
    click.echo(f"{'='*60}")

    if not trends:
        click.echo("  No trends detected yet. Create more ideas!")
    else:
        for i, trend in enumerate(trends[:10], 1):
            emoji = "🏷️" if trend['type'] == 'tag' else "📋"
            click.echo(f"  {i}. {emoji} {trend['topic']} ({trend['type']})")
            click.echo(f"     {trend['count']} ideas ({trend['percentage']:.0f}%)")

    click.echo(f"\n{'='*60}\n")


@cli.command()
@click.option('-o', '--output', default='IDEAS.md', help='Output file path')
@click.option('--status', help='Filter by status')
@click.option('--priority', help='Filter by priority')
@click.option('--archived', is_flag=True, help='Include archived ideas')
@click.pass_context
def export(ctx, output, status, priority, archived):
    """Export ideas to markdown (Kanban board format)."""
    from exporter import MarkdownExporter

    exporter = MarkdownExporter()
    output_path = exporter.export_kanban(
        output_path=output,
        status_filter=status,
        priority_filter=priority,
        include_archived=archived
    )

    click.echo(f"✅ Exported to {output_path}")


@cli.command('export-backup')
@click.option('-o', '--output-dir', help='Output directory (default: .mem0/backups/)')
@click.pass_context
def export_backup(ctx, output_dir):
    """Create a timestamped markdown backup of all ideas."""
    from exporter import MarkdownExporter

    exporter = MarkdownExporter()

    click.echo("\n💾 Creating database backup...")

    try:
        backup_path = exporter.export_backup(output_dir=output_dir)
        click.echo(f"✅ Backup created: {backup_path}")

        # Show file size
        backup_file = Path(backup_path)
        size_kb = backup_file.stat().st_size / 1024
        click.echo(f"📦 Backup size: {size_kb:.1f} KB")

        # Count ideas
        manager = ctx.obj['manager']
        stats = manager.get_stats()
        click.echo(f"📊 Total ideas backed up: {stats.total}")

        click.echo(f"\n⚠️  RESTORE INSTRUCTIONS:")
        click.echo(f"   ./ccc ideas restore --from {backup_file.name}")
        click.echo()

    except Exception as e:
        click.echo(f"❌ Backup failed: {e}", err=True)
        sys.exit(1)


@cli.command('restore')
@click.option('--from', 'backup_file', required=True, help='Backup file to restore from')
@click.option('--clear', is_flag=True, help='Clear existing ideas before restoring')
@click.option('--yes', '-y', is_flag=True, help='Skip confirmation prompt')
@click.pass_context
def restore(ctx, backup_file, clear, yes):
    """Restore ideas database from markdown backup."""
    manager = ctx.obj['manager']

    # Resolve backup file path
    backup_path = Path(backup_file)
    if not backup_path.is_absolute():
        # Try .mem0/backups/ first
        backups_dir = Path(__file__).parent.parent.parent / ".mem0" / "backups"
        backup_path = backups_dir / backup_file

    if not backup_path.exists():
        click.echo(f"❌ Backup file not found: {backup_file}", err=True)
        click.echo(f"\n💡 Available backups:")
        backups_dir = Path(__file__).parent.parent.parent / ".mem0" / "backups"
        if backups_dir.exists():
            for f in sorted(backups_dir.glob("IDEAS_BACKUP_*.md"), reverse=True):
                click.echo(f"   - {f.name}")
        sys.exit(1)

    # Show what we're about to do
    click.echo(f"\n⚠️  Database Restore")
    click.echo(f"{'='*60}")
    click.echo(f"Backup file: {backup_path}")
    if clear:
        click.echo(f"Action: CLEAR existing data and restore from backup")
    else:
        click.echo(f"Action: Restore from backup (skip duplicates)")

    # Confirm unless --yes flag
    if not yes:
        if clear:
            if not click.confirm("\n⚠️  This will DELETE all existing ideas. Continue?"):
                click.echo("❌ Restore cancelled")
                sys.exit(0)
        else:
            if not click.confirm("\nContinue with restore?"):
                click.echo("❌ Restore cancelled")
                sys.exit(0)

    # Perform restore
    click.echo(f"\n💾 Restoring from backup...")

    try:
        stats = manager.restore_from_backup(str(backup_path), clear_existing=clear)

        click.echo(f"\n✅ Restore complete!")
        click.echo(f"{'='*60}")
        click.echo(f"Ideas restored: {stats['restored']}")
        click.echo(f"Ideas skipped: {stats['skipped']} (duplicates)")

        if stats['errors']:
            click.echo(f"⚠️  Errors: {len(stats['errors'])}")
            for error in stats['errors'][:3]:
                click.echo(f"   - {error}")
            if len(stats['errors']) > 3:
                click.echo(f"   ... and {len(stats['errors']) - 3} more")

        if clear:
            click.echo(f"🗑️  Existing data: CLEARED")

        click.echo()

    except Exception as e:
        click.echo(f"\n❌ Restore failed: {e}", err=True)
        sys.exit(1)


@cli.command('board')
@click.option('--priority', type=click.Choice(['high', 'medium', 'low']), help='Filter by priority')
@click.option('--archived', is_flag=True, help='Include archived ideas')
@click.pass_context
def board(ctx, priority, archived):
    """Show interactive Kanban board (TUI)."""
    from tui import get_tui

    tui = get_tui()
    tui.show_kanban(priority_filter=priority, include_archived=archived)


@cli.command('detail')
@click.argument('idea_id', type=int)
@click.pass_context
def detail(ctx, idea_id):
    """Show detailed view of an idea (TUI)."""
    from tui import get_tui

    tui = get_tui()
    tui.show_idea_detail(idea_id)


@cli.command('adjust-threshold')
@click.option('--dry-run', is_flag=True, help='Calculate optimal threshold without applying it')
@click.pass_context
def adjust_threshold(ctx, dry_run):
    """P6 Adaptive Threshold - Automatically adjust duplicate detection threshold."""
    from idea_analyzer import get_analyzer

    analyzer = get_analyzer()

    click.echo("\n🔧 P6 Adaptive Threshold Adjustment")
    click.echo("=" * 50)

    if dry_run:
        click.echo("📊 DRY RUN: Calculating optimal threshold...\n")
    else:
        click.echo("⚙️  Analyzing duplicate detection quality...\n")

    # Run adjustment
    result = analyzer.adjust_threshold_adaptive(dry_run=dry_run)

    # Display results
    click.echo(f"Current threshold: {result['current_threshold']:.2f}")

    if result['optimal_threshold'] is not None:
        click.echo(f"Optimal threshold: {result['optimal_threshold']:.2f}")
    else:
        click.echo(f"Optimal threshold: N/A")

    click.echo(f"Missed duplicates detected: {result['missed_duplicates']}")

    if result['adjusted']:
        click.echo(f"\n✅ Threshold adjusted: {result['current_threshold']:.2f} → {result['optimal_threshold']:.2f}")
        click.echo(f"📝 Reason: {result['reason']}")
        click.echo(f"\n💡 Config updated in config.yaml")
        click.echo(f"🔍 New duplicate detection will use threshold {result['optimal_threshold']:.2f}")
    elif dry_run and result['optimal_threshold'] != result['current_threshold']:
        click.echo(f"\n📊 DRY RUN: Would adjust to {result['optimal_threshold']:.2f}")
        click.echo(f"📝 Reason: {result['reason']}")
        click.echo(f"\n💡 Run without --dry-run to apply adjustment")
    else:
        click.echo(f"\n✅ No adjustment needed")
        click.echo(f"📝 Reason: {result['reason']}")

    click.echo()


@cli.command('handle-event')
@click.argument('event_type')
@click.argument('event_json')
@click.pass_context
def handle_event(ctx, event_type, event_json):
    """
    Handle events from EventRouter (CCC v3 Phase 3).

    This command is called by EventRouter when events are routed to this module.
    Not intended for direct user invocation.

    Args:
        event_type: Type of event (e.g., 'project.indexed')
        event_json: JSON string with event data
    """
    from event_handlers import handle_event_cli
    import sys

    # Call handler and exit with result code
    exit_code = handle_event_cli(event_type, event_json)
    sys.exit(exit_code)


if __name__ == '__main__':
    cli(obj={})
