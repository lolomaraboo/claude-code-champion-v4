"""
Project Detector Module

Integrates with ClaudeCodeChampion's ProjectManager to detect the active project.
"""

from pathlib import Path
from typing import Optional, Tuple
import sys


class ProjectDetector:
    """
    Detects the active project from ClaudeCodeChampion's ProjectManager.

    Integrates with existing project management system to determine
    which project the user is currently working on.
    """

    def __init__(self, repo_path: Optional[Path] = None):
        """
        Initialize Project Detector.

        Args:
            repo_path: Path to repository root. If None, uses current directory.
        """
        self.repo_path = repo_path or Path.cwd()
        self._project_manager = None

    def _get_project_manager(self):
        """
        Lazy-load ProjectManager to avoid circular imports.

        Returns:
            ProjectManager instance or None if not available
        """
        if self._project_manager is not None:
            return self._project_manager

        try:
            # Add parent directory to path if needed
            parent_dir = self.repo_path
            if str(parent_dir) not in sys.path:
                sys.path.insert(0, str(parent_dir))

            from project_manager import ProjectManager
            self._project_manager = ProjectManager(base_dir=self.repo_path)
            return self._project_manager
        except ImportError:
            # ProjectManager not available (e.g., testing environment)
            return None

    def get_active_project(self) -> Tuple[Optional[str], float]:
        """
        Get the currently active project from ProjectManager.

        Returns:
            Tuple[Optional[str], float]: (project_id, confidence)
            - project_id: Name of active project or None
            - confidence: 0.9 if found via ProjectManager, 0.0 if not found
        """
        pm = self._get_project_manager()

        if pm is None:
            return (None, 0.0)

        try:
            active_project = pm.get_active_project_name()

            if active_project:
                # High confidence - this comes from explicit user selection
                return (active_project, 0.9)
            else:
                # No active project set
                return (None, 0.0)

        except Exception:
            # Error accessing ProjectManager
            return (None, 0.0)

    def list_all_projects(self) -> list[str]:
        """
        List all registered projects.

        Returns:
            List[str]: List of all project names
        """
        pm = self._get_project_manager()

        if pm is None:
            return []

        try:
            result = pm.list_projects()
            if result.get("success"):
                return list(result.get("projects", {}).keys())
            return []
        except Exception:
            return []

    def get_project_info(self, project_name: str) -> dict:
        """
        Get detailed information about a specific project.

        Args:
            project_name: Name of the project

        Returns:
            dict: Project information or empty dict if not found
        """
        pm = self._get_project_manager()

        if pm is None:
            return {}

        try:
            result = pm.get_project_info(project_name)
            if result.get("success"):
                return result.get("project", {})
            return {}
        except Exception:
            return {}

    def validate_project_exists(self, project_name: str) -> bool:
        """
        Check if a project exists in the registry.

        Args:
            project_name: Name of the project to check

        Returns:
            bool: True if project exists, False otherwise
        """
        all_projects = self.list_all_projects()
        return project_name in all_projects
