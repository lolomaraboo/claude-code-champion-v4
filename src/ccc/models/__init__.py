"""
Data models for CCC.

Clean, well-designed dataclasses migrated from the old codebase.
These are the GOOD parts we're keeping.
"""

from ccc.models.idea import Idea, IdeaComment, IdeaStats
from ccc.models.cache import CacheConfig, CacheStats, CacheHealth, CacheWarning

__all__ = [
    # Idea models
    "Idea",
    "IdeaComment",
    "IdeaStats",
    # Cache models
    "CacheConfig",
    "CacheStats",
    "CacheHealth",
    "CacheWarning",
]
