# Memory Manager

**CCC v3 Module** - Centralized CRUD operations for memories with event-driven updates.

## Overview

Memory Manager provides a unified interface for all memory operations in ClaudeCodeChampion:
- **Core CRUD** - Create, Read, Update, Delete operations
- **Search & Filter** - Powerful search and filtering capabilities
- **Batch Operations** - Efficient bulk operations
- **Event-Driven** - Emits events for observability
- **Cache Integration** - Automatic caching via cache-manager
- **Tag Management** - Tag operations via tag-manager
- **Import/Export** - Support for JSON, CSV, Markdown formats

## Installation

The module is part of CCC v3 and requires:
- Python 3.9+
- mem0_bridge (for API access)
- click >= 8.0

Optional integrations:
- cache-manager (for caching)
- tag-manager (for tags)
- event-bus (for events)

## CLI Usage

### Create Memory

```bash
./ccc memory create "Your memory content" --type decision --tags urgent,bug
```

### Get Memory

```bash
./ccc memory get <memory-id>
./ccc memory get <memory-id> --format json
```

### List Memories

```bash
# List all
./ccc memory list

# Filter by type
./ccc memory list --type decision

# Filter by tags
./ccc memory list --tags urgent,bug

# Filter by date range
./ccc memory list --since 2025-01-01 --until 2025-12-31

# Limit results
./ccc memory list --limit 10
```

### Update Memory

```bash
# Update content
./ccc memory update <memory-id> --content "New content"

# Update tags
./ccc memory update <memory-id> --tags tag1,tag2,tag3
```

### Delete Memory

```bash
./ccc memory delete <memory-id>
./ccc memory delete <memory-id> --yes  # Skip confirmation
```

### Search Memories

```bash
./ccc memory search "authentication bug"
./ccc memory search "API" --type pattern --limit 5
./ccc memory search "database" --tags urgent --format json
```

### Batch Operations

```bash
# Batch create from file
./ccc memory batch-create memories.json

# Batch delete
./ccc memory batch-delete id1 id2 id3 --yes
```

### Import/Export

```bash
# Export to JSON
./ccc memory export memories.json

# Export to CSV
./ccc memory export memories.csv --format csv

# Export with filters
./ccc memory export decisions.json --type decision --since 2025-01-01

# Import from file
./ccc memory import memories.json
./ccc memory import memories.csv --format csv --no-skip-duplicates
```

### Statistics

```bash
./ccc memory stats
./ccc memory stats --format json
```

## Python API

```python
from memory_manager import get_memory_manager, MemoryType, MemoryFilter

# Get manager instance
mgr = get_memory_manager()

# Create memory
memory = mgr.create(
    content="User authentication bug in login endpoint",
    memory_type=MemoryType.ISSUE,
    tags=["bug", "auth", "urgent"],
    metadata={"severity": "high"}
)

# Get memory
memory = mgr.get(memory_id="abc123")

# Get all memories
memories = mgr.get_all()

# Get with filter
filter = MemoryFilter(
    memory_type=MemoryType.DECISION,
    tags=["architecture"],
    since="2025-01-01",
    limit=50
)
memories = mgr.get_all(filter=filter)

# Update memory
mgr.update(
    memory_id="abc123",
    content="Updated content",
    tags=["new", "tags"]
)

# Delete memory
mgr.delete(memory_id="abc123")

# Search
result = mgr.search("authentication", filter=filter)
for memory in result.memories:
    print(memory.content)

# Batch create
memories = [
    {"content": "Memory 1", "memory_type": "general", "tags": ["tag1"]},
    {"content": "Memory 2", "memory_type": "decision", "tags": ["tag2"]},
]
result = mgr.batch_create(memories)

# Export
result = mgr.export(
    file_path="export.json",
    format="json",
    filter=filter
)

# Import
result = mgr.import_from_file(
    file_path="import.json",
    format="json",
    skip_duplicates=True
)
```

## Memory Types

- **general** - General-purpose memories
- **decision** - Architecture/design decisions
- **pattern** - Code patterns and best practices
- **context** - Project context and background
- **issue** - Bugs, problems, and issues

## Events

The module emits the following events:

- `memory.created` - When a memory is created
- `memory.updated` - When a memory is updated
- `memory.deleted` - When a memory is deleted
- `memory.batch_created` - When batch create completes
- `memory.batch_deleted` - When batch delete completes

The module listens to:

- `cache.invalidated` - Updates internal cache stats
- `tag.updated` - Refreshes tag associations

## Integration with Other Modules

### Cache Manager

Automatic caching of:
- Individual memories (by ID)
- Search results (by query + filters)

Cache invalidation on:
- Memory updates
- Memory deletions
- Tag changes

### Tag Manager

Automatic tag operations:
- Add tags to memories
- Remove tags from memories
- Tag normalization (lowercase)

### Event Bus

All operations emit events for:
- Observability
- Cross-module coordination
- Audit trail

## Configuration

Edit `config.yaml` to customize:
- Default memory type
- Batch sizes
- Duplicate detection
- Export/import settings
- Event emission
- Integration toggles

## Testing

```bash
# Run all tests
pytest projects/memory-manager/tests/

# Run specific test
pytest projects/memory-manager/tests/test_memory_manager.py::test_create

# With coverage
pytest --cov=projects/memory-manager projects/memory-manager/tests/
```

## Architecture

```
memory-manager/
├── manager.py          # Core MemoryManager class
├── models.py           # Data models (Memory, Filter, Results)
├── cli.py              # Click-based CLI
├── event_handlers.py   # Event Bus integration
├── config.yaml         # Configuration
├── __init__.py         # Module exports
├── README.md           # This file
└── tests/
    └── test_memory_manager.py  # Test suite
```

## Version History

### 1.0.0 (2025-11-14)
- Initial release
- Core CRUD operations
- Batch operations
- Import/Export (JSON, CSV, Markdown)
- Event-driven updates
- Cache integration
- Tag management integration

## License

Part of ClaudeCodeChampion project.

## Author

ClaudeCodeChampion Team
