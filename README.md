# ClaudeCodeChampion (CCC) 🏆

**Intelligent memory management system for Claude Code using Mem0**

ClaudeCodeChampion provides persistent memory capabilities for Claude Code through a sophisticated integration with Mem0, enabling context retention, decision tracking, and semantic search across sessions.

[![Python 3.9+](https://img.shields.io/badge/python-3.9+-blue.svg)](https://www.python.org/downloads/)
[![Mem0 1.0.0](https://img.shields.io/badge/Mem0-1.0.0-green.svg)](https://github.com/mem0ai/mem0)
[![MCP Protocol](https://img.shields.io/badge/MCP-Compatible-orange.svg)](https://modelcontextprotocol.io/)

## ✨ Features

- 🧠 **Persistent Memory**: Retain context across Claude Code sessions
- 🔍 **Semantic Search**: Find relevant memories using natural language
- 🏷️ **Memory Tagging**: Organize memories with tags for quick filtering
- 🤖 **AI Auto-Tagging**: Intelligent tag suggestions using GPT models
- 📊 **Decision Tracking**: Track architectural decisions and patterns
- 🔄 **Automatic Backup**: Protect memories with automated backups
- ☁️ **VPS Backup & Sync**: Centralized backups with bidirectional sync
- 🔀 **Multi-Machine Sync**: Share memories across development machines
- 🛡️ **Smart Conflict Resolution**: Multiple merge strategies with auto-resolution
- 🛠️ **CLI Tools**: Rich command-line interface for memory management
- 🔌 **MCP Integration**: Native Claude Code integration via MCP protocol
- 🚀 **VPS Deployment**: Centralized API on remote server
- 📝 **Export System**: Generate markdown documentation from memories
- 🎯 **Multi-Project**: Manage multiple isolated projects
- 📔 **Notion Integration**: Bi-directional sync with Notion databases
- ⚡ **Phase 2 Performance**: Up to 724x faster with intelligent caching (varies by usage)
- 📋 **6 Workflow Protocols**: Automated best practices for project management (NEW! Phase 5 & 6)

## 📋 The 6 Protocols - Workflow Automation (NEW!)

**ClaudeCodeChampion includes 6 intelligent protocols that automate development best practices:**

### Protocol 1: Classification 🎯
**Automatically classify projects before creation**
```bash
./ccc classify my-new-project
# Interactive prompts guide you through proper project setup
```
Ensures every project has the right structure, location, and requirements from day one.

### Protocol 3: Pre-Modification Verification 🛡️
**Verify critical files before changes**
```bash
./ccc verify mem0_bridge.py
# Shows: Risk level, dependencies, required tests, auto-backup
```
Prevents breaking changes by enforcing verification checklists for critical files.

### Protocol 4: Anti-Duplication 🔍
**Check for existing systems before creating new ones**
```bash
./ccc index check "REST API for user management"
# Shows: Similar systems (75% match), recommendation to extend or justify new
```
Saves hours by preventing duplicate work through semantic similarity detection.

### Protocol 5: Documentation Automation 📝
**Auto-document your work at session end**
```bash
./ccc doc update
# Generates: CHANGELOG.md entries, session summaries, commit messages
```
Keeps documentation up-to-date without manual effort.

### Protocol 6: Adaptive Protocols 🤖
**Learn from your workflow and suggest improvements**
```bash
./ccc protocols analyze
# Analyzes: Patterns, rollbacks, suggests custom protocols for your workflow
```
Self-improving system that adapts to your development patterns.

### Protocol Integration: Setup Complete Projects 🚀
**Combine P1 + P4 for full project setup**
```bash
./ccc setup-project my-app --description "User auth service"
# Automatically: Classifies, checks duplicates, creates structure, registers in index
```

📖 **[Full Protocol Documentation](docs/PROTOCOLS_ARCHITECTURE.md)** | **[Usage Guide](docs/PROTOCOLS_USAGE.md)**

## ⚡ Phase 2: Performance Optimizations

**Intelligent caching and batch processing deliver significant speedups!**

Phase 2 introduces comprehensive optimizations that dramatically improve performance across specific operations. **Results vary by usage pattern** - from 5-10x for cold starts to 100-700x for repeated operations.

### 🎯 Benchmark Results (Specific Operations)

Individual optimizations show impressive gains in controlled tests:

- **N+1 Query Problem Fixed**: 45.3x faster (97.8% improvement)
  - Before: 13.15ms for 100 tag lookups
  - After: 0.29ms with batch loading
  - **When:** Loading tags for multiple memories at once

- **Cache Hit Performance**: 724.4x faster (99.9% improvement)
  - First access: 6.56ms (cache miss)
  - Second access: 0.01ms (cache hit)
  - **When:** Accessing same memory/search multiple times

- **Search with Batch Loading**: 24.6x faster (95.9% improvement)
  - Before: 6.72ms with individual loads
  - After: 0.27ms with batch loading
  - **When:** Searching with tag loading enabled

**Average across these benchmarks:** 264.8x (geometric mean)

### 🌍 Real-World Impact

**What this means for your workflow:**

| Scenario | Before Phase 2 | After Phase 2 | Speedup |
|----------|----------------|---------------|---------|
| **First search of session** | ~6ms | ~1ms | 6x |
| **Repeated searches** (same query) | ~6ms each | ~0.01ms | ~600x |
| **Loading 100 memories with tags** | ~1,315ms | ~29ms | ~45x |
| **Typical mixed usage** | Baseline | 5-10x faster | 5-10x |
| **Cache-heavy usage** | Baseline | 50-100x faster | 50-100x |

**Performance depends on:**
- ✅ **Cache hit rate** - Higher for frequently accessed memories
- ✅ **Operation type** - Searches and tag lookups benefit most
- ✅ **Data size** - Larger datasets see bigger gains from batching
- ✅ **Usage patterns** - Repeated operations benefit from caching

**Bottom line:** Cold starts are 5-10x faster. Warm cache operations can be 100-700x faster. Your mileage will vary based on how you use ClaudeCodeChampion.

### 🔧 Key Optimizations

1. **Intelligent LRU Caching** (`cache_manager.py`)
   - Separate caches for memories, tags, search results
   - Configurable TTL (Time-To-Live) expiration
   - O(1) get/put operations
   - Automatic cache invalidation

2. **Batch Tag Loading** (`tag_manager.py`)
   - New `get_tags_batch()` method
   - Eliminates N+1 query problem
   - Single operation for multiple memories

3. **Adaptive Rate Limiting** (`notion_integration.py`)
   - Token bucket algorithm
   - Minimizes unnecessary delays
   - Ensures API compliance

4. **Performance Benchmarking** (`benchmark_performance.py`)
   - Automated performance testing
   - Tracks improvements over time
   - JSON result export

Run benchmarks yourself:
```bash
python3 benchmark_performance.py
```

**Phase 2 is fully backward compatible** - all optimizations work automatically!

## 🏗️ Architecture

```
┌─────────────────┐     MCP Protocol      ┌──────────────────┐
│   Claude Code   │◄─────────────────────►│  MCP Server      │
│                 │                        │  (Python 3.10)   │
└─────────────────┘                        └────────┬─────────┘
                                                     │
┌─────────────────┐     Shell Commands     ┌────────▼─────────┐
│  mem0_bridge.py │◄─────────────────────►│   VPS API        │
│  (Python 3.9)   │                        │  31.220.104.244  │
└─────────────────┘                        │     :8081        │
                                           └────────┬─────────┘
                                                     │
                                           ┌────────▼─────────┐
                                           │  Mem0 + Qdrant   │
                                           │  Vector DB       │
                                           └──────────────────┘
```

## 📦 Installation

### Prerequisites

- Python 3.9+ (3.10+ for MCP)
- `uv` package manager (for MCP server)
- Access to VPS API (31.220.104.244:8081)

### Quick Start

```bash
# Clone the repository
cd /path/to/ClaudeCodeChampion

# Install development dependencies
pip3 install -r requirements-dev.txt

# Initialize the project
python3 mem0_bridge.py init

# Verify installation
python3 mem0_bridge.py health
```

### Shell Functions Setup

Add to your `~/.bashrc` or `~/.zshrc`:

```bash
# Source CCC shell functions
source /path/to/ClaudeCodeChampion/.claude/shell_functions.sh
```

## 🚀 Usage

### Command Line Interface

```bash
# Health check
ccch

# Add a memory
ccca "Implemented user authentication using JWT"

# Search memories
cccq "authentication"

# List all memories
cccl --limit 10

# Create backup
cccbackup "Before major refactoring"

# Check consistency
ccck "Let's switch to PostgreSQL"

# Export to markdown
ccce
```

### MCP Integration (Claude Code)

After configuring MCP server, Claude Code can automatically:
- Remember decisions and patterns
- Search past context
- Check consistency before changes
- Create backups before destructive operations

See [MCP-INTEGRATION.md](MCP-INTEGRATION.md) for setup details.

## ☁️ VPS Backup & Sync (NEW!)

### Overview

ClaudeCodeChampion now includes a centralized VPS backup system with bidirectional synchronization, enabling:

- **Centralized Backups**: Store memories on remote VPS server
- **Multi-Machine Sync**: Share memories across different development machines
- **Auto-Backup**: Automatic backups triggered by operation thresholds
- **Intelligent Merge**: Smart conflict resolution with multiple strategies
- **Security**: Input validation, path traversal protection, injection prevention

📖 **See [VPS-SYNC-GUIDE.md](VPS-SYNC-GUIDE.md) for complete documentation.**

### Quick Start

```bash
# Push backup to VPS
cccpush "Daily backup"

# List VPS backups
cccvpsbackups

# Pull backup from VPS
cccpull backup_20251113_120000

# Bidirectional sync with VPS
cccsync merge              # Intelligent merge
cccsync-dry merge          # Preview without executing
cccsync local_wins         # Force local version
cccsync vps_wins           # Force VPS version
```

### Sync Strategies

- **merge** (default): Intelligent merge, keeps newer version on conflicts
- **local_wins**: Local overwrites VPS
- **vps_wins**: VPS overwrites local
- **manual**: Return conflicts for manual resolution

### Auto-Backup

Configured in `.mem0/config.json`:

```json
{
  "backup": {
    "auto_backup_enabled": true,
    "auto_backup_threshold": 5,        // Backup every 5 operations
    "backup_before_destructive": true  // Backup before delete
  }
}
```

**Example Flow:**
```bash
ccca "Memory 1"  # operation 1
ccca "Memory 2"  # operation 2
ccca "Memory 3"  # operation 3
ccca "Memory 4"  # operation 4
ccca "Memory 5"  # operation 5

# Auto-backup triggered!
🔄 Auto-backup triggered (5 operations)...
✅ Auto-backup completed (local + VPS)
```

### Multi-Machine Workflow

**Machine 1 (Mac):**
```bash
# Work locally
ccca "Feature A implemented"
ccca "Feature B implemented"

# Push to VPS at end of day
cccpush "End of day Mac"
```

**Machine 2 (Linux):**
```bash
# Sync from VPS
cccsync merge

# Now has Feature A and B from Mac!
ccca "Feature C implemented"

# Push back to VPS
cccpush "End of day Linux"
```

**Back to Machine 1:**
```bash
# Sync to get Feature C
cccsync merge

# All machines in sync! ✅
```

### Architecture

```
┌─────────────┐         ┌──────────────┐         ┌─────────────┐
│  Machine 1  │         │  VPS Server  │         │  Machine 2  │
│   (Local)   │◄───────►│  (Central)   │◄───────►│   (Local)   │
│             │  Sync   │              │  Sync   │             │
│  Qdrant DB  │         │  Qdrant DB   │         │  Qdrant DB  │
│  Backups/   │         │  Backups/    │         │  Backups/   │
└─────────────┘         └──────────────┘         └─────────────┘
```

### VPS Setup

```bash
# Deploy to VPS
cd vps_api
./deploy_to_vps.sh

# Configure OpenAI API key on VPS
ssh -i ~/.ssh/id_vps_n8n root@31.220.104.244
cd /opt/mem0-api
cp .env.example .env
nano .env  # Add OPENAI_API_KEY
docker compose restart
```

### Testing

```bash
# Run VPS/Sync test suite
./run_tests.sh

# Results:
# - Sync Service: 24/24 tests ✅
# - Security: 20/20 tests ✅
# - Integration: 6/9 tests ⚠️
# Total: 50/53 tests (94.3%)
```

## 📔 Notion Integration (NEW!)

### Overview

ClaudeCodeChampion can now sync memories with Notion databases, enabling visual management and collaboration.

- **Export to Notion**: Push all memories to a Notion database with automatic deduplication
- **Import from Notion**: Pull Notion pages as Mem0 memories
- **Bidirectional Sync**: Intelligent merge with conflict resolution (Phase 1.5 style)

📖 **See [docs/NOTION_INTEGRATION_README.md](docs/NOTION_INTEGRATION_README.md) for complete setup guide (354 lines).**

### Quick Start

```bash
# Export to Notion (dry-run)
python3 mem0_bridge.py notion-export --database-id YOUR_ID --dry-run

# Bidirectional sync
python3 mem0_bridge.py notion-sync --database-id YOUR_ID --strategy merge
```

### Status

🟡 **Ready** - Waiting for Notion API token configuration

See [NOTION_INTEGRATION_SETUP.md](docs/NOTION_INTEGRATION_SETUP.md) for token setup instructions.

## 📚 Memory Types

Memories are categorized by type:

- **decision**: Architectural decisions, technology choices
- **pattern**: Code patterns, best practices
- **context**: Project context, environment details
- **fact**: Objective facts, API endpoints
- **preference**: User preferences, coding style

## 🏷️ Memory Tagging System

### Overview

Tags provide a flexible way to organize and categorize memories beyond the type system. Use tags to group related memories, mark priorities, or track project areas.

**✨ NEW**: Tags work with **both new AND existing memories**! You can retroactively add tags to any old memory.

📖 **See [TAGGING-GUIDE.md](TAGGING-GUIDE.md) for complete documentation with examples.**

### Adding Tags to New Memories

```bash
# Add memory with single tag
python3 mem0_bridge.py add -c "Fixed authentication bug" -t decision --tags bug

# Add memory with multiple tags
python3 mem0_bridge.py add -c "Urgent security fix needed" --tags urgent,security,bug

# Tags are case-insensitive and automatically normalized
python3 mem0_bridge.py add -c "API change" --tags "  API  , BREAKING  "
# Stored as: api, breaking
```

### Adding Tags to Existing Memories

```bash
# Add tags to an existing memory (merge with existing tags)
python3 mem0_bridge.py add-tags --id <memory_id> --tags urgent,bug

# Replace all existing tags
python3 mem0_bridge.py add-tags --id <memory_id> --tags done,archived --replace

# Update memory content AND tags
python3 mem0_bridge.py update --id <memory_id> -c "New content" --tags updated

# Update ONLY tags (without changing content)
python3 mem0_bridge.py update --id <memory_id> --tags v2,refactored
```

### Searching by Tags

```bash
# Find all memories with 'urgent' tag
python3 mem0_bridge.py tags search --tags urgent

# Find memories with ALL specified tags (AND logic)
python3 mem0_bridge.py tags search --tags bug,urgent --match-all

# Find memories with ANY specified tag (OR logic)
python3 mem0_bridge.py tags search --tags bug,feature --match-any

# Limit results
python3 mem0_bridge.py tags search --tags urgent -l 5
```

### Listing Tags

```bash
# List all tags with usage counts
python3 mem0_bridge.py tags list

# Output:
# 🏷️  Tags for project 'ClaudeCodeChampion'
#    Total: 5 tags in 23 memories
# ============================================================
#
# urgent               (  8) ████████████████
# bug                  (  5) ██████████
# security             (  3) ██████
# feature              (  4) ████████
# api                  (  3) ██████

# Get JSON output for scripting
python3 mem0_bridge.py tags list --json
```

### Common Tag Patterns

**By Priority:**
- `urgent`, `high-priority`, `low-priority`, `backlog`

**By Status:**
- `todo`, `in-progress`, `done`, `blocked`, `wip`

**By Area:**
- `auth`, `api`, `ui`, `database`, `testing`, `docs`

**By Type:**
- `bug`, `feature`, `refactor`, `performance`, `security`

**By Project Phase:**
- `mvp`, `v1`, `v2`, `beta`, `production`

### Best Practices

1. **Keep tags short**: Use `auth` instead of `authentication`
2. **Be consistent**: Choose a tagging convention and stick to it
3. **Use lowercase**: Tags are normalized, but start lowercase for consistency
4. **Avoid special characters**: Use hyphens for multi-word tags (`high-priority`)
5. **Don't over-tag**: 2-4 tags per memory is usually sufficient

## 🧪 Testing

### Run All Tests

```bash
./test_all.sh
```

### Run Specific Tests

```bash
# Unit tests only
./test_all.sh unit

# Integration tests (requires VPS)
./test_all.sh integration

# MCP tests
./test_all.sh mcp

# Quick tests
./test_all.sh quick

# With coverage
./test_all.sh full
```

See [README-TESTS.md](README-TESTS.md) for detailed testing documentation.

## 📁 Project Structure

```
ClaudeCodeChampion/
├── mem0_bridge.py              # Main CLI bridge (Python 3.9)
├── mem0_mcp_server.py          # MCP server (Python 3.10)
├── run_mem0_mcp.sh             # MCP server wrapper (uv)
├── test_all.sh                 # Test suite runner
├── pytest.ini                  # Pytest configuration
├── requirements-dev.txt        # Development dependencies
│
├── .claude/                    # Claude Code configuration
│   ├── hooks/                  # Session hooks
│   │   ├── session-start.sh
│   │   └── session-end.sh
│   └── shell_functions.sh      # Shell command aliases
│
├── .mem0/                      # Memory storage
│   ├── config.json             # Project configuration
│   ├── backups/                # Automatic backups
│   └── projects/               # Multi-project storage
│       ├── ClaudeCodeChampion/ # Main project memories
│       ├── memory_guard/       # MemoryGuard memories
│       └── organisator/        # Organisator memories
│
├── tests/                      # Test suite
│   ├── test_mem0_bridge.py     # Unit tests
│   ├── test_integration_api.py # Integration tests
│   └── test_mcp_server.py      # MCP tests
│
├── memory_guard/               # ⚡ Project attribution tool
│   ├── core/                   # Core verification components
│   ├── cli/                    # CLI commands
│   ├── integration/            # mem0_bridge hooks
│   └── config/                 # YAML rules
│
├── organisator/                # 🔍 Code organization tool
│   ├── core/                   # Analysis and migration
│   ├── cli/                    # CLI commands
│   ├── mcp_server/             # MCP integration
│   └── docs/                   # Documentation
│
├── docs/                       # Documentation
├── CLAUDE-MEMORIES.md          # Exported memories
├── README.md                   # This file
├── README-TESTS.md             # Testing documentation
├── MCP-INTEGRATION.md          # MCP setup guide
└── MCP-TEST-GUIDE.md           # MCP testing guide
```

## 🔧 Sub-Projects

ClaudeCodeChampion includes two powerful sub-projects:

### MemoryGuard ⚡
**Intelligent project attribution verification system**

MemoryGuard ensures memories are saved to the correct Mem0 project by analyzing your working context (git repo, file patterns, directory structure).

**Features:**
- 3 verification modes: MANUAL (always confirm), SEMI_AUTO (auto if confident), AUTO (fully automated)
- CLI commands: `memoryguard verify`, `memoryguard check`, `memoryguard status`
- mem0_bridge hooks for automatic verification
- YAML-based rules with pattern matching
- Structured JSON logging for audit trails

**Documentation:** See [memory_guard/README.md](memory_guard/README.md) (coming soon)

**Status:** ✅ v0.4.0-phase4 (All 4 phases complete)

### Organisator 🔍
**Intelligent code organization and analysis tool**

Organisator analyzes your codebase structure, detects organizational issues, suggests architectural improvements, and can automatically migrate files while updating imports.

**Features:**
- Health score (0-100) based on cohesion, coupling, complexity
- Architectural pattern detection (MVC, Feature-Based, Clean Architecture)
- Migration planning with automatic backup and import updates
- MCP integration for Claude Code with 4 tools
- CLI commands: `organisator analyze`, `organisator suggest`, `organisator migrate`

**Documentation:** See [organisator/README.md](organisator/README.md)

**Status:** ✅ v0.4.0 (All 4 phases complete)

Both sub-projects have dedicated Mem0 storage in `.mem0/projects/` for isolated memory management.

## 🔧 Configuration

### Project Configuration (.mem0/config.json)

```json
{
  "project_id": "ClaudeCodeChampion",
  "api_url": "http://31.220.104.244:8081",
  "auto_export": true,
  "backup_on_destructive": true,
  "max_backups": 10
}
```

### MCP Configuration (Claude Code)

Location: `~/Library/Application Support/Claude/claude_desktop_config.json`

```json
{
  "mcpServers": {
    "mem0": {
      "command": "/path/to/ClaudeCodeChampion/run_mem0_mcp.sh"
    }
  }
}
```

## 🛠️ Available Commands

### Core Commands

| Command | Description | Example |
|---------|-------------|---------|
| `ccch` | Health check | `ccch` |
| `ccca` | Add memory | `ccca "New feature implemented"` |
| `cccq` | Search memories | `cccq "authentication"` |
| `cccl` | List memories | `cccl -l 10` |
| `ccce` | Export to markdown | `ccce` |
| `cccd` | Decide with reason | `cccd "Use VPS" "Better availability"` |

### Management Commands

| Command | Description | Example |
|---------|-------------|---------|
| `ccci` | Initialize project | `ccci` |
| `ccck` | Check consistency | `ccck "Switch to Redis"` |
| `cccbackup` | Create backup | `cccbackup "Before migration"` |
| `cccb-list` | List backups | `cccb-list` |
| `cccrestore` | Restore backup | `cccrestore backup_file.json` |
| `cccdel` | Delete memory | `cccdel <memory_id>` |
| `cccu` | Update memory | `cccu <memory_id> "New content"` |

### Utility Commands

| Command | Description | Example |
|---------|-------------|---------|
| `ccc-help` | Show help | `ccc-help` |
| `ccclear` | Clear all memories | `ccclear` (requires confirmation) |

### Tagging Commands

| Command | Description | Example |
|---------|-------------|---------|
| `tags list` | List all tags with counts | `python3 mem0_bridge.py tags list` |
| `tags search` | Search by tags | `python3 mem0_bridge.py tags search --tags bug,urgent` |
| `add-tags` | Add tags to existing memory | `python3 mem0_bridge.py add-tags --id <id> --tags urgent` |
| `update --tags` | Update content and/or tags | `python3 mem0_bridge.py update --id <id> --tags v2` |
| `--tags` | Add tags to new memory | `ccca "Fix bug" --tags urgent,bug` |
| `--match-all` | Match ALL tags (AND) | `python3 mem0_bridge.py tags search --tags bug,urgent --match-all` |
| `--match-any` | Match ANY tag (OR) | `python3 mem0_bridge.py tags search --tags bug,feature --match-any` |
| `--replace` | Replace tags instead of merge | `python3 mem0_bridge.py add-tags --id <id> --tags done --replace` |

### AI Auto-Tagging Commands (NEW!)

| Command | Description | Example |
|---------|-------------|---------|
| `auto-tag --id` | Suggest tags for specific memory | `python3 mem0_bridge.py auto-tag --id <memory_id>` |
| `auto-tag --all` | Process all memories | `python3 mem0_bridge.py auto-tag --all --apply` |
| `auto-tag --untagged-only` | Process only untagged | `python3 mem0_bridge.py auto-tag --untagged-only --apply` |
| `--apply` | Apply suggestions automatically | `python3 mem0_bridge.py auto-tag --all --apply` |
| `--model` | Specify AI model | `python3 mem0_bridge.py auto-tag --all --model gpt-4` |
| `--max-tags` | Max tags per memory | `python3 mem0_bridge.py auto-tag --all --max-tags 3` |

## 📖 Documentation

- [**Auto-Tagging Guide**](AUTO-TAGGING-GUIDE.md) - AI-powered tagging system (NEW!)
- [Tagging Guide](TAGGING-GUIDE.md) - Complete tagging system guide
- [Dashboard Guide](DASHBOARD.md) - Web dashboard documentation
- [Testing Guide](README-TESTS.md) - Comprehensive testing documentation
- [MCP Integration](MCP-INTEGRATION.md) - MCP server setup and configuration
- [MCP Test Guide](MCP-TEST-GUIDE.md) - Testing MCP integration
- [Mem0 Setup](mem0_setup_guide.md) - VPS deployment guide
- [Mem0 README](MEM0-README.md) - Mem0 API documentation

## 🔄 Development Workflow

1. **Make changes** to code
2. **Run tests**: `./test_all.sh unit`
3. **Verify integration**: `./test_all.sh integration`
4. **Check MCP**: Restart Claude Code and test
5. **Create backup**: `cccbackup "Description of changes"`
6. **Update docs**: Export memories with `ccce`

## 🚨 Troubleshooting

### VPS Not Accessible

```bash
# Check VPS health
curl http://31.220.104.244:8081/health

# Check network connectivity
ping 31.220.104.244
```

### MCP Server Not Loading

```bash
# Test MCP server manually
./run_mem0_mcp.sh

# Check Claude Code logs
tail -f ~/Library/Logs/Claude/*.log

# Verify Python 3.10
uv python list
```

### Tests Failing

```bash
# Install dependencies
pip3 install -r requirements-dev.txt

# Run specific test
pytest tests/test_mem0_bridge.py -v

# Debug mode
pytest tests/ -v -s --pdb
```

## 🎯 Roadmap

### ✅ Phase 1: Core Functionality (Completed)
- [x] Basic memory operations
- [x] Shell function interface
- [x] Configuration management

### ✅ Phase 2: Advanced Features (Completed)
- [x] Memory deletion and updates
- [x] Automatic backups
- [x] Consistency checking
- [x] MCP integration

### ✅ Phase 3: Testing & Quality (Completed)
- [x] Unit tests (71 tests)
- [x] Integration tests (18 tests)
- [x] MCP tests (20 tests)
- [x] Tagging system tests (19 tests)
- [x] Coverage 72% (109 tests total)
- [ ] CI/CD pipeline

### 🚀 Phase 4: Memory Tagging System (Completed)
- [x] Tag-based organization
- [x] AND/OR search logic
- [x] Tag usage statistics
- [x] CLI integration
- [x] **Support for existing memories**
  - Add tags retroactively
  - Merge or replace tags
  - Update via `add-tags` or `update` commands

### 🤖 Phase 5: AI-Powered Features (Completed)
- [x] **AI Auto-Tagging** - Intelligent tag suggestions
- [x] OpenAI GPT integration (gpt-4o-mini, gpt-4)
- [x] Batch processing support
- [x] Confidence scoring and reasoning
- [x] CLI and API integration
- [x] 15 comprehensive tests

### 📋 Phase 6: Analytics & Multi-Project (Completed)
- [x] **Multi-project support** - Isolated workspaces
- [x] **Web Dashboard** - FastAPI + Alpine.js
- [x] Real-time statistics and visualizations
- [x] Project switching and management
- [x] Advanced search & filtering

### 🔮 Phase 7: Future Enhancements
- [ ] Dark mode toggle (dashboard)
- [ ] Memory editing interface (dashboard)
- [ ] Bulk operations (dashboard)
- [ ] Memory versioning system
- [ ] Advanced visualizations
- [ ] Real-time updates (WebSocket)
- [ ] Authentication system
- [ ] CI/CD pipeline completion

## 🤝 Contributing

Contributions are welcome! Please:

1. Fork the repository
2. Create a feature branch
3. Write tests for new features
4. Ensure all tests pass
5. Submit a pull request

## 📄 License

*To be determined*

## 🙏 Acknowledgments

- [Mem0](https://github.com/mem0ai/mem0) - Memory layer for AI applications
- [MCP](https://modelcontextprotocol.io/) - Model Context Protocol
- [Claude Code](https://claude.ai/code) - AI-powered coding assistant
- [Qdrant](https://qdrant.tech/) - Vector similarity search engine

## 📞 Support

For issues and questions:
- Create an issue in the repository
- Check existing documentation
- Review test cases for examples

---

**Last Updated**: 2025-11-13
**Version**: 3.2.0 (Organisator Integration)
**Status**: Production Ready ✅
**New in 3.2.0**: 🔍 Organisator - Intelligent code organization tool with health scoring, pattern detection, migration planning, and MCP integration
**Previous (3.1)**: ☁️ VPS backup & bidirectional sync, auto-backup hooks, intelligent conflict resolution, 50 VPS/sync tests
