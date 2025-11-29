"""
Rich-based TUI (Text User Interface) for idea management.

Interactive Kanban board visualization:
- Column layout by status
- Color-coded priorities
- Emoji indicators
- Stats dashboard
- Filterable views
"""

from typing import List, Optional
from pathlib import Path
import sys

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.layout import Layout
from rich.columns import Columns
from rich.text import Text
from rich import box

from models import Idea, VALID_STATUSES
from manager import IdeaManager


class IdeaTUI:
    """Rich-based TUI for idea management."""

    # Color scheme
    PRIORITY_COLORS = {
        'high': 'red',
        'medium': 'yellow',
        'low': 'green'
    }

    STATUS_COLORS = {
        'inbox': 'cyan',
        'backlog': 'blue',
        'todo': 'magenta',
        'in-progress': 'yellow',
        'done': 'green',
        'archived': 'dim'
    }

    # Emoji mappings
    PRIORITY_EMOJI = {
        'high': '🔴',
        'medium': '🟡',
        'low': '🟢'
    }

    TYPE_EMOJI = {
        'feature': '✨',
        'bug': '🐛',
        'improvement': '⚡',
        'research': '🔍',
        'question': '❓'
    }

    STATUS_EMOJI = {
        'inbox': '📥',
        'backlog': '📋',
        'todo': '📝',
        'in-progress': '🚧',
        'done': '✅',
        'archived': '📦'
    }

    def __init__(self, manager: Optional[IdeaManager] = None):
        """Initialize TUI."""
        self.console = Console()
        self.manager = manager or IdeaManager()

    def show_kanban(
        self,
        priority_filter: Optional[str] = None,
        include_archived: bool = False
    ):
        """
        Display Kanban board view.

        Args:
            priority_filter: Optional priority filter
            include_archived: Include archived ideas
        """
        # Get ideas
        ideas = self.manager.list_ideas(
            priority=priority_filter,
            limit=1000
        )

        # Filter archived
        if not include_archived:
            ideas = [idea for idea in ideas if idea.status != 'archived']

        # Get stats
        stats = self.manager.get_stats()

        # Clear console
        self.console.clear()

        # Create layout
        layout = Layout()
        layout.split_column(
            Layout(name="header", size=5),
            Layout(name="kanban")
        )

        # Header with stats
        layout["header"].update(self._create_header(stats, priority_filter))

        # Kanban board
        layout["kanban"].update(self._create_kanban(ideas, include_archived))

        # Display
        self.console.print(layout)

    def _create_header(self, stats, priority_filter: Optional[str]) -> Panel:
        """Create header panel with stats."""
        title = Text("📊 Ideas Board", style="bold cyan", justify="center")

        # Build stats line
        stats_text = Text()
        stats_text.append(f"Total: {stats.total}  ", style="bold")
        stats_text.append(f"Completion: {stats.completion_rate:.0%}  ", style="green")
        stats_text.append(f"Votes: {stats.total_votes}  ", style="yellow")

        if priority_filter:
            stats_text.append(f"Filter: {priority_filter}  ", style="magenta")

        # Combine
        header_content = Text("\n", justify="center")
        header_content.append_text(title)
        header_content.append("\n")
        header_content.append_text(stats_text)

        return Panel(
            header_content,
            box=box.DOUBLE,
            style="bold cyan"
        )

    def _create_kanban(self, ideas: List[Idea], include_archived: bool) -> Columns:
        """Create Kanban board with columns."""
        # Group by status
        by_status = {status: [] for status in VALID_STATUSES}
        for idea in ideas:
            by_status[idea.status].append(idea)

        # Sort each group by priority then votes
        priority_order = {'high': 0, 'medium': 1, 'low': 2}
        for status in by_status:
            by_status[status].sort(
                key=lambda i: (priority_order.get(i.priority, 3), -i.votes)
            )

        # Create columns
        columns = ['inbox', 'backlog', 'todo', 'in-progress', 'done']
        if include_archived:
            columns.append('archived')

        column_panels = []
        for status in columns:
            panel = self._create_column(status, by_status[status])
            column_panels.append(panel)

        return Columns(column_panels, equal=True, expand=True)

    def _create_column(self, status: str, ideas: List[Idea]) -> Panel:
        """Create a single Kanban column."""
        emoji = self.STATUS_EMOJI.get(status, '📌')
        color = self.STATUS_COLORS.get(status, 'white')

        # Column title
        title = f"{emoji} {status.upper().replace('-', ' ')} ({len(ideas)})"

        # Create cards
        cards = []
        for idea in ideas[:10]:  # Limit to 10 per column
            card = self._create_idea_card(idea)
            cards.append(card)

        if not cards:
            cards.append(Text("No ideas", style="dim italic", justify="center"))

        if len(ideas) > 10:
            cards.append(Text(f"\n... and {len(ideas) - 10} more", style="dim"))

        # Join cards
        content = Text()
        for i, card in enumerate(cards):
            if i > 0:
                content.append("\n\n")
            content.append_text(card)

        return Panel(
            content,
            title=title,
            border_style=color,
            box=box.ROUNDED,
            padding=(1, 1)
        )

    def _create_idea_card(self, idea: Idea) -> Text:
        """Create a card for a single idea."""
        card = Text()

        # Title line with emoji
        priority_emoji = self.PRIORITY_EMOJI.get(idea.priority, '⚪')
        type_emoji = self.TYPE_EMOJI.get(idea.type, '💡') if idea.type else '💡'
        priority_color = self.PRIORITY_COLORS.get(idea.priority, 'white')

        card.append(f"{priority_emoji} {type_emoji} ", style="bold")
        card.append(f"#{idea.id}: ", style="dim")
        card.append(f"{idea.title[:40]}", style=f"bold {priority_color}")
        if len(idea.title) > 40:
            card.append("...", style="dim")
        card.append("\n")

        # Tags
        if idea.tags:
            tags_line = " ".join(f"#{tag}" for tag in idea.tags[:3])
            card.append(tags_line, style="dim italic")
            card.append("\n")

        # Votes
        if idea.votes > 0:
            card.append(f"👍 {idea.votes}", style="yellow")

        return card

    def show_stats(self):
        """Display statistics dashboard."""
        stats = self.manager.get_stats()

        self.console.clear()

        # Create table
        table = Table(title="📊 Idea Statistics", box=box.ROUNDED, show_header=False)
        table.add_column("Metric", style="bold cyan", width=30)
        table.add_column("Value", justify="right", width=20)

        # Overall stats
        table.add_row("Total Ideas", str(stats.total))
        table.add_row("Completion Rate", f"{stats.completion_rate:.1%}")
        table.add_row("Total Votes", str(stats.total_votes))
        table.add_row("Average Votes", f"{stats.avg_votes:.1f}")
        table.add_row("", "")  # Separator

        # By status
        table.add_section()
        for status, count in stats.by_status.items():
            emoji = self.STATUS_EMOJI.get(status, '📌')
            table.add_row(f"{emoji} {status}", str(count))

        table.add_row("", "")  # Separator

        # By priority
        table.add_section()
        for priority, count in stats.by_priority.items():
            emoji = self.PRIORITY_EMOJI.get(priority, '⚪')
            color = self.PRIORITY_COLORS.get(priority, 'white')
            table.add_row(
                f"{emoji} {priority}",
                Text(str(count), style=color)
            )

        self.console.print("\n")
        self.console.print(table)
        self.console.print("\n")

    def show_idea_detail(self, idea_id: int):
        """
        Display detailed view of a single idea.

        Args:
            idea_id: ID of idea to display
        """
        idea = self.manager.get_idea(idea_id)
        if not idea:
            self.console.print(f"[red]❌ Idea #{idea_id} not found[/red]")
            return

        self.console.clear()

        # Create detail panel
        priority_emoji = self.PRIORITY_EMOJI.get(idea.priority, '⚪')
        type_emoji = self.TYPE_EMOJI.get(idea.type, '💡') if idea.type else '💡'

        title = f"{priority_emoji} {type_emoji} #{idea.id}: {idea.title}"

        # Build content
        content = Text()

        # Status line
        status_emoji = self.STATUS_EMOJI.get(idea.status, '📌')
        content.append(f"{status_emoji} Status: ", style="bold")
        content.append(f"{idea.status}\n", style=self.STATUS_COLORS.get(idea.status, 'white'))

        # Priority
        content.append(f"{priority_emoji} Priority: ", style="bold")
        content.append(f"{idea.priority}\n", style=self.PRIORITY_COLORS.get(idea.priority, 'white'))

        # Type & Complexity
        if idea.type:
            content.append(f"{type_emoji} Type: ", style="bold")
            content.append(f"{idea.type}\n")

        if idea.complexity:
            content.append("📏 Complexity: ", style="bold")
            content.append(f"{idea.complexity}\n")

        # Votes
        if idea.votes > 0:
            content.append("👍 Votes: ", style="bold")
            content.append(f"{idea.votes}\n", style="yellow")

        content.append("\n")

        # Description
        if idea.description:
            content.append("📝 Description:\n", style="bold cyan")
            content.append(f"{idea.description}\n\n")

        # Tags
        if idea.tags:
            content.append("🏷️  Tags: ", style="bold")
            tags_str = ", ".join(f"#{tag}" for tag in idea.tags)
            content.append(f"{tags_str}\n\n", style="magenta")

        # Context
        if idea.context:
            content.append("💭 Context:\n", style="bold cyan")
            content.append(f"{idea.context}\n\n", style="dim italic")

        # Project
        if idea.project:
            content.append("🔗 Project: ", style="bold")
            content.append(f"{idea.project}\n\n")

        # Timestamps
        content.append("⏰ Created: ", style="dim")
        content.append(f"{idea.created_at}\n", style="dim")
        if idea.completed_at:
            content.append("✅ Completed: ", style="dim")
            content.append(f"{idea.completed_at}\n", style="dim")

        # Get comments
        comments = self.manager.get_comments(idea_id)
        if comments:
            content.append(f"\n💬 Comments ({len(comments)}):\n", style="bold cyan")
            for comment in comments[:5]:  # Limit to 5
                content.append(f"• {comment.author}: ", style="bold")
                content.append(f"{comment.content}\n", style="dim")

        # Display
        panel = Panel(
            content,
            title=title,
            border_style=self.PRIORITY_COLORS.get(idea.priority, 'white'),
            box=box.DOUBLE,
            padding=(1, 2)
        )

        self.console.print("\n")
        self.console.print(panel)
        self.console.print("\n")


def get_tui() -> IdeaTUI:
    """Get IdeaTUI instance."""
    return IdeaTUI()
