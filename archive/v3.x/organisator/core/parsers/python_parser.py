"""
Python source code parser using AST
"""

import ast
from pathlib import Path
from typing import List, Optional, Tuple

from organisator.core.types import FileInfo, Language, DependencyEdge


class PythonParser:
    """Parser for Python source files"""

    def __init__(self, project_root: Path):
        """
        Initialize parser

        Args:
            project_root: Root directory of the project
        """
        self.project_root = project_root

    def parse_file(self, file_path: Path) -> Optional[FileInfo]:
        """
        Parse a Python file and extract information

        Args:
            file_path: Path to the Python file

        Returns:
            FileInfo object or None if parsing fails
        """
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()

            tree = ast.parse(content, filename=str(file_path))

            # Extract information
            imports = self._extract_imports(tree, file_path)
            classes = self._extract_classes(tree)
            functions = self._extract_functions(tree)
            exports = self._extract_exports(tree)

            # Count lines (excluding empty lines and comments for meaningful count)
            line_count = len(content.splitlines())
            size_bytes = len(content.encode('utf-8'))

            relative_path = file_path.relative_to(self.project_root)

            return FileInfo(
                path=file_path,
                relative_path=relative_path,
                language=Language.PYTHON,
                size_bytes=size_bytes,
                line_count=line_count,
                imports=imports,
                exports=exports,
                functions=functions,
                classes=classes,
            )

        except (SyntaxError, UnicodeDecodeError, Exception) as e:
            # If file can't be parsed, return None
            # In a production system, you might want to log this
            return None

    def _extract_imports(self, tree: ast.AST, file_path: Path) -> List[str]:
        """
        Extract all import statements from AST

        Args:
            tree: Parsed AST
            file_path: Path to the file being parsed

        Returns:
            List of imported module names
        """
        imports = []

        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    imports.append(alias.name)

            elif isinstance(node, ast.ImportFrom):
                if node.module:
                    imports.append(node.module)
                # For relative imports like "from . import foo"
                elif node.level > 0:
                    # Construct the module path based on relative level
                    relative_import = self._resolve_relative_import(
                        file_path, node.level, node.module
                    )
                    if relative_import:
                        imports.append(relative_import)

        return imports

    def _resolve_relative_import(
        self,
        file_path: Path,
        level: int,
        module: Optional[str]
    ) -> Optional[str]:
        """
        Resolve relative imports to absolute module paths

        Args:
            file_path: Path to file with the import
            level: Number of dots in relative import
            module: Module name after the dots (if any)

        Returns:
            Resolved module path or None
        """
        try:
            # Get the package path
            relative_path = file_path.relative_to(self.project_root)
            parts = list(relative_path.parts[:-1])  # Exclude filename

            # Go up 'level' directories
            if level > len(parts):
                return None

            base_parts = parts[:len(parts) - level + 1]

            # Add module if provided
            if module:
                base_parts.append(module)

            return '.'.join(base_parts) if base_parts else None

        except (ValueError, IndexError):
            return None

    def _extract_classes(self, tree: ast.AST) -> List[str]:
        """
        Extract class names from AST

        Args:
            tree: Parsed AST

        Returns:
            List of class names defined in the file
        """
        classes = []

        for node in ast.walk(tree):
            if isinstance(node, ast.ClassDef):
                classes.append(node.name)

        return classes

    def _extract_functions(self, tree: ast.AST) -> List[str]:
        """
        Extract function names from AST (module-level only)

        Args:
            tree: Parsed AST

        Returns:
            List of function names defined at module level
        """
        functions = []

        # Only extract top-level functions, not methods
        if isinstance(tree, ast.Module):
            for node in tree.body:
                if isinstance(node, ast.FunctionDef):
                    functions.append(node.name)
                elif isinstance(node, ast.AsyncFunctionDef):
                    functions.append(node.name)

        return functions

    def _extract_exports(self, tree: ast.AST) -> List[str]:
        """
        Extract explicitly exported names from __all__

        Args:
            tree: Parsed AST

        Returns:
            List of exported names, or empty list if __all__ not defined
        """
        exports = []

        if isinstance(tree, ast.Module):
            for node in tree.body:
                # Look for __all__ = [...]
                if isinstance(node, ast.Assign):
                    for target in node.targets:
                        if isinstance(target, ast.Name) and target.id == '__all__':
                            # Extract string literals from the list
                            if isinstance(node.value, (ast.List, ast.Tuple)):
                                for elt in node.value.elts:
                                    if isinstance(elt, ast.Constant) and isinstance(elt.value, str):
                                        exports.append(elt.value)

        return exports

    def extract_dependencies(self, file_info: FileInfo) -> List[DependencyEdge]:
        """
        Extract dependency edges from file imports

        Args:
            file_info: Parsed file information

        Returns:
            List of dependency edges
        """
        dependencies = []

        try:
            with open(file_info.path, 'r', encoding='utf-8') as f:
                content = f.read()

            tree = ast.parse(content, filename=str(file_info.path))

            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        dep = self._create_dependency_edge(
                            file_info.path,
                            alias.name,
                            "absolute",
                            getattr(node, 'lineno', None)
                        )
                        if dep:
                            dependencies.append(dep)

                elif isinstance(node, ast.ImportFrom):
                    import_type = "relative" if node.level > 0 else "absolute"
                    module = node.module or ""

                    if node.level > 0:
                        # Resolve relative import
                        module = self._resolve_relative_import(
                            file_info.path, node.level, node.module
                        ) or module

                    dep = self._create_dependency_edge(
                        file_info.path,
                        module,
                        import_type,
                        getattr(node, 'lineno', None)
                    )
                    if dep:
                        dependencies.append(dep)

        except (SyntaxError, UnicodeDecodeError, Exception):
            pass

        return dependencies

    def _create_dependency_edge(
        self,
        source: Path,
        target_module: str,
        import_type: str,
        line_number: Optional[int]
    ) -> Optional[DependencyEdge]:
        """
        Create a dependency edge from source file to target module

        Args:
            source: Source file path
            target_module: Target module name
            import_type: Type of import ("absolute", "relative", "local")
            line_number: Line number of import statement

        Returns:
            DependencyEdge or None if target cannot be resolved
        """
        # Try to resolve target module to a file path
        target_path = self._resolve_module_to_path(target_module)

        if target_path and target_path.exists():
            return DependencyEdge(
                source=source,
                target=target_path,
                import_type=import_type,
                line_number=line_number
            )

        return None

    def _resolve_module_to_path(self, module_name: str) -> Optional[Path]:
        """
        Resolve a module name to a file path

        Args:
            module_name: Python module name (e.g., "package.submodule")

        Returns:
            Path to the module file or None if not found
        """
        if not module_name:
            return None

        # Replace dots with path separators
        module_path = Path(module_name.replace('.', '/'))

        # Strategy 1: Try as direct path from project root
        file_path = self.project_root / f"{module_path}.py"
        if file_path.exists():
            return file_path

        package_path = self.project_root / module_path / "__init__.py"
        if package_path.exists():
            return package_path

        # Strategy 2: Try removing first component (package name)
        # For imports like "simple_project.models.user" where project_root is "simple_project/"
        parts = module_name.split('.')
        if len(parts) > 1:
            # Remove first component
            without_root = '.'.join(parts[1:])
            module_path_alt = Path(without_root.replace('.', '/'))

            file_path_alt = self.project_root / f"{module_path_alt}.py"
            if file_path_alt.exists():
                return file_path_alt

            package_path_alt = self.project_root / module_path_alt / "__init__.py"
            if package_path_alt.exists():
                return package_path_alt

        # Strategy 3: Check if the first component matches project root name
        # This handles cases where project root is named same as package
        project_root_name = self.project_root.name
        if parts and parts[0] == project_root_name:
            # Import matches project name, try without it
            if len(parts) > 1:
                without_project_name = '.'.join(parts[1:])
                module_path_proj = Path(without_project_name.replace('.', '/'))

                file_path_proj = self.project_root / f"{module_path_proj}.py"
                if file_path_proj.exists():
                    return file_path_proj

                package_path_proj = self.project_root / module_path_proj / "__init__.py"
                if package_path_proj.exists():
                    return package_path_proj

        return None
