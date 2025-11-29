"""
Main project analyzer - orchestrates analysis workflow
"""

from pathlib import Path
from typing import Dict, List, Optional
from datetime import datetime
import networkx as nx

from organisator.core.types import (
    AnalysisResult,
    FileInfo,
    Issue,
    IssueType,
    IssueSeverity,
    Language,
    ProjectStructure,
    DependencyEdge,
    PatternMatch,
)
from organisator.core.parsers.python_parser import PythonParser
from organisator.core.graph.builder import DependencyGraphBuilder
from organisator.core.metrics.health_score import HealthScoreCalculator
from organisator.core.patterns.feature_based import FeatureBasedDetector
from organisator.core.patterns.mvc import MVCDetector
from organisator.core.patterns.clean_architecture import CleanArchitectureDetector


class ProjectAnalyzer:
    """Main analyzer that coordinates the complete project analysis"""

    def __init__(
        self,
        project_path: Path,
        config: Optional[Dict] = None
    ):
        """
        Initialize analyzer

        Args:
            project_path: Root directory of the project to analyze
            config: Optional configuration dictionary
        """
        self.project_path = Path(project_path).resolve()
        self.config = config or self._default_config()

        # Initialize components
        self.python_parser = PythonParser(self.project_path)
        self.graph_builder = DependencyGraphBuilder(self.project_path)
        self.health_calculator = HealthScoreCalculator(
            weights=self.config.get('health_score', {}).get('weights')
        )

        # Initialize pattern detectors
        self.pattern_detectors = [
            FeatureBasedDetector(),
            MVCDetector(),
            CleanArchitectureDetector()
        ]

    def _default_config(self) -> Dict:
        """Get default configuration"""
        return {
            'analysis': {
                'languages': ['python'],
                'max_depth': 10,
                'ignore_patterns': [
                    '*/tests/*',
                    '*/test/*',
                    '*/venv/*',
                    '*/.venv/*',
                    '*/node_modules/*',
                    '*/__pycache__/*',
                    '*/.git/*',
                    '*/.pytest_cache/*',
                    '*/dist/*',
                    '*/build/*',
                ],
            },
            'health_score': {
                'weights': {
                    'cohesion': 0.25,
                    'coupling': 0.25,
                    'depth': 0.15,
                    'circular': 0.20,
                    'orphans': 0.15,
                }
            }
        }

    async def analyze(self) -> AnalysisResult:
        """
        Perform complete project analysis

        Returns:
            Complete analysis result
        """
        # 1. Scan all files
        files = await self._scan_files()

        # 2. Detect main language
        main_language = self._detect_main_language(files)

        # 3. Build dependency graph
        dependency_graph, dependencies = await self._build_dependency_graph(files)

        # 4. Analyze structure
        structure = self._analyze_structure(files)

        # 5. Compute metrics
        metrics = self._compute_metrics(dependency_graph, files, structure)

        # 6. Detect issues
        issues = self._detect_issues(dependency_graph, files, metrics)

        # 7. Calculate health score
        health_score = self.health_calculator.compute_health_score(
            dependency_graph,
            metrics,
            issues
        )

        # 8. Detect architectural patterns
        patterns = self._detect_patterns(structure, files)

        return AnalysisResult(
            project_path=self.project_path,
            structure=structure,
            files=files,
            dependency_graph=dependency_graph,
            health_score=health_score,
            issues=issues,
            metrics=metrics,
            circular_dependencies=metrics['circular_deps'],
            orphan_files=metrics['orphan_files'],
            patterns=patterns,
            analysis_timestamp=datetime.now().isoformat()
        )

    async def _scan_files(self) -> List[FileInfo]:
        """
        Scan project directory and parse all relevant files

        Returns:
            List of parsed file information
        """
        files = []
        ignore_patterns = self.config['analysis']['ignore_patterns']

        for file_path in self.project_path.rglob('*.py'):
            # Skip if matches ignore pattern
            if self._should_ignore(file_path, ignore_patterns):
                continue

            file_info = self.python_parser.parse_file(file_path)
            if file_info:
                files.append(file_info)

        return files

    def _should_ignore(self, file_path: Path, ignore_patterns: List[str]) -> bool:
        """Check if file should be ignored based on patterns"""
        relative_path = str(file_path.relative_to(self.project_path))

        for pattern in ignore_patterns:
            # Simple wildcard matching
            pattern_parts = pattern.strip('*/').split('/')

            if any(part in relative_path for part in pattern_parts):
                return True

        return False

    def _detect_main_language(self, files: List[FileInfo]) -> Language:
        """
        Detect the primary language of the project

        Args:
            files: List of files

        Returns:
            Primary language
        """
        if not files:
            return Language.PYTHON

        # Count files by language
        language_counts = {}
        for file_info in files:
            lang = file_info.language
            language_counts[lang] = language_counts.get(lang, 0) + 1

        # Return most common language
        return max(language_counts.keys(), key=lambda k: language_counts[k])

    async def _build_dependency_graph(
        self,
        files: List[FileInfo]
    ) -> tuple[nx.DiGraph, List[DependencyEdge]]:
        """
        Build dependency graph from files

        Args:
            files: List of parsed files

        Returns:
            Tuple of (dependency graph, list of dependency edges)
        """
        all_dependencies = []

        # Extract dependencies from each file
        for file_info in files:
            dependencies = self.python_parser.extract_dependencies(file_info)
            all_dependencies.extend(dependencies)

        # Build graph
        graph = self.graph_builder.build(files, all_dependencies)

        return graph, all_dependencies

    def _analyze_structure(self, files: List[FileInfo]) -> ProjectStructure:
        """
        Analyze project structure

        Args:
            files: List of files

        Returns:
            Project structure information
        """
        total_lines = sum(f.line_count for f in files)

        # Get unique directories
        directories = set()
        max_depth = 0

        for file_info in files:
            parts = file_info.relative_path.parts[:-1]  # Exclude filename

            for i in range(len(parts)):
                dir_path = self.project_path / Path(*parts[:i+1])
                directories.add(dir_path)
                max_depth = max(max_depth, i + 1)

        # Count files by language
        files_by_language = {}
        for file_info in files:
            lang = file_info.language
            files_by_language[lang] = files_by_language.get(lang, 0) + 1

        main_language = self._detect_main_language(files)

        return ProjectStructure(
            root_path=self.project_path,
            main_language=main_language,
            total_files=len(files),
            total_lines=total_lines,
            directory_depth=max_depth,
            files_by_language=files_by_language,
            directories=sorted(directories)
        )

    def _compute_metrics(
        self,
        dependency_graph: nx.DiGraph,
        files: List[FileInfo],
        structure: ProjectStructure
    ) -> Dict:
        """
        Compute various metrics

        Args:
            dependency_graph: Dependency graph
            files: List of files
            structure: Project structure

        Returns:
            Dictionary of metrics
        """
        # Find circular dependencies
        circular_deps = self.graph_builder.find_circular_dependencies(dependency_graph)

        # Find orphan files
        orphan_files = self.graph_builder.find_orphan_files(dependency_graph, files)

        # Compute modules
        modules = self.graph_builder.compute_modules(dependency_graph)

        # Compute cohesion and coupling
        module_cohesion = self.health_calculator.compute_module_cohesion(
            dependency_graph,
            modules
        )

        coupling = self.health_calculator.compute_coupling(
            dependency_graph,
            modules
        )

        # Graph complexity metrics
        complexity_metrics = self.graph_builder.compute_complexity_metrics(
            dependency_graph
        )

        return {
            'total_files': len(files),
            'total_lines': structure.total_lines,
            'max_depth': structure.directory_depth,
            'circular_deps': circular_deps,
            'orphan_files': orphan_files,
            'module_cohesion': module_cohesion,
            'coupling': coupling,
            'num_modules': len(modules),
            **complexity_metrics,
        }

    def _detect_issues(
        self,
        dependency_graph: nx.DiGraph,
        files: List[FileInfo],
        metrics: Dict
    ) -> List[Issue]:
        """
        Detect organizational issues

        Args:
            dependency_graph: Dependency graph
            files: List of files
            metrics: Computed metrics

        Returns:
            List of issues
        """
        issues = []

        # 1. Circular dependencies
        for cycle in metrics['circular_deps']:
            cycle_str = ' → '.join(f.name for f in cycle)
            issues.append(Issue(
                type=IssueType.CIRCULAR_DEPENDENCY,
                severity=IssueSeverity.HIGH,
                file_path=cycle[0],
                description=f"Circular dependency detected: {cycle_str}",
                suggested_fix="Refactor to break the cycle using interfaces or reorganizing modules",
                additional_info={'cycle': cycle}
            ))

        # 2. Orphan files
        for orphan in metrics['orphan_files']:
            issues.append(Issue(
                type=IssueType.ORPHAN_FILE,
                severity=IssueSeverity.MEDIUM,
                file_path=orphan,
                description=f"Orphaned file with no dependencies: {orphan.name}",
                suggested_fix="Either integrate this file into the project or remove it",
                additional_info={'file': orphan}
            ))

        # 3. Deep nesting
        if metrics['max_depth'] > 5:
            issues.append(Issue(
                type=IssueType.DEEP_NESTING,
                severity=IssueSeverity.MEDIUM if metrics['max_depth'] <= 7 else IssueSeverity.HIGH,
                file_path=self.project_path,
                description=f"Deep directory nesting detected: {metrics['max_depth']} levels",
                suggested_fix="Consider flattening the directory structure",
                additional_info={'depth': metrics['max_depth']}
            ))

        # 4. Low cohesion
        if metrics['module_cohesion'] < 0.3:
            issues.append(Issue(
                type=IssueType.LOW_COHESION,
                severity=IssueSeverity.MEDIUM,
                file_path=self.project_path,
                description=f"Low module cohesion: {metrics['module_cohesion']:.2f}",
                suggested_fix="Group related files together in cohesive modules",
                additional_info={'cohesion': metrics['module_cohesion']}
            ))

        # 5. High coupling
        if metrics['coupling'] > 0.7:
            issues.append(Issue(
                type=IssueType.HIGH_COUPLING,
                severity=IssueSeverity.HIGH,
                file_path=self.project_path,
                description=f"High coupling between modules: {metrics['coupling']:.2f}",
                suggested_fix="Reduce inter-module dependencies through better interfaces",
                additional_info={'coupling': metrics['coupling']}
            ))

        return issues

    def _detect_patterns(
        self,
        structure: ProjectStructure,
        files: List[FileInfo]
    ) -> List[PatternMatch]:
        """
        Detect architectural patterns

        Args:
            structure: Project structure
            files: List of files

        Returns:
            List of detected patterns
        """
        patterns = []

        for detector in self.pattern_detectors:
            pattern = detector.detect(structure, files)
            patterns.append(pattern)

        # Sort by confidence (highest first)
        patterns.sort(key=lambda p: p.confidence, reverse=True)

        return patterns
