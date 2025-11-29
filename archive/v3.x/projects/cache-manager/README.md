# Cache Manager

**Intelligent LRU caching for ClaudeCodeChampion**

Provides high-performance caching layer for memories, tags, and search results with TTL expiration, event-driven invalidation, and comprehensive monitoring.

## Features

- 🚀 **LRU Caching** - O(1) operations with automatic eviction
- ⏰ **TTL Expiration** - Automatic cache expiry
- 🎯 **Pattern Invalidation** - Wildcard-based cache clearing
- 📊 **Statistics** - Hit rates, evictions, size tracking
- 🔔 **Event-Driven** - Auto-invalidate on memory changes
- 🛠️ **CLI Tools** - Rich command-line interface

## Installation

```bash
# Standalone usage
python3 -m pip install -r requirements.txt

# Via CCC orchestrator
./ccc cache stats
```

## Usage

### Standalone

```python
from cache_manager import get_cache_manager

# Get singleton instance
cache = get_cache_manager()

# Cache operations
cache.put_memory(memory_id, memory_data)
memory = cache.get_memory(memory_id)

# Statistics
stats = cache.get_stats()
print(f"Hit rate: {stats['memories']['hit_rate']:.2%}")
```

### CLI Commands

```bash
# View statistics
./ccc cache stats
./ccc cache stats --cache memories --format json

# Clear caches
./ccc cache clear                    # All caches
./ccc cache clear --cache search     # Specific cache
./ccc cache clear --pattern "tags:*" # Pattern-based

# Configuration
./ccc cache config
./ccc cache config --set memories.max_size=1000

# Health check
./ccc cache health

# Performance benchmark
./ccc cache benchmark
```

## Architecture

### Cache Types

1. **memories** - Individual memory objects (500 items, 5 min TTL)
2. **search** - Search query results (200 items, 3 min TTL)
3. **tags** - Memory tags (1000 items, 10 min TTL)
4. **batch_tags** - Batch tag operations (2000 items, 10 min TTL)
5. **metadata** - Memory metadata (100 items, 5 min TTL)

### Event Integration

**Listens to:**
- `memory.added` → Invalidate search + tags
- `memory.updated` → Invalidate search + tags + memories
- `memory.deleted` → Invalidate ALL caches
- `memory.tag_added/removed` → Invalidate tags + search

**Emits:**
- `cache.hit` - Cache hit occurred
- `cache.miss` - Cache miss occurred
- `cache.invalidated` - Cache invalidated
- `cache.stats_updated` - Statistics updated

## Configuration

Edit `config.yaml`:

```yaml
caches:
  memories:
    max_size: 500
    ttl_seconds: 300  # 5 minutes
    enabled: true
```

See `config.yaml` for full configuration options.

## Testing

```bash
# Run tests
pytest tests/

# With coverage
pytest tests/ --cov=. --cov-report=html
```

## Performance

- **Cache operations:** O(1) get/put
- **Hit rate:** 70-90% typical
- **Event routing:** <10ms overhead
- **Memory usage:** ~1MB per 1000 cached items

## License

MIT
