"""
Core data types used throughout Organisator
"""

from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Dict, List, Optional, Set


class Language(str, Enum):
    """Supported programming languages"""
    PYTHON = "python"
    JAVASCRIPT = "javascript"
    TYPESCRIPT = "typescript"
    BASH = "bash"


class IssueSeverity(str, Enum):
    """Issue severity levels"""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class IssueType(str, Enum):
    """Types of organizational issues"""
    CIRCULAR_DEPENDENCY = "circular_dependency"
    ORPHAN_FILE = "orphan_file"
    DEEP_NESTING = "deep_nesting"
    MISPLACED_FILE = "misplaced_file"
    LOW_COHESION = "low_cohesion"
    HIGH_COUPLING = "high_coupling"
    MISSING_INIT = "missing_init"
    UNUSED_IMPORT = "unused_import"


@dataclass
class FileInfo:
    """Information about a source code file"""
    path: Path
    relative_path: Path
    language: Language
    size_bytes: int
    line_count: int
    imports: List[str] = field(default_factory=list)
    exports: List[str] = field(default_factory=list)
    functions: List[str] = field(default_factory=list)
    classes: List[str] = field(default_factory=list)


@dataclass
class DependencyEdge:
    """An edge in the dependency graph"""
    source: Path
    target: Path
    import_type: str  # "absolute", "relative", "local"
    line_number: Optional[int] = None


@dataclass
class Issue:
    """An organizational issue detected in the codebase"""
    type: IssueType
    severity: IssueSeverity
    file_path: Path
    description: str
    suggested_fix: Optional[str] = None
    line_number: Optional[int] = None
    additional_info: Dict[str, any] = field(default_factory=dict)


@dataclass
class HealthScore:
    """Health score for a codebase"""
    overall: float  # 0-100
    metrics: Dict[str, float]
    breakdown: Dict[str, float]  # Individual component scores

    def __str__(self) -> str:
        return f"Health Score: {self.overall:.1f}/100"


@dataclass
class ProjectStructure:
    """Analyzed structure of a project"""
    root_path: Path
    main_language: Language
    total_files: int
    total_lines: int
    directory_depth: int
    files_by_language: Dict[Language, int]
    directories: List[Path]


@dataclass
class AnalysisResult:
    """Complete analysis result for a project"""
    project_path: Path
    structure: ProjectStructure
    files: List[FileInfo]
    dependency_graph: any  # networkx.DiGraph
    health_score: HealthScore
    issues: List[Issue]
    metrics: Dict[str, any]
    circular_dependencies: List[List[Path]]
    orphan_files: List[Path]
    patterns: List['PatternMatch']
    analysis_timestamp: str

    def get_issues_by_severity(self, severity: IssueSeverity) -> List[Issue]:
        """Filter issues by severity"""
        return [i for i in self.issues if i.severity == severity]

    def get_issues_by_type(self, issue_type: IssueType) -> List[Issue]:
        """Filter issues by type"""
        return [i for i in self.issues if i.type == issue_type]


@dataclass
class MigrationStep:
    """A single step in a migration plan"""
    step_number: int
    action: str  # "move", "rename", "delete", "create"
    source: Optional[Path]
    destination: Optional[Path]
    affected_imports: List[Path]
    description: str


@dataclass
class MigrationPlan:
    """A complete migration plan"""
    plan_id: str
    name: str
    description: str
    steps: List[MigrationStep]
    estimated_changes: int
    affected_files: List[Path]
    safety_checks: List[str]
    rollback_plan: Optional[str] = None


@dataclass
class PatternMatch:
    """A detected architectural pattern"""
    pattern_name: str
    confidence: float  # 0.0-1.0
    matching_structure: Dict[str, any]
    description: str
    examples: List[Path]
