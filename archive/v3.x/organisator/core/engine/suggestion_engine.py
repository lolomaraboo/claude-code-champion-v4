"""
Suggestion engine - provides recommendations based on analysis
"""

from typing import Dict, List
from organisator.core.types import AnalysisResult, PatternMatch, Issue, IssueType


class SuggestionEngine:
    """Generates suggestions based on analysis results"""

    def generate_suggestions(self, analysis: AnalysisResult, patterns: List[PatternMatch]) -> Dict[str, List[str]]:
        """
        Generate actionable suggestions

        Args:
            analysis: Complete analysis result
            patterns: Detected patterns

        Returns:
            Dictionary of suggestion categories and their suggestions
        """
        suggestions = {
            'architecture': [],
            'organization': [],
            'refactoring': [],
            'best_practices': []
        }

        # Architecture suggestions based on patterns
        best_pattern = self._find_best_pattern(patterns)
        if best_pattern and best_pattern.confidence < 0.5:
            suggestions['architecture'].append(
                f"Consider adopting {best_pattern.pattern_name} architecture "
                f"(current confidence: {best_pattern.confidence:.1%})"
            )

        # Suggestions based on health score
        if analysis.health_score.overall < 50:
            suggestions['organization'].append(
                f"Health score is low ({analysis.health_score.overall:.1f}/100). "
                "Focus on improving code organization."
            )

        # Suggestions based on specific issues
        circular_issues = [i for i in analysis.issues if i.type == IssueType.CIRCULAR_DEPENDENCY]
        if circular_issues:
            suggestions['refactoring'].append(
                f"Fix {len(circular_issues)} circular dependencies by introducing interfaces or reorganizing modules."
            )

        orphan_issues = [i for i in analysis.issues if i.type == IssueType.ORPHAN_FILE]
        if len(orphan_issues) > 3:
            suggestions['organization'].append(
                f"Remove or integrate {len(orphan_issues)} orphaned files to improve project clarity."
            )

        # Suggestions based on metrics
        if analysis.metrics.get('coupling', 0) > 0.7:
            suggestions['refactoring'].append(
                "High coupling detected. Consider breaking down large modules into smaller, focused components."
            )

        if analysis.metrics.get('module_cohesion', 1) < 0.3:
            suggestions['organization'].append(
                "Low module cohesion. Group related files together to improve maintainability."
            )

        if analysis.metrics.get('max_depth', 0) > 5:
            suggestions['organization'].append(
                f"Deep directory nesting ({analysis.metrics['max_depth']} levels). "
                "Consider flattening the structure."
            )

        # Best practices
        if not best_pattern or best_pattern.confidence < 0.3:
            suggestions['best_practices'].append(
                "No clear architectural pattern detected. Choose and implement a consistent architecture (MVC, Feature-Based, or Clean Architecture)."
            )

        # If all looks good
        if analysis.health_score.overall > 80 and not any(suggestions.values()):
            suggestions['best_practices'].append(
                "Project is well-organized! Continue maintaining good practices."
            )

        return suggestions

    def _find_best_pattern(self, patterns: List[PatternMatch]) -> PatternMatch:
        """Find pattern with highest confidence"""
        if not patterns:
            return None
        return max(patterns, key=lambda p: p.confidence)
