"""
Memory Manager - Centralized memory CRUD for ClaudeCodeChampion.

Provides high-performance memory management with event-driven updates,
caching integration, and tag management.

Usage:
    from memory_manager import get_memory_manager

    mgr = get_memory_manager()
    memory = mgr.create(content="Test memory", tags=["test"])
    memories = mgr.get_all()
"""

__version__ = "1.0.0"
__author__ = "ClaudeCodeChampion Team"

# Support both relative and absolute imports
try:
    from .manager import MemoryManager, get_memory_manager
    from .models import Memory, MemoryFilter, MemoryType, MemorySearchResult
except ImportError:
    from manager import MemoryManager, get_memory_manager
    from models import Memory, MemoryFilter, MemoryType, MemorySearchResult

__all__ = [
    'MemoryManager',
    'get_memory_manager',
    'Memory',
    'MemoryFilter',
    'MemoryType',
    'MemorySearchResult',
]
