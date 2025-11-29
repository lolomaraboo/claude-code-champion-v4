# Tag Manager - CCC v3 Module

Local tag storage and management for ClaudeCodeChampion memories.

## Features

- 🏷️ **Tag Management** - Add, remove, search tags for memories
- 🔍 **Advanced Search** - AND/OR logic, fuzzy matching (future)
- 📊 **Statistics** - Tag usage counts, trending tags
- 🚀 **Performance** - LRU caching, batch operations
- 🔔 **Event-Driven** - Emits tag.* events for observability
- ⚙️ **YAML Config** - Flexible configuration
- 🧪 **Well-Tested** - >95% test coverage

## Quick Start

```python
from tag_manager import get_tag_manager

# Get singleton instance
tag_mgr = get_tag_manager()

# Add tags
tag_mgr.add_tags("mem-123", ["bug", "urgent", "auth"])

# Get tags
tags = tag_mgr.get_tags("mem-123")
# Returns: ["auth", "bug", "urgent"]

# Search by tags
memory_ids = tag_mgr.search_by_tags(["bug", "urgent"], match_all=True)

# List all tags with counts
all_tags = tag_mgr.list_all_tags()
# Returns: {"bug": 15, "urgent": 8, "feature": 12, ...}

# Get statistics
stats = tag_mgr.get_stats()
print(f"Total tags: {stats['total_unique_tags']}")
```

## CLI Usage

```bash
# List all tags
./ccc tags list

# Add tags to memory
./ccc tags add mem-123 bug urgent auth

# Remove tags
./ccc tags remove mem-123 urgent

# Search by tags (AND)
./ccc tags search bug auth --match-all

# Search by tags (OR)
./ccc tags search bug feature --match-any

# View statistics
./ccc tags stats

# Export tags
./ccc tags export tags_backup.json

# Import tags
./ccc tags import tags_backup.json
```

## Architecture

```
projects/tag-manager/
├── .ccc-module          # Module manifest
├── config.yaml          # Configuration
├── manager.py           # Core TagManager class
├── models.py            # Data models
├── cli.py               # CLI commands
├── event_handlers.py    # Event listeners/emitters
└── tests/               # Test suite
```

## Events

### Emitted Events
- `tag.added` - When tags are added to a memory
- `tag.removed` - When tags are removed
- `tag.updated` - When tags are updated
- `tag.stats_updated` - Periodic statistics update

### Listened Events
- `memory.added` - Auto-tag new memories (if configured)
- `memory.deleted` - Cleanup tags for deleted memories
- `cache.invalidated` - Sync with cache-manager

## Configuration

See `config.yaml` for full configuration options.

Key settings:
- Tag normalization (lowercase, strip, max length)
- Search defaults (AND/OR, case sensitivity)
- Auto-tagging rules (future)
- Event emission settings
- Cache integration

## Integration

Tag Manager integrates with:
- **cache-manager** - Caching for performance
- **mem0_bridge** - Primary consumer of tag data
- **Event Bus** - Event-driven architecture

## Version

**Version:** 2.0.0 (CCC v3)
**Status:** Production-ready
**Author:** ClaudeCodeChampion Team
**Date:** 2025-11-14
