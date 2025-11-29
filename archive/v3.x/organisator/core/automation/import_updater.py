"""
Import updater - automatically updates import statements when files are moved
"""

import ast
import astor
from pathlib import Path
from typing import List, Dict, Tuple

from organisator.core.types import MigrationStep


class ImportUpdater:
    """Updates import statements when files are moved"""

    def __init__(self, project_path: Path):
        """
        Initialize import updater

        Args:
            project_path: Root directory of the project
        """
        self.project_path = Path(project_path).resolve()

    def update_imports_for_step(
        self,
        step: MigrationStep,
        dry_run: bool = False
    ) -> Dict[Path, str]:
        """
        Update imports for a single migration step

        Args:
            step: Migration step to process
            dry_run: If True, only return changes without writing

        Returns:
            Dictionary mapping file paths to updated content
        """
        if step.action != "move":
            return {}

        updated_files = {}

        # Calculate old and new module paths
        old_module = self._path_to_module(step.source)
        new_module = self._path_to_module(step.destination)

        # Update imports in affected files
        for affected_file in step.affected_imports:
            if not affected_file.exists():
                continue

            try:
                content = affected_file.read_text()
                tree = ast.parse(content)

                # Replace imports
                modified = False
                for node in ast.walk(tree):
                    if isinstance(node, ast.Import):
                        for alias in node.names:
                            if old_module in alias.name:
                                alias.name = alias.name.replace(old_module, new_module)
                                modified = True

                    elif isinstance(node, ast.ImportFrom):
                        if node.module and old_module in node.module:
                            node.module = node.module.replace(old_module, new_module)
                            modified = True

                if modified:
                    updated_content = astor.to_source(tree)
                    updated_files[affected_file] = updated_content

                    if not dry_run:
                        affected_file.write_text(updated_content)

            except Exception as e:
                print(f"Warning: Could not update imports in {affected_file}: {e}")
                continue

        return updated_files

    def _path_to_module(self, file_path: Path) -> str:
        """
        Convert file path to Python module path

        Args:
            file_path: Absolute file path

        Returns:
            Module path (e.g., 'myproject.models.user')
        """
        try:
            relative = file_path.relative_to(self.project_path)
            parts = list(relative.parts[:-1]) + [relative.stem]
            return '.'.join(parts)
        except ValueError:
            return file_path.stem
