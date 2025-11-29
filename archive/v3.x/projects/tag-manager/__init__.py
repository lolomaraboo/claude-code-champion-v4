"""
Tag Manager - Local tag storage and management for ClaudeCodeChampion.

Provides intelligent tag management with caching, search, and event-driven updates.

Usage:
    from tag_manager import get_tag_manager

    tag_mgr = get_tag_manager()
    tag_mgr.add_tags(memory_id, ["tag1", "tag2"])
    tags = tag_mgr.get_tags(memory_id)
"""

__version__ = "2.0.0"
__author__ = "ClaudeCodeChampion Team"

# Support both relative and absolute imports
try:
    from .manager import TagManager, get_tag_manager
except ImportError:
    from manager import TagManager, get_tag_manager

__all__ = ['TagManager', 'get_tag_manager']
