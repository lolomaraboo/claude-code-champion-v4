"""
MemoryGuard - Memory Attribution Verification Module

Part of ClaudeCodeChampion toolkit.
Verifies that memories are attributed to the correct projects during work sessions.
"""

# Phase 1: Context Analyzer
from memory_guard.core.types import WorkContext, AttributionResult, VerificationMode
from memory_guard.core.analyzers.work_context import WorkContextAnalyzer

# Phase 2: Attribution Rules Engine
from memory_guard.core.rules.pattern_matcher import PatternMatcher, PatternMatch
from memory_guard.core.rules.rule_engine import RuleEngine, AttributionRule, ProjectMatch

# Phase 3: Verification & 3 Modes
from memory_guard.core.verification.guardian import MemoryGuardian

# Phase 4: CLI & Hooks
from memory_guard.cli.commands import cli
from memory_guard.core.config_manager import ConfigManager
from memory_guard.core.logging_manager import MemoryGuardLogger
from memory_guard.integration.mem0_hooks import MemoryGuardHook, install_hook, uninstall_hook

__version__ = "0.4.0-phase4"
__all__ = [
    # Phase 1: Types and Context
    "WorkContext",
    "AttributionResult",
    "VerificationMode",
    "WorkContextAnalyzer",
    # Phase 2: Rules
    "PatternMatcher",
    "PatternMatch",
    "RuleEngine",
    "AttributionRule",
    "ProjectMatch",
    # Phase 3: Verification
    "MemoryGuardian",
    # Phase 4: CLI & Hooks
    "cli",
    "ConfigManager",
    "MemoryGuardLogger",
    "MemoryGuardHook",
    "install_hook",
    "uninstall_hook",
]
