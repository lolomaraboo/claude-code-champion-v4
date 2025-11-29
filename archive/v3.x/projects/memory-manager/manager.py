#!/usr/bin/env python3
"""
Memory Manager

Centralized CRUD operations for memories with event-driven updates.

Provides:
- Core CRUD operations (Create, Read, Update, Delete)
- Batch operations
- Search and filtering
- Event emission for observability
- Cache integration
- Tag management integration
- Import/Export capabilities
- Validation and deduplication

Author: ClaudeCodeChampion Team
Date: 2025-11-14
Version: 1.0.0
"""

import csv
import json
import logging
import sys
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

# Support both relative and absolute imports
try:
    from .models import (
        Memory,
        MemoryBatchResult,
        MemoryExportResult,
        MemoryFilter,
        MemoryImportResult,
        MemorySearchResult,
        MemoryType,
    )
except ImportError:
    from models import (
        Memory,
        MemoryBatchResult,
        MemoryExportResult,
        MemoryFilter,
        MemoryImportResult,
        MemorySearchResult,
        MemoryType,
    )

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Get project root and add to path for imports
PROJECT_ROOT = Path(__file__).parent.parent.parent
sys.path.insert(0, str(PROJECT_ROOT))


class MemoryManager:
    """
    Memory Manager - Centralized memory operations.

    Wraps mem0_bridge with additional features:
    - Event emission for all operations
    - Cache integration
    - Tag management
    - Validation
    - Batch operations
    - Import/Export
    """

    _instance = None  # Singleton instance

    def __new__(cls, *args, **kwargs):
        """Singleton pattern"""
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self, project_id: Optional[str] = None):
        """
        Initialize Memory Manager.

        Args:
            project_id: Project ID for memory isolation
        """
        # Skip re-initialization if already initialized
        if hasattr(self, "_initialized") and self._initialized:
            return

        # Import mem0_bridge
        try:
            from mem0_bridge import Mem0Bridge
            self.mem0 = Mem0Bridge(project_id=project_id)
            self.project_id = self.mem0.project_id
        except ImportError as e:
            logger.error(f"Failed to import mem0_bridge: {e}")
            raise

        # Get Event Bus (optional)
        try:
            from organisator.event_bus import get_event_bus
            self.event_bus = get_event_bus()
        except ImportError:
            logger.warning("Event Bus not available - events will not be emitted")
            self.event_bus = None

        # Get Cache Manager (optional)
        try:
            sys.path.insert(0, str(PROJECT_ROOT / "projects" / "cache-manager"))
            from manager import get_cache_manager
            self.cache_mgr = get_cache_manager()
        except ImportError:
            logger.warning("Cache Manager not available - caching disabled")
            self.cache_mgr = None

        # Get Tag Manager (optional)
        try:
            sys.path.insert(0, str(PROJECT_ROOT / "projects" / "tag-manager"))
            from manager import get_tag_manager
            self.tag_mgr = get_tag_manager()
        except ImportError:
            logger.warning("Tag Manager not available - tag operations disabled")
            self.tag_mgr = None

        self._initialized = True
        logger.info(f"MemoryManager initialized for project: {self.project_id}")

    # ========================================================================
    # CRUD OPERATIONS
    # ========================================================================

    def create(
        self,
        content: str,
        memory_type: MemoryType = MemoryType.GENERAL,
        tags: Optional[List[str]] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> Optional[Memory]:
        """
        Create a new memory.

        Args:
            content: Memory content
            memory_type: Type of memory
            tags: List of tags
            metadata: Additional metadata

        Returns:
            Created Memory object or None if failed
        """
        # Validate content
        if not content or not content.strip():
            logger.error("Cannot create memory with empty content")
            return None

        # Normalize tags
        if tags:
            tags = [tag.lower().strip() for tag in tags if tag.strip()]

        # Call mem0_bridge
        result = self.mem0.add_memory(
            content=content.strip(),
            memory_type=memory_type.value if isinstance(memory_type, MemoryType) else memory_type,
            metadata=metadata,
            tags=tags,
        )

        if not result.get("success"):
            logger.error(f"Failed to create memory: {result.get('error')}")
            return None

        # Extract memory ID
        memory_id = self._extract_memory_id(result)
        if not memory_id:
            logger.error("Memory created but ID not found in response")
            return None

        # Create Memory object
        memory = Memory(
            id=memory_id,
            content=content.strip(),
            memory_type=memory_type,
            tags=tags or [],
            metadata=metadata or {},
            created_at=datetime.now(),
            project=self.project_id,
        )

        # Emit event
        self._emit_event("memory.created", {"memory": memory.to_dict()})

        logger.info(f"Memory created: {memory_id}")
        return memory

    def get(self, memory_id: str) -> Optional[Memory]:
        """
        Get a single memory by ID.

        Args:
            memory_id: Memory ID

        Returns:
            Memory object or None if not found
        """
        # Check cache first
        if self.cache_mgr:
            cached = self.cache_mgr.get_memory(memory_id)
            if cached:
                return Memory.from_dict(cached)

        # Get all memories and filter (mem0_bridge doesn't have get-by-id)
        result = self.mem0.get_all_memories(limit=1000)

        if not result.get("success"):
            logger.error(f"Failed to get memories: {result.get('error')}")
            return None

        # Extract memories
        memories = self._extract_memories(result)

        # Find matching memory
        for mem_data in memories:
            if mem_data.get("id") == memory_id:
                memory = Memory.from_dict(mem_data)

                # Cache it
                if self.cache_mgr:
                    self.cache_mgr.put_memory(memory_id, memory.to_dict())

                return memory

        logger.warning(f"Memory not found: {memory_id}")
        return None

    def get_all(self, filter: Optional[MemoryFilter] = None) -> List[Memory]:
        """
        Get all memories with optional filtering.

        Args:
            filter: MemoryFilter for filtering results

        Returns:
            List of Memory objects
        """
        if filter is None:
            filter = MemoryFilter()

        # Call mem0_bridge
        result = self.mem0.get_all_memories(
            limit=filter.limit,
            memory_type=filter.memory_type.value if filter.memory_type else None,
            since=filter.since,
            until=filter.until,
        )

        if not result.get("success"):
            logger.error(f"Failed to get memories: {result.get('error')}")
            return []

        # Extract and convert memories
        memories_data = self._extract_memories(result)
        memories = [Memory.from_dict(m) for m in memories_data]

        # Apply tag filter if specified
        if filter.tags:
            memories = [m for m in memories if any(tag in m.tags for tag in filter.tags)]

        return memories

    def update(
        self,
        memory_id: str,
        content: Optional[str] = None,
        tags: Optional[List[str]] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> bool:
        """
        Update an existing memory.

        Args:
            memory_id: Memory ID
            content: New content (optional)
            tags: New tags (optional)
            metadata: New metadata (optional)

        Returns:
            True if successful, False otherwise
        """
        # Update content
        if content:
            result = self.mem0.update_memory(memory_id, content.strip())
            if not result.get("success"):
                logger.error(f"Failed to update memory content: {result.get('error')}")
                return False

        # Update tags
        if tags is not None:
            normalized_tags = [tag.lower().strip() for tag in tags if tag.strip()]
            result = self.mem0.add_tags_to_memory(memory_id, normalized_tags, replace=True)
            if not result.get("success"):
                logger.error(f"Failed to update memory tags: {result.get('error')}")
                return False

        # Invalidate cache
        if self.cache_mgr:
            self.cache_mgr.invalidate_memory(memory_id)
            self.cache_mgr.search_cache.clear()

        # Emit event
        self._emit_event(
            "memory.updated",
            {
                "memory_id": memory_id,
                "content_updated": content is not None,
                "tags_updated": tags is not None,
                "metadata_updated": metadata is not None,
            },
        )

        logger.info(f"Memory updated: {memory_id}")
        return True

    def delete(self, memory_id: str) -> bool:
        """
        Delete a memory.

        Args:
            memory_id: Memory ID

        Returns:
            True if successful, False otherwise
        """
        result = self.mem0.delete_memory(memory_id)

        if not result.get("success"):
            logger.error(f"Failed to delete memory: {result.get('error')}")
            return False

        # Invalidate cache
        if self.cache_mgr:
            self.cache_mgr.invalidate_memory(memory_id)
            self.cache_mgr.clear_all()

        # Remove from tag manager
        if self.tag_mgr:
            self.tag_mgr.remove_all_tags(memory_id)

        # Emit event
        self._emit_event("memory.deleted", {"memory_id": memory_id})

        logger.info(f"Memory deleted: {memory_id}")
        return True

    def search(
        self, query: str, filter: Optional[MemoryFilter] = None
    ) -> MemorySearchResult:
        """
        Search memories by query and filters.

        Args:
            query: Search query
            filter: Optional filters

        Returns:
            MemorySearchResult
        """
        if filter is None:
            filter = MemoryFilter(query=query)
        else:
            filter.query = query

        # Check cache
        cache_key = f"{query}:{filter.memory_type}:{filter.tags}"
        if self.cache_mgr:
            cached = self.cache_mgr.search_cache.get(cache_key)
            if cached:
                return MemorySearchResult.from_dict(cached)

        # Call mem0_bridge search
        result = self.mem0.search_memories(
            query=query,
            limit=filter.limit,
            tags=filter.tags,
            memory_type=filter.memory_type.value if filter.memory_type else None,
        )

        if not result.get("success"):
            logger.error(f"Failed to search memories: {result.get('error')}")
            return MemorySearchResult(memories=[], total=0, query=query, filters=filter)

        # Extract memories
        memories_data = self._extract_memories(result)
        memories = [Memory.from_dict(m) for m in memories_data]

        # Create result
        search_result = MemorySearchResult(
            memories=memories, total=len(memories), query=query, filters=filter
        )

        # Cache result
        if self.cache_mgr:
            self.cache_mgr.search_cache.put(cache_key, search_result.to_dict())

        return search_result

    # ========================================================================
    # BATCH OPERATIONS
    # ========================================================================

    def batch_create(
        self, memories: List[Dict[str, Any]]
    ) -> MemoryBatchResult:
        """
        Create multiple memories in batch.

        Args:
            memories: List of memory dicts with content, memory_type, tags, metadata

        Returns:
            MemoryBatchResult
        """
        succeeded = 0
        failed = 0
        errors = []
        memory_ids = []

        for i, mem_data in enumerate(memories):
            try:
                memory = self.create(
                    content=mem_data.get("content", ""),
                    memory_type=MemoryType(mem_data.get("memory_type", "general")),
                    tags=mem_data.get("tags"),
                    metadata=mem_data.get("metadata"),
                )

                if memory:
                    succeeded += 1
                    memory_ids.append(memory.id)
                else:
                    failed += 1
                    errors.append(f"Memory {i}: Creation failed")

            except Exception as e:
                failed += 1
                errors.append(f"Memory {i}: {str(e)}")

        # Emit batch event
        self._emit_event(
            "memory.batch_created",
            {
                "total": len(memories),
                "succeeded": succeeded,
                "failed": failed,
                "memory_ids": memory_ids,
            },
        )

        return MemoryBatchResult(
            success=failed == 0,
            total=len(memories),
            succeeded=succeeded,
            failed=failed,
            errors=errors,
            memory_ids=memory_ids,
        )

    def batch_delete(self, memory_ids: List[str]) -> MemoryBatchResult:
        """
        Delete multiple memories in batch.

        Args:
            memory_ids: List of memory IDs

        Returns:
            MemoryBatchResult
        """
        succeeded = 0
        failed = 0
        errors = []

        for memory_id in memory_ids:
            try:
                if self.delete(memory_id):
                    succeeded += 1
                else:
                    failed += 1
                    errors.append(f"Memory {memory_id}: Deletion failed")
            except Exception as e:
                failed += 1
                errors.append(f"Memory {memory_id}: {str(e)}")

        # Emit batch event
        self._emit_event(
            "memory.batch_deleted",
            {"total": len(memory_ids), "succeeded": succeeded, "failed": failed},
        )

        return MemoryBatchResult(
            success=failed == 0,
            total=len(memory_ids),
            succeeded=succeeded,
            failed=failed,
            errors=errors,
            memory_ids=memory_ids,
        )

    # ========================================================================
    # IMPORT/EXPORT
    # ========================================================================

    def export(
        self, file_path: str, format: str = "json", filter: Optional[MemoryFilter] = None
    ) -> MemoryExportResult:
        """
        Export memories to file.

        Args:
            file_path: Output file path
            format: Export format (json, csv, markdown)
            filter: Optional filter

        Returns:
            MemoryExportResult
        """
        # Get memories
        memories = self.get_all(filter)

        # Export based on format
        try:
            if format == "json":
                self._export_json(memories, file_path)
            elif format == "csv":
                self._export_csv(memories, file_path)
            elif format == "markdown":
                self._export_markdown(memories, file_path)
            else:
                raise ValueError(f"Unsupported format: {format}")

            logger.info(f"Exported {len(memories)} memories to {file_path}")

            return MemoryExportResult(
                success=True,
                file_path=file_path,
                format=format,
                count=len(memories),
                timestamp=datetime.now().isoformat(),
            )

        except Exception as e:
            logger.error(f"Export failed: {e}")
            return MemoryExportResult(
                success=False,
                file_path=file_path,
                format=format,
                count=0,
                timestamp=datetime.now().isoformat(),
            )

    def import_from_file(
        self, file_path: str, format: str = "json", skip_duplicates: bool = True
    ) -> MemoryImportResult:
        """
        Import memories from file.

        Args:
            file_path: Input file path
            format: Import format (json, csv)
            skip_duplicates: Skip duplicate content

        Returns:
            MemoryImportResult
        """
        try:
            # Load memories
            if format == "json":
                memories = self._import_json(file_path)
            elif format == "csv":
                memories = self._import_csv(file_path)
            else:
                raise ValueError(f"Unsupported format: {format}")

            # Import memories
            imported = 0
            skipped = 0
            failed = 0
            errors = []

            # Get existing content for duplicate check
            existing_content = set()
            if skip_duplicates:
                existing_memories = self.get_all()
                existing_content = {m.content for m in existing_memories}

            for i, mem_data in enumerate(memories):
                try:
                    content = mem_data.get("content", "")

                    # Check for duplicates
                    if skip_duplicates and content in existing_content:
                        skipped += 1
                        continue

                    # Create memory
                    memory = self.create(
                        content=content,
                        memory_type=MemoryType(mem_data.get("memory_type", "general")),
                        tags=mem_data.get("tags", []),
                        metadata=mem_data.get("metadata", {}),
                    )

                    if memory:
                        imported += 1
                        existing_content.add(content)
                    else:
                        failed += 1
                        errors.append(f"Memory {i}: Import failed")

                except Exception as e:
                    failed += 1
                    errors.append(f"Memory {i}: {str(e)}")

            logger.info(
                f"Imported {imported} memories, skipped {skipped}, failed {failed}"
            )

            return MemoryImportResult(
                success=failed == 0,
                total=len(memories),
                imported=imported,
                skipped=skipped,
                failed=failed,
                errors=errors,
            )

        except Exception as e:
            logger.error(f"Import failed: {e}")
            return MemoryImportResult(
                success=False, total=0, imported=0, skipped=0, failed=0, errors=[str(e)]
            )

    # ========================================================================
    # HELPER METHODS
    # ========================================================================

    def _extract_memory_id(self, result: Dict[str, Any]) -> Optional[str]:
        """Extract memory ID from API result"""
        # Try different response formats
        if "result" in result and "results" in result["result"]:
            results = result["result"]["results"]
            if results and len(results) > 0:
                return results[0].get("id")
        elif "memory_id" in result:
            return result["memory_id"]
        elif "id" in result:
            return result["id"]
        return None

    def _extract_memories(self, result: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Extract memories list from API result"""
        if "memories" in result and "results" in result["memories"]:
            return result["memories"]["results"]
        elif "results" in result:
            return result["results"]
        return []

    def _emit_event(self, event_type: str, data: Dict[str, Any]) -> None:
        """Emit event to Event Bus"""
        if not self.event_bus:
            return

        try:
            self.event_bus.emit(
                event_type=event_type,
                data=json.dumps(data),
                project=self.project_id,
            )
            logger.debug(f"Emitted event: {event_type}")
        except Exception as e:
            logger.error(f"Failed to emit event {event_type}: {e}")

    def _export_json(self, memories: List[Memory], file_path: str) -> None:
        """Export memories to JSON"""
        data = [m.to_dict() for m in memories]
        with open(file_path, "w") as f:
            json.dump(data, f, indent=2)

    def _export_csv(self, memories: List[Memory], file_path: str) -> None:
        """Export memories to CSV"""
        with open(file_path, "w", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(["id", "content", "type", "tags", "created_at", "project"])
            for m in memories:
                writer.writerow([
                    m.id,
                    m.content,
                    m.memory_type.value if isinstance(m.memory_type, MemoryType) else m.memory_type,
                    ",".join(m.tags),
                    m.created_at.isoformat() if m.created_at else "",
                    m.project or "",
                ])

    def _export_markdown(self, memories: List[Memory], file_path: str) -> None:
        """Export memories to Markdown"""
        with open(file_path, "w") as f:
            f.write(f"# Memories Export\n\n")
            f.write(f"Project: {self.project_id}\n")
            f.write(f"Exported: {datetime.now().isoformat()}\n")
            f.write(f"Total: {len(memories)}\n\n")
            f.write("---\n\n")

            for m in memories:
                f.write(f"## {m.id}\n\n")
                f.write(f"**Type:** {m.memory_type.value if isinstance(m.memory_type, MemoryType) else m.memory_type}\n")
                f.write(f"**Tags:** {', '.join(m.tags)}\n")
                f.write(f"**Created:** {m.created_at.isoformat() if m.created_at else 'N/A'}\n\n")
                f.write(f"{m.content}\n\n")
                f.write("---\n\n")

    def _import_json(self, file_path: str) -> List[Dict[str, Any]]:
        """Import memories from JSON"""
        with open(file_path, "r") as f:
            return json.load(f)

    def _import_csv(self, file_path: str) -> List[Dict[str, Any]]:
        """Import memories from CSV"""
        memories = []
        with open(file_path, "r") as f:
            reader = csv.DictReader(f)
            for row in reader:
                memories.append({
                    "content": row["content"],
                    "memory_type": row.get("type", "general"),
                    "tags": row.get("tags", "").split(",") if row.get("tags") else [],
                    "metadata": {},
                })
        return memories


# ========================================================================
# SINGLETON ACCESSOR
# ========================================================================

_memory_manager_instance = None


def get_memory_manager(project_id: Optional[str] = None) -> MemoryManager:
    """
    Get singleton MemoryManager instance.

    Args:
        project_id: Optional project ID

    Returns:
        MemoryManager instance
    """
    global _memory_manager_instance
    if _memory_manager_instance is None:
        _memory_manager_instance = MemoryManager(project_id=project_id)
    return _memory_manager_instance
