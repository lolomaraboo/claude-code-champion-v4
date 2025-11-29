"""
Repository layer - Data access only.

Repositories handle ONLY database operations. No business logic here.
Clean separation of concerns.
"""

from ccc.repositories.base import BaseRepository
from ccc.repositories.idea_repo import IdeaRepository

__all__ = [
    "BaseRepository",
    "IdeaRepository",
]
