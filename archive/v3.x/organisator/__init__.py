"""
Organisator - Intelligent code organization tool

Analyzes code structure, detects issues, suggests improvements, and executes migrations.
"""

__version__ = "0.1.0"
__author__ = "ClaudeCodeChampion"
__license__ = "MIT"

from organisator.core.analyzer import ProjectAnalyzer
from organisator.core.graph.builder import DependencyGraphBuilder
from organisator.core.metrics.health_score import HealthScoreCalculator

__all__ = [
    "ProjectAnalyzer",
    "DependencyGraphBuilder",
    "HealthScoreCalculator",
]
