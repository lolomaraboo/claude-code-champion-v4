#!/usr/bin/env python3
"""
Tag Manager Data Models

Data classes for tag configuration, statistics, and search results.

Author: ClaudeCodeChampion Team
Date: 2025-11-14
Version: 2.0.0
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, List, Optional


@dataclass
class TagConfig:
    """
    Configuration for tag normalization and behavior.

    Attributes:
        lowercase: Convert tags to lowercase
        strip_whitespace: Strip leading/trailing whitespace
        max_tag_length: Maximum tag length
        replace_spaces_with: Character to replace spaces with
        allowed_chars: Regex pattern for allowed characters
    """

    lowercase: bool = True
    strip_whitespace: bool = True
    max_tag_length: int = 50
    replace_spaces_with: str = "_"
    allowed_chars: str = "a-z0-9_-"

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "lowercase": self.lowercase,
            "strip_whitespace": self.strip_whitespace,
            "max_tag_length": self.max_tag_length,
            "replace_spaces_with": self.replace_spaces_with,
            "allowed_chars": self.allowed_chars,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "TagConfig":
        """Create from dictionary."""
        return cls(
            lowercase=data.get("lowercase", True),
            strip_whitespace=data.get("strip_whitespace", True),
            max_tag_length=data.get("max_tag_length", 50),
            replace_spaces_with=data.get("replace_spaces_with", "_"),
            allowed_chars=data.get("allowed_chars", "a-z0-9_-"),
        )


@dataclass
class TagData:
    """
    Data for a single memory's tags.

    Attributes:
        memory_id: Memory ID
        tags: List of tags
        content_preview: Preview of memory content
        updated_at: Last update timestamp
    """

    memory_id: str
    tags: List[str] = field(default_factory=list)
    content_preview: str = ""
    updated_at: str = field(default_factory=lambda: datetime.now().isoformat())

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "tags": self.tags,
            "content_preview": self.content_preview,
            "updated_at": self.updated_at,
        }

    @classmethod
    def from_dict(cls, memory_id: str, data: Dict[str, Any]) -> "TagData":
        """Create from dictionary."""
        return cls(
            memory_id=memory_id,
            tags=data.get("tags", []),
            content_preview=data.get("content_preview", ""),
            updated_at=data.get("updated_at", datetime.now().isoformat()),
        )


@dataclass
class TagStats:
    """
    Statistics for tag usage.

    Attributes:
        total_memories_tagged: Number of memories with tags
        total_unique_tags: Number of unique tags
        total_tag_assignments: Total tag assignments across all memories
        top_tags: Top N tags with counts
        average_tags_per_memory: Average number of tags per memory
    """

    total_memories_tagged: int = 0
    total_unique_tags: int = 0
    total_tag_assignments: int = 0
    top_tags: Dict[str, int] = field(default_factory=dict)
    average_tags_per_memory: float = 0.0

    @property
    def has_tags(self) -> bool:
        """Check if any tags exist."""
        return self.total_unique_tags > 0

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "total_memories_tagged": self.total_memories_tagged,
            "total_unique_tags": self.total_unique_tags,
            "total_tag_assignments": self.total_tag_assignments,
            "top_tags": self.top_tags,
            "average_tags_per_memory": round(self.average_tags_per_memory, 2),
            "has_tags": self.has_tags,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "TagStats":
        """Create from dictionary."""
        return cls(
            total_memories_tagged=data.get("total_memories_tagged", 0),
            total_unique_tags=data.get("total_unique_tags", 0),
            total_tag_assignments=data.get("total_tag_assignments", 0),
            top_tags=data.get("top_tags", {}),
            average_tags_per_memory=data.get("average_tags_per_memory", 0.0),
        )


@dataclass
class TagSearchResult:
    """
    Result from tag search.

    Attributes:
        query_tags: Tags that were searched for
        match_all: Whether all tags must match (AND) or any (OR)
        memory_ids: List of matching memory IDs
        count: Number of results
        execution_time_ms: Search execution time in milliseconds
    """

    query_tags: List[str]
    match_all: bool
    memory_ids: List[str] = field(default_factory=list)
    count: int = 0
    execution_time_ms: float = 0.0

    def __post_init__(self):
        """Calculate count after initialization."""
        self.count = len(self.memory_ids)

    @property
    def match_mode(self) -> str:
        """Get match mode as string."""
        return "AND" if self.match_all else "OR"

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "query_tags": self.query_tags,
            "match_all": self.match_all,
            "match_mode": self.match_mode,
            "memory_ids": self.memory_ids,
            "count": self.count,
            "execution_time_ms": round(self.execution_time_ms, 2),
        }


@dataclass
class TagEvent:
    """
    Tag event for Event Bus.

    Attributes:
        event_type: Type of event (tag.added, tag.removed, etc.)
        memory_id: Memory ID
        tags: Tags involved in the event
        replace: Whether tags were replaced (for add operations)
        metadata: Additional metadata
        timestamp: Event timestamp
    """

    event_type: str
    memory_id: str
    tags: List[str] = field(default_factory=list)
    replace: bool = False
    metadata: Dict[str, Any] = field(default_factory=dict)
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for Event Bus."""
        return {
            "event_type": self.event_type,
            "memory_id": self.memory_id,
            "tags": self.tags,
            "replace": self.replace,
            "metadata": self.metadata,
            "timestamp": self.timestamp,
        }


@dataclass
class TagImportResult:
    """
    Result from tag import operation.

    Attributes:
        total_imported: Total number of memory entries imported
        tags_imported: Total number of tags imported
        errors: List of errors encountered
        skipped: Number of entries skipped
    """

    total_imported: int = 0
    tags_imported: int = 0
    errors: List[str] = field(default_factory=list)
    skipped: int = 0

    @property
    def success(self) -> bool:
        """Check if import was successful."""
        return len(self.errors) == 0

    @property
    def success_rate(self) -> float:
        """Calculate success rate."""
        total = self.total_imported + self.skipped
        if total == 0:
            return 0.0
        return (self.total_imported / total) * 100

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "total_imported": self.total_imported,
            "tags_imported": self.tags_imported,
            "errors": self.errors,
            "skipped": self.skipped,
            "success": self.success,
            "success_rate": round(self.success_rate, 2),
        }


@dataclass
class TagExportResult:
    """
    Result from tag export operation.

    Attributes:
        total_exported: Total number of memory entries exported
        tags_exported: Total number of tags exported
        file_path: Path to exported file
        file_size_bytes: Size of exported file in bytes
    """

    total_exported: int = 0
    tags_exported: int = 0
    file_path: str = ""
    file_size_bytes: int = 0

    @property
    def file_size_kb(self) -> float:
        """Get file size in KB."""
        return round(self.file_size_bytes / 1024, 2)

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "total_exported": self.total_exported,
            "tags_exported": self.tags_exported,
            "file_path": self.file_path,
            "file_size_bytes": self.file_size_bytes,
            "file_size_kb": self.file_size_kb,
        }
