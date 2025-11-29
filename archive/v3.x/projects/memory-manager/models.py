#!/usr/bin/env python3
"""
Memory Manager Models

Data models for memory operations.

Author: ClaudeCodeChampion Team
Date: 2025-11-14
Version: 1.0.0
"""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional


class MemoryType(Enum):
    """Memory type enumeration"""
    GENERAL = "general"
    DECISION = "decision"
    PATTERN = "pattern"
    CONTEXT = "context"
    ISSUE = "issue"


@dataclass
class Memory:
    """
    Memory data model.

    Represents a single memory with content, metadata, and tags.
    """
    id: str
    content: str
    memory_type: MemoryType = MemoryType.GENERAL
    tags: List[str] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    project: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            "id": self.id,
            "content": self.content,
            "memory_type": self.memory_type.value if isinstance(self.memory_type, MemoryType) else self.memory_type,
            "tags": self.tags,
            "metadata": self.metadata,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
            "project": self.project,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Memory":
        """Create from dictionary"""
        # Handle memory_type
        mem_type = data.get("memory_type", "general")
        if isinstance(mem_type, str):
            try:
                mem_type = MemoryType(mem_type)
            except ValueError:
                mem_type = MemoryType.GENERAL

        # Handle timestamps
        created_at = data.get("created_at")
        if isinstance(created_at, str):
            try:
                created_at = datetime.fromisoformat(created_at.replace("Z", "+00:00"))
            except Exception:
                created_at = None

        updated_at = data.get("updated_at")
        if isinstance(updated_at, str):
            try:
                updated_at = datetime.fromisoformat(updated_at.replace("Z", "+00:00"))
            except Exception:
                updated_at = None

        # Extract tags from metadata if not in top-level
        tags = data.get("tags", [])
        metadata = data.get("metadata", {})
        if not tags and "tags" in metadata:
            tags = metadata.get("tags", [])

        return cls(
            id=data.get("id", ""),
            content=data.get("content", ""),
            memory_type=mem_type,
            tags=tags,
            metadata=metadata,
            created_at=created_at,
            updated_at=updated_at,
            project=data.get("project"),
        )


@dataclass
class MemoryFilter:
    """
    Filter criteria for memory queries.

    Used to filter memories by various criteria.
    """
    memory_type: Optional[MemoryType] = None
    tags: Optional[List[str]] = None
    since: Optional[str] = None  # ISO date: YYYY-MM-DD
    until: Optional[str] = None  # ISO date: YYYY-MM-DD
    query: Optional[str] = None  # Text search query
    limit: int = 50

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        result = {"limit": self.limit}

        if self.memory_type:
            result["memory_type"] = self.memory_type.value if isinstance(self.memory_type, MemoryType) else self.memory_type

        if self.tags:
            result["tags"] = self.tags

        if self.since:
            result["since"] = self.since

        if self.until:
            result["until"] = self.until

        if self.query:
            result["query"] = self.query

        return result


@dataclass
class MemorySearchResult:
    """
    Search result container.

    Contains search results and metadata.
    """
    memories: List[Memory]
    total: int
    query: str
    filters: Optional[MemoryFilter] = None

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            "memories": [m.to_dict() for m in self.memories],
            "total": self.total,
            "query": self.query,
            "filters": self.filters.to_dict() if self.filters else None,
        }


@dataclass
class MemoryBatchResult:
    """
    Batch operation result.

    Contains results of batch create/update/delete operations.
    """
    success: bool
    total: int
    succeeded: int
    failed: int
    errors: List[str] = field(default_factory=list)
    memory_ids: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            "success": self.success,
            "total": self.total,
            "succeeded": self.succeeded,
            "failed": self.failed,
            "errors": self.errors,
            "memory_ids": self.memory_ids,
        }


@dataclass
class MemoryExportResult:
    """
    Export operation result.

    Contains export metadata and file path.
    """
    success: bool
    file_path: str
    format: str  # json, csv, markdown
    count: int
    timestamp: str

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            "success": self.success,
            "file_path": self.file_path,
            "format": self.format,
            "count": self.count,
            "timestamp": self.timestamp,
        }


@dataclass
class MemoryImportResult:
    """
    Import operation result.

    Contains import statistics and errors.
    """
    success: bool
    total: int
    imported: int
    skipped: int
    failed: int
    errors: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            "success": self.success,
            "total": self.total,
            "imported": self.imported,
            "skipped": self.skipped,
            "failed": self.failed,
            "errors": self.errors,
        }
