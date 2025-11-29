"""
File Scanner Module

Scans files for patterns and keywords to detect work context.
"""

from pathlib import Path
from typing import List, Set
import re


class FileScanner:
    """
    Scans files for patterns and keywords.

    Helps identify project affiliation based on:
    - File paths and names
    - Content keywords
    """

    # Common keywords by project
    PROJECT_KEYWORDS = {
        "ClaudeCodeChampion": [
            "Mem0Bridge", "ProjectManager", "TagManager",
            "AutoTagger", "dashboard_server", "mem0_bridge",
            "project_manager", "tag_manager", "auto_tagger"
        ],
        "organisator": [
            "Organisator", "ProjectAnalyzer", "HealthScore",
            "DependencyGraph", "MigrationPlanner", "ImportUpdater",
            "organisator", "project_analyzer", "health_score"
        ],
        "MemoryGuard": [
            "MemoryGuardian", "GitAnalyzer", "FileScanner",
            "WorkContext", "AttributionResult", "memory_guard"
        ]
    }

    def __init__(self):
        pass

    def scan_file_path(self, file_path: Path) -> Set[str]:
        """
        Detect keywords from file path.

        Args:
            file_path: Path to scan

        Returns:
            Set[str]: Detected keywords
        """
        keywords = set()
        path_str = str(file_path).lower()

        # Check against known project keywords
        for project, project_keywords in self.PROJECT_KEYWORDS.items():
            for keyword in project_keywords:
                if keyword.lower() in path_str:
                    keywords.add(keyword)

        # Extract file and directory names as keywords
        keywords.add(file_path.name)
        for part in file_path.parts:
            if len(part) > 3:  # Skip very short names
                keywords.add(part)

        return keywords

    def scan_file_content(self, file_path: Path, max_lines: int = 100) -> Set[str]:
        """
        Scan file content for keywords.

        Args:
            file_path: Path to file
            max_lines: Maximum lines to scan

        Returns:
            Set[str]: Detected keywords
        """
        keywords = set()

        try:
            if not file_path.exists() or not file_path.is_file():
                return keywords

            # Skip binary files
            if file_path.suffix in [".pyc", ".pyo", ".so", ".dylib", ".exe", ".dll", ".jpg", ".png"]:
                return keywords

            with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                for i, line in enumerate(f):
                    if i >= max_lines:
                        break

                    # Look for imports
                    if "import" in line:
                        # Extract module names
                        match = re.search(r"from\s+(\w+)|import\s+(\w+)", line)
                        if match:
                            module = match.group(1) or match.group(2)
                            keywords.add(module)

                    # Look for class definitions
                    if "class " in line:
                        match = re.search(r"class\s+(\w+)", line)
                        if match:
                            keywords.add(match.group(1))

                    # Look for known project keywords
                    for project_keywords in self.PROJECT_KEYWORDS.values():
                        for keyword in project_keywords:
                            if keyword in line:
                                keywords.add(keyword)

        except Exception:
            pass

        return keywords

    def match_project_keywords(self, keywords: Set[str]) -> dict[str, int]:
        """
        Match keywords against project signatures.

        Args:
            keywords: Set of detected keywords

        Returns:
            dict: {project_id: match_count}
        """
        matches = {}

        for project, project_keywords in self.PROJECT_KEYWORDS.items():
            count = sum(1 for kw in project_keywords if any(k.lower() == kw.lower() for k in keywords))
            if count > 0:
                matches[project] = count

        return matches
