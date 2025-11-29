"""
Data models for idea-capture system.

Defines core dataclasses for ideas, comments, and statistics.
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import List, Optional, Dict, Any
import json


@dataclass
class Idea:
    """Represents a captured idea with all metadata."""

    # Core fields
    title: str
    description: str = ""

    # Workflow fields
    status: str = "inbox"  # inbox, backlog, todo, in-progress, done, archived
    priority: str = "medium"  # high, medium, low

    # Classification
    type: Optional[str] = None  # feature, bug, improvement, research, question
    complexity: Optional[str] = None  # trivial, small, medium, large, epic
    tags: List[str] = field(default_factory=list)

    # Context & Relations
    context: str = ""  # Why/when this idea came up
    project: Optional[str] = None  # Link to PROJECT-INDEX system
    related_ideas: List[int] = field(default_factory=list)  # IDs of related ideas
    duplicate_of: Optional[int] = None  # If this is a duplicate

    # Social/Voting
    votes: int = 0  # Upvotes for prioritization

    # Metadata
    id: Optional[int] = None
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())
    updated_at: str = field(default_factory=lambda: datetime.now().isoformat())
    completed_at: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization."""
        return {
            'id': self.id,
            'title': self.title,
            'description': self.description,
            'status': self.status,
            'priority': self.priority,
            'type': self.type,
            'complexity': self.complexity,
            'tags': self.tags,
            'context': self.context,
            'project': self.project,
            'related_ideas': self.related_ideas,
            'duplicate_of': self.duplicate_of,
            'votes': self.votes,
            'created_at': self.created_at,
            'updated_at': self.updated_at,
            'completed_at': self.completed_at
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Idea':
        """Create Idea from dictionary."""
        # Handle JSON strings for list fields
        if isinstance(data.get('tags'), str):
            data['tags'] = json.loads(data['tags']) if data['tags'] else []
        if isinstance(data.get('related_ideas'), str):
            data['related_ideas'] = json.loads(data['related_ideas']) if data['related_ideas'] else []

        return cls(**data)

    def __str__(self) -> str:
        """Human-readable representation."""
        status_emoji = {
            'inbox': '📥',
            'backlog': '📋',
            'todo': '📝',
            'in-progress': '🚧',
            'done': '✅',
            'archived': '📦'
        }
        priority_emoji = {'high': '🔴', 'medium': '🟡', 'low': '🟢'}

        emoji = status_emoji.get(self.status, '❓')
        priority = priority_emoji.get(self.priority, '')

        return f"{emoji} {priority} #{self.id}: {self.title}"


@dataclass
class IdeaComment:
    """Represents a comment/note on an idea."""

    idea_id: int
    content: str
    author: str = "user"  # For future multi-user support
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())
    id: Optional[int] = None

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            'id': self.id,
            'idea_id': self.idea_id,
            'content': self.content,
            'author': self.author,
            'created_at': self.created_at
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'IdeaComment':
        """Create IdeaComment from dictionary."""
        return cls(**data)


@dataclass
class IdeaStats:
    """Statistics about the idea collection."""

    total: int = 0
    by_status: Dict[str, int] = field(default_factory=dict)
    by_priority: Dict[str, int] = field(default_factory=dict)
    by_type: Dict[str, int] = field(default_factory=dict)
    by_complexity: Dict[str, int] = field(default_factory=dict)
    by_project: Dict[str, int] = field(default_factory=dict)

    # Workflow metrics
    completion_rate: float = 0.0  # done / (done + in-progress + todo)
    avg_votes: float = 0.0
    total_votes: int = 0

    # Recent activity
    created_today: int = 0
    created_this_week: int = 0
    completed_today: int = 0
    completed_this_week: int = 0

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            'total': self.total,
            'by_status': self.by_status,
            'by_priority': self.by_priority,
            'by_type': self.by_type,
            'by_complexity': self.by_complexity,
            'by_project': self.by_project,
            'completion_rate': self.completion_rate,
            'avg_votes': self.avg_votes,
            'total_votes': self.total_votes,
            'created_today': self.created_today,
            'created_this_week': self.created_this_week,
            'completed_today': self.completed_today,
            'completed_this_week': self.completed_this_week
        }

    def __str__(self) -> str:
        """Human-readable representation."""
        return (
            f"📊 Idea Stats:\n"
            f"  Total: {self.total}\n"
            f"  By Status: {self.by_status}\n"
            f"  Completion Rate: {self.completion_rate:.1%}\n"
            f"  This Week: {self.created_this_week} created, {self.completed_this_week} completed"
        )


# Valid values for enums
VALID_STATUSES = ['inbox', 'backlog', 'todo', 'in-progress', 'done', 'archived']
VALID_PRIORITIES = ['high', 'medium', 'low']
VALID_TYPES = ['feature', 'bug', 'improvement', 'research', 'question']
VALID_COMPLEXITIES = ['trivial', 'small', 'medium', 'large', 'epic']
