"""
Git Analysis Module

Analyzes git state to detect current work context:
- Modified files
- Current branch
- Recent changes
"""

from pathlib import Path
from typing import List, Optional
import subprocess

from memory_guard.core.types import FileChange


class GitAnalyzer:
    """
    Analyzes git repository state to determine work context.

    Uses git commands to detect:
    - Currently modified files (staged + unstaged)
    - Current branch
    - File change statistics
    """

    def __init__(self, repo_path: Optional[Path] = None):
        """
        Initialize Git Analyzer.

        Args:
            repo_path: Path to git repository root. If None, uses current directory.
        """
        self.repo_path = repo_path or Path.cwd()

    def is_git_repo(self) -> bool:
        """Check if current directory is a git repository"""
        try:
            result = subprocess.run(
                ["git", "rev-parse", "--git-dir"],
                cwd=self.repo_path,
                capture_output=True,
                text=True,
                timeout=5
            )
            return result.returncode == 0
        except Exception:
            return False

    def get_current_branch(self) -> str:
        """
        Get current git branch name.

        Returns:
            str: Branch name (e.g., "main", "feature/xyz"), or empty string if not in git repo
        """
        if not self.is_git_repo():
            return ""

        try:
            result = subprocess.run(
                ["git", "rev-parse", "--abbrev-ref", "HEAD"],
                cwd=self.repo_path,
                capture_output=True,
                text=True,
                timeout=5
            )
            if result.returncode == 0:
                return result.stdout.strip()
        except Exception:
            pass

        return ""

    def get_modified_files(self, include_untracked: bool = True) -> List[FileChange]:
        """
        Get list of modified files in the repository.

        Includes:
        - Staged changes (git add)
        - Unstaged changes (modified but not staged)
        - Optionally untracked files

        Args:
            include_untracked: Include untracked files in results

        Returns:
            List[FileChange]: List of modified files with status
        """
        if not self.is_git_repo():
            return []

        changes = []

        try:
            # Get status with porcelain format for easy parsing
            result = subprocess.run(
                ["git", "status", "--porcelain"],
                cwd=self.repo_path,
                capture_output=True,
                text=True,
                timeout=10
            )

            if result.returncode != 0:
                return []

            for line in result.stdout.strip().split("\n"):
                if not line:
                    continue

                # Parse status format: "XY filename"
                # X = status of index, Y = status of working tree
                status_code = line[:2]
                file_path = line[3:]  # Skip status and space

                # Skip untracked if not wanted
                if status_code == "??" and not include_untracked:
                    continue

                # Determine status
                if status_code.startswith("M"):
                    status = "M"  # Modified
                elif status_code.startswith("A"):
                    status = "A"  # Added
                elif status_code.startswith("D"):
                    status = "D"  # Deleted
                elif status_code == "??":
                    status = "U"  # Untracked
                elif status_code.startswith("R"):
                    status = "R"  # Renamed
                else:
                    status = "M"  # Default to modified

                # Get line count for this file (best effort)
                lines_changed = self._get_line_count(file_path)

                # Get content preview for keyword analysis
                preview = self._get_file_preview(Path(self.repo_path) / file_path)

                changes.append(FileChange(
                    path=Path(file_path),
                    status=status,
                    lines_changed=lines_changed,
                    content_preview=preview
                ))

        except Exception:
            # If git commands fail, return empty list
            pass

        return changes

    def _get_line_count(self, file_path: str) -> int:
        """
        Get number of changed lines for a file.

        Uses git diff --numstat for accurate counts.
        """
        try:
            result = subprocess.run(
                ["git", "diff", "--numstat", "HEAD", file_path],
                cwd=self.repo_path,
                capture_output=True,
                text=True,
                timeout=5
            )

            if result.returncode == 0 and result.stdout.strip():
                # Format: "added\tdeleted\tfilename"
                parts = result.stdout.strip().split("\t")
                if len(parts) >= 2:
                    added = int(parts[0]) if parts[0].isdigit() else 0
                    deleted = int(parts[1]) if parts[1].isdigit() else 0
                    return added + deleted

        except Exception:
            pass

        return 0

    def _get_file_preview(self, file_path: Path, max_chars: int = 200) -> str:
        """
        Get first N characters of file for keyword detection.

        Args:
            file_path: Path to file
            max_chars: Maximum characters to read

        Returns:
            str: File preview (first max_chars characters)
        """
        try:
            if not file_path.exists() or not file_path.is_file():
                return ""

            # Skip binary files
            if file_path.suffix in [".pyc", ".pyo", ".so", ".dylib", ".exe", ".dll"]:
                return ""

            with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                content = f.read(max_chars)
                return content

        except Exception:
            return ""

    def get_recent_commit_files(self, num_commits: int = 1) -> List[Path]:
        """
        Get files modified in recent commits.

        Useful for detecting work context from recent history.

        Args:
            num_commits: Number of recent commits to analyze

        Returns:
            List[Path]: Files modified in recent commits
        """
        if not self.is_git_repo():
            return []

        try:
            result = subprocess.run(
                ["git", "diff-tree", "--no-commit-id", "--name-only", "-r", f"HEAD~{num_commits}..HEAD"],
                cwd=self.repo_path,
                capture_output=True,
                text=True,
                timeout=10
            )

            if result.returncode == 0:
                files = [Path(f) for f in result.stdout.strip().split("\n") if f]
                return files

        except Exception:
            pass

        return []
