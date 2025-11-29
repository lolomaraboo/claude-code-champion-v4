# VPS Backup & Sync Guide

Complete guide for the VPS Backup and Bidirectional Synchronization system in ClaudeCodeChampion.

## Table of Contents

- [Overview](#overview)
- [Architecture](#architecture)
- [Quick Start](#quick-start)
- [Configuration](#configuration)
- [VPS Backup](#vps-backup)
- [Bidirectional Sync](#bidirectional-sync)
- [Auto-Backup](#auto-backup)
- [Security](#security)
- [Troubleshooting](#troubleshooting)
- [API Reference](#api-reference)

---

## Overview

The VPS Backup & Sync system provides:

- **Centralized Backup**: Store memories on a remote VPS server
- **Bidirectional Sync**: Intelligent merge between local and VPS memories
- **Auto-Backup**: Automatic backups triggered by operation thresholds
- **Conflict Resolution**: Multiple strategies for handling conflicts
- **Security**: Input validation, path traversal protection, injection prevention

### Key Features

✅ **Content-based Deduplication**: SHA256 hashing eliminates duplicates
✅ **Timestamp-based Conflict Resolution**: Keep the most recent version
✅ **Multiple Sync Strategies**: merge, local_wins, vps_wins, manual
✅ **Auto-Backup Hooks**: Triggered after N operations or before destructive actions
✅ **Multi-Machine Support**: Sync memories across multiple development machines

---

## Architecture

```
┌─────────────┐         ┌──────────────┐         ┌─────────────┐
│  Machine 1  │         │  VPS Server  │         │  Machine 2  │
│   (Local)   │◄───────►│  (Central)   │◄───────►│   (Local)   │
│             │  Sync   │              │  Sync   │             │
│  Qdrant DB  │         │  Qdrant DB   │         │  Qdrant DB  │
│  Backups/   │         │  Backups/    │         │  Backups/   │
└─────────────┘         └──────────────┘         └─────────────┘
```

### Components

1. **Local Bridge** (`mem0_bridge.py`)
   - Manages local Mem0 instance
   - Communicates with VPS API
   - Executes sync operations

2. **VPS API** (`vps_api/main.py`)
   - FastAPI server
   - Mem0 + Qdrant + OpenAI
   - Backup & sync endpoints

3. **Sync Service** (`vps_api/services/sync_service.py`)
   - Intelligent merge logic
   - Conflict detection
   - Strategy-based resolution

---

## Quick Start

### 1. VPS Setup

**Prerequisites:**
- VPS with Docker installed
- OpenAI API key
- SSH access

**Deploy to VPS:**

```bash
# From local machine
cd vps_api
./deploy_to_vps.sh
```

**Configure VPS:**

```bash
# SSH into VPS
ssh -i ~/.ssh/id_vps_n8n root@31.220.104.244

# Navigate to API directory
cd /opt/mem0-api

# Create .env file
cp .env.example .env
nano .env

# Add your OpenAI API key:
OPENAI_API_KEY=sk-your-key-here

# Restart services
docker compose restart
```

### 2. Local Configuration

**Create/Edit `.mem0/config.json`:**

```json
{
  "backup": {
    "auto_backup_enabled": true,
    "auto_backup_threshold": 5,
    "backup_before_destructive": true
  },
  "sync": {
    "auto_sync_enabled": false,
    "default_strategy": "merge"
  },
  "vps": {
    "enabled": true,
    "url": "http://31.220.104.244:8081"
  }
}
```

### 3. Test Connection

```bash
# Health check
python3 mem0_bridge.py health

# Or using shell function
source .claude/shell_functions.sh
ccch
```

---

## Configuration

### Config File: `.mem0/config.json`

```json
{
  "version": "3.0.0",
  "backup": {
    "auto_backup_enabled": true,           // Enable auto-backup
    "auto_backup_threshold": 5,            // Backup after N operations
    "auto_backup_interval_minutes": 60,    // Time-based backup (future)
    "keep_local_backups": 10,              // Local retention count
    "keep_vps_backups": 30,                // VPS retention count
    "backup_before_destructive": true      // Backup before delete
  },
  "sync": {
    "auto_sync_enabled": false,            // Auto-sync (future)
    "default_strategy": "merge",           // merge|local_wins|vps_wins|manual
    "sync_on_startup": false,              // Sync on init (future)
    "sync_interval_minutes": 120,          // Auto-sync interval (future)
    "conflict_resolution": "timestamp"     // timestamp|manual
  },
  "vps": {
    "enabled": true,                       // Enable VPS features
    "url": "http://31.220.104.244:8081",   // VPS API URL
    "health_check_on_startup": true,       // Health check on init
    "timeout_seconds": 30                  // Request timeout
  },
  "advanced": {
    "memory_limit": 10000,                 // Max memories per project
    "debug_mode": false,                   // Enable debug logging
    "log_level": "INFO"                    // INFO|DEBUG|WARNING|ERROR
  }
}
```

### Sync Metadata: `.mem0/sync_metadata.json`

Automatically managed by the system:

```json
{
  "last_sync": "2025-11-13T02:00:00",
  "last_backup_vps": "2025-11-13T01:30:00",
  "last_backup_local": "2025-11-13T01:30:00",
  "operations_since_last_backup": 3,
  "total_syncs": 15,
  "total_backups_vps": 8,
  "total_backups_local": 12,
  "conflicts_resolved": 2,
  "machine_id": null
}
```

---

## VPS Backup

### Push Backup to VPS

**Command:**
```bash
python3 mem0_bridge.py vps-push --reason "Daily backup"

# Or using shell function
cccpush "Daily backup"
```

**What Happens:**
1. Retrieves all local memories
2. Creates backup JSON with metadata
3. Sends to VPS `/api/backup/{user_id}`
4. VPS stores in `/opt/mem0-api/backups/{user_id}/backup_{timestamp}.json`
5. VPS auto-cleans old backups (keeps last 30)

### List VPS Backups

```bash
python3 mem0_bridge.py vps-backups

# Or
cccvpsbackups
```

**Output:**
```
☁️  VPS Backups for ClaudeCodeChampion

📦 backup_20251113_015717
   📅 2025-11-13 01:57:17
   📊 0 memories | 156 bytes
   💬 Test deployment - first VPS backup

📦 backup_20251112_180000
   📅 2025-11-12 18:00:00
   📊 45 memories | 12.4 KB
   💬 Before major refactoring
```

### Pull Backup from VPS

```bash
python3 mem0_bridge.py vps-pull --backup-file backup_20251113_015717

# Or
cccpull backup_20251113_015717
```

**Options:**
- Downloads backup from VPS
- Optionally saves to local `.mem0/backups/`
- Does NOT restore automatically (use `restore` command separately)

### Delete VPS Backup

```bash
python3 mem0_bridge.py vps-delete --backup-file backup_20251113_015717

# Or
cccvpsdel backup_20251113_015717
```

### Compare Local vs VPS Backups

```bash
python3 mem0_bridge.py vps-compare

# Or
cccvpscmp
```

**Output:**
```
📊 Backup Comparison
====================================
Local backups: 5
VPS backups: 3
Sync status: OUT_OF_SYNC

📥 Only on local (2):
   - backup_20251113_020000
   - backup_20251113_010000

☁️  Only on VPS (0):

✅ In both (3)
```

---

## Bidirectional Sync

### How Sync Works

```
┌──────────────────────────────────────────────────────────┐
│                    Sync Workflow                         │
└──────────────────────────────────────────────────────────┘

1. Local gets all memories (A, B, C)
2. Local sends to VPS /sync endpoint
3. VPS gets its memories (B, C, D)
4. VPS computes sync plan:
   - Hash each memory (SHA256 of content)
   - Detect differences:
     * Only local: A
     * Only VPS: D
     * In both: B, C
   - Check timestamps for B, C
   - Apply strategy (merge/local_wins/vps_wins)
5. VPS executes VPS-side actions:
   - Add A to VPS
   - Update B or C if needed
6. VPS returns local-side actions:
   - Add D to local
7. Local executes local-side actions
8. Sync complete!
```

### Sync Strategies

**1. MERGE (Intelligent, Default)**

```bash
python3 mem0_bridge.py vps-sync --strategy merge

# Or
cccsync merge
```

**Behavior:**
- ✅ Add local-only memories to VPS
- ✅ Add VPS-only memories to local
- ✅ For common memories: compare timestamps, keep newer version
- ✅ Identical memories: keep unchanged

**Use Case:** Regular syncing across machines

---

**2. LOCAL_WINS (Force Local)**

```bash
python3 mem0_bridge.py vps-sync --strategy local_wins

# Or
cccsync local_wins
```

**Behavior:**
- ✅ Add local-only memories to VPS
- ✅ Overwrite VPS versions with local versions
- ⚠️  VPS-only memories are NOT pulled to local

**Use Case:** After major local changes, force VPS to match local state

---

**3. VPS_WINS (Force VPS)**

```bash
python3 mem0_bridge.py vps-sync --strategy vps_wins

# Or
cccsync vps_wins
```

**Behavior:**
- ✅ Add VPS-only memories to local
- ✅ Overwrite local versions with VPS versions
- ⚠️  Local-only memories are NOT pushed to VPS

**Use Case:** After VPS changes, force local to match VPS state

---

**4. MANUAL (Detect Only)**

```bash
python3 mem0_bridge.py vps-sync --strategy manual
```

**Behavior:**
- ✅ Add unique memories (local-only, VPS-only)
- ⚠️  Common memories with differences are returned as conflicts
- 📋 User must manually resolve conflicts

**Use Case:** Review conflicts before automatic resolution

---

### Dry Run (Preview Changes)

```bash
# Preview what would be synced without executing
python3 mem0_bridge.py vps-sync --strategy merge --dry-run

# Or
cccsync-dry merge
```

**Output:**
```
📊 Local memories: 10

📈 Sync Summary:
   Strategy: merge
   Local count: 10
   VPS count: 8
   Only local: 3
   Only VPS: 1
   In both: 7

✅ VPS Actions Executed:
   Added to VPS: 0
   Updated on VPS: 0
   Kept unchanged: 0

🔄 Local Actions Required:
   To add locally: 1
   To update locally: 0

🔍 Dry run - no local actions executed
```

---

## Auto-Backup

### How Auto-Backup Works

Auto-backup triggers automatically based on:
1. **Operation Count**: After N add/update/delete operations
2. **Destructive Actions**: Before delete operations

### Configuration

```json
{
  "backup": {
    "auto_backup_enabled": true,
    "auto_backup_threshold": 5,
    "backup_before_destructive": true
  }
}
```

### Example Flow

```bash
# Start with 0 operations
ccca "Memory 1"  # operations_since_last_backup: 1
ccca "Memory 2"  # operations_since_last_backup: 2
ccca "Memory 3"  # operations_since_last_backup: 3
ccca "Memory 4"  # operations_since_last_backup: 4
ccca "Memory 5"  # operations_since_last_backup: 5

# Threshold reached!
🔄 Auto-backup triggered (5 operations)...
💾 Creating backup...
✅ Auto-backup completed (local + VPS)
# Counter reset to 0
```

### Backup Before Delete

When `backup_before_destructive: true`:

```bash
cccdel mem_id_123

# Output:
💾 Creating backup: Before deleting memory mem_id_1
✅ Backup created: backup_20251113_120000
🗑️  Deleting memory mem_id_123...
✅ Memory deleted
```

---

## Security

### Input Validation

All user inputs are validated:

**User ID / Project ID:**
- Alphanumeric, underscore, hyphen only
- Max length: 100 characters
- No path traversal (`../`, `/`, `\`)
- No special characters (`;`, `&&`, `|`, `` ` ``, `$()`)

**Backup ID:**
- Must match format: `backup_YYYYMMDD_HHMMSS`
- No path traversal
- No special characters

### Path Traversal Protection

```python
# ❌ Rejected
validate_user_id("../../../etc/passwd")
validate_user_id("/root/secrets")

# ✅ Accepted
validate_user_id("MyProject")
validate_user_id("Project_123-v2")
```

### Injection Prevention

All inputs are sanitized to prevent:
- SQL Injection: `'; DROP TABLE--`
- Command Injection: `; rm -rf /`
- XSS: `<script>alert(1)</script>`

### Safe Path Construction

```python
# VPS enforces base directory
base = Path('/opt/mem0-api/backups')
user_path = get_safe_path(base, 'Project')
# Result: /opt/mem0-api/backups/Project

# Attempt to escape is rejected
get_safe_path(base, '../../../etc')
# Raises HTTPException(400, "Path traversal not allowed")
```

---

## Troubleshooting

### VPS Connection Failed

**Symptom:**
```
❌ Error: Cannot connect to VPS
```

**Solutions:**
1. Check VPS is running:
   ```bash
   ssh -i ~/.ssh/id_vps_n8n root@31.220.104.244
   docker compose ps
   ```

2. Check firewall/network:
   ```bash
   curl http://31.220.104.244:8081/health
   ```

3. Check VPS logs:
   ```bash
   ssh -i ~/.ssh/id_vps_n8n root@31.220.104.244
   cd /opt/mem0-api
   docker compose logs -f mem0-api
   ```

---

### OpenAI API Key Error

**Symptom:**
```
ERROR: Error code: 401 - You didn't provide an API key
```

**Solution:**
```bash
# SSH to VPS
ssh -i ~/.ssh/id_vps_n8n root@31.220.104.244

# Edit .env
cd /opt/mem0-api
nano .env

# Add:
OPENAI_API_KEY=sk-your-actual-key

# Restart
docker compose restart
```

---

### Sync Conflicts

**Symptom:**
```
⚠️  Conflicts detected: 3
```

**Solutions:**

1. **Review conflicts** (manual strategy):
   ```bash
   python3 mem0_bridge.py vps-sync --strategy manual
   ```

2. **Force local version**:
   ```bash
   python3 mem0_bridge.py vps-sync --strategy local_wins
   ```

3. **Force VPS version**:
   ```bash
   python3 mem0_bridge.py vps-sync --strategy vps_wins
   ```

4. **Merge intelligently** (keep newer):
   ```bash
   python3 mem0_bridge.py vps-sync --strategy merge
   ```

---

### Backup Not Found

**Symptom:**
```
❌ Backup not found: backup_20251113_015717
```

**Solutions:**

1. List available backups:
   ```bash
   cccvpsbackups
   ```

2. Check backup ID format:
   ```
   ✅ Correct: backup_20251113_015717
   ❌ Wrong: backup_20251113_015717.json (no .json)
   ❌ Wrong: backup-20251113-015717 (use underscore)
   ```

---

## API Reference

### VPS Endpoints

**Base URL:** `http://31.220.104.244:8081`

#### Health Check

```http
GET /health
```

**Response:**
```json
{
  "status": "healthy",
  "version": "2.0.0",
  "llm_provider": "openai",
  "llm_model": "gpt-4o-mini",
  "vector_store": "qdrant (qdrant:6333)",
  "backup_enabled": true,
  "backup_root": "/opt/mem0-api/backups"
}
```

---

#### Create Backup

```http
POST /api/backup/{user_id}
Content-Type: application/json

{
  "reason": "Daily backup"
}
```

**Response:**
```json
{
  "success": true,
  "backup_id": "backup_20251113_120000",
  "timestamp": "2025-11-13T12:00:00",
  "count": 45,
  "size_bytes": 12543,
  "message": "Backup created successfully"
}
```

---

#### List Backups

```http
GET /api/backups/{user_id}
```

**Response:**
```json
{
  "success": true,
  "user_id": "ClaudeCodeChampion",
  "backups": [
    {
      "backup_id": "backup_20251113_120000",
      "user_id": "ClaudeCodeChampion",
      "timestamp": "2025-11-13T12:00:00",
      "reason": "Daily backup",
      "count": 45,
      "size_bytes": 12543,
      "file_path": "/opt/mem0-api/backups/ClaudeCodeChampion/backup_20251113_120000.json"
    }
  ],
  "total": 1
}
```

---

#### Download Backup

```http
GET /api/backup/{user_id}/{backup_id}
```

**Response:**
```json
{
  "success": true,
  "backup_id": "backup_20251113_120000",
  "data": {
    "user_id": "ClaudeCodeChampion",
    "timestamp": "2025-11-13T12:00:00",
    "reason": "Daily backup",
    "count": 45,
    "memories": [...]
  }
}
```

---

#### Delete Backup

```http
DELETE /api/backup/{user_id}/{backup_id}
```

**Response:**
```json
{
  "success": true,
  "backup_id": "backup_20251113_120000",
  "message": "Backup deleted successfully"
}
```

---

#### Sync Memories

```http
POST /api/sync/{user_id}
Content-Type: application/json

{
  "local_memories": [...],
  "strategy": "merge"
}
```

**Response:**
```json
{
  "success": true,
  "strategy": "merge",
  "summary": {
    "local_count": 10,
    "vps_count": 8,
    "only_local": 3,
    "only_vps": 1,
    "in_both": 7
  },
  "actions_executed": {
    "added_to_vps": 3,
    "updated_on_vps": 0,
    "added_to_local": 1,
    "updated_on_local": 0
  },
  "actions_for_client": {
    "add_to_local": [...],
    "update_local": [...]
  },
  "conflicts": [],
  "message": "Sync complete with strategy 'merge'"
}
```

---

### Local CLI Commands

```bash
# VPS Backup Commands
python3 mem0_bridge.py vps-push --reason "Backup reason"
python3 mem0_bridge.py vps-pull --backup-file backup_20251113_120000
python3 mem0_bridge.py vps-backups
python3 mem0_bridge.py vps-delete --backup-file backup_20251113_120000
python3 mem0_bridge.py vps-compare

# Sync Commands
python3 mem0_bridge.py vps-sync --strategy merge
python3 mem0_bridge.py vps-sync --strategy merge --dry-run
python3 mem0_bridge.py vps-sync --strategy local_wins
python3 mem0_bridge.py vps-sync --strategy vps_wins
python3 mem0_bridge.py vps-sync --strategy manual
```

### Shell Functions

```bash
# Source shell functions
source .claude/shell_functions.sh

# VPS Backup
cccpush "Backup reason"
cccpull backup_20251113_120000
cccvpsbackups
cccvpsdel backup_20251113_120000
cccvpscmp

# Sync
cccsync merge
cccsync local_wins
cccsync vps_wins
cccsync-dry merge  # Dry run
```

---

## Advanced Topics

### Multi-Machine Sync Workflow

**Scenario:** Developer works on 2 machines (Mac + Linux)

**Day 1 - Mac:**
```bash
# Work on Mac
ccca "Feature A implemented"
ccca "Feature B implemented"

# Push to VPS at end of day
cccpush "End of day Mac"
```

**Day 2 - Linux:**
```bash
# Start on Linux
cccsync merge  # Pull changes from VPS

# Work on Linux
ccca "Feature C implemented"

# Push to VPS
cccpush "End of day Linux"
```

**Day 3 - Mac:**
```bash
# Back to Mac
cccsync merge  # Get Feature C from VPS

# All machines now in sync!
```

---

### Conflict Resolution Example

**Scenario:** Same memory edited on both machines

**Mac:** Updates memory "Auth flow uses JWT" → "Auth flow uses OAuth2"
**Linux:** Updates same memory "Auth flow uses JWT" → "Auth flow uses Passkeys"

**Sync:**
```bash
# On Mac
cccsync merge

# Output:
⚠️  Conflicts detected: 1
   - Auth flow... (Mac: OAuth2, Linux: Passkeys)
   Resolution: Mac version (newer timestamp)
```

**Strategies:**
- **merge**: Uses timestamp, keeps Mac version (newer)
- **local_wins**: Keeps Mac version (local)
- **vps_wins**: Keeps Linux version (already on VPS)
- **manual**: Returns conflict for manual review

---

## Best Practices

### 1. Regular Syncs

```bash
# At start of day
cccsync merge

# At end of day
cccpush "End of day backup"
```

### 2. Before Major Changes

```bash
# Create backup before refactoring
cccbackup "Before auth refactoring"
cccpush "Before auth refactoring"
```

### 3. Auto-Backup Configuration

For active development:
```json
{
  "backup": {
    "auto_backup_threshold": 5  // Backup every 5 operations
  }
}
```

For less active projects:
```json
{
  "backup": {
    "auto_backup_threshold": 20  // Less frequent backups
  }
}
```

### 4. Conflict Prevention

- Sync frequently to minimize conflicts
- Use descriptive reasons for backups
- Review conflicts with `--dry-run` before actual sync

---

## Testing

### Run Test Suite

```bash
# All tests
./run_tests.sh

# Specific test suites
python3 -m pytest tests/test_sync_service.py -v
python3 -m pytest tests/test_security.py -v
python3 -m pytest tests/test_integration.py -v
```

### Test Coverage

- **Sync Service**: 24/24 tests ✅
- **Security**: 20/20 tests ✅
- **Integration**: 6/9 tests ⚠️

Total: **50/53 tests (94.3%)**

---

## FAQ

### Q: What happens if VPS is down during auto-backup?

**A:** Auto-backup continues with local backup only. VPS backup will fail gracefully without blocking the operation.

### Q: Can I sync specific memories instead of all?

**A:** Not currently. The sync operation syncs all memories for the project. Use manual strategy to review before syncing.

### Q: How much disk space do backups use?

**A:** Each backup is a JSON file. Typical sizes:
- 10 memories: ~5 KB
- 100 memories: ~50 KB
- 1000 memories: ~500 KB

VPS auto-cleans old backups (keeps last 30).

### Q: Can I use a different VPS?

**A:** Yes! Update the VPS URL in `.mem0/config.json`:
```json
{
  "vps": {
    "url": "http://your-vps-ip:8081"
  }
}
```

### Q: Is my data encrypted?

**A:** Currently, data is transmitted over HTTP without encryption. For production, configure HTTPS on the VPS with a reverse proxy (nginx).

---

## Support

- **Issues**: https://github.com/anthropics/claude-code/issues
- **Documentation**: This guide + README.md
- **Tests**: Run `./run_tests.sh` for validation

---

**Version:** 3.0.0
**Last Updated:** 2025-11-13
**Author:** ClaudeCodeChampion Team
