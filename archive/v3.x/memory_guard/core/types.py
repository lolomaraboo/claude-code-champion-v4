"""
Core type definitions for MemoryGuard.

Defines dataclasses and enums used throughout the module.
"""

from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import List, Optional, Dict, Any
from datetime import datetime


class VerificationMode(str, Enum):
    """Verification modes for memory attribution"""
    MANUAL = "manual"          # Always ask confirmation
    SEMI_AUTO = "semi_auto"    # Auto if confidence ≥ threshold, else ask
    AUTO = "auto"              # Always auto-correct, log only


@dataclass
class FileChange:
    """Represents a file modification detected by git"""
    path: Path
    status: str  # 'M' (modified), 'A' (added), 'D' (deleted), etc.
    lines_changed: int = 0
    content_preview: str = ""  # First 200 chars for keyword analysis

    def __str__(self) -> str:
        return f"{self.status} {self.path} (+{self.lines_changed} lines)"


@dataclass
class ProjectSignature:
    """Unique signature identifying a project"""
    project_id: str
    key_files: List[str] = field(default_factory=list)  # e.g., ["mem0_bridge.py", "dashboard_server.py"]
    key_patterns: List[str] = field(default_factory=list)  # e.g., ["organisator/*", "memory_guard/*"]
    keywords: List[str] = field(default_factory=list)  # e.g., ["Mem0Bridge", "ProjectManager"]
    base_path: Optional[Path] = None  # Root directory if standalone project

    def matches(self, file_path: Path, keywords: List[str]) -> float:
        """
        Calculate match confidence (0.0-1.0) based on file path and keywords.

        Returns:
            float: Confidence score 0.0-1.0
        """
        score = 0.0
        max_score = 0.0

        # Check key files
        if self.key_files:
            max_score += 0.4
            for key_file in self.key_files:
                if file_path.name == key_file or str(file_path).endswith(key_file):
                    score += 0.4
                    break

        # Check patterns
        if self.key_patterns:
            max_score += 0.3
            file_str = str(file_path)
            for pattern in self.key_patterns:
                # Simple pattern matching (can be improved with glob)
                if pattern.replace("*", "") in file_str:
                    score += 0.3
                    break

        # Check keywords
        if self.keywords and keywords:
            max_score += 0.3
            matches = sum(1 for kw in self.keywords if any(kw.lower() in k.lower() for k in keywords))
            if matches > 0:
                score += 0.3 * min(matches / len(self.keywords), 1.0)

        return score / max_score if max_score > 0 else 0.0


@dataclass
class WorkContext:
    """
    Aggregated context about current work session.
    Contains analysis from all analyzers with confidence scoring.
    """
    detected_project: Optional[str] = None
    confidence: float = 0.0

    # Git context
    current_branch: str = ""
    modified_files: List[FileChange] = field(default_factory=list)

    # File context
    primary_file: Optional[Path] = None  # Main file being worked on
    related_files: List[Path] = field(default_factory=list)
    detected_keywords: List[str] = field(default_factory=list)

    # Project context
    active_project: Optional[str] = None  # From ProjectManager
    suggested_projects: Dict[str, float] = field(default_factory=dict)  # {project_id: confidence}

    # Analysis metadata
    analyzed_at: datetime = field(default_factory=datetime.now)
    evidence: List[str] = field(default_factory=list)  # Human-readable reasons

    def add_evidence(self, reason: str, confidence_boost: float = 0.0):
        """Add evidence for project detection"""
        self.evidence.append(reason)
        self.confidence = min(1.0, self.confidence + confidence_boost)

    def get_best_project(self) -> tuple[Optional[str], float]:
        """
        Get the most likely project based on all signals.

        Returns:
            tuple: (project_id, confidence)
        """
        if self.detected_project:
            return (self.detected_project, self.confidence)

        if self.suggested_projects:
            best = max(self.suggested_projects.items(), key=lambda x: x[1])
            return best

        if self.active_project:
            return (self.active_project, 0.5)  # Medium confidence from active project

        return (None, 0.0)

    def __str__(self) -> str:
        project, conf = self.get_best_project()
        return f"WorkContext(project={project}, confidence={conf:.2f}, files={len(self.modified_files)})"


@dataclass
class AttributionResult:
    """
    Result of memory attribution verification.
    Returned by MemoryGuardian.verify_attribution()
    """
    # Core fields
    correct_project: str  # The correct project to use (either original or corrected)
    confidence: float

    # Action fields (Phase 3)
    requires_confirmation: bool = False  # True if user confirmation is needed
    suggested_action: str = "keep"  # "keep" or "change"
    evidence: List[str] = field(default_factory=list)  # Evidence supporting the decision
    original_project: Optional[str] = None  # Original project (if correction was needed)

    # Compatibility fields (for Phase 1 & 2)
    approved: bool = True
    corrected_project: Optional[str] = None
    reason: str = ""
    mode_used: VerificationMode = VerificationMode.MANUAL
    context: Optional[WorkContext] = None
    user_confirmed: bool = False  # True if user manually confirmed

    @property
    def final_project(self) -> str:
        """Get the final project to use"""
        return self.corrected_project if self.corrected_project else self.correct_project

    @property
    def was_corrected(self) -> bool:
        """Check if project was corrected"""
        return self.suggested_action == "change"

    def __str__(self) -> str:
        if self.was_corrected:
            return f"AttributionResult(corrected: {self.original_project} → {self.correct_project}, confidence={self.confidence:.2f})"
        return f"AttributionResult(approved: {self.correct_project}, confidence={self.confidence:.2f})"


@dataclass
class Rule:
    """Attribution rule for pattern matching"""
    name: str
    project_id: str
    file_patterns: List[str] = field(default_factory=list)
    keywords: List[str] = field(default_factory=list)
    confidence: float = 0.9
    enabled: bool = True

    def matches(self, file_path: Path, content_keywords: List[str]) -> float:
        """
        Check if rule matches given file and keywords.

        Returns:
            float: Match confidence (0.0 if no match)
        """
        if not self.enabled:
            return 0.0

        file_str = str(file_path)
        score = 0.0
        max_score = 0.0

        # Check file patterns
        if self.file_patterns:
            max_score += 0.6
            for pattern in self.file_patterns:
                if pattern.replace("*", "") in file_str:
                    score += 0.6
                    break

        # Check keywords
        if self.keywords and content_keywords:
            max_score += 0.4
            matches = sum(1 for kw in self.keywords if any(kw.lower() in ck.lower() for ck in content_keywords))
            if matches > 0:
                score += 0.4 * min(matches / len(self.keywords), 1.0)

        if max_score == 0:
            return 0.0

        return (score / max_score) * self.confidence
