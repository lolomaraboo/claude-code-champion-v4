"""
ClaudeCodeChampion (CCC) - Intelligent memory and workflow management.

A clean, maintainable system for managing development workflows with Claude Code.

Version 4.0.0 - Complete rebuild with proper architecture.
"""

__version__ = "4.0.0"
__author__ = "ClaudeCodeChampion Team"

from ccc.config import Config
from ccc.container import ServiceContainer
from ccc.paths import Paths

__all__ = [
    "__version__",
    "__author__",
    "Config",
    "ServiceContainer",
    "Paths",
]
