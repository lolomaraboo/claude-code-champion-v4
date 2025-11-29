#!/usr/bin/env python3
"""
Tag Manager - CCC v3 Module

Local tag storage and management with event-driven updates.

Features:
- Tag normalization (lowercase, strip, max length)
- Advanced search (AND/OR logic)
- Statistics tracking
- Event emission (tag.*)
- Cache integration
- YAML configuration
- Singleton pattern

Author: ClaudeCodeChampion Team
Date: 2025-11-14
Version: 2.0.0 - CCC v3 Module
"""

import json
import logging
import re
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Set

import yaml

# Setup logging
logger = logging.getLogger(__name__)


class TagManager:
    """
    Manages tags for memories locally with event-driven updates.

    Storage Format (JSON):
    {
        "memory_id": {
            "tags": ["tag1", "tag2"],
            "content_preview": "First 100 chars...",
            "updated_at": "2025-11-14T..."
        }
    }

    Features:
    - YAML configuration
    - Tag normalization
    - Event emission
    - Cache integration
    - Search (AND/OR)
    - Statistics
    """

    def __init__(
        self,
        config_path: Optional[Path] = None,
        project_dir: Optional[Path] = None,
        cache_manager=None,
    ):
        """
        Initialize Tag Manager.

        Args:
            config_path: Path to config.yaml (default: ./config.yaml)
            project_dir: Project directory for tag storage
            cache_manager: Optional CacheManager instance
        """
        self.project_dir = project_dir or Path.cwd()
        self.config_path = config_path or (Path(__file__).parent / "config.yaml")

        # Load configuration
        self.config = self._load_config()

        # Determine storage location
        self._init_storage()

        # Load existing tags
        self.tags_data = self._load_tags()

        # Cache manager integration
        self.cache_manager = cache_manager

        # Event Bus (lazy loaded)
        self._event_bus = None

        logger.info(f"TagManager initialized (version 2.0.0)")

    def _load_config(self) -> Dict:
        """Load configuration from YAML file."""
        if not self.config_path.exists():
            logger.warning(f"Config file not found: {self.config_path}, using defaults")
            return self._get_default_config()

        try:
            with open(self.config_path, "r") as f:
                config = yaml.safe_load(f)
            logger.info(f"Loaded config from {self.config_path}")
            return config
        except Exception as e:
            logger.error(f"Failed to load config: {e}, using defaults")
            return self._get_default_config()

    def _get_default_config(self) -> Dict:
        """Get default configuration."""
        return {
            "global": {"enabled": True, "auto_save": True, "log_level": "INFO"},
            "storage": {"format": "json", "backup_enabled": False},
            "normalization": {
                "lowercase": True,
                "strip_whitespace": True,
                "max_tag_length": 50,
                "replace_spaces_with": "_",
            },
            "search": {"default_match_mode": "all", "case_sensitive": False},
            "events": {
                "emit_on_add": True,
                "emit_on_remove": True,
                "emit_on_update": True,
            },
            "cache": {"enabled": True, "use_cache_manager": True},
        }

    def _init_storage(self):
        """Initialize storage location."""
        # Detect multi-project mode
        is_multi_project = ".mem0/projects" in str(self.project_dir) or (
            self.project_dir.parent.name == "projects"
            and self.project_dir.parent.parent.name == ".mem0"
        )

        if is_multi_project:
            # Multi-project mode: tags.json in project directory
            self.tags_file = self.project_dir / "tags.json"
        else:
            # Legacy mode: tags.json in .mem0/
            mem0_dir = self.project_dir / ".mem0"
            mem0_dir.mkdir(exist_ok=True)
            self.tags_file = mem0_dir / "tags.json"

        # Ensure parent exists
        self.tags_file.parent.mkdir(parents=True, exist_ok=True)

    def _load_tags(self) -> Dict:
        """Load tags from file."""
        if self.tags_file.exists():
            try:
                with open(self.tags_file, "r") as f:
                    return json.load(f)
            except Exception as e:
                logger.error(f"Error loading tags: {e}")
                return {}
        return {}

    def _save_tags(self):
        """Save tags to file."""
        if not self.config.get("global", {}).get("auto_save", True):
            return

        try:
            with open(self.tags_file, "w") as f:
                json.dump(self.tags_data, f, indent=2)
        except Exception as e:
            logger.error(f"Error saving tags: {e}")

    def _normalize_tag(self, tag: str) -> str:
        """
        Normalize a tag according to configuration.

        Args:
            tag: Raw tag string

        Returns:
            Normalized tag
        """
        norm_config = self.config.get("normalization", {})

        # Strip whitespace
        if norm_config.get("strip_whitespace", True):
            tag = tag.strip()

        # Lowercase
        if norm_config.get("lowercase", True):
            tag = tag.lower()

        # Replace spaces
        replace_char = norm_config.get("replace_spaces_with", "_")
        tag = tag.replace(" ", replace_char)

        # Max length
        max_length = norm_config.get("max_tag_length", 50)
        if len(tag) > max_length:
            tag = tag[:max_length]

        return tag

    def _normalize_tags(self, tags: List[str]) -> List[str]:
        """Normalize a list of tags."""
        return [self._normalize_tag(tag) for tag in tags if tag.strip()]

    # Core Tag Operations

    def add_tags(
        self,
        memory_id: str,
        tags: List[str],
        content_preview: str = "",
        replace: bool = False,
    ):
        """
        Add tags to a memory.

        Args:
            memory_id: Memory ID
            tags: List of tags to add
            content_preview: Preview of memory content
            replace: If True, replace existing tags. If False, merge
        """
        # Normalize tags
        normalized_tags = self._normalize_tags(tags)

        if not normalized_tags:
            return

        # Create entry if doesn't exist
        if memory_id not in self.tags_data:
            self.tags_data[memory_id] = {
                "tags": [],
                "content_preview": content_preview[:100],
                "updated_at": datetime.now().isoformat(),
            }

        # Add or replace tags
        if replace:
            self.tags_data[memory_id]["tags"] = sorted(normalized_tags)
        else:
            # Merge tags (remove duplicates)
            existing = set(self.tags_data[memory_id]["tags"])
            existing.update(normalized_tags)
            self.tags_data[memory_id]["tags"] = sorted(list(existing))

        # Update metadata
        self.tags_data[memory_id]["updated_at"] = datetime.now().isoformat()
        if content_preview:
            self.tags_data[memory_id]["content_preview"] = content_preview[:100]

        # Save
        self._save_tags()

        # Invalidate cache
        if self.cache_manager and self.config.get("cache", {}).get("enabled", True):
            self.cache_manager.invalidate_tags(memory_id)

        # Emit event
        if self.config.get("events", {}).get("emit_on_add", True):
            self._emit_event(
                "tag.added",
                {
                    "memory_id": memory_id,
                    "tags": normalized_tags,
                    "replace": replace,
                },
            )

    def get_tags(self, memory_id: str) -> List[str]:
        """
        Get tags for a memory (with cache optimization).

        Args:
            memory_id: Memory ID

        Returns:
            List of tags
        """
        # Check cache first
        if self.cache_manager and self.config.get("cache", {}).get("enabled", True):
            cached = self.cache_manager.get_tags(memory_id)
            if cached is not None:
                return cached

        # Load from data
        tags = self.tags_data.get(memory_id, {}).get("tags", [])

        # Cache the result
        if self.cache_manager and self.config.get("cache", {}).get("enabled", True):
            self.cache_manager.put_tags(memory_id, tags)

        return tags

    def remove_tags(self, memory_id: str, tags: Optional[List[str]] = None):
        """
        Remove tags from a memory.

        Args:
            memory_id: Memory ID
            tags: Specific tags to remove (if None, removes all tags)
        """
        if memory_id not in self.tags_data:
            return

        if tags is None:
            # Remove all tags
            del self.tags_data[memory_id]
            removed_tags = "all"
        else:
            # Remove specific tags
            normalized_tags = set(self._normalize_tags(tags))
            current_tags = set(self.tags_data[memory_id].get("tags", []))
            remaining_tags = current_tags - normalized_tags
            removed_tags = list(normalized_tags)

            if remaining_tags:
                self.tags_data[memory_id]["tags"] = sorted(list(remaining_tags))
                self.tags_data[memory_id]["updated_at"] = datetime.now().isoformat()
            else:
                # No tags left, remove entry
                del self.tags_data[memory_id]

        # Save
        self._save_tags()

        # Invalidate cache
        if self.cache_manager and self.config.get("cache", {}).get("enabled", True):
            self.cache_manager.invalidate_tags(memory_id)

        # Emit event
        if self.config.get("events", {}).get("emit_on_remove", True):
            self._emit_event(
                "tag.removed", {"memory_id": memory_id, "tags": removed_tags}
            )

    def get_tags_batch(self, memory_ids: List[str]) -> Dict[str, List[str]]:
        """
        Get tags for multiple memories (batch operation).

        Args:
            memory_ids: List of memory IDs

        Returns:
            Dict mapping memory_id -> tags list
        """
        result = {}

        # Try cache first
        if self.cache_manager and self.config.get("cache", {}).get("enabled", True):
            cached = self.cache_manager.get_tags_batch(memory_ids)
            result.update(cached)
            remaining_ids = [mid for mid in memory_ids if mid not in result]
        else:
            remaining_ids = memory_ids

        # Load remaining from data
        for memory_id in remaining_ids:
            tags = self.tags_data.get(memory_id, {}).get("tags", [])
            result[memory_id] = tags

        # Cache batch results
        if (
            self.cache_manager
            and self.config.get("cache", {}).get("enabled", True)
            and remaining_ids
        ):
            batch_to_cache = {mid: result[mid] for mid in remaining_ids}
            self.cache_manager.put_tags_batch(batch_to_cache)

        return result

    # Search & Query

    def search_by_tags(
        self, tags: List[str], match_all: Optional[bool] = None
    ) -> List[str]:
        """
        Search memory IDs by tags.

        Args:
            tags: List of tags to search for
            match_all: If True, match ALL tags (AND). If False, match ANY tag (OR).
                      If None, use config default.

        Returns:
            List of matching memory IDs
        """
        if match_all is None:
            match_all = (
                self.config.get("search", {}).get("default_match_mode", "all") == "all"
            )

        search_tags = set(self._normalize_tags(tags))
        results = []

        for memory_id, data in self.tags_data.items():
            memory_tags = set(data.get("tags", []))

            if match_all:
                # AND logic
                if search_tags.issubset(memory_tags):
                    results.append(memory_id)
            else:
                # OR logic
                if search_tags.intersection(memory_tags):
                    results.append(memory_id)

        return results

    def list_all_tags(self) -> Dict[str, int]:
        """
        List all tags with usage counts.

        Returns:
            Dict mapping tag -> count, sorted by count (descending)
        """
        tag_counts = {}

        for memory_id, data in self.tags_data.items():
            for tag in data.get("tags", []):
                tag_counts[tag] = tag_counts.get(tag, 0) + 1

        # Sort by count (descending) then alphabetically
        sorted_tags = dict(sorted(tag_counts.items(), key=lambda x: (-x[1], x[0])))
        return sorted_tags

    # Statistics & Monitoring

    def get_stats(self) -> Dict:
        """
        Get tag statistics.

        Returns:
            Dict with statistics
        """
        all_tags = self.list_all_tags()
        top_count = self.config.get("monitoring", {}).get("top_tags_count", 10)

        return {
            "total_memories_tagged": len(self.tags_data),
            "total_unique_tags": len(all_tags),
            "total_tag_assignments": sum(all_tags.values()),
            "top_tags": dict(list(all_tags.items())[:top_count]),
            "average_tags_per_memory": (
                sum(all_tags.values()) / len(self.tags_data)
                if self.tags_data
                else 0
            ),
        }

    # Data Import/Export

    def export_to_dict(self) -> Dict:
        """Export all tag data."""
        return self.tags_data.copy()

    def import_from_dict(self, data: Dict):
        """Import tag data."""
        self.tags_data = data
        self._save_tags()

    # Event Emission

    def _get_event_bus(self):
        """Get Event Bus instance (lazy loading)."""
        if self._event_bus is not None:
            return self._event_bus

        try:
            import sys
            from pathlib import Path

            # Add project root to path
            project_root = Path(__file__).parent.parent.parent
            sys.path.insert(0, str(project_root))

            from core.event_bus import get_event_bus

            self._event_bus = get_event_bus()
            return self._event_bus
        except ImportError:
            logger.warning("Event Bus not available")
            return None

    def _emit_event(self, event_type: str, data: Dict):
        """Emit event to Event Bus."""
        event_bus = self._get_event_bus()
        if not event_bus:
            return

        try:
            event_bus.emit(
                event_type=event_type, data=json.dumps(data), project="tag-manager"
            )
            logger.debug(f"Emitted event: {event_type}")
        except Exception as e:
            logger.error(f"Failed to emit event {event_type}: {e}")


# Singleton pattern
_tag_manager_instance: Optional[TagManager] = None


def get_tag_manager(
    config_path: Optional[Path] = None,
    project_dir: Optional[Path] = None,
    cache_manager=None,
    force_reload: bool = False,
) -> TagManager:
    """
    Get singleton TagManager instance.

    Args:
        config_path: Path to config.yaml
        project_dir: Project directory
        cache_manager: CacheManager instance
        force_reload: Force reload of configuration

    Returns:
        TagManager singleton instance
    """
    global _tag_manager_instance

    if _tag_manager_instance is None or force_reload:
        _tag_manager_instance = TagManager(
            config_path=config_path,
            project_dir=project_dir,
            cache_manager=cache_manager,
        )

    return _tag_manager_instance
