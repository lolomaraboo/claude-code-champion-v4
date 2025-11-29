"""
CCC v3 Orchestrator - Dynamic Module Loading System

The orchestrator enables modular architecture by discovering, registering,
and loading modules dynamically from manifest files (.ccc-module).

Phase 0 POC Components:
- ModuleRegistry: Discover and register modules from manifests
- ModuleLoader: Dynamically load and execute module commands
- POC CLI: Demonstrate dynamic command generation

Architecture:
    User → POC CLI → ModuleLoader → Module CLI (subprocess)
                 ↓
            ModuleRegistry ← .ccc-module manifests
                 ↓
            module_registry.json

Author: ClaudeCodeChampion Team
Date: 2025-11-14
Phase: 0 (POC - Validation)
"""

__version__ = "0.1.0-poc"

from .registry import ModuleRegistry, Module
from .module_loader import ModuleLoader, LoadedModule

__all__ = [
    "ModuleRegistry",
    "Module",
    "ModuleLoader",
    "LoadedModule",
]
