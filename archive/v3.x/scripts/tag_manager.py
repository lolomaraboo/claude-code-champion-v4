#!/usr/bin/env python3
"""
Local Tag Manager - Stores tag mappings locally since Mem0 doesn't persist metadata

This creates a local mapping file (.mem0/tags.json) that tracks:
{
  "memory_id": {
    "tags": ["tag1", "tag2"],
    "content_preview": "First 100 chars...",
    "updated_at": "2025-11-12T..."
  }
}
"""

import json
import os
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Set, Optional

# Import cache manager for performance optimization (Phase 2)
try:
    from cache_manager import CacheManager
    CACHE_AVAILABLE = True
except ImportError:
    CACHE_AVAILABLE = False


class TagManager:
    """Manages tags for memories locally with intelligent caching (Phase 2)"""

    def __init__(self, project_dir: str = None, cache_manager: 'CacheManager' = None):
        """Initialize tag manager

        Args:
            project_dir: Project directory or base directory
                        - If path contains tags.json directly, use it (multi-project mode)
                        - Otherwise use path/.mem0/tags.json (legacy single-project mode)
            cache_manager: Optional CacheManager instance for performance optimization
        """
        if project_dir is None:
            project_dir = Path.cwd()
        else:
            project_dir = Path(project_dir)

        # Detect if we're in multi-project mode or single-project mode
        # Multi-project mode: project_dir is inside .mem0/projects/
        # Legacy mode: project_dir is base directory, tags in .mem0/tags.json

        is_multi_project = ".mem0/projects" in str(project_dir) or (
            project_dir.parent.name == "projects" and project_dir.parent.parent.name == ".mem0"
        )

        if is_multi_project:
            # Multi-project mode: tags.json directly in project directory
            self.project_dir = project_dir
            self.tags_file = project_dir / "tags.json"
        else:
            # Legacy single-project mode: project_dir is base, tags in .mem0/
            self.project_dir = project_dir
            self.mem0_dir = project_dir / ".mem0"
            self.mem0_dir.mkdir(exist_ok=True)
            self.tags_file = self.mem0_dir / "tags.json"

        # Ensure parent directory exists
        self.tags_file.parent.mkdir(parents=True, exist_ok=True)

        # Load existing tags
        self.tags_data = self._load_tags()

        # Phase 2: Initialize cache manager for performance
        if cache_manager:
            self.cache_manager = cache_manager
        elif CACHE_AVAILABLE:
            self.cache_manager = CacheManager(project_dir=self.project_dir)
        else:
            self.cache_manager = None

    def _load_tags(self) -> Dict:
        """Load tags from file"""
        if self.tags_file.exists():
            try:
                with open(self.tags_file, "r") as f:
                    return json.load(f)
            except Exception:
                return {}
        return {}

    def _save_tags(self):
        """Save tags to file"""
        try:
            with open(self.tags_file, "w") as f:
                json.dump(self.tags_data, f, indent=2)
        except Exception as e:
            print(f"Error saving tags: {e}")

    def add_tags(self, memory_id: str, tags: List[str], content_preview: str = "", replace: bool = False):
        """Add tags to a memory

        Args:
            memory_id: Memory ID
            tags: List of tags to add
            content_preview: Preview of memory content
            replace: If True, replace existing tags. If False, merge
        """
        # Normalize tags
        normalized_tags = [tag.lower().strip() for tag in tags if tag.strip()]

        if memory_id not in self.tags_data:
            self.tags_data[memory_id] = {
                "tags": [],
                "content_preview": content_preview[:100],
                "updated_at": datetime.now().isoformat(),
            }

        if replace:
            self.tags_data[memory_id]["tags"] = normalized_tags
        else:
            # Merge tags (remove duplicates)
            existing = set(self.tags_data[memory_id]["tags"])
            existing.update(normalized_tags)
            self.tags_data[memory_id]["tags"] = sorted(list(existing))

        self.tags_data[memory_id]["updated_at"] = datetime.now().isoformat()

        if content_preview:
            self.tags_data[memory_id]["content_preview"] = content_preview[:100]

        self._save_tags()

        # Phase 2: Invalidate cache when tags change
        if self.cache_manager:
            self.cache_manager.invalidate_tags(memory_id)

    def get_tags(self, memory_id: str) -> List[str]:
        """Get tags for a memory (with cache optimization - Phase 2)

        Args:
            memory_id: Memory ID

        Returns:
            List of tags
        """
        # Phase 2: Check cache first
        if self.cache_manager:
            cached = self.cache_manager.get_tags(memory_id)
            if cached is not None:
                return cached

        # Load from data
        tags = self.tags_data.get(memory_id, {}).get("tags", [])

        # Phase 2: Cache the result
        if self.cache_manager:
            self.cache_manager.put_tags(memory_id, tags)

        return tags

    def remove_tags(self, memory_id: str, tags: List[str] = None):
        """Remove tags from a memory

        Args:
            memory_id: Memory ID
            tags: Specific tags to remove (if None, removes all tags for this memory)
        """
        if memory_id not in self.tags_data:
            return

        if tags is None:
            # Remove all tags
            del self.tags_data[memory_id]
        else:
            # Remove specific tags
            normalized_tags = set(tag.lower().strip() for tag in tags)
            current_tags = set(self.tags_data[memory_id].get("tags", []))
            current_tags -= normalized_tags
            self.tags_data[memory_id]["tags"] = sorted(list(current_tags))

            # Remove entry if no tags left
            if not self.tags_data[memory_id]["tags"]:
                del self.tags_data[memory_id]

        self._save_tags()

        # Phase 2: Invalidate cache when tags are removed
        if self.cache_manager:
            self.cache_manager.invalidate_tags(memory_id)

    def get_tags_batch(self, memory_ids: List[str]) -> Dict[str, List[str]]:
        """
        Get tags for multiple memories in one operation (Phase 2 optimization).

        This avoids the N+1 query problem by loading all tags at once.

        Args:
            memory_ids: List of memory IDs

        Returns:
            Dict mapping memory_id -> tags list
        """
        result = {}

        # Phase 2: Try to get from cache first
        if self.cache_manager:
            cached = self.cache_manager.get_tags_batch(memory_ids)
            result.update(cached)
            # Get remaining IDs that weren't cached
            remaining_ids = [mid for mid in memory_ids if mid not in result]
        else:
            remaining_ids = memory_ids

        # Load remaining from data
        for memory_id in remaining_ids:
            tags = self.tags_data.get(memory_id, {}).get("tags", [])
            result[memory_id] = tags

        # Phase 2: Cache the batch results
        if self.cache_manager and remaining_ids:
            batch_to_cache = {mid: result[mid] for mid in remaining_ids}
            self.cache_manager.put_tags_batch(batch_to_cache)

        return result

    def search_by_tags(self, tags: List[str], match_all: bool = True) -> List[str]:
        """Search memory IDs by tags

        Args:
            tags: List of tags to search for
            match_all: If True, match ALL tags (AND). If False, match ANY tag (OR)

        Returns:
            List of memory IDs that match
        """
        search_tags = set(tag.lower().strip() for tag in tags)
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
        """List all tags with usage counts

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

    def get_stats(self) -> Dict:
        """Get tag statistics

        Returns:
            Dict with statistics
        """
        all_tags = self.list_all_tags()
        return {
            "total_memories_tagged": len(self.tags_data),
            "total_unique_tags": len(all_tags),
            "total_tag_assignments": sum(all_tags.values()),
            "top_tags": dict(list(all_tags.items())[:10]),
        }

    def export_to_dict(self) -> Dict:
        """Export all tag data

        Returns:
            Complete tags data
        """
        return self.tags_data.copy()

    def import_from_dict(self, data: Dict):
        """Import tag data

        Args:
            data: Tags data to import
        """
        self.tags_data = data
        self._save_tags()


if __name__ == "__main__":
    # Test the tag manager
    tm = TagManager()

    print("Tag Manager Test")
    print("=" * 60)

    # Add some test tags
    tm.add_tags("mem-123", ["test", "urgent"], "Test memory content")
    tm.add_tags("mem-456", ["test", "feature"], "Another memory")
    tm.add_tags("mem-789", ["urgent", "bug"], "Bug report")

    print(f"\n✅ Added tags to 3 memories")

    # Search
    print(f"\n🔍 Search 'test' AND 'urgent': {tm.search_by_tags(['test', 'urgent'], match_all=True)}")
    print(f"🔍 Search 'test' OR 'bug': {tm.search_by_tags(['test', 'bug'], match_all=False)}")

    # List all tags
    print(f"\n🏷️  All tags: {tm.list_all_tags()}")

    # Stats
    stats = tm.get_stats()
    print(f"\n📊 Stats:")
    print(f"   Memories tagged: {stats['total_memories_tagged']}")
    print(f"   Unique tags: {stats['total_unique_tags']}")
    print(f"   Total assignments: {stats['total_tag_assignments']}")

    print(f"\n💾 Tags saved to: {tm.tags_file}")
