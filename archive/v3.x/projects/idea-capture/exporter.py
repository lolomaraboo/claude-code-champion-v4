"""
Idea Exporter - Markdown Export

Exports ideas to markdown files:
- IDEAS.md: Kanban-style board with all ideas
- Grouped by status (columns)
- Rich metadata (priority, tags, votes, etc.)
- Summary statistics
- Customizable filters and formats
"""

from typing import List, Optional, Dict, Any
from pathlib import Path
from datetime import datetime
import sys
import json

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

from models import Idea, VALID_STATUSES
from manager import IdeaManager


class MarkdownExporter:
    """Export ideas to markdown format."""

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
        """Initialize exporter."""
        self.manager = manager or IdeaManager()

    def export_kanban(
        self,
        output_path: str = "IDEAS.md",
        status_filter: Optional[str] = None,
        priority_filter: Optional[str] = None,
        include_archived: bool = False
    ) -> str:
        """
        Export ideas in Kanban board format.

        Args:
            output_path: Path to output file
            status_filter: Optional status filter
            priority_filter: Optional priority filter
            include_archived: Include archived ideas

        Returns:
            Path to exported file
        """
        # Get ideas
        ideas = self.manager.list_ideas(
            status=status_filter,
            priority=priority_filter,
            limit=1000
        )

        # Filter out archived unless explicitly included
        if not include_archived:
            ideas = [idea for idea in ideas if idea.status != 'archived']

        # Group by status
        by_status: Dict[str, List[Idea]] = {status: [] for status in VALID_STATUSES}
        for idea in ideas:
            by_status[idea.status].append(idea)

        # Sort each group by priority (high -> medium -> low), then by votes
        priority_order = {'high': 0, 'medium': 1, 'low': 2}
        for status in by_status:
            by_status[status].sort(
                key=lambda i: (priority_order.get(i.priority, 3), -i.votes)
            )

        # Generate markdown
        md = self._generate_header(ideas)
        md += self._generate_kanban_columns(by_status, include_archived)
        md += self._generate_footer()

        # Write to file
        output_file = Path(output_path)
        output_file.write_text(md)

        return str(output_file)

    def _generate_header(self, ideas: List[Idea]) -> str:
        """Generate markdown header with summary."""
        stats = self.manager.get_stats()
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M")

        header = f"""# Ideas Board

**Last Updated**: {timestamp}
**Total Ideas**: {stats.total} | **Completion Rate**: {stats.completion_rate:.0%} | **Total Votes**: {stats.total_votes}

---

"""
        return header

    def _generate_kanban_columns(
        self,
        by_status: Dict[str, List[Idea]],
        include_archived: bool
    ) -> str:
        """Generate Kanban-style columns."""
        md = ""

        # Define column order
        columns = ['inbox', 'backlog', 'todo', 'in-progress', 'done']
        if include_archived:
            columns.append('archived')

        for status in columns:
            ideas = by_status.get(status, [])
            emoji = self.STATUS_EMOJI.get(status, '📌')

            md += f"## {emoji} {status.upper().replace('-', ' ')} ({len(ideas)})\n\n"

            if not ideas:
                md += "_No ideas_\n\n"
            else:
                for idea in ideas:
                    md += self._format_idea_card(idea)

            md += "---\n\n"

        return md

    def _format_idea_card(self, idea: Idea) -> str:
        """Format a single idea as a card."""
        # Title with priority
        priority_emoji = self.PRIORITY_EMOJI.get(idea.priority, '⚪')
        type_emoji = self.TYPE_EMOJI.get(idea.type, '💡') if idea.type else '💡'

        card = f"### {priority_emoji} {type_emoji} #{idea.id}: {idea.title}\n\n"

        # Metadata line
        metadata = []
        metadata.append(f"**Priority**: {idea.priority}")
        if idea.type:
            metadata.append(f"**Type**: {idea.type}")
        if idea.complexity:
            metadata.append(f"**Complexity**: {idea.complexity}")
        if idea.votes > 0:
            metadata.append(f"**Votes**: {idea.votes} 👍")

        card += " | ".join(metadata) + "\n\n"

        # Tags
        if idea.tags:
            tags_str = " ".join(f"`{tag}`" for tag in idea.tags)
            card += f"**Tags**: {tags_str}\n\n"

        # Description
        if idea.description:
            card += f"{idea.description}\n\n"

        # Context
        if idea.context:
            card += f"> 💭 **Context**: {idea.context}\n\n"

        # Project link
        if idea.project:
            card += f"🔗 **Project**: {idea.project}\n\n"

        # Timestamps
        created = datetime.fromisoformat(idea.created_at).strftime("%Y-%m-%d")
        card += f"_Created: {created}_"

        if idea.status == 'done' and idea.completed_at:
            completed = datetime.fromisoformat(idea.completed_at).strftime("%Y-%m-%d")
            card += f" | _Completed: {completed}_"

        card += "\n\n"

        return card

    def _generate_footer(self) -> str:
        """Generate markdown footer."""
        return f"""---

_Generated by idea-capture system_
"""

    def export_list(
        self,
        output_path: str = "IDEAS_LIST.md",
        group_by: str = "status"
    ) -> str:
        """
        Export ideas as a simple list.

        Args:
            output_path: Path to output file
            group_by: Group by 'status', 'priority', or 'type'

        Returns:
            Path to exported file
        """
        ideas = self.manager.list_ideas(limit=1000)

        # Group ideas
        groups: Dict[str, List[Idea]] = {}
        for idea in ideas:
            if group_by == "status":
                key = idea.status
            elif group_by == "priority":
                key = idea.priority
            elif group_by == "type":
                key = idea.type or "uncategorized"
            else:
                key = "all"

            if key not in groups:
                groups[key] = []
            groups[key].append(idea)

        # Generate markdown
        md = f"# Ideas List\n\n"
        md += f"**Grouped by**: {group_by}\n"
        md += f"**Total**: {len(ideas)} ideas\n\n"
        md += "---\n\n"

        for group_name, group_ideas in sorted(groups.items()):
            md += f"## {group_name.upper()} ({len(group_ideas)})\n\n"

            for idea in group_ideas:
                md += f"- **#{idea.id}**: {idea.title}"
                if idea.priority != 'medium':
                    md += f" [{idea.priority}]"
                if idea.votes > 0:
                    md += f" 👍{idea.votes}"
                md += "\n"

            md += "\n"

        # Write to file
        output_file = Path(output_path)
        output_file.write_text(md)

        return str(output_file)

    def export_idea_detail(self, idea_id: int, output_path: Optional[str] = None) -> str:
        """
        Export a single idea to markdown.

        Args:
            idea_id: Idea ID
            output_path: Optional output path (defaults to idea-{id}.md)

        Returns:
            Path to exported file
        """
        idea = self.manager.get_idea(idea_id)
        if not idea:
            raise ValueError(f"Idea #{idea_id} not found")

        if not output_path:
            output_path = f"idea-{idea_id}.md"

        # Generate markdown
        md = f"# {idea.title}\n\n"
        md += f"**ID**: {idea.id} | **Status**: {idea.status} | **Priority**: {idea.priority}\n\n"

        if idea.description:
            md += f"## Description\n\n{idea.description}\n\n"

        if idea.type:
            md += f"**Type**: {idea.type}\n"
        if idea.complexity:
            md += f"**Complexity**: {idea.complexity}\n"
        if idea.tags:
            md += f"**Tags**: {', '.join(idea.tags)}\n"
        if idea.project:
            md += f"**Project**: {idea.project}\n"

        md += "\n"

        if idea.context:
            md += f"## Context\n\n{idea.context}\n\n"

        # Comments
        comments = self.manager.get_comments(idea_id)
        if comments:
            md += f"## Comments ({len(comments)})\n\n"
            for comment in comments:
                created = datetime.fromisoformat(comment.created_at).strftime("%Y-%m-%d %H:%M")
                md += f"**{comment.author}** ({created}):\n"
                md += f"> {comment.content}\n\n"

        # Metadata
        md += "## Metadata\n\n"
        md += f"- **Created**: {idea.created_at}\n"
        md += f"- **Updated**: {idea.updated_at}\n"
        if idea.completed_at:
            md += f"- **Completed**: {idea.completed_at}\n"
        md += f"- **Votes**: {idea.votes}\n"

        # Write to file
        output_file = Path(output_path)
        output_file.write_text(md)

        return str(output_file)

    def export_backup(self, output_dir: Optional[str] = None) -> str:
        """
        Export complete database backup as markdown.

        Creates a timestamped backup file containing all ideas with full metadata.
        This backup can be used to restore the database in case of corruption.

        Args:
            output_dir: Directory for backup (defaults to .mem0/backups/)

        Returns:
            Path to backup file
        """
        if output_dir is None:
            # Default to .mem0/backups/
            backup_dir = Path(__file__).parent.parent.parent / ".mem0" / "backups"
        else:
            backup_dir = Path(output_dir)

        backup_dir.mkdir(parents=True, exist_ok=True)

        # Generate filename with timestamp
        timestamp = datetime.now().strftime("%Y-%m-%d_%H%M%S")
        backup_file = backup_dir / f"IDEAS_BACKUP_{timestamp}.md"

        # Get ALL ideas (including archived)
        all_ideas = self.manager.list_ideas(limit=10000)

        # Generate comprehensive backup markdown
        md = f"""# Ideas Database Backup

**Backup Date**: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}
**Total Ideas**: {len(all_ideas)}
**Database**: ideas.db

---

⚠️ **RESTORE INSTRUCTIONS**:
```bash
./ccc ideas restore --from {backup_file.name}
```

---

"""

        # Export each idea with full detail
        for idea in all_ideas:
            md += f"\n## IDEA #{idea.id}\n\n"
            md += f"```json\n"
            md += f"{{\n"
            md += f'  "id": {idea.id},\n'
            md += f'  "title": "{self._escape_json(idea.title)}",\n'
            md += f'  "description": "{self._escape_json(idea.description or "")}",\n'
            md += f'  "context": "{self._escape_json(idea.context or "")}",\n'
            md += f'  "status": "{idea.status}",\n'
            md += f'  "priority": "{idea.priority}",\n'
            md += f'  "type": "{idea.type or ""}",\n'
            md += f'  "complexity": "{idea.complexity or ""}",\n'
            md += f'  "tags": {json.dumps(idea.tags)},\n'
            md += f'  "project": "{idea.project or ""}",\n'
            md += f'  "votes": {idea.votes},\n'
            md += f'  "created_at": "{idea.created_at}",\n'
            md += f'  "updated_at": "{idea.updated_at}",\n'
            md += f'  "completed_at": "{idea.completed_at or ""}"\n'
            md += f"}}\n"
            md += f"```\n\n"

            # Human-readable format
            priority_emoji = self.PRIORITY_EMOJI.get(idea.priority, '⚪')
            status_emoji = self.STATUS_EMOJI.get(idea.status, '📌')

            md += f"**{status_emoji} {priority_emoji} {idea.title}**\n\n"
            if idea.description:
                md += f"{idea.description}\n\n"
            if idea.tags:
                md += f"Tags: {', '.join(f'`{t}`' for t in idea.tags)}\n\n"

            md += "---\n\n"

        # Write backup file
        backup_file.write_text(md, encoding='utf-8')

        return str(backup_file)

    def _escape_json(self, text: str) -> str:
        """Escape special characters for JSON string."""
        if not text:
            return ""
        return text.replace('\\', '\\\\').replace('"', '\\"').replace('\n', '\\n').replace('\r', '\\r').replace('\t', '\\t')


# Singleton
_exporter = None


def get_exporter() -> MarkdownExporter:
    """Get the global MarkdownExporter instance."""
    global _exporter
    if _exporter is None:
        _exporter = MarkdownExporter()
    return _exporter
