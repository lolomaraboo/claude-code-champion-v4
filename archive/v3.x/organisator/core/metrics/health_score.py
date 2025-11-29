"""
Health score calculator for code organization quality
"""

from typing import Dict, List
from pathlib import Path
import networkx as nx

from organisator.core.types import HealthScore, Issue, IssueSeverity


class HealthScoreCalculator:
    """Calculates health scores based on code organization metrics"""

    def __init__(self, weights: Dict[str, float] = None):
        """
        Initialize calculator with custom weights

        Args:
            weights: Custom weights for different metrics (defaults to balanced)
        """
        self.weights = weights or {
            'cohesion': 0.25,
            'coupling': 0.25,
            'depth': 0.15,
            'circular': 0.20,
            'orphans': 0.15,
        }

    def compute_health_score(
        self,
        dependency_graph: nx.DiGraph,
        metrics: Dict[str, any],
        issues: List[Issue]
    ) -> HealthScore:
        """
        Compute overall health score

        Args:
            dependency_graph: The project's dependency graph
            metrics: Computed metrics dictionary
            issues: List of detected issues

        Returns:
            HealthScore object with overall score and breakdown
        """
        scores = {
            'cohesion': self._compute_cohesion_score(metrics),
            'coupling': self._compute_coupling_score(metrics),
            'depth': self._compute_depth_score(metrics),
            'circular': self._compute_circular_deps_score(metrics),
            'orphans': self._compute_orphans_score(metrics),
        }

        # Apply issue penalties
        penalty = self._compute_issue_penalty(issues)

        # Calculate weighted average
        overall = sum(scores[k] * self.weights[k] for k in scores)
        overall = max(0, overall - penalty)  # Apply penalty but keep >= 0

        return HealthScore(
            overall=round(overall, 1),
            metrics=metrics,
            breakdown=scores
        )

    def _compute_cohesion_score(self, metrics: Dict[str, any]) -> float:
        """
        Score based on module cohesion (0-100)
        Higher cohesion = better organization
        """
        cohesion = metrics.get('module_cohesion', 0.5)
        return cohesion * 100

    def _compute_coupling_score(self, metrics: Dict[str, any]) -> float:
        """
        Score based on coupling (0-100)
        Lower coupling = higher score
        """
        coupling = metrics.get('coupling', 0.5)
        return (1 - coupling) * 100

    def _compute_depth_score(self, metrics: Dict[str, any]) -> float:
        """
        Score based on directory depth (0-100)
        Shallower = better (but not too shallow)
        Optimal depth: 3-4 levels
        """
        max_depth = metrics.get('max_depth', 5)

        if max_depth <= 2:
            # Too shallow - might indicate poor organization
            return 60
        elif max_depth <= 4:
            # Optimal depth
            return 100
        elif max_depth <= 6:
            # Acceptable depth
            return 80 - (max_depth - 4) * 15
        else:
            # Too deep
            return max(0, 50 - (max_depth - 6) * 10)

    def _compute_circular_deps_score(self, metrics: Dict[str, any]) -> float:
        """
        Score based on circular dependencies (0-100)
        No circular deps = 100, each cycle reduces score
        """
        circular_deps = metrics.get('circular_deps', [])
        num_cycles = len(circular_deps)

        if num_cycles == 0:
            return 100
        elif num_cycles <= 2:
            return 80 - num_cycles * 10
        elif num_cycles <= 5:
            return 60 - (num_cycles - 2) * 8
        else:
            return max(0, 40 - (num_cycles - 5) * 5)

    def _compute_orphans_score(self, metrics: Dict[str, any]) -> float:
        """
        Score based on orphaned files (0-100)
        No orphans = 100
        """
        orphan_files = metrics.get('orphan_files', [])
        total_files = metrics.get('total_files', 1)

        orphan_ratio = len(orphan_files) / total_files

        if orphan_ratio == 0:
            return 100
        elif orphan_ratio <= 0.05:  # < 5% orphans
            return 90
        elif orphan_ratio <= 0.10:  # < 10% orphans
            return 75
        elif orphan_ratio <= 0.20:  # < 20% orphans
            return 50
        else:
            return max(0, 30 - orphan_ratio * 50)

    def _compute_issue_penalty(self, issues: List[Issue]) -> float:
        """
        Compute penalty based on issues found

        Returns:
            Penalty points to subtract from overall score (0-30)
        """
        severity_penalties = {
            IssueSeverity.LOW: 0.5,
            IssueSeverity.MEDIUM: 2.0,
            IssueSeverity.HIGH: 5.0,
            IssueSeverity.CRITICAL: 10.0,
        }

        total_penalty = sum(
            severity_penalties.get(issue.severity, 0)
            for issue in issues
        )

        # Cap penalty at 30 points
        return min(30, total_penalty)

    def compute_module_cohesion(
        self,
        dependency_graph: nx.DiGraph,
        modules: Dict[str, List[Path]]
    ) -> float:
        """
        Compute average module cohesion

        Cohesion = intra-module dependencies / total module dependencies
        Higher = better (files in same module depend on each other)

        Args:
            dependency_graph: Project dependency graph
            modules: Dictionary mapping module names to file lists

        Returns:
            Average cohesion score (0.0-1.0)
        """
        if not modules:
            return 0.0

        cohesion_scores = []

        for module_name, files in modules.items():
            file_set = set(files)

            intra_deps = 0  # Dependencies within module
            total_deps = 0  # All dependencies from module

            for file in files:
                if file in dependency_graph:
                    for target in dependency_graph.successors(file):
                        total_deps += 1
                        if target in file_set:
                            intra_deps += 1

            if total_deps > 0:
                cohesion = intra_deps / total_deps
                cohesion_scores.append(cohesion)

        return sum(cohesion_scores) / len(cohesion_scores) if cohesion_scores else 0.0

    def compute_coupling(
        self,
        dependency_graph: nx.DiGraph,
        modules: Dict[str, List[Path]]
    ) -> float:
        """
        Compute average coupling between modules

        Coupling = inter-module dependencies / total dependencies
        Lower = better (modules are more independent)

        Args:
            dependency_graph: Project dependency graph
            modules: Dictionary mapping module names to file lists

        Returns:
            Average coupling score (0.0-1.0)
        """
        if not modules or len(modules) <= 1:
            return 0.0

        total_deps = 0
        inter_module_deps = 0

        # Build file-to-module mapping
        file_to_module = {}
        for module_name, files in modules.items():
            for file in files:
                file_to_module[file] = module_name

        # Count dependencies
        for source, target in dependency_graph.edges():
            total_deps += 1

            source_module = file_to_module.get(source)
            target_module = file_to_module.get(target)

            if source_module and target_module and source_module != target_module:
                inter_module_deps += 1

        return inter_module_deps / total_deps if total_deps > 0 else 0.0
