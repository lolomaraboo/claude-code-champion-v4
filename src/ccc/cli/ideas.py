"""
CLI commands for idea management.

User-friendly commands for working with ideas.
"""

import click
from rich.console import Console
from rich.table import Table
from rich.panel import Panel

console = Console()


@click.group()
def idea():
    """Manage ideas."""
    pass


@idea.command("create")
@click.argument("title")
@click.option("-d", "--description", default="", help="Idea description")
@click.option("-p", "--priority", type=click.Choice(["high", "medium", "low"]), default="medium", help="Priority")
@click.option("-s", "--status", type=click.Choice(["inbox", "backlog", "todo", "in-progress", "done"]), default="inbox", help="Status")
@click.pass_obj
def idea_create(container, title, description, priority, status):
    """Create a new idea."""
    try:
        idea = container.idea_service.create_idea(
            title=title,
            description=description,
            priority=priority,
            status=status,
        )

        console.print(f"\n[green]✓[/green] Created idea #{idea.id}")
        console.print(f"  Title: {idea.title}")
        console.print(f"  Status: {idea.status}")
        console.print(f"  Priority: {idea.priority}")

    except ValueError as e:
        console.print(f"[red]Error: {e}[/red]")
        raise click.Abort()


@idea.command("list")
@click.option("-s", "--status", help="Filter by status")
@click.option("-p", "--priority", help="Filter by priority")
@click.option("-l", "--limit", default=20, help="Max results")
@click.pass_obj
def idea_list(container, status, priority, limit):
    """List ideas."""
    ideas = container.idea_service.list_ideas(
        status=status,
        priority=priority,
        limit=limit,
    )

    if not ideas:
        console.print("\nNo ideas found.")
        return

    # Create table
    table = Table(title=f"\nIdeas ({len(ideas)} found)")
    table.add_column("ID", style="cyan")
    table.add_column("Title", style="white")
    table.add_column("Status", style="yellow")
    table.add_column("Priority", style="magenta")
    table.add_column("Created", style="dim")

    for idea in ideas:
        # Shorten created_at
        created = idea.created_at[:10] if idea.created_at else ""

        table.add_row(
            str(idea.id),
            idea.title[:50],  # Truncate long titles
            idea.status,
            idea.priority,
            created,
        )

    console.print(table)


@idea.command("show")
@click.argument("idea_id", type=int)
@click.pass_obj
def idea_show(container, idea_id):
    """Show idea details."""
    idea = container.idea_service.get_idea(idea_id)

    if not idea:
        console.print(f"[red]Idea #{idea_id} not found[/red]")
        raise click.Abort()

    # Show details in panel
    content = f"""
[bold]Title:[/bold] {idea.title}
[bold]Status:[/bold] {idea.status}
[bold]Priority:[/bold] {idea.priority}
[bold]Created:[/bold] {idea.created_at}
[bold]Updated:[/bold] {idea.updated_at}

[bold]Description:[/bold]
{idea.description or '(none)'}

[bold]Context:[/bold]
{idea.context or '(none)'}

[bold]Type:[/bold] {idea.type or '(none)'}
[bold]Complexity:[/bold] {idea.complexity or '(none)'}
[bold]Votes:[/bold] {idea.votes}
[bold]Tags:[/bold] {', '.join(idea.tags) if idea.tags else '(none)'}
"""

    console.print(Panel(content.strip(), title=f"Idea #{idea.id}"))

    # Show comments
    comments = container.idea_service.get_comments(idea_id)
    if comments:
        console.print(f"\n[bold]Comments ({len(comments)}):[/bold]")
        for comment in comments:
            console.print(f"  • {comment.content}")


@idea.command("search")
@click.argument("query")
@click.option("-l", "--limit", default=20, help="Max results")
@click.pass_obj
def idea_search(container, query, limit):
    """Search ideas (full-text)."""
    try:
        ideas = container.idea_service.search_ideas(query, limit=limit)

        if not ideas:
            console.print(f"\nNo ideas found for: [yellow]{query}[/yellow]")
            return

        console.print(f"\nFound {len(ideas)} ideas for: [yellow]{query}[/yellow]\n")

        for idea in ideas:
            console.print(f"  {idea}")

    except ValueError as e:
        console.print(f"[red]Error: {e}[/red]")
        raise click.Abort()


@idea.command("update")
@click.argument("idea_id", type=int)
@click.option("--title", help="New title")
@click.option("--description", help="New description")
@click.option("--status", type=click.Choice(["inbox", "backlog", "todo", "in-progress", "done", "archived"]))
@click.option("--priority", type=click.Choice(["high", "medium", "low"]))
@click.pass_obj
def idea_update(container, idea_id, title, description, status, priority):
    """Update idea fields."""
    updates = {}
    if title:
        updates["title"] = title
    if description:
        updates["description"] = description
    if status:
        updates["status"] = status
    if priority:
        updates["priority"] = priority

    if not updates:
        console.print("[yellow]No updates specified[/yellow]")
        return

    try:
        idea = container.idea_service.update_idea(idea_id, **updates)

        if idea:
            console.print(f"\n[green]✓[/green] Updated idea #{idea_id}")
            for key, value in updates.items():
                console.print(f"  {key}: {value}")
        else:
            console.print(f"[red]Idea #{idea_id} not found[/red]")

    except ValueError as e:
        console.print(f"[red]Error: {e}[/red]")
        raise click.Abort()


@idea.command("delete")
@click.argument("idea_id", type=int)
@click.confirmation_option(prompt="Are you sure?")
@click.pass_obj
def idea_delete(container, idea_id):
    """Delete an idea."""
    success = container.idea_service.delete_idea(idea_id)

    if success:
        console.print(f"\n[green]✓[/green] Deleted idea #{idea_id}")
    else:
        console.print(f"[red]Idea #{idea_id} not found[/red]")


@idea.command("stats")
@click.pass_obj
def idea_stats(container):
    """Show idea statistics."""
    stats = container.idea_service.get_stats()

    console.print("\n[bold]Idea Statistics[/bold]")
    console.print(f"\nTotal: {stats.total}")

    if stats.by_status:
        console.print("\nBy Status:")
        for status, count in stats.by_status.items():
            console.print(f"  {status}: {count}")

    if stats.by_priority:
        console.print("\nBy Priority:")
        for priority, count in stats.by_priority.items():
            console.print(f"  {priority}: {count}")

    console.print(f"\nCompletion Rate: {stats.completion_rate:.1f}%")
    console.print(f"Total Votes: {stats.total_votes}")


@idea.command("comment")
@click.argument("idea_id", type=int)
@click.argument("content")
@click.pass_obj
def idea_comment(container, idea_id, content):
    """Add comment to idea."""
    try:
        comment = container.idea_service.add_comment(idea_id, content)

        if comment:
            console.print(f"\n[green]✓[/green] Added comment to idea #{idea_id}")
        else:
            console.print(f"[red]Idea #{idea_id} not found[/red]")

    except ValueError as e:
        console.print(f"[red]Error: {e}[/red]")
        raise click.Abort()
