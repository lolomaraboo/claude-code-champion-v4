#!/usr/bin/env python3
"""
Mem0 MCP Bridge for Claude Code
Connects to Mem0 API on VPS for persistent memory management
"""

import argparse
import json
import os
import sys
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

import requests

from project_manager import ProjectManager
from tag_manager import TagManager
from sync_metrics import SyncMetrics

# Phase 2: Import cache manager for performance optimization
try:
    from cache_manager import CacheManager
    CACHE_AVAILABLE = True
except ImportError:
    CACHE_AVAILABLE = False

# Phase 4: Import Event Bus for event emission
try:
    from core.event_bus import get_event_bus
    EVENT_BUS_AVAILABLE = True
except ImportError:
    EVENT_BUS_AVAILABLE = False


# ============================================================================
# WORKING DIRECTORY VALIDATION (P0-1 Fix)
# ============================================================================
def _validate_working_directory():
    """
    Validate that script is running from ClaudeCodeChampion directory.
    This prevents catastrophic errors like creating .mem0/ in wrong location.

    Raises:
        RuntimeError: If not in correct directory
    """
    script_dir = Path(__file__).resolve().parent

    # Check for marker files that indicate ClaudeCodeChampion directory
    required_markers = [
        script_dir / "mem0_bridge.py",
        script_dir / ".mem0",
        script_dir / "project_manager.py"
    ]

    missing = [str(m.name) for m in required_markers if not m.exists()]

    if missing:
        raise RuntimeError(
            f"❌ ERROR: mem0_bridge.py must be run from ClaudeCodeChampion directory\n"
            f"   Current directory: {script_dir}\n"
            f"   Missing markers: {', '.join(missing)}\n"
            f"   \n"
            f"   Solution: cd to ClaudeCodeChampion/ before running this script"
        )

    # Change to script directory to ensure consistent behavior
    os.chdir(script_dir)

# Run validation at module import time
_validate_working_directory()
# ============================================================================


class Mem0Bridge:
    """Bridge to Mem0 API running on VPS"""

    def __init__(self, api_url: str = None, project_id: str = None):
        """Initialize Mem0 Bridge

        Args:
            api_url: Mem0 API URL (default from env or config)
            project_id: Project ID for memory isolation (defaults to active project)
        """
        self.api_url = api_url or os.getenv("MEM0_API_URL", "http://31.220.104.244:8081")

        # Initialize project manager
        self.project_manager = ProjectManager()

        # Get project_id from active project or use provided/detected
        if project_id is None:
            active_project = self.project_manager.get_active_project_name()
            if active_project:
                self.project_id = active_project
            else:
                # Fallback to directory name if no active project
                self.project_id = self._detect_project_id()
        else:
            self.project_id = project_id

        # Get project directory for isolated storage
        self.project_dir = self.project_manager.get_project_dir(self.project_id)

        # Load config
        self.config = self._load_config()

        # Phase 2: Initialize cache manager for performance optimization
        if CACHE_AVAILABLE:
            self.cache_manager = CacheManager(project_dir=self.project_dir)
        else:
            self.cache_manager = None

        # Phase 4: Initialize Event Bus for event emission
        if EVENT_BUS_AVAILABLE:
            try:
                self.event_bus = get_event_bus()
            except Exception:
                self.event_bus = None
        else:
            self.event_bus = None

        # Initialize tag manager with project-specific directory and cache
        if self.project_dir:
            self.tag_manager = TagManager(project_dir=self.project_dir, cache_manager=self.cache_manager)
            self.sync_metrics = SyncMetrics(project_dir=self.project_dir)
        else:
            self.tag_manager = TagManager(cache_manager=self.cache_manager)  # Legacy single-project mode
            self.sync_metrics = SyncMetrics()  # Legacy single-project mode

    def _detect_project_id(self) -> str:
        """Auto-detect project ID from current directory"""
        cwd = Path.cwd()
        return cwd.name

    def _load_config(self) -> Dict:
        """Load project-specific configuration"""
        # Try project-specific config first
        if self.project_dir:
            config_path = self.project_dir / "config.json"
            if config_path.exists():
                with open(config_path) as f:
                    return json.load(f)

        # Fallback to legacy location
        config_path = Path.cwd() / ".mem0" / "config.json"
        if config_path.exists():
            with open(config_path) as f:
                return json.load(f)

        # Default config
        return {
            "auto_export_to_claude_md": False,
            "memory_types": ["decision", "pattern", "context", "issue", "general"],
            "isolation": "strict",
        }

    def _get_backups_dir(self) -> Path:
        """Get backups directory for current project

        Returns:
            Path to backups directory
        """
        if self.project_dir:
            # Multi-project mode: use project-specific backups
            return self.project_dir / "backups"
        else:
            # Legacy mode: use .mem0/backups
            return Path.cwd() / ".mem0" / "backups"

    def _get_sync_metadata_path(self) -> Path:
        """Get path to sync metadata file"""
        if self.project_dir:
            return self.project_dir / "sync_metadata.json"
        else:
            return Path.cwd() / ".mem0" / "sync_metadata.json"

    def _load_sync_metadata(self) -> Dict:
        """Load sync metadata"""
        metadata_path = self._get_sync_metadata_path()
        if metadata_path.exists():
            with open(metadata_path) as f:
                return json.load(f)

        # Return default metadata
        return {
            "last_sync": None,
            "last_backup_vps": None,
            "last_backup_local": None,
            "operations_since_last_backup": 0,
            "total_syncs": 0,
            "total_backups_vps": 0,
            "total_backups_local": 0,
            "conflicts_resolved": 0,
            "machine_id": None
        }

    def _save_sync_metadata(self, metadata: Dict):
        """Save sync metadata"""
        metadata_path = self._get_sync_metadata_path()
        metadata_path.parent.mkdir(parents=True, exist_ok=True)
        with open(metadata_path, 'w') as f:
            json.dump(metadata, f, indent=2)

    def _should_auto_backup(self) -> bool:
        """Check if auto-backup should be triggered based on config and metadata

        Returns:
            True if auto-backup should run
        """
        # Check if auto-backup is enabled
        backup_config = self.config.get('backup', {})
        if not backup_config.get('auto_backup_enabled', False):
            return False

        # Load metadata
        metadata = self._load_sync_metadata()
        operations_count = metadata.get('operations_since_last_backup', 0)
        threshold = backup_config.get('auto_backup_threshold', 5)

        # Trigger backup if threshold reached
        return operations_count >= threshold

    def _increment_operations_counter(self):
        """Increment operations counter in sync metadata"""
        metadata = self._load_sync_metadata()
        metadata['operations_since_last_backup'] = metadata.get('operations_since_last_backup', 0) + 1
        self._save_sync_metadata(metadata)

    def _reset_operations_counter(self):
        """Reset operations counter after backup"""
        metadata = self._load_sync_metadata()
        metadata['operations_since_last_backup'] = 0
        self._save_sync_metadata(metadata)

    def _auto_backup_if_needed(self, reason: str = "Auto-backup triggered"):
        """Perform auto-backup if threshold reached

        Args:
            reason: Reason for backup
        """
        if self._should_auto_backup():
            print(f"🔄 Auto-backup triggered ({self._load_sync_metadata()['operations_since_last_backup']} operations)...")
            try:
                # Local backup
                self.create_backup(reason=reason)

                # VPS backup if enabled
                vps_config = self.config.get('vps', {})
                if vps_config.get('enabled', True):
                    result = self.push_backup_to_vps(reason=reason)
                    if result.get('success'):
                        print(f"✅ Auto-backup completed (local + VPS)")
                        # Update metadata
                        metadata = self._load_sync_metadata()
                        metadata['last_backup_vps'] = datetime.now().isoformat()
                        metadata['total_backups_vps'] += 1
                        self._save_sync_metadata(metadata)
                    else:
                        print(f"⚠️  Auto-backup completed (local only, VPS failed)")
                else:
                    print(f"✅ Auto-backup completed (local only)")

                # Update local backup metadata
                metadata = self._load_sync_metadata()
                metadata['last_backup_local'] = datetime.now().isoformat()
                metadata['total_backups_local'] += 1
                self._reset_operations_counter()
                self._save_sync_metadata(metadata)

            except Exception as e:
                print(f"⚠️  Auto-backup failed: {e}")

    def health(self) -> Dict:
        """Check API health"""
        try:
            response = requests.get(f"{self.api_url}/health", timeout=5)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            return {"status": "error", "error": str(e)}

    def _auto_export(self):
        """Auto-export if configured"""
        if self.config.get("auto_export_to_claude_md", False):
            try:
                self.export_to_markdown()
            except:
                pass  # Silent fail for auto-export

    def add_memory(
        self, content: str, memory_type: str = "general", metadata: Dict = None, tags: List[str] = None
    ) -> Dict:
        """Add a new memory

        Args:
            content: Memory content
            memory_type: Type of memory (decision, pattern, context, issue, general)
            metadata: Additional metadata
            tags: List of tags for categorization (e.g., ['urgent', 'bug', 'auth'])

        Returns:
            API response
        """
        if metadata is None:
            metadata = {}

        # Add tags to metadata if provided
        if tags:
            # Normalize tags: lowercase, strip whitespace
            normalized_tags = [tag.lower().strip() for tag in tags if tag.strip()]
            if normalized_tags:
                metadata["tags"] = normalized_tags

        metadata.update({"type": memory_type, "project": self.project_id, "timestamp": datetime.now().isoformat()})

        payload = {"content": content, "user_id": self.project_id, "metadata": metadata}

        try:
            response = requests.post(f"{self.api_url}/memory", json=payload, timeout=30)
            response.raise_for_status()
            result = response.json()

            # Store tags locally if provided and memory was created successfully
            if tags and result.get("success"):
                # Extract memory ID from result (varies by API response format)
                memory_id = None
                if "result" in result and "results" in result["result"]:
                    results = result["result"]["results"]
                    if results and len(results) > 0:
                        memory_id = results[0].get("id")
                elif "memory_id" in result:
                    memory_id = result["memory_id"]

                # Save tags locally
                if memory_id:
                    self.tag_manager.add_tags(memory_id, tags, content[:100])

            # Auto-export if configured
            self._auto_export()

            # Increment operations counter and check for auto-backup
            if result.get("success"):
                self._increment_operations_counter()
                self._auto_backup_if_needed(reason="After add memory operation")

                # Cache invalidation (P0-5): New memory might match search queries
                if self.cache_manager:
                    self.cache_manager.search_cache.clear()
                    if memory_id and tags:
                        self.cache_manager.invalidate_tags(memory_id)

                # Phase 4: Emit memory.added event
                if self.event_bus and memory_id:
                    try:
                        self.event_bus.emit(
                            event_type="memory.added",
                            data=json.dumps({"memory_id": memory_id, "content": content[:100], "tags": tags or []}),
                            project=self.project_id
                        )
                    except Exception as e:
                        # Don't fail the operation if event emission fails
                        pass

            return result
        except Exception as e:
            return {"success": False, "error": str(e)}

    def get_all_memories(self, limit: int = 50, memory_type: str = None, since: str = None, until: str = None) -> Dict:
        """Get all memories for this project with optional filters

        Args:
            limit: Maximum number of memories to retrieve
            memory_type: Filter by type (decision, pattern, context, issue, general)
            since: Filter memories created after this date (ISO format: YYYY-MM-DD)
            until: Filter memories created before this date (ISO format: YYYY-MM-DD)

        Returns:
            API response with memories (filtered if criteria provided)
        """
        try:
            response = requests.get(f"{self.api_url}/memory/{self.project_id}", params={"limit": limit}, timeout=10)
            response.raise_for_status()
            result = response.json()

            # Apply filters if specified
            if memory_type or since or until:
                result = self._apply_filters(result, memory_type=memory_type, since=since, until=until)

            return result
        except Exception as e:
            return {"success": False, "error": str(e)}

    def _apply_filters(self, result: Dict, memory_type: str = None, since: str = None, until: str = None) -> Dict:
        """Apply filters to memory results

        Args:
            result: API result with memories
            memory_type: Filter by memory type
            since: Filter by start date (YYYY-MM-DD)
            until: Filter by end date (YYYY-MM-DD)

        Returns:
            Filtered result
        """
        from datetime import datetime

        # Extract memories from result
        memories = []
        if "memories" in result and "results" in result["memories"]:
            memories = result["memories"]["results"]
        elif "results" in result:
            memories = result["results"]

        filtered = []
        for mem in memories:
            if mem is None or not isinstance(mem, dict):
                continue

            # Filter by type
            if memory_type:
                metadata = mem.get("metadata") or {}
                mem_type = metadata.get("type", "general")
                if mem_type != memory_type:
                    continue

            # Filter by date
            if since or until:
                created_at = mem.get("created_at")
                if created_at:
                    try:
                        # Parse ISO datetime (handle timezone)
                        mem_date = datetime.fromisoformat(created_at.replace("Z", "+00:00"))
                        mem_date_str = mem_date.strftime("%Y-%m-%d")

                        if since and mem_date_str < since:
                            continue
                        if until and mem_date_str > until:
                            continue
                    except Exception:
                        # If date parsing fails, skip this filter
                        pass

            filtered.append(mem)

        # Update result with filtered memories
        if "memories" in result and "results" in result["memories"]:
            result["memories"]["results"] = filtered
            result["count"] = len(filtered)
        else:
            result["results"] = filtered
            result["count"] = len(filtered)

        return result

    def search_memories(self, query: str, limit: int = 10, tags: List[str] = None, memory_type: str = None) -> Dict:
        """Search memories semantically with optional filters (Phase 2 optimized)

        Args:
            query: Search query
            limit: Maximum results
            tags: Filter by tags (combined with semantic search)
            memory_type: Filter by memory type

        Returns:
            Search results with similarity scores
        """
        # Phase 2: Check cache first for search results
        cache_filters = {'tags': tags, 'type': memory_type}
        if self.cache_manager:
            cached_result = self.cache_manager.get_search_results(query, cache_filters)
            if cached_result is not None:
                return cached_result

        payload = {"query": query, "user_id": self.project_id, "limit": limit * 2}  # Get more for filtering

        try:
            response = requests.post(f"{self.api_url}/memory/search", json=payload, timeout=30)
            response.raise_for_status()
            result = response.json()

            # Extract results
            results = result.get("results", [])

            # Phase 2: Batch load tags for ALL results at once (avoid N+1)
            memory_ids = [mem.get("id") for mem in results if mem and isinstance(mem, dict) and mem.get("id")]
            tags_batch = self.tag_manager.get_tags_batch(memory_ids) if memory_ids else {}

            # Apply filters if specified
            filtered = []
            for mem in results:
                if mem is None or not isinstance(mem, dict):
                    continue

                # Filter by type
                if memory_type:
                    metadata = mem.get("metadata") or {}
                    mem_type = metadata.get("type", "general")
                    if mem_type != memory_type:
                        continue

                # Filter by tags (using batch-loaded tags)
                memory_id = mem.get("id")
                if tags and memory_id:
                    memory_tags = tags_batch.get(memory_id, [])
                    # Check if memory has all requested tags
                    if not all(tag.lower().strip() in memory_tags for tag in tags):
                        continue

                # Add tags to result (using batch-loaded tags)
                if memory_id:
                    mem_tags = tags_batch.get(memory_id, [])
                    if mem.get("metadata") is None:
                        mem["metadata"] = {}
                    mem["metadata"]["tags"] = mem_tags

                filtered.append(mem)

                # Stop when we have enough
                if len(filtered) >= limit:
                    break

            result["results"] = filtered
            result["count"] = len(filtered)

            # Phase 2: Cache the search results
            if self.cache_manager:
                self.cache_manager.put_search_results(query, cache_filters, result)

            return result
        except Exception as e:
            return {"success": False, "error": str(e)}

    def search_by_tags(self, tags: List[str], match_all: bool = True, limit: int = 50) -> Dict:
        """Search memories by tags (using local tag database - Phase 2 optimized)

        Args:
            tags: List of tags to search for
            match_all: If True, match ALL tags (AND). If False, match ANY tag (OR)
            limit: Maximum number of results

        Returns:
            Dict with matching memories
        """
        try:
            # Search memory IDs using TagManager
            matching_ids = self.tag_manager.search_by_tags(tags, match_all=match_all)

            # Phase 2: Instead of fetching ALL memories (expensive!),
            # only fetch as many as we need based on matching IDs
            fetch_limit = min(len(matching_ids) + 20, 1000)  # Buffer of 20
            all_memories = self.get_all_memories(limit=fetch_limit)
            memories_list = []
            if "memories" in all_memories and "results" in all_memories["memories"]:
                memories_list = all_memories["memories"]["results"]
            elif "results" in all_memories:
                memories_list = all_memories["results"]

            # Phase 2: Batch load tags for filtered memories (avoid N+1)
            filtered_memory_ids = [m.get("id") for m in memories_list if m and m.get("id") in matching_ids]
            tags_batch = self.tag_manager.get_tags_batch(filtered_memory_ids) if filtered_memory_ids else {}

            # Filter memories by matching IDs and enrich with tags
            filtered = []
            for memory in memories_list:
                if memory and memory.get("id") in matching_ids:
                    # Add tags from batch (no per-memory query!)
                    memory_id = memory["id"]
                    memory_tags = tags_batch.get(memory_id, [])
                    if memory.get("metadata") is None:
                        memory["metadata"] = {}
                    memory["metadata"]["tags"] = memory_tags
                    filtered.append(memory)

                    # Limit results
                    if len(filtered) >= limit:
                        break

            return {
                "success": True,
                "results": filtered,
                "count": len(filtered),
                "match_mode": "ALL" if match_all else "ANY",
                "search_tags": [tag.lower().strip() for tag in tags],
            }

        except Exception as e:
            import traceback

            traceback.print_exc()
            return {"success": False, "error": str(e)}

    def list_all_tags(self) -> Dict:
        """List all tags used in memories with counts (using local tag database)

        Returns:
            Dict with tag names and their usage counts
        """
        try:
            # Get tag statistics from TagManager
            tag_counts = self.tag_manager.list_all_tags()
            stats = self.tag_manager.get_stats()

            return {
                "success": True,
                "tags": tag_counts,
                "total_tags": stats["total_unique_tags"],
                "total_memories": stats["total_memories_tagged"],
            }

        except Exception as e:
            import traceback

            traceback.print_exc()
            return {"success": False, "error": str(e)}

    def add_decision(self, decision: str, reason: str, alternatives: List[str] = None) -> Dict:
        """Add an architectural decision

        Args:
            decision: The decision made
            reason: Reason for the decision
            alternatives: Alternatives considered

        Returns:
            API response
        """
        content = f"Decision: {decision}\nReason: {reason}"
        if alternatives:
            content += f"\nAlternatives considered: {', '.join(alternatives)}"

        result = self.add_memory(
            content, memory_type="decision", metadata={"reason": reason, "alternatives": alternatives}
        )

        # Note: auto-export is already called in add_memory()
        return result

    def init_project(self) -> Dict:
        """Initialize project with .mem0 directory and config

        In multi-project mode, projects are managed by ProjectManager.
        In legacy mode, creates .mem0 directory structure.

        Returns:
            Status dict with created paths
        """
        # If multi-project mode, check if project exists or create it
        projects_info = self.project_manager.list_projects()
        if projects_info["total"] > 0:
            # Multi-project mode active
            if self.project_id not in projects_info["projects"]:
                # Create new project
                return self.project_manager.create_project(self.project_id, f"Project {self.project_id}")
            else:
                # Project already exists
                return {"success": True, "message": f"Project '{self.project_id}' already initialized"}

        # Legacy single-project mode
        mem0_dir = Path.cwd() / ".mem0"
        mem0_dir.mkdir(exist_ok=True)

        config_path = mem0_dir / "config.json"
        claude_md_path = Path.cwd() / "CLAUDE-MEMORIES.md"

        # Create default config if not exists
        if not config_path.exists():
            config = {
                "project_name": self.project_id,
                "created": datetime.now().isoformat(),
                "auto_export_to_claude_md": False,
                "memory_types": ["decision", "pattern", "context", "issue", "general"],
                "isolation": "strict",
            }
            with open(config_path, "w") as f:
                json.dump(config, f, indent=2)

        # Create initial CLAUDE-MEMORIES.md if not exists
        if not claude_md_path.exists():
            with open(claude_md_path, "w") as f:
                f.write(f"# {self.project_id} - Mem0 Memories\n\n")
                f.write("## Project Overview\n\n")
                f.write("*Add project description here*\n\n")
                f.write("## 📐 Architectural Decisions\n\n")
                f.write("*Decisions will be auto-added here by Mem0*\n\n")

        # Add initialization memory
        self.add_memory(
            f"Project {self.project_id} initialized with Mem0", memory_type="context", metadata={"action": "init"}
        )

        return {
            "success": True,
            "mem0_dir": str(mem0_dir),
            "config_path": str(config_path),
            "claude_md_path": str(claude_md_path),
        }

    def check_consistency(self, proposal: str) -> Dict:
        """Check if a proposal conflicts with past decisions

        Args:
            proposal: The proposal to check

        Returns:
            Dict with conflicts and related memories
        """
        # Search for related decisions
        search_result = self.search_memories(proposal, limit=20)

        if not search_result.get("success"):
            return {"success": False, "error": search_result.get("error")}

        results = search_result.get("results", {}).get("results", [])

        conflicts = []
        related = []

        for mem in results:
            mem_type = (mem.get("metadata") or {}).get("type")
            memory_text = mem.get("memory", "").lower()

            # Add to related list
            related.append(
                {
                    "memory": mem["memory"],
                    "type": mem_type,
                    "score": mem.get("score", 0),
                    "date": mem.get("created_at", "unknown")[:10] if mem.get("created_at") else "unknown",
                }
            )

            # Check for conflicts (decisions with contradictory keywords)
            if mem_type == "decision":
                proposal_lower = proposal.lower()

                # Simple conflict detection keywords
                conflict_indicators = [
                    ("not", "instead of", "avoid", "don't"),
                    ("rejected", "dismissed", "decided against"),
                ]

                has_conflict = False
                for indicator_group in conflict_indicators:
                    if any(indicator in memory_text for indicator in indicator_group):
                        # Check if the proposal contradicts this decision
                        has_conflict = True
                        break

                if has_conflict:
                    conflicts.append(
                        {
                            "memory": mem["memory"],
                            "date": mem.get("created_at", "unknown")[:10] if mem.get("created_at") else "unknown",
                            "id": mem.get("id", "unknown"),
                        }
                    )

        return {
            "success": True,
            "has_conflicts": len(conflicts) > 0,
            "conflicts": conflicts,
            "related_memories": related,
            "related_count": len(related),
        }

    def delete_memory(self, memory_id: str) -> Dict:
        """Delete a specific memory by ID

        Args:
            memory_id: The ID of the memory to delete

        Returns:
            Status dict
        """
        try:
            # Backup before destructive operation if configured
            backup_config = self.config.get('backup', {})
            if backup_config.get('backup_before_destructive', True):
                self.backup(reason=f"Before deleting memory {memory_id[:8]}")

            # DELETE /memory/{user_id}/{memory_id}
            response = requests.delete(f"{self.api_url}/memory/{self.project_id}/{memory_id}", timeout=10)
            response.raise_for_status()
            result = response.json()

            # Increment operations counter and check for auto-backup
            if result.get("success"):
                self._increment_operations_counter()
                self._auto_backup_if_needed(reason="After delete memory operation")

                # Cache invalidation (P0-5): Clear all caches for safety after delete
                if self.cache_manager:
                    self.cache_manager.clear_all()

                # Phase 4: Emit memory.deleted event
                if self.event_bus:
                    try:
                        self.event_bus.emit(
                            event_type="memory.deleted",
                            data=json.dumps({"memory_id": memory_id}),
                            project=self.project_id
                        )
                    except Exception:
                        pass

            return result
        except Exception as e:
            return {"success": False, "error": str(e)}

    def update_memory(
        self, memory_id: str, new_content: str = None, metadata: Dict = None, tags: List[str] = None
    ) -> Dict:
        """Update a specific memory by ID

        Args:
            memory_id: The ID of the memory to update
            new_content: New content for the memory (optional)
            metadata: Additional metadata to update (optional)
            tags: Tags to add/replace (optional)

        Returns:
            Status dict
        """
        try:
            payload = {}

            # Add content if provided
            if new_content is not None:
                payload["content"] = new_content

            # Handle metadata and tags
            if metadata is not None or tags is not None:
                payload["metadata"] = metadata or {}

                # Add tags to metadata if provided
                if tags:
                    normalized_tags = [tag.lower().strip() for tag in tags if tag.strip()]
                    if normalized_tags:
                        payload["metadata"]["tags"] = normalized_tags

            # PUT /memory/{memory_id}
            response = requests.put(f"{self.api_url}/memory/{memory_id}", json=payload, timeout=30)
            response.raise_for_status()
            result = response.json()

            # Increment operations counter and check for auto-backup
            if result.get("success"):
                self._increment_operations_counter()
                self._auto_backup_if_needed(reason="After update memory operation")

                # Cache invalidation (P0-5): Updated memory affects all related caches
                if self.cache_manager:
                    self.cache_manager.invalidate_all_for_memory(memory_id)

                # Phase 4: Emit memory.updated event
                if self.event_bus:
                    try:
                        self.event_bus.emit(
                            event_type="memory.updated",
                            data=json.dumps({"memory_id": memory_id, "content": new_content[:100] if new_content else None, "tags": tags}),
                            project=self.project_id
                        )
                    except Exception:
                        pass

            return result
        except Exception as e:
            return {"success": False, "error": str(e)}

    def add_tags_to_memory(self, memory_id: str, tags: List[str], replace: bool = False) -> Dict:
        """Add tags to an existing memory (stored locally)

        Args:
            memory_id: The ID of the memory to tag
            tags: List of tags to add
            replace: If True, replace existing tags. If False, merge with existing

        Returns:
            Status dict
        """
        try:
            # Verify memory exists in API
            response = requests.get(f"{self.api_url}/memory/{self.project_id}", params={"limit": 1000}, timeout=30)
            response.raise_for_status()
            data = response.json()

            # Find the specific memory
            memories = data.get("memories", {}).get("results", [])
            target_memory = None
            for mem in memories:
                if mem and mem.get("id") == memory_id:
                    target_memory = mem
                    break

            if not target_memory:
                return {"success": False, "error": f"Memory {memory_id} not found"}

            # Get content preview
            content_preview = target_memory.get("memory", "")[:100]

            # Normalize new tags
            normalized_tags = [tag.lower().strip() for tag in tags if tag.strip()]

            # Get existing tags from TagManager
            existing_tags = self.tag_manager.get_tags(memory_id)

            # Store tags locally using TagManager
            self.tag_manager.add_tags(memory_id, normalized_tags, content_preview, replace=replace)

            # Get final tags
            final_tags = self.tag_manager.get_tags(memory_id)

            # Cache invalidation (P0-5): Tags changed, invalidate tags and search caches
            if self.cache_manager:
                self.cache_manager.invalidate_tags(memory_id)
                self.cache_manager.search_cache.clear()

            # Phase 4: Emit memory.tag_added event
            if self.event_bus:
                try:
                    self.event_bus.emit(
                        event_type="memory.tag_added",
                        data=json.dumps({"memory_id": memory_id, "tags": normalized_tags, "final_tags": final_tags}),
                        project=self.project_id
                    )
                except Exception:
                    pass

            return {
                "success": True,
                "memory_id": memory_id,
                "tags_added": normalized_tags,
                "final_tags": final_tags,
                "message": f"Added {len(normalized_tags)} tags to memory (stored locally)",
            }

        except Exception as e:
            return {"success": False, "error": str(e)}

    def clear_memories(self, confirm: bool = False) -> Dict:
        """Clear all memories for this project

        Args:
            confirm: Must be True to actually delete

        Returns:
            Status dict with count of deleted memories
        """
        if not confirm:
            return {"success": False, "error": "Confirmation required. Use confirm=True"}

        try:
            # DELETE /memory/{user_id}
            response = requests.delete(f"{self.api_url}/memory/{self.project_id}", timeout=30)
            response.raise_for_status()
            result = response.json()
            return result
        except Exception as e:
            return {"success": False, "error": str(e)}

    def export_to_markdown(
        self,
        output_path: str = None,
        memory_type: str = None,
        tags: List[str] = None,
        since: str = None,
        until: str = None,
    ) -> str:
        """Export memories to CLAUDE.md format with optional filters

        Args:
            output_path: Output file path (default: ./CLAUDE-MEMORIES.md)
            memory_type: Filter by memory type
            tags: Filter by tags
            since: Filter by start date (YYYY-MM-DD)
            until: Filter by end date (YYYY-MM-DD)

        Returns:
            Path to exported file
        """
        if output_path is None:
            output_path = Path.cwd() / "CLAUDE-MEMORIES.md"
        else:
            output_path = Path(output_path)

        # Get memories with filters
        memories_data = self.get_all_memories(limit=1000, memory_type=memory_type, since=since, until=until)

        # Apply tag filter if provided
        if tags and memories_data.get("success"):
            tag_filtered = []
            memories = memories_data.get("memories", {}).get("results", [])
            for mem in memories:
                memory_id = mem.get("id")
                if memory_id:
                    memory_tags = self.tag_manager.get_tags(memory_id)
                    if all(tag.lower().strip() in memory_tags for tag in tags):
                        tag_filtered.append(mem)
            memories_data["memories"]["results"] = tag_filtered
            memories_data["count"] = len(tag_filtered)

        if not memories_data.get("success"):
            raise Exception(f"Failed to get memories: {memories_data.get('error')}")

        memories = memories_data.get("memories", {}).get("results", [])

        # Group by type
        grouped = {}
        for mem in memories:
            mem_type = (mem.get("metadata") or {}).get("type", "general")
            if mem_type not in grouped:
                grouped[mem_type] = []
            grouped[mem_type].append(mem)

        # Generate markdown
        content = f"# {self.project_id} - Mem0 Memories\n\n"
        content += f"*Exported on {datetime.now().strftime('%Y-%m-%d %H:%M')}*\n\n"
        content += f"**Total Memories:** {len(memories)}\n\n"

        if "decision" in grouped:
            content += "## 📐 Architectural Decisions\n\n"
            for mem in grouped["decision"]:
                content += f"- {mem['memory']}\n"
                if mem.get("created_at"):
                    content += f"  *({mem['created_at'][:10]})*\n"
            content += "\n"

        if "pattern" in grouped:
            content += "## 🎨 Code Patterns\n\n"
            for mem in grouped["pattern"]:
                content += f"- {mem['memory']}\n"
            content += "\n"

        if "context" in grouped:
            content += "## 📝 Project Context\n\n"
            for mem in grouped["context"]:
                content += f"- {mem['memory']}\n"
            content += "\n"

        if "issue" in grouped:
            content += "## ⚠️ Known Issues\n\n"
            for mem in grouped["issue"]:
                content += f"- {mem['memory']}\n"
            content += "\n"

        if "general" in grouped or "profile" in grouped:
            content += "## 📋 General\n\n"
            for mem in grouped.get("general", []) + grouped.get("profile", []):
                content += f"- {mem['memory']}\n"
            content += "\n"

        # Write file
        output_path.write_text(content)

        return str(output_path)

    def create_backup(self, reason: str = None) -> Dict:
        """Create a backup of all memories

        Args:
            reason: Optional reason for the backup

        Returns:
            Dict with backup info and path
        """
        # Create backups directory
        backups_dir = self._get_backups_dir()
        backups_dir.mkdir(parents=True, exist_ok=True)

        # Get all memories (use high limit to ensure we get everything)
        memories_data = self.get_all_memories(limit=100000)

        if not memories_data.get("success"):
            return {"success": False, "error": f"Failed to get memories: {memories_data.get('error')}"}

        memories = memories_data.get("memories", {}).get("results", [])

        # Create backup file with timestamp
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_file = backups_dir / f"backup_{timestamp}.json"

        backup_data = {
            "project_id": self.project_id,
            "timestamp": datetime.now().isoformat(),
            "reason": reason,
            "count": len(memories),
            "memories": memories,
        }

        # Save backup
        with open(backup_file, "w") as f:
            json.dump(backup_data, f, indent=2)

        # Cleanup old backups (keep last 10)
        self._cleanup_old_backups(backups_dir, keep=10)

        return {"success": True, "backup_file": str(backup_file), "count": len(memories), "timestamp": timestamp}

    def list_backups(self) -> List[Dict]:
        """List all available backups

        Returns:
            List of backup info dicts
        """
        backups_dir = self._get_backups_dir()

        if not backups_dir.exists():
            return []

        backups = []
        for backup_file in sorted(backups_dir.glob("backup_*.json"), reverse=True):
            try:
                with open(backup_file) as f:
                    data = json.load(f)
                    # Count actual memories in backup instead of trusting metadata
                    actual_count = len(data.get("memories", []))
                    backups.append(
                        {
                            "file": backup_file.name,
                            "path": str(backup_file),
                            "timestamp": data.get("timestamp"),
                            "reason": data.get("reason"),
                            "count": actual_count,  # Use actual count from JSON content
                            "size": backup_file.stat().st_size,
                        }
                    )
            except Exception as e:
                # Skip corrupted backups
                continue

        return backups

    def restore_backup(self, backup_file: str, clear_existing: bool = True) -> Dict:
        """Restore memories from a backup

        Args:
            backup_file: Path to backup file or just filename
            clear_existing: Whether to clear existing memories first

        Returns:
            Status dict with restore info
        """
        # Handle both full path and filename
        if not backup_file.startswith("/"):
            backup_path = self._get_backups_dir() / backup_file
        else:
            backup_path = Path(backup_file)

        if not backup_path.exists():
            return {"success": False, "error": f"Backup file not found: {backup_path}"}

        # Load backup
        try:
            with open(backup_path) as f:
                backup_data = json.load(f)
        except Exception as e:
            return {"success": False, "error": f"Failed to read backup: {e}"}

        memories_to_restore = backup_data.get("memories", [])

        if len(memories_to_restore) == 0:
            return {"success": False, "error": "No memories in backup file"}

        # Clear existing memories if requested
        if clear_existing:
            clear_result = self.clear_memories(confirm=True)
            if not clear_result.get("success"):
                return {"success": False, "error": f'Failed to clear existing memories: {clear_result.get("error")}'}

        # Restore memories
        restored = 0
        failed = []

        for mem in memories_to_restore:
            content = mem.get("memory")
            metadata = mem.get("metadata", {})
            mem_type = metadata.get("type", "general")

            result = self.add_memory(content, memory_type=mem_type, metadata=metadata)

            if result.get("success"):
                restored += 1
            else:
                failed.append({"content": content[:50] + "...", "error": result.get("error")})

        return {
            "success": True,
            "restored": restored,
            "failed": len(failed),
            "total_in_backup": len(memories_to_restore),
            "failed_details": failed if failed else None,
        }

    # ============================================================================
    # VPS Backup Methods (NEW)
    # ============================================================================

    def push_backup_to_vps(self, reason: str = None) -> Dict:
        """Create a backup on the VPS storage

        This differs from create_backup() which creates local backups.
        This method creates a backup directly on the VPS for centralized storage.

        Args:
            reason: Optional reason for creating the backup

        Returns:
            Status dict with backup info from VPS
        """
        try:
            # Call VPS backup endpoint
            payload = {}
            if reason:
                payload['reason'] = reason

            response = requests.post(
                f"{self.api_url}/api/backup/{self.project_id}",
                json=payload,
                timeout=30
            )

            if response.status_code == 200:
                data = response.json()
                return {
                    "success": True,
                    "backup_id": data.get("backup_id"),
                    "timestamp": data.get("timestamp"),
                    "count": data.get("count"),
                    "size_bytes": data.get("size_bytes"),
                    "location": "VPS",
                    "message": data.get("message")
                }
            else:
                return {
                    "success": False,
                    "error": f"VPS backup failed: {response.status_code} - {response.text}"
                }

        except requests.exceptions.Timeout:
            return {"success": False, "error": "VPS backup request timed out"}
        except requests.exceptions.ConnectionError:
            return {"success": False, "error": "Cannot connect to VPS (connection error)"}
        except Exception as e:
            return {"success": False, "error": f"VPS backup error: {str(e)}"}

    def list_vps_backups(self) -> Dict:
        """List all backups stored on VPS

        Returns:
            Dict with success flag and list of backup metadata
        """
        try:
            response = requests.get(
                f"{self.api_url}/api/backups/{self.project_id}",
                timeout=10
            )

            if response.status_code == 200:
                data = response.json()
                return {
                    "success": True,
                    "backups": data.get("backups", []),
                    "total": data.get("total", 0),
                    "location": "VPS"
                }
            else:
                return {
                    "success": False,
                    "error": f"Failed to list VPS backups: {response.status_code}"
                }

        except requests.exceptions.Timeout:
            return {"success": False, "error": "VPS request timed out"}
        except requests.exceptions.ConnectionError:
            return {"success": False, "error": "Cannot connect to VPS"}
        except Exception as e:
            return {"success": False, "error": f"Error listing VPS backups: {str(e)}"}

    def pull_backup_from_vps(self, backup_id: str, save_local: bool = True) -> Dict:
        """Download a backup from VPS

        Args:
            backup_id: Backup identifier (e.g., 'backup_20251112_120000')
            save_local: If True, save the backup to local storage as well

        Returns:
            Status dict with backup data
        """
        try:
            # Remove .json extension if provided
            if backup_id.endswith('.json'):
                backup_id = backup_id[:-5]

            response = requests.get(
                f"{self.api_url}/api/backup/{self.project_id}/{backup_id}",
                timeout=30
            )

            if response.status_code == 200:
                data = response.json()
                backup_data = data.get("data", {})

                # Optionally save to local storage
                if save_local:
                    backups_dir = self._get_backups_dir()
                    backups_dir.mkdir(parents=True, exist_ok=True)

                    local_backup_path = backups_dir / f"{backup_id}.json"

                    with open(local_backup_path, 'w') as f:
                        json.dump(backup_data, f, indent=2)

                    return {
                        "success": True,
                        "backup_id": backup_id,
                        "data": backup_data,
                        "saved_local": True,
                        "local_path": str(local_backup_path),
                        "count": backup_data.get("count", 0)
                    }
                else:
                    return {
                        "success": True,
                        "backup_id": backup_id,
                        "data": backup_data,
                        "saved_local": False,
                        "count": backup_data.get("count", 0)
                    }

            elif response.status_code == 404:
                return {"success": False, "error": f"Backup not found on VPS: {backup_id}"}
            else:
                return {
                    "success": False,
                    "error": f"Failed to download backup: {response.status_code}"
                }

        except requests.exceptions.Timeout:
            return {"success": False, "error": "VPS request timed out"}
        except requests.exceptions.ConnectionError:
            return {"success": False, "error": "Cannot connect to VPS"}
        except Exception as e:
            return {"success": False, "error": f"Error pulling backup from VPS: {str(e)}"}

    def delete_vps_backup(self, backup_id: str) -> Dict:
        """Delete a backup from VPS

        Args:
            backup_id: Backup identifier

        Returns:
            Status dict
        """
        try:
            # Remove .json extension if provided
            if backup_id.endswith('.json'):
                backup_id = backup_id[:-5]

            response = requests.delete(
                f"{self.api_url}/api/backup/{self.project_id}/{backup_id}",
                timeout=10
            )

            if response.status_code == 200:
                data = response.json()
                return {
                    "success": True,
                    "backup_id": backup_id,
                    "message": data.get("message", "Backup deleted from VPS")
                }
            elif response.status_code == 404:
                return {"success": False, "error": f"Backup not found on VPS: {backup_id}"}
            else:
                return {
                    "success": False,
                    "error": f"Failed to delete backup: {response.status_code}"
                }

        except requests.exceptions.Timeout:
            return {"success": False, "error": "VPS request timed out"}
        except requests.exceptions.ConnectionError:
            return {"success": False, "error": "Cannot connect to VPS"}
        except Exception as e:
            return {"success": False, "error": f"Error deleting VPS backup: {str(e)}"}

    def compare_local_vs_vps_backups(self) -> Dict:
        """Compare local and VPS backups

        Returns:
            Dict with comparison results
        """
        local_backups_result = self.list_backups()
        vps_backups_result = self.list_vps_backups()

        if not vps_backups_result.get("success"):
            return {
                "success": False,
                "error": f"Failed to get VPS backups: {vps_backups_result.get('error')}"
            }

        local_backup_ids = {b['backup_id'] for b in local_backups_result}
        vps_backup_ids = {b['backup_id'] for b in vps_backups_result.get('backups', [])}

        only_local = local_backup_ids - vps_backup_ids
        only_vps = vps_backup_ids - local_backup_ids
        both = local_backup_ids & vps_backup_ids

        return {
            "success": True,
            "local_count": len(local_backups_result),
            "vps_count": len(vps_backup_ids),
            "only_local": list(only_local),
            "only_vps": list(only_vps),
            "in_both": list(both),
            "sync_status": "synced" if not only_local and not only_vps else "out_of_sync"
        }

    def _display_sync_preview(self, preview_result: Dict):
        """Display detailed sync preview with changes and conflicts

        Args:
            preview_result: Result from dry-run sync
        """
        print("\n" + "=" * 70)
        print("📋 SYNC PREVIEW")
        print("=" * 70)

        summary = preview_result.get('summary', {})

        print(f"\n📊 Current State:")
        print(f"   Local memories:  {summary.get('local_count', 0)}")
        print(f"   VPS memories:    {summary.get('vps_count', 0)}")

        only_local = summary.get('only_local', 0)
        only_vps = summary.get('only_vps', 0)
        in_both = summary.get('in_both', 0)

        print(f"\n🔄 Changes to Apply:")
        if only_local > 0:
            print(f"   → Will push to VPS:      {only_local} memories")
        if only_vps > 0:
            print(f"   → Will pull from VPS:    {only_vps} memories")
        if in_both > 0:
            print(f"   → Already in sync:       {in_both} memories")

        # Display conflicts if any
        conflicts_count = preview_result.get('conflicts', 0)
        if isinstance(conflicts_count, list):
            conflicts_count = len(conflicts_count)

        if conflicts_count > 0:
            print(f"\n⚠️  CONFLICTS DETECTED: {conflicts_count}")
            print(f"   Strategy will use: timestamp resolution (newer wins)")

        total_changes = only_local + only_vps
        if total_changes == 0 and conflicts_count == 0:
            print(f"\n✅ Everything is already in sync!")

        print("=" * 70)

    def _prompt_sync_approval(self, preview_result: Dict) -> bool:
        """Prompt user for approval to proceed with sync

        Args:
            preview_result: Result from dry-run sync

        Returns:
            True if user approves, False otherwise
        """
        summary = preview_result.get('summary', {})

        # Handle conflicts - can be list or int
        conflicts_count = preview_result.get('conflicts', 0)
        if isinstance(conflicts_count, list):
            conflicts_count = len(conflicts_count)

        # Handle actions_to_execute from dry-run (these are already counts)
        actions_to_exec = preview_result.get('actions_to_execute', {})
        if actions_to_exec:
            # Dry-run format: actions are already counted
            add_count = actions_to_exec.get('add_to_local', 0)
            update_count = actions_to_exec.get('update_local', 0)
            total_changes = add_count + update_count
        else:
            # Regular format: use summary
            only_local = summary.get('only_local', 0)
            only_vps = summary.get('only_vps', 0)
            total_changes = only_local + only_vps

        # If no changes and no conflicts, auto-approve
        if total_changes == 0 and conflicts_count == 0:
            print("\nℹ️  No changes needed - skipping sync")
            return False

        # Prompt for approval
        print(f"\n❓ Proceed with sync?")
        if conflicts_count > 0:
            print(f"   Note: {conflicts_count} conflict(s) will be resolved automatically (newer wins)")

        try:
            response = input("   [Y/n/d(etails)]: ").strip().lower()

            if response == 'd':
                # Show more details
                print("\n📝 Detailed breakdown:")
                print(f"   Strategy: {preview_result.get('strategy', 'merge')}")

                # Get counts (handle both formats)
                only_local = summary.get('only_local', 0)
                only_vps = summary.get('only_vps', 0)

                if actions_to_exec:
                    # Dry-run format
                    if actions_to_exec.get('add_to_local', 0) > 0:
                        print(f"   • {actions_to_exec['add_to_local']} VPS memories will be pulled locally")
                    if only_local > 0:
                        print(f"   • ~{only_local} local memories will be pushed to VPS")
                else:
                    # Regular format
                    if only_local > 0:
                        print(f"   • {only_local} local memories will be pushed to VPS")
                    if only_vps > 0:
                        print(f"   • {only_vps} VPS memories will be pulled locally")

                # Re-prompt
                response = input("\n❓ Proceed? [Y/n]: ").strip().lower()

            return response in ['', 'y', 'yes']

        except (KeyboardInterrupt, EOFError):
            print("\n\n❌ Sync cancelled by user")
            return False

    def sync_with_vps(self, strategy: str = "merge", dry_run: bool = False) -> Dict:
        """Bidirectional sync with VPS using intelligent merge

        Performs intelligent synchronization:
        1. Gets all local memories
        2. Sends to VPS /sync endpoint
        3. VPS compares with its memories and executes VPS-side actions
        4. Client executes local-side actions from response

        Args:
            strategy: Sync strategy (merge|local_wins|vps_wins|manual)
            dry_run: If True, only shows what would be synced without executing

        Returns:
            Dict with sync results and statistics
        """
        # Phase 1.5: Auto dry-run and prompt before sync
        if not dry_run:
            # Load config to check if auto dry-run is enabled
            config = self._load_config()
            sync_config = config.get('sync', {})

            # Check if dry-run before sync is enabled
            if sync_config.get('dry_run_before_sync', False):
                print("🔍 Running automatic dry-run preview...")

                # Run dry-run recursively
                preview_result = self.sync_with_vps(strategy=strategy, dry_run=True)

                # Check if preview failed
                if not preview_result.get('success'):
                    print(f"❌ Dry-run failed: {preview_result.get('error')}")
                    return preview_result

                # Display preview if configured
                if sync_config.get('show_preview_on_changes', True):
                    self._display_sync_preview(preview_result)

                # Prompt for approval if configured
                conflict_resolution = sync_config.get('conflict_resolution', 'timestamp')
                if conflict_resolution == 'prompt_on_conflict':
                    if not self._prompt_sync_approval(preview_result):
                        cancelled_result = {
                            "success": False,
                            "cancelled": True,
                            "message": "Sync cancelled by user"
                        }
                        return cancelled_result

                print("\n✅ Proceeding with actual sync...\n")

        # Start metrics tracking
        self.sync_metrics.start_sync(strategy=strategy, dry_run=dry_run)

        try:
            # Get all local memories
            result = self.get_all_memories(limit=10000)
            if not result.get('success'):
                error_result = {"success": False, "error": f"Failed to get local memories: {result.get('error')}"}
                return self.sync_metrics.end_sync(error_result)

            # Extract memories from result (handle both formats)
            if 'memories' in result and isinstance(result['memories'], dict):
                local_memories = result['memories'].get('results', [])
            else:
                local_memories = result.get('results', [])

            print(f"📊 Local memories: {len(local_memories)}")

            # Prepare sync request
            sync_data = {
                'local_memories': local_memories,
                'strategy': strategy
            }

            # Call VPS sync endpoint
            response = requests.post(
                f"{self.api_url}/api/sync/{self.project_id}",
                json=sync_data,
                timeout=60
            )

            if response.status_code != 200:
                error_result = {
                    "success": False,
                    "error": f"VPS sync failed: {response.status_code} - {response.text}"
                }
                return self.sync_metrics.end_sync(error_result)

            result = response.json()

            # Display summary
            summary = result.get('summary', {})
            print(f"\n📈 Sync Summary:")
            print(f"   Strategy: {result.get('strategy')}")
            print(f"   Local count: {summary.get('local_count')}")
            print(f"   VPS count: {summary.get('vps_count')}")
            print(f"   Only local: {summary.get('only_local')}")
            print(f"   Only VPS: {summary.get('only_vps')}")
            print(f"   In both: {summary.get('in_both')}")

            # Display VPS actions executed
            actions_exec = result.get('actions_executed', {})
            print(f"\n✅ VPS Actions Executed:")
            print(f"   Added to VPS: {actions_exec.get('added_to_vps', 0)}")
            print(f"   Updated on VPS: {actions_exec.get('updated_on_vps', 0)}")
            print(f"   Kept unchanged: {actions_exec.get('kept_unchanged', 0)}")

            # Get client actions
            actions_for_client = result.get('actions_for_client', {})
            add_to_local = actions_for_client.get('add_to_local', [])
            update_local = actions_for_client.get('update_local', [])

            # Ensure they are lists (VPS might return None or int)
            if not isinstance(add_to_local, list):
                add_to_local = []
            if not isinstance(update_local, list):
                update_local = []

            print(f"\n🔄 Local Actions Required:")
            print(f"   To add locally: {len(add_to_local)}")
            print(f"   To update locally: {len(update_local)}")

            # Display conflicts if any
            conflicts = result.get('conflicts', [])

            # Ensure conflicts is a list (VPS might return int or list)
            if not isinstance(conflicts, list):
                conflicts = []

            if conflicts:
                print(f"\n⚠️  Conflicts detected: {len(conflicts)}")
                for conflict in conflicts[:5]:  # Show first 5
                    print(f"   - {conflict.get('content', '')[:60]}...")

            if dry_run:
                print("\n🔍 Dry run - no local actions executed")
                dry_run_result = {
                    "success": True,
                    "dry_run": True,
                    "summary": summary,
                    "actions_to_execute": {
                        "add_to_local": len(add_to_local),
                        "update_local": len(update_local)
                    },
                    "conflicts": len(conflicts)
                }
                return self.sync_metrics.end_sync(dry_run_result)

            # Execute local actions
            local_added = 0
            local_updated = 0
            local_failed = 0

            # Add new memories from VPS
            for action in add_to_local:
                try:
                    add_result = self.add_memory(
                        content=action['content'],
                        metadata=action.get('metadata', {})
                    )
                    if add_result.get('success'):
                        local_added += 1
                    else:
                        print(f"   ⚠️  Failed to add memory: {add_result.get('error')}")
                        local_failed += 1
                except Exception as e:
                    print(f"   ⚠️  Failed to add memory: {e}")
                    local_failed += 1

            # Update local memories (delete + add)
            for action in update_local:
                try:
                    local_id = action.get('local_id')
                    if local_id:
                        # Delete old version
                        delete_result = self.delete_memory(memory_id=local_id)
                        if not delete_result.get('success'):
                            raise Exception(f"Delete failed: {delete_result.get('error')}")

                        # Add updated version
                        add_result = self.add_memory(
                            content=action['content'],
                            metadata=action.get('metadata', {})
                        )
                        if add_result.get('success'):
                            local_updated += 1
                        else:
                            raise Exception(f"Add failed: {add_result.get('error')}")
                except Exception as e:
                    print(f"   ⚠️  Failed to update memory: {e}")
                    local_failed += 1

            print(f"\n✅ Local Actions Executed:")
            print(f"   Added locally: {local_added}")
            print(f"   Updated locally: {local_updated}")
            if local_failed > 0:
                print(f"   Failed: {local_failed}")

            print(f"\n{result.get('message')}")

            success_result = {
                "success": True,
                "summary": summary,
                "vps_actions": actions_exec,
                "local_actions": {
                    "added": local_added,
                    "updated": local_updated,
                    "failed": local_failed
                },
                "conflicts": conflicts
            }
            return self.sync_metrics.end_sync(success_result)

        except requests.RequestException as e:
            error_result = {
                "success": False,
                "error": f"Network error during sync: {str(e)}"
            }
            return self.sync_metrics.end_sync(error_result)
        except Exception as e:
            error_result = {
                "success": False,
                "error": f"Sync failed: {str(e)}"
            }
            return self.sync_metrics.end_sync(error_result)

    def _cleanup_old_backups(self, backups_dir: Path, keep: int = 10):
        """Remove old backups, keeping only the most recent ones

        Args:
            backups_dir: Directory containing backups
            keep: Number of backups to keep
        """
        backups = sorted(backups_dir.glob("backup_*.json"), reverse=True)

        for old_backup in backups[keep:]:
            try:
                old_backup.unlink()
            except Exception:
                pass  # Ignore errors during cleanup


def main():
    """CLI interface"""
    parser = argparse.ArgumentParser(description="Mem0 Bridge for Claude Code")
    parser.add_argument(
        "command",
        choices=[
            "health",
            "add",
            "list",
            "search",
            "decide",
            "export",
            "init",
            "check",
            "clear",
            "delete",
            "update",
            "backup",
            "restore",
            "backups",
            "tags",
            "add-tags",
            "auto-tag",
            "projects",
            "vps-push",          # NEW: Push backup to VPS
            "vps-pull",          # NEW: Pull backup from VPS
            "vps-backups",       # NEW: List VPS backups
            "vps-delete",        # NEW: Delete VPS backup
            "vps-compare",       # NEW: Compare local vs VPS backups
            "vps-sync",          # NEW: Bidirectional sync with VPS
            "sync-stats",        # NEW: Show sync performance statistics
            "notion-export",     # NEW: Export memories to Notion database
            "notion-import",     # NEW: Import Notion pages as memories
            "notion-sync",       # NEW: Bidirectional sync with Notion
        ],
    )
    parser.add_argument("subcommand", nargs="?", help="Subcommand (e.g., tags list, tags search)")
    parser.add_argument("--content", "-c", help="Content to remember")
    parser.add_argument("--type", "-t", help="Memory type", default="general")
    parser.add_argument("--query", "-q", help="Search query")
    parser.add_argument("--reason", "-r", help="Reason for decision")
    parser.add_argument("--project", "-p", help="Project ID")
    parser.add_argument("--limit", "-l", type=int, default=10000, help="Result limit (default: 10000, use -1 for unlimited)")
    parser.add_argument("--output", "-o", help="Output file path")
    parser.add_argument("--json", action="store_true", help="Output as JSON")
    parser.add_argument("--yes", "-y", action="store_true", help="Auto-confirm dangerous operations")
    parser.add_argument("--id", "-i", help="Memory ID for delete/update operations")
    parser.add_argument("--backup-file", "-b", help="Backup file path or name")
    parser.add_argument("--no-backup", action="store_true", help="Skip automatic backup before destructive operations")
    parser.add_argument("--tags", help='Comma-separated list of tags (e.g., "bug,urgent,auth")')
    parser.add_argument("--match-all", action="store_true", help="Match ALL tags (AND logic, default)")
    parser.add_argument("--match-any", action="store_true", help="Match ANY tag (OR logic)")
    parser.add_argument("--replace", action="store_true", help="Replace existing tags instead of merging")
    parser.add_argument("--description", "-d", help="Project description")
    parser.add_argument("--filter-type", help="Filter by memory type (decision, pattern, context, issue, general)")
    parser.add_argument("--since", help="Filter memories created after this date (YYYY-MM-DD)")
    parser.add_argument("--until", help="Filter memories created before this date (YYYY-MM-DD)")
    parser.add_argument("--show-scores", action="store_true", help="Show similarity scores in search results")
    parser.add_argument("--apply", action="store_true", help="Auto-tag: apply suggestions automatically")
    parser.add_argument("--all", action="store_true", help="Auto-tag: process all memories")
    parser.add_argument("--untagged-only", action="store_true", help="Auto-tag: process only untagged memories")
    parser.add_argument("--model", help="Auto-tag: AI model to use (default: gpt-4o-mini)", default="gpt-4o-mini")
    parser.add_argument("--max-tags", type=int, help="Auto-tag: max tags per memory (default: 4)", default=4)
    parser.add_argument("--strategy", "-s", help="VPS sync strategy: merge|local_wins|vps_wins|manual (default: merge)", default="merge")
    parser.add_argument("--dry-run", action="store_true", help="VPS sync: show what would be synced without executing")
    parser.add_argument("--database-id", help="Notion database ID (32 hex characters)")

    args = parser.parse_args()

    # For 'projects' command, don't pass project_id to bridge (it manages projects itself)
    if args.command == "projects":
        bridge = Mem0Bridge()
    else:
        bridge = Mem0Bridge(project_id=args.project)

    if args.command == "health":
        result = bridge.health()
        if args.json:
            print(json.dumps(result, indent=2))
        else:
            status = result.get("status", "unknown")
            if status == "healthy":
                print(f"✅ Mem0 API is healthy")
                print(f"   LLM: {result.get('llm_provider')} ({result.get('llm_model')})")
                print(f"   Vector Store: {result.get('vector_store')}")
            else:
                print(f"❌ Mem0 API error: {result.get('error')}")
                sys.exit(1)

    elif args.command == "add":
        if not args.content:
            print("❌ Error: --content required")
            sys.exit(1)

        # Parse tags if provided
        tags = None
        if args.tags:
            tags = [tag.strip() for tag in args.tags.split(",") if tag.strip()]

        result = bridge.add_memory(args.content, args.type, tags=tags)
        if args.json:
            print(json.dumps(result, indent=2))
        else:
            if result.get("success"):
                memories = result.get("result", {}).get("results", [])
                print(f"✅ Added {len(memories)} memories:")
                for mem in memories:
                    print(f"   • {mem.get('memory')}")
                if tags:
                    print(f"   🏷️  Tags: {', '.join(tags)}")
            else:
                print(f"❌ Error: {result.get('error')}")
                sys.exit(1)

    elif args.command == "list":
        # Apply filters
        result = bridge.get_all_memories(
            limit=args.limit, memory_type=args.filter_type, since=args.since, until=args.until
        )
        if args.json:
            print(json.dumps(result, indent=2))
        else:
            if result.get("success"):
                memories = result.get("memories", {}).get("results", [])

                # Build filter description
                filters_desc = []
                if args.filter_type:
                    filters_desc.append(f"type={args.filter_type}")
                if args.since:
                    filters_desc.append(f"since={args.since}")
                if args.until:
                    filters_desc.append(f"until={args.until}")
                filter_str = f" (filtered by {', '.join(filters_desc)})" if filters_desc else ""

                print(f"\n📚 Memories for {bridge.project_id} ({len(memories)} total{filter_str})")
                print("=" * 60)
                for mem in memories:
                    if mem is None or not isinstance(mem, dict):
                        continue
                    mem_type = (mem.get("metadata") or {}).get("type", "general")
                    print(f"\n[{mem_type}] {mem['memory']}")
                    if mem.get("created_at"):
                        print(f"  📅 {mem['created_at'][:10]}")
                    # Show tags if available
                    metadata = mem.get("metadata") or {}
                    tags = metadata.get("tags", [])
                    if tags:
                        print(f"  🏷️  {', '.join(tags)}")
            else:
                print(f"❌ Error: {result.get('error')}")
                sys.exit(1)

    elif args.command == "search":
        if not args.query:
            print("❌ Error: --query required")
            sys.exit(1)

        # Parse tags if provided
        search_tags = None
        if args.tags:
            search_tags = [tag.strip() for tag in args.tags.split(",") if tag.strip()]

        result = bridge.search_memories(args.query, args.limit, tags=search_tags, memory_type=args.filter_type)
        if args.json:
            print(json.dumps(result, indent=2))
        else:
            if result.get("success"):
                results = result.get("results", [])

                # Build filter description
                filters_desc = []
                if search_tags:
                    filters_desc.append(f"tags={','.join(search_tags)}")
                if args.filter_type:
                    filters_desc.append(f"type={args.filter_type}")
                filter_str = f" (+ filters: {', '.join(filters_desc)})" if filters_desc else ""

                print(f"\n🔍 Search Results for '{args.query}'{filter_str}")
                print("=" * 60)
                print(f"Found {len(results)} results\n")

                for res in results:
                    score = res.get("score", 0)
                    memory = res.get("memory", "")

                    # Show score if requested or by default
                    if args.show_scores:
                        print(f"\n• {memory}")
                        print(f"  📊 Relevance: {score:.3f}")
                    else:
                        print(f"\n• {memory} ({score:.2f})")

                    # Show metadata
                    metadata = res.get("metadata") or {}
                    mem_type = metadata.get("type", "general")
                    print(f"  📁 Type: {mem_type}")

                    # Show tags
                    tags = metadata.get("tags", [])
                    if tags:
                        print(f"  🏷️  Tags: {', '.join(tags)}")

                    # Show date
                    if res.get("created_at"):
                        print(f"  📅 {res['created_at'][:10]}")
            else:
                print(f"❌ Error: {result.get('error')}")
                sys.exit(1)

    elif args.command == "decide":
        if not args.content or not args.reason:
            print("❌ Error: --content and --reason required")
            sys.exit(1)
        result = bridge.add_decision(args.content, args.reason)
        if args.json:
            print(json.dumps(result, indent=2))
        else:
            if result.get("success"):
                print(f"✅ Decision saved")
            else:
                print(f"❌ Error: {result.get('error')}")
                sys.exit(1)

    elif args.command == "export":
        try:
            # Parse tags if provided
            export_tags = None
            if args.tags:
                export_tags = [tag.strip() for tag in args.tags.split(",") if tag.strip()]

            path = bridge.export_to_markdown(
                output_path=args.output,
                memory_type=args.filter_type,
                tags=export_tags,
                since=args.since,
                until=args.until,
            )

            # Build filter description
            filters_desc = []
            if args.filter_type:
                filters_desc.append(f"type={args.filter_type}")
            if export_tags:
                filters_desc.append(f"tags={','.join(export_tags)}")
            if args.since:
                filters_desc.append(f"since={args.since}")
            if args.until:
                filters_desc.append(f"until={args.until}")

            if filters_desc:
                print(f"✅ Exported (filtered by {', '.join(filters_desc)}) to {path}")
            else:
                print(f"✅ Exported to {path}")
        except Exception as e:
            print(f"❌ Error: {e}")
            sys.exit(1)

    elif args.command == "init":
        try:
            result = bridge.init_project()
            if args.json:
                print(json.dumps(result, indent=2))
            else:
                if result.get("success"):
                    print(f"✅ Initialized Mem0 for project '{bridge.project_id}'")
                    print(f"   📁 .mem0 directory: {result['mem0_dir']}")
                    print(f"   ⚙️  Config file: {result['config_path']}")
                    print(f"   📄 CLAUDE.md: {result['claude_md_path']}")
                    print("\n💡 Tip: Edit .mem0/config.json to customize settings")
                else:
                    print(f"❌ Error: {result.get('error')}")
                    sys.exit(1)
        except Exception as e:
            print(f"❌ Error: {e}")
            sys.exit(1)

    elif args.command == "check":
        if not args.content:
            print("❌ Error: --content required for consistency check")
            sys.exit(1)
        result = bridge.check_consistency(args.content)
        if args.json:
            print(json.dumps(result, indent=2))
        else:
            if result.get("success"):
                print(f"\n🔍 Consistency Check for: '{args.content}'")
                print("=" * 60)

                if result["has_conflicts"]:
                    print(f"\n⚠️  Found {len(result['conflicts'])} potential conflict(s):\n")
                    for conflict in result["conflicts"]:
                        print(f"• {conflict['memory']}")
                        print(f"  📅 Date: {conflict['date']}\n")
                else:
                    print(f"\n✅ No conflicts detected")

                if result["related_count"] > 0:
                    print(f"\n📚 Related memories ({result['related_count']}):\n")
                    for rel in result["related_memories"][:5]:  # Show top 5
                        print(f"• [{rel['type']}] {rel['memory'][:100]}...")
                        print(f"  Relevance: {rel['score']:.2f} | Date: {rel['date']}\n")
            else:
                print(f"❌ Error: {result.get('error')}")
                sys.exit(1)

    elif args.command == "clear":
        # Get memory count first
        memories_data = bridge.get_all_memories(limit=1000)
        if not memories_data.get("success"):
            print(f"❌ Error getting memories: {memories_data.get('error')}")
            sys.exit(1)

        mem_count = len(memories_data.get("memories", {}).get("results", []))

        if mem_count == 0:
            print(f"✅ No memories to clear for project '{bridge.project_id}'")
            sys.exit(0)

        # Confirmation
        if not args.yes:
            print(f"⚠️  You are about to delete ALL {mem_count} memories for project '{bridge.project_id}'")
            print("   This action CANNOT be undone!")
            confirm = input("\nType 'yes' to confirm: ")
            if confirm.lower() != "yes":
                print("❌ Cancelled")
                sys.exit(0)

        # Create backup before clearing (unless --no-backup flag is set)
        if not args.no_backup:
            print(f"\n💾 Creating backup before clearing...")
            backup_result = bridge.create_backup(reason=f"Auto-backup before clear command")
            if backup_result.get("success"):
                print(f"✅ Backup created: {backup_result['backup_file']}")
            else:
                print(f"⚠️  Backup failed: {backup_result.get('error')}")
                if not args.yes:
                    proceed = input("Continue without backup? (yes/no): ")
                    if proceed.lower() != "yes":
                        print("❌ Cancelled")
                        sys.exit(0)

        print(f"\n🗑️  Clearing {mem_count} memories...")
        result = bridge.clear_memories(confirm=True)

        if args.json:
            print(json.dumps(result, indent=2))
        else:
            if result.get("success"):
                print(f"✅ {result['message']}")
                if result.get("failed"):
                    print(f"⚠️  Failed to delete {len(result['failed'])} memories")
            else:
                print(f"❌ Error: {result.get('error')}")
                sys.exit(1)

    elif args.command == "delete":
        if not args.id:
            print("❌ Error: --id required for delete")
            sys.exit(1)

        # Confirmation
        if not args.yes:
            print(f"⚠️  You are about to delete memory ID: {args.id}")
            confirm = input("Type 'yes' to confirm: ")
            if confirm.lower() != "yes":
                print("❌ Cancelled")
                sys.exit(0)

        result = bridge.delete_memory(args.id)
        if args.json:
            print(json.dumps(result, indent=2))
        else:
            if result.get("success"):
                print(f"✅ {result.get('message', 'Memory deleted')}")
            else:
                print(f"❌ Error: {result.get('error')}")
                sys.exit(1)

    elif args.command == "update":
        if not args.id:
            print("❌ Error: --id required for update")
            sys.exit(1)

        # Parse tags if provided
        tags = None
        if args.tags:
            tags = [tag.strip() for tag in args.tags.split(",") if tag.strip()]

        # Allow updating content, tags, or both
        if not args.content and not tags:
            print("❌ Error: --content or --tags required for update")
            sys.exit(1)

        result = bridge.update_memory(args.id, args.content, tags=tags)
        if args.json:
            print(json.dumps(result, indent=2))
        else:
            if result.get("success"):
                print(f"✅ {result.get('message', 'Memory updated')}")
                if args.content:
                    print(f"   New content: {args.content[:100]}...")
                if tags:
                    print(f"   🏷️  Tags: {', '.join(tags)}")
            else:
                print(f"❌ Error: {result.get('error')}")
                sys.exit(1)

    elif args.command == "add-tags":
        if not args.id:
            print("❌ Error: --id required for add-tags")
            sys.exit(1)
        if not args.tags:
            print("❌ Error: --tags required")
            print("   Example: python mem0_bridge.py add-tags --id <memory_id> --tags urgent,bug")
            sys.exit(1)

        # Parse tags
        tags = [tag.strip() for tag in args.tags.split(",") if tag.strip()]

        result = bridge.add_tags_to_memory(args.id, tags, replace=args.replace)

        if args.json:
            print(json.dumps(result, indent=2))
        else:
            if result.get("success"):
                print(f"✅ {result['message']}")
                print(f"   Memory ID: {result['memory_id']}")
                print(f"   Tags added: {', '.join(result['tags_added'])}")
                print(f"   Final tags: {', '.join(result['final_tags'])}")
            else:
                print(f"❌ Error: {result.get('error')}")
                sys.exit(1)

    elif args.command == "backup":
        reason = args.reason or "Manual backup"
        print(f"💾 Creating backup...")
        result = bridge.create_backup(reason=reason)

        if args.json:
            print(json.dumps(result, indent=2))
        else:
            if result.get("success"):
                print(f"✅ Backup created successfully")
                print(f"   File: {result['backup_file']}")
                print(f"   Memories: {result['count']}")
                print(f"   Timestamp: {result['timestamp']}")
            else:
                print(f"❌ Error: {result.get('error')}")
                sys.exit(1)

    elif args.command == "backups":
        backups = bridge.list_backups()

        if args.json:
            print(json.dumps(backups, indent=2))
        else:
            if len(backups) == 0:
                print(f"📦 No backups found for project '{bridge.project_id}'")
            else:
                print(f"\n📦 Available Backups ({len(backups)})")
                print("=" * 80)
                for i, backup in enumerate(backups, 1):
                    print(f"\n{i}. {backup['file']}")
                    print(f"   Timestamp: {backup['timestamp'][:19] if backup['timestamp'] else 'unknown'}")
                    print(f"   Memories: {backup['count']}")
                    print(f"   Size: {backup['size'] / 1024:.1f} KB")
                    if backup.get("reason"):
                        print(f"   Reason: {backup['reason']}")
                print("\n💡 Tip: Use 'cccrestore <filename>' to restore a backup")

    elif args.command == "restore":
        if not args.backup_file:
            # Show list of backups and prompt
            backups = bridge.list_backups()
            if len(backups) == 0:
                print("❌ No backups available")
                sys.exit(1)

            print("\n📦 Available Backups:")
            for i, backup in enumerate(backups, 1):
                print(
                    f"{i}. {backup['file']} ({backup['count']} memories, {backup['timestamp'][:19] if backup['timestamp'] else 'unknown'})"
                )

            choice = input("\nEnter backup number or filename: ").strip()

            # Handle numeric choice or filename
            if choice.isdigit() and 1 <= int(choice) <= len(backups):
                args.backup_file = backups[int(choice) - 1]["file"]
            else:
                args.backup_file = choice

        # Confirmation
        if not args.yes:
            print(f"\n⚠️  You are about to restore from backup: {args.backup_file}")
            print("   This will DELETE all current memories and replace them with the backup!")
            confirm = input("\nType 'yes' to confirm: ")
            if confirm.lower() != "yes":
                print("❌ Cancelled")
                sys.exit(0)

        print(f"\n♻️  Restoring from backup...")
        result = bridge.restore_backup(args.backup_file)

        if args.json:
            print(json.dumps(result, indent=2))
        else:
            if result.get("success"):
                print(f"✅ Restore completed")
                print(f"   Restored: {result['restored']} memories")
                print(f"   Failed: {result['failed']}")
                if result.get("failed_details"):
                    print("\n⚠️  Failed items:")
                    for item in result["failed_details"][:5]:
                        print(f"   • {item['content']}: {item['error']}")
            else:
                print(f"❌ Error: {result.get('error')}")
                sys.exit(1)

    elif args.command == "tags":
        subcommand = args.subcommand or "list"

        if subcommand == "list":
            # List all tags with counts
            result = bridge.list_all_tags()

            if args.json:
                print(json.dumps(result, indent=2))
            else:
                if result.get("success"):
                    tags = result.get("tags", {})
                    total_tags = result.get("total_tags", 0)
                    total_memories = result.get("total_memories", 0)

                    if total_tags == 0:
                        print(f"\n🏷️  No tags found in {total_memories} memories")
                    else:
                        print(f"\n🏷️  Tags for project '{bridge.project_id}'")
                        print(f"   Total: {total_tags} tags in {total_memories} memories")
                        print("=" * 60)

                        for tag, count in list(tags.items())[: args.limit]:
                            bar_length = min(40, count * 2)
                            bar = "█" * bar_length
                            print(f"\n{tag:20s} ({count:3d}) {bar}")
                else:
                    print(f"❌ Error: {result.get('error')}")
                    sys.exit(1)

        elif subcommand == "search":
            # Search by tags
            if not args.tags:
                print("❌ Error: --tags required for search")
                print("   Example: python mem0_bridge.py tags search --tags bug,urgent")
                sys.exit(1)

            # Parse tags
            search_tags = [tag.strip() for tag in args.tags.split(",") if tag.strip()]

            # Determine match mode (default: match_all=True)
            match_all = not args.match_any

            result = bridge.search_by_tags(search_tags, match_all=match_all, limit=args.limit)

            if args.json:
                print(json.dumps(result, indent=2))
            else:
                if result.get("success"):
                    results = result.get("results", [])
                    count = result.get("count", 0)
                    match_mode = result.get("match_mode", "ALL")

                    print(f"\n🔍 Search by tags: {', '.join(search_tags)}")
                    print(f"   Mode: Match {match_mode} tags")
                    print(f"   Results: {count}")
                    print("=" * 60)

                    if count == 0:
                        print("\n   No memories found with these tags")
                    else:
                        for mem in results:
                            metadata = mem.get("metadata") or {}
                            mem_type = metadata.get("type", "general")
                            tags_list = metadata.get("tags", [])
                            print(f"\n[{mem_type}] {mem['memory']}")
                            if tags_list:
                                print(f"  🏷️  {', '.join(tags_list)}")
                            if mem.get("created_at"):
                                print(f"  📅 {mem['created_at'][:10]}")
                else:
                    print(f"❌ Error: {result.get('error')}")
                    sys.exit(1)

        else:
            print(f"❌ Unknown subcommand: {subcommand}")
            print("   Available: list, search")
            print("\n   Examples:")
            print("   python mem0_bridge.py tags list")
            print("   python mem0_bridge.py tags search --tags bug,urgent --match-all")
            sys.exit(1)

    elif args.command == "auto-tag":
        # AI-powered auto-tagging
        try:
            from auto_tagger import AutoTagger
        except ImportError:
            print("❌ Error: auto_tagger module not found")
            print("   Make sure auto_tagger.py is in the same directory")
            sys.exit(1)

        # Check for OpenAI API key
        if not os.getenv("OPENAI_API_KEY"):
            print("❌ Error: OPENAI_API_KEY environment variable not set")
            print("   Set it with: export OPENAI_API_KEY='your-key-here'")
            print("   Or add it to your shell profile (~/.bashrc or ~/.zshrc)")
            sys.exit(1)

        # Initialize auto-tagger
        try:
            tagger = AutoTagger(model=args.model)
            print(f"🤖 AI Auto-Tagger initialized (model: {args.model})\n")
        except Exception as e:
            print(f"❌ Error initializing auto-tagger: {e}")
            sys.exit(1)

        # Determine which memories to process
        if args.id:
            # Process specific memory
            print(f"📋 Processing memory: {args.id}")

            # Get the memory
            all_memories = bridge.get_all_memories(limit=1000)
            if not all_memories.get("success"):
                print(f"❌ Error getting memories: {all_memories.get('error')}")
                sys.exit(1)

            memories = all_memories.get("memories", {}).get("results", [])
            target_memory = None
            for mem in memories:
                if mem.get("id") == args.id:
                    target_memory = mem
                    break

            if not target_memory:
                print(f"❌ Memory not found: {args.id}")
                sys.exit(1)

            memories_to_process = [target_memory]

        elif args.all:
            # Process all memories
            print(f"📋 Fetching all memories for project '{bridge.project_id}'...")
            all_memories = bridge.get_all_memories(limit=1000)
            if not all_memories.get("success"):
                print(f"❌ Error getting memories: {all_memories.get('error')}")
                sys.exit(1)

            memories_to_process = all_memories.get("memories", {}).get("results", [])
            print(f"   Found {len(memories_to_process)} memories")

        elif args.untagged_only:
            # Process only untagged memories
            print(f"📋 Fetching untagged memories...")
            all_memories = bridge.get_all_memories(limit=1000)
            if not all_memories.get("success"):
                print(f"❌ Error getting memories: {all_memories.get('error')}")
                sys.exit(1)

            all_mems = all_memories.get("memories", {}).get("results", [])
            memories_to_process = []
            for mem in all_mems:
                mem_id = mem.get("id")
                existing_tags = bridge.tag_manager.get_tags(mem_id)
                if not existing_tags:
                    memories_to_process.append(mem)

            print(f"   Found {len(memories_to_process)} untagged memories")

        else:
            print("❌ Error: specify --id, --all, or --untagged-only")
            print("\n   Examples:")
            print("   python mem0_bridge.py auto-tag --id <memory_id>")
            print("   python mem0_bridge.py auto-tag --all --apply")
            print("   python mem0_bridge.py auto-tag --untagged-only")
            sys.exit(1)

        if len(memories_to_process) == 0:
            print("✅ No memories to process")
            sys.exit(0)

        # Get existing tag vocabulary for better suggestions
        existing_tags_vocab = list(bridge.tag_manager.list_all_tags().keys())

        # Prepare memories for batch processing
        memories_for_tagger = []
        for mem in memories_to_process:
            memories_for_tagger.append({
                "id": mem.get("id"),
                "content": mem.get("memory", ""),
                "type": (mem.get("metadata") or {}).get("type", "general")
            })

        # Batch process
        results = tagger.batch_suggest_tags(
            memories=memories_for_tagger,
            max_tags=args.max_tags,
            use_vocabulary=True,
            existing_tags=existing_tags_vocab
        )

        # Display results and optionally apply
        print("\n" + "=" * 60)
        print("📊 Auto-Tagging Results:\n")

        applied_count = 0
        failed_count = 0

        for mem_id, result in results.items():
            if not result.get("success"):
                print(f"❌ {mem_id}: {result.get('error')}")
                failed_count += 1
                continue

            suggested_tags = result.get("suggested_tags", [])
            confidence = result.get("confidence", 0)
            reasoning = result.get("reasoning", "")

            # Find original memory content
            original_content = ""
            for mem in memories_to_process:
                if mem.get("id") == mem_id:
                    original_content = mem.get("memory", "")
                    break

            print(f"Memory: {original_content[:80]}...")
            print(f"  Suggested: {', '.join(suggested_tags)}")
            print(f"  Confidence: {confidence:.0%}")
            if reasoning:
                print(f"  Reasoning: {reasoning[:100]}")

            # Apply tags if --apply flag is set
            if args.apply:
                if suggested_tags:
                    bridge.tag_manager.add_tags(
                        memory_id=mem_id,
                        tags=suggested_tags,
                        content_preview=original_content
                    )
                    print(f"  ✅ Applied tags")
                    applied_count += 1
            else:
                print(f"  ℹ️  Use --apply to apply these tags")

            print()

        # Summary
        print("=" * 60)
        success_count = len([r for r in results.values() if r.get("success")])
        print(f"✅ Processed: {success_count}/{len(memories_to_process)} memories")
        if failed_count > 0:
            print(f"❌ Failed: {failed_count}")
        if args.apply:
            print(f"🏷️  Applied tags to: {applied_count} memories")
        else:
            print(f"\nℹ️  To apply these tags, run again with --apply flag")

    elif args.command == "projects":
        subcommand = args.subcommand or "list"

        if subcommand == "list":
            # List all projects
            result = bridge.project_manager.list_projects()

            if args.json:
                print(json.dumps(result, indent=2))
            else:
                if result["success"]:
                    projects = result["projects"]
                    active = result["active_project"]

                    if len(projects) == 0:
                        print("\n📋 No projects found")
                        print("   Create one with: python mem0_bridge.py projects create <name>")
                    else:
                        print(f"\n📋 Projects ({result['total']})")
                        print("=" * 60)
                        for name, info in projects.items():
                            active_mark = "⭐" if name == active else "  "
                            created = info.get("created_at", "")[:10] if info.get("created_at") else "unknown"
                            desc = info.get("description", "No description")
                            print(f"\n{active_mark} {name}")
                            print(f"   Created: {created}")
                            print(f"   Description: {desc}")
                else:
                    print(f"❌ Error: {result.get('error')}")
                    sys.exit(1)

        elif subcommand == "create":
            # Create new project
            if not args.project:
                print("❌ Error: --project required for create")
                print(
                    "   Example: python mem0_bridge.py projects create --project MyApp --description 'My application'"
                )
                sys.exit(1)

            description = args.description or ""
            result = bridge.project_manager.create_project(args.project, description)

            if args.json:
                print(json.dumps(result, indent=2))
            else:
                if result["success"]:
                    print(f"✅ Project '{result['project']}' created")
                    print(f"   Path: {result['path']}")
                else:
                    print(f"❌ Error: {result.get('error')}")
                    sys.exit(1)

        elif subcommand == "switch":
            # Switch active project
            if not args.project:
                print("❌ Error: --project required for switch")
                print("   Example: python mem0_bridge.py projects switch --project MyApp")
                sys.exit(1)

            result = bridge.project_manager.switch_project(args.project)

            if args.json:
                print(json.dumps(result, indent=2))
            else:
                if result["success"]:
                    print(f"✅ Switched to project '{result['active_project']}'")
                else:
                    print(f"❌ Error: {result.get('error')}")
                    sys.exit(1)

        elif subcommand == "delete":
            # Delete project
            if not args.project:
                print("❌ Error: --project required for delete")
                sys.exit(1)

            # Confirmation
            if not args.yes:
                print(f"⚠️  You are about to delete project: {args.project}")
                print("   This will delete all project data (config, tags, backups)!")
                confirm = input("\nType 'yes' to confirm: ")
                if confirm.lower() != "yes":
                    print("❌ Cancelled")
                    sys.exit(0)

            result = bridge.project_manager.delete_project(args.project, confirm=True)

            if args.json:
                print(json.dumps(result, indent=2))
            else:
                if result["success"]:
                    print(f"✅ Project '{result['deleted_project']}' deleted")
                else:
                    print(f"❌ Error: {result.get('error')}")
                    sys.exit(1)

        elif subcommand == "info":
            # Show project info
            project_name = args.project  # None = active project

            result = bridge.project_manager.get_project_info(project_name)

            if args.json:
                print(json.dumps(result, indent=2))
            else:
                if result["success"]:
                    project = result["project"]
                    active_mark = "⭐ ACTIVE" if project["is_active"] else ""

                    print(f"\n📋 Project: {project['name']} {active_mark}")
                    print("=" * 60)
                    print(f"Description: {project.get('description', 'N/A')}")
                    print(f"Created: {project.get('created_at', 'N/A')[:19]}")
                    print(f"Path: {project['path']}")
                    print(f"Backups: {project.get('backup_count', 0)}")

                    if "config" in project:
                        print("\nConfiguration:")
                        for key, value in project["config"].items():
                            if key not in ["created", "project_name"]:
                                print(f"  {key}: {value}")
                else:
                    print(f"❌ Error: {result.get('error')}")
                    sys.exit(1)

        else:
            print(f"❌ Unknown subcommand: {subcommand}")
            print("   Available: list, create, switch, delete, info")
            print("\n   Examples:")
            print("   python mem0_bridge.py projects list")
            print("   python mem0_bridge.py projects create --project MyApp --description 'My app'")
            print("   python mem0_bridge.py projects switch --project MyApp")
            print("   python mem0_bridge.py projects delete --project MyApp")
            print("   python mem0_bridge.py projects info")
            sys.exit(1)

    # ============================================================================
    # VPS Backup Commands (NEW)
    # ============================================================================

    elif args.command == "vps-push":
        # Push backup to VPS
        reason = args.reason or "Manual VPS backup"

        print(f"📤 Creating backup on VPS...")
        result = bridge.push_backup_to_vps(reason=reason)

        if args.json:
            print(json.dumps(result, indent=2))
        else:
            if result.get("success"):
                print(f"✅ VPS backup created successfully")
                print(f"   Backup ID: {result.get('backup_id')}")
                print(f"   Timestamp: {result.get('timestamp')}")
                print(f"   Memories: {result.get('count')}")
                print(f"   Size: {result.get('size_bytes')} bytes")
            else:
                print(f"❌ VPS backup failed: {result.get('error')}")
                sys.exit(1)

    elif args.command == "vps-pull":
        # Pull backup from VPS
        if not args.backup_file:
            print("❌ Error: --backup-file required")
            print("   Example: python mem0_bridge.py vps-pull --backup-file backup_20251112_120000")
            sys.exit(1)

        print(f"📥 Downloading backup from VPS: {args.backup_file}")
        result = bridge.pull_backup_from_vps(args.backup_file, save_local=True)

        if args.json:
            print(json.dumps(result, indent=2))
        else:
            if result.get("success"):
                print(f"✅ Backup downloaded successfully")
                print(f"   Backup ID: {result.get('backup_id')}")
                print(f"   Memories: {result.get('count')}")
                if result.get('saved_local'):
                    print(f"   Saved to: {result.get('local_path')}")
            else:
                print(f"❌ Download failed: {result.get('error')}")
                sys.exit(1)

    elif args.command == "vps-backups":
        # List VPS backups
        print(f"📋 Listing backups on VPS for project '{bridge.project_id}'...")
        result = bridge.list_vps_backups()

        if args.json:
            print(json.dumps(result, indent=2))
        else:
            if result.get("success"):
                backups = result.get("backups", [])
                total = result.get("total", 0)

                if total == 0:
                    print("   No backups found on VPS")
                else:
                    print(f"\n📦 VPS Backups ({total})")
                    print("=" * 80)
                    for backup in backups:
                        timestamp = backup.get("timestamp", "")[:19]
                        count = backup.get("count", 0)
                        size_kb = backup.get("size_bytes", 0) / 1024
                        reason = backup.get("reason") or "No reason"
                        print(f"\n📁 {backup.get('backup_id')}")
                        print(f"   Timestamp: {timestamp}")
                        print(f"   Memories: {count}")
                        print(f"   Size: {size_kb:.1f} KB")
                        print(f"   Reason: {reason}")
            else:
                print(f"❌ Error: {result.get('error')}")
                sys.exit(1)

    elif args.command == "vps-delete":
        # Delete VPS backup
        if not args.backup_file:
            print("❌ Error: --backup-file required")
            print("   Example: python mem0_bridge.py vps-delete --backup-file backup_20251112_120000")
            sys.exit(1)

        # Confirmation
        if not args.yes:
            print(f"⚠️  You are about to delete VPS backup: {args.backup_file}")
            confirm = input("Type 'yes' to confirm: ")
            if confirm.lower() != "yes":
                print("❌ Cancelled")
                sys.exit(0)

        result = bridge.delete_vps_backup(args.backup_file)

        if args.json:
            print(json.dumps(result, indent=2))
        else:
            if result.get("success"):
                print(f"✅ VPS backup deleted: {result.get('backup_id')}")
            else:
                print(f"❌ Delete failed: {result.get('error')}")
                sys.exit(1)

    elif args.command == "vps-compare":
        # Compare local vs VPS backups
        print(f"🔍 Comparing local and VPS backups...")
        result = bridge.compare_local_vs_vps_backups()

        if args.json:
            print(json.dumps(result, indent=2))
        else:
            if result.get("success"):
                print(f"\n📊 Backup Comparison")
                print("=" * 60)
                print(f"Local backups: {result.get('local_count')}")
                print(f"VPS backups: {result.get('vps_count')}")
                print(f"Sync status: {result.get('sync_status').upper()}")

                only_local = result.get("only_local", [])
                only_vps = result.get("only_vps", [])
                in_both = result.get("in_both", [])

                if only_local:
                    print(f"\n📥 Only on local ({len(only_local)}):")
                    for backup_id in only_local[:5]:
                        print(f"   - {backup_id}")
                    if len(only_local) > 5:
                        print(f"   ... and {len(only_local) - 5} more")

                if only_vps:
                    print(f"\n☁️  Only on VPS ({len(only_vps)}):")
                    for backup_id in only_vps[:5]:
                        print(f"   - {backup_id}")
                    if len(only_vps) > 5:
                        print(f"   ... and {len(only_vps) - 5} more")

                if in_both:
                    print(f"\n✅ In both ({len(in_both)})")
            else:
                print(f"❌ Error: {result.get('error')}")
                sys.exit(1)

    elif args.command == "vps-sync":
        # Bidirectional sync with VPS
        print(f"🔄 Syncing with VPS (strategy: {args.strategy})...")
        if args.dry_run:
            print("   (Dry run mode - no changes will be made)")

        result = bridge.sync_with_vps(strategy=args.strategy, dry_run=args.dry_run)

        if args.json:
            print(json.dumps(result, indent=2))
        else:
            if result.get("success"):
                if result.get("dry_run"):
                    print(f"\n✅ Dry run complete - no changes made")
                else:
                    print(f"\n✅ Sync complete!")

                # Show final statistics
                if result.get("conflicts"):
                    conflicts = result.get("conflicts", [])
                    if len(conflicts) > 0:
                        print(f"\n⚠️  {len(conflicts)} conflicts need manual resolution")
            else:
                print(f"\n❌ Sync failed: {result.get('error')}")
                sys.exit(1)

    elif args.command == "sync-stats":
        # Show sync performance statistics
        last_n = args.limit if args.limit else 10
        bridge.sync_metrics.print_stats(last_n=last_n)

    elif args.command == "notion-export":
        # Export memories to Notion database
        if not args.database_id:
            print("❌ Error: --database-id required")
            print("   Get your Notion database ID from: https://www.notion.so")
            sys.exit(1)

        # Import NotionIntegration
        try:
            from notion_integration import NotionIntegration
        except ImportError:
            print("❌ Error: notion_integration.py not found")
            sys.exit(1)

        # Get all memories
        result = bridge.get_all_memories(limit=args.limit)
        if 'memories' in result and isinstance(result['memories'], dict):
            memories = result['memories'].get('results', [])
        else:
            memories = result.get('results', [])

        # Initialize Notion integration
        notion = NotionIntegration(database_id=args.database_id, mem0_bridge=bridge)

        # Export
        export_result = notion.export_to_notion(memories, dry_run=args.dry_run)

        if args.json:
            print(json.dumps(export_result, indent=2))
        else:
            if export_result.get("success"):
                print(f"\n✅ Export {'preview' if args.dry_run else 'complete'}!")
            else:
                print(f"\n❌ Export failed")
                if export_result.get("errors"):
                    print(f"Errors: {len(export_result['errors'])}")
                sys.exit(1)

    elif args.command == "notion-import":
        # Import Notion pages as memories
        if not args.database_id:
            print("❌ Error: --database-id required")
            print("   Get your Notion database ID from: https://www.notion.so")
            sys.exit(1)

        # Import NotionIntegration
        try:
            from notion_integration import NotionIntegration
        except ImportError:
            print("❌ Error: notion_integration.py not found")
            sys.exit(1)

        # Initialize Notion integration
        notion = NotionIntegration(database_id=args.database_id, mem0_bridge=bridge)

        # Import
        import_result = notion.import_from_notion(dry_run=args.dry_run)

        if args.json:
            print(json.dumps(import_result, indent=2))
        else:
            if import_result.get("success"):
                print(f"\n✅ Import {'preview' if args.dry_run else 'complete'}!")
            else:
                print(f"\n❌ Import failed: {import_result.get('error')}")
                sys.exit(1)

    elif args.command == "notion-sync":
        # Bidirectional sync with Notion
        if not args.database_id:
            print("❌ Error: --database-id required")
            print("   Get your Notion database ID from: https://www.notion.so")
            sys.exit(1)

        # Import NotionIntegration
        try:
            from notion_integration import NotionIntegration
        except ImportError:
            print("❌ Error: notion_integration.py not found")
            sys.exit(1)

        # Initialize Notion integration
        notion = NotionIntegration(database_id=args.database_id, mem0_bridge=bridge)

        # Sync
        sync_result = notion.sync_with_notion(strategy=args.strategy, dry_run=args.dry_run)

        if args.json:
            print(json.dumps(sync_result, indent=2))
        else:
            if sync_result.get("success"):
                if sync_result.get("dry_run"):
                    print(f"\n✅ Dry run complete - no changes made")
                elif sync_result.get("skipped"):
                    print(f"\n✅ Already in sync - no changes needed")
                else:
                    print(f"\n✅ Sync complete!")
            elif sync_result.get("cancelled"):
                print(f"\n❌ Sync cancelled by user")
            else:
                print(f"\n❌ Sync failed: {sync_result.get('error')}")
                sys.exit(1)


if __name__ == "__main__":
    main()
