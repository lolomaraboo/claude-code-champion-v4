"""
Work Context Aggregator

Combines all analyzers to build comprehensive work context.
"""

from pathlib import Path
from typing import Optional

from memory_guard.core.types import WorkContext
from memory_guard.core.analyzers.git_analyzer import GitAnalyzer
from memory_guard.core.analyzers.file_scanner import FileScanner
from memory_guard.core.analyzers.project_detector import ProjectDetector


class WorkContextAnalyzer:
    """
    Aggregates all context analyzers to determine current work session.

    Combines:
    - Git analysis (modified files, branch)
    - File scanning (keywords, patterns)
    - Project detection (active project from ProjectManager)

    Outputs:
    - WorkContext with detected project and confidence score
    """

    def __init__(self, repo_path: Optional[Path] = None):
        """
        Initialize Work Context Analyzer.

        Args:
            repo_path: Path to repository root. If None, uses current directory.
        """
        self.repo_path = repo_path or Path.cwd()

        # Initialize all analyzers
        self.git_analyzer = GitAnalyzer(repo_path=self.repo_path)
        self.file_scanner = FileScanner()
        self.project_detector = ProjectDetector(repo_path=self.repo_path)

    def analyze(self, include_untracked: bool = True) -> WorkContext:
        """
        Perform comprehensive work context analysis.

        Args:
            include_untracked: Include untracked files in git analysis

        Returns:
            WorkContext: Complete analysis with detected project and confidence
        """
        context = WorkContext()

        # 1. Get git context
        context.current_branch = self.git_analyzer.get_current_branch()
        context.modified_files = self.git_analyzer.get_modified_files(
            include_untracked=include_untracked
        )

        if context.current_branch:
            context.add_evidence(
                f"Working on branch: {context.current_branch}",
                confidence_boost=0.05
            )

        # 2. Detect active project from ProjectManager
        active_project, pm_confidence = self.project_detector.get_active_project()
        context.active_project = active_project

        if active_project:
            context.add_evidence(
                f"Active project from ProjectManager: {active_project}",
                confidence_boost=pm_confidence
            )
            context.suggested_projects[active_project] = pm_confidence

        # 3. Analyze modified files for keywords
        all_keywords = set()

        for file_change in context.modified_files:
            file_path = self.repo_path / file_change.path

            # Scan file path
            path_keywords = self.file_scanner.scan_file_path(file_path)
            all_keywords.update(path_keywords)

            # Scan file content
            content_keywords = self.file_scanner.scan_file_content(file_path)
            all_keywords.update(content_keywords)

        context.detected_keywords = list(all_keywords)

        # 4. Match keywords against project signatures
        project_matches = self.file_scanner.match_project_keywords(all_keywords)

        for project, match_count in project_matches.items():
            # Calculate confidence based on match count
            # More matches = higher confidence
            confidence = min(0.8, match_count * 0.15)  # Cap at 0.8
            context.suggested_projects[project] = max(
                context.suggested_projects.get(project, 0.0),
                confidence
            )
            context.add_evidence(
                f"Found {match_count} keyword matches for {project}",
                confidence_boost=0.0  # Already added to suggested_projects
            )

        # 5. Determine primary file (most changed file)
        if context.modified_files:
            # Sort by lines changed
            sorted_files = sorted(
                context.modified_files,
                key=lambda f: f.lines_changed,
                reverse=True
            )
            context.primary_file = sorted_files[0].path

            context.add_evidence(
                f"Primary file: {context.primary_file} ({sorted_files[0].lines_changed} lines changed)",
                confidence_boost=0.05
            )

        # 6. Set detected project as best match
        best_project, best_confidence = context.get_best_project()
        context.detected_project = best_project
        context.confidence = best_confidence

        if best_project:
            context.add_evidence(
                f"Best match: {best_project} (confidence: {best_confidence:.2f})",
                confidence_boost=0.0
            )

        # 7. Add related files
        context.related_files = [fc.path for fc in context.modified_files]

        return context

    def quick_check(self) -> tuple[Optional[str], float]:
        """
        Quick project detection without full analysis.

        Useful for fast checks without building full context.

        Returns:
            tuple[Optional[str], float]: (project_id, confidence)
        """
        # Just check active project from ProjectManager
        active_project, confidence = self.project_detector.get_active_project()
        return (active_project, confidence)

    def get_modified_file_paths(self) -> list[Path]:
        """
        Get list of modified file paths only.

        Returns:
            list[Path]: Paths of modified files
        """
        modified_files = self.git_analyzer.get_modified_files()
        return [fc.path for fc in modified_files]
