# Mem0 Setup - Production-Ready Memory System

## 🎉 Installation Completed!

Mem0 is now running on your VPS with full production deployment.

## 📊 Architecture

```
┌─────────────────────────────┐
│   Your Mac (Local)          │
│   ├── mem0_bridge.py        │ ← CLI to interact with VPS
│   └── Claude Code           │
└──────────────┬──────────────┘
               │ HTTP
               ↓
┌─────────────────────────────┐
│   VPS (31.220.104.244)      │
│   ├── Nginx (reverse proxy) │ Port 8081
│   ├── Mem0 API (FastAPI)    │
│   ├── Qdrant (Vector DB)    │ Port 6333
│   └── Docker Compose        │
└─────────────────────────────┘
```

## 🔧 Services

### On VPS

**Location:** `/opt/mem0-api`

**Services:**
- `mem0-api` - FastAPI server (port 8081)
- `mem0-qdrant` - Vector database (port 6333)

**Configuration:**
- LLM: OpenAI (gpt-4o-mini)
- Embeddings: OpenAI (text-embedding-3-small)
- Vector Store: Qdrant

**API URL:** http://31.220.104.244:8081

**Endpoints:**
- `GET /health` - Health check
- `POST /memory` - Add memory
- `GET /memory/{user_id}` - Get all memories
- `POST /memory/search` - Semantic search
- `GET /docs` - Interactive API docs (Swagger)

### On Mac

**Script:** `mem0_bridge.py`

**Commands:**
```bash
# Check API health
python3 mem0_bridge.py health

# Add a memory
python3 mem0_bridge.py add -c "User prefers Python and TypeScript" -t preference

# List all memories
python3 mem0_bridge.py list

# Search memories
python3 mem0_bridge.py search -q "What programming languages?"

# Add a decision
python3 mem0_bridge.py decide -c "Use PostgreSQL" -r "Need ACID transactions"

# Export to markdown
python3 mem0_bridge.py export
```

## 🚀 Quick Start

### 1. Test Connection

```bash
python3 mem0_bridge.py health
```

Expected output:
```
✅ Mem0 API is healthy
   LLM: openai (gpt-4o-mini)
   Vector Store: qdrant (qdrant:6333)
```

### 2. Add Your First Memory

```bash
python3 mem0_bridge.py add -c "I love using Claude for AI projects. My name is Maraboo." -t profile
```

### 3. Search Memories

```bash
python3 mem0_bridge.py search -q "What is my name?"
```

### 4. Export to File

```bash
python3 mem0_bridge.py export
# Creates CLAUDE-MEMORIES.md in current directory
```

## 📝 Usage Examples

### Add Project Context

```bash
python3 mem0_bridge.py add \
  -c "This project uses FastAPI with Docker for deployment. Database is PostgreSQL." \
  -t context
```

### Save Architectural Decision

```bash
python3 mem0_bridge.py decide \
  -c "Use microservices architecture" \
  -r "Better scalability and maintainability"
```

### Document Code Pattern

```bash
python3 mem0_bridge.py add \
  -c "Always use async/await for database operations" \
  -t pattern
```

### Report Known Issue

```bash
python3 mem0_bridge.py add \
  -c "Memory leak in background worker when processing large files" \
  -t issue
```

## 🔐 API Keys

**Stored in:** `/opt/mem0-api/.env` (VPS)
**Also documented in:** `/opt/mem0-api/README.md` (VPS)

- **OpenAI API Key:** `sk-proj-bmHi...` (for LLM + embeddings)
- **Anthropic API Key:** `sk-ant-api03-xMr4...` (backup, not currently used)

## 🛠️ VPS Management

### Check Service Status

```bash
ssh vps-n8n "docker ps | grep mem0"
```

### View Logs

```bash
ssh vps-n8n "docker logs mem0-api --tail 50"
ssh vps-n8n "docker logs mem0-qdrant --tail 50"
```

### Restart Services

```bash
ssh vps-n8n "cd /opt/mem0-api && docker compose restart"
```

### Stop Services

```bash
ssh vps-n8n "cd /opt/mem0-api && docker compose down"
```

### Start Services

```bash
ssh vps-n8n "cd /opt/mem0-api && docker compose up -d"
```

### Rebuild After Changes

```bash
ssh vps-n8n "cd /opt/mem0-api && docker compose down && docker compose up -d --build"
```

## 📊 Interactive API Documentation

Open in your browser: http://31.220.104.244:8081/docs

This provides:
- Interactive API testing
- Request/Response examples
- Schema documentation
- Try it out directly

## 🔍 Troubleshooting

### API Not Responding

```bash
# Check if containers are running
ssh vps-n8n "docker ps | grep mem0"

# Check logs
ssh vps-n8n "docker logs mem0-api --tail 100"

# Restart services
ssh vps-n8n "cd /opt/mem0-api && docker compose restart"
```

### Can't Connect from Mac

```bash
# Test network connectivity
curl http://31.220.104.244:8081/health

# Check firewall
ssh vps-n8n "ufw status | grep 8081"
```

### Memory Not Being Saved

Check Qdrant collection:
```bash
curl http://31.220.104.244:6333/collections/mem0/points/scroll \
  -H 'Content-Type: application/json' \
  -d '{"limit": 10}'
```

## 📚 Advanced Usage

### Custom Project ID

By default, the bridge uses the current directory name as project ID. To override:

```bash
python3 mem0_bridge.py add -c "Content" -p "my-custom-project"
```

### JSON Output

For scripting/automation:

```bash
python3 mem0_bridge.py list --json | jq '.memories.results[].memory'
```

### Integration with Claude Code

Create a hook in `.claude/hooks/pre-session-close.sh`:

```bash
#!/bin/bash
# Auto-save session summary to Mem0

SUMMARY="$1"  # Session summary from Claude

if [ -n "$SUMMARY" ]; then
    python3 /path/to/mem0_bridge.py add \
        -c "$SUMMARY" \
        -t "session"
fi
```

## 🔄 Backup & Restore

### Backup Qdrant Data

```bash
ssh vps-n8n "cd /opt/mem0-api && docker compose exec -T qdrant tar -czf /tmp/qdrant-backup.tar.gz /qdrant/storage"
ssh vps-n8n "docker cp mem0-qdrant:/tmp/qdrant-backup.tar.gz /root/backups/"
```

### Restore Qdrant Data

```bash
scp /local/qdrant-backup.tar.gz vps-n8n:/tmp/
ssh vps-n8n "docker cp /tmp/qdrant-backup.tar.gz mem0-qdrant:/tmp/ && docker compose exec qdrant tar -xzf /tmp/qdrant-backup.tar.gz -C /"
```

## 🚧 Optional: Add SSL with Nginx

If you want to secure the API with HTTPS:

```bash
ssh vps-n8n
cd /opt/mem0-api

# Create nginx config
sudo nano /etc/nginx/sites-available/mem0

# Add SSL certificate (using existing Let's Encrypt)
# Configure reverse proxy to localhost:8081

# Update API URL in mem0_bridge.py to https://
```

## 📈 Monitoring

### Resource Usage

```bash
ssh vps-n8n "docker stats mem0-api mem0-qdrant --no-stream"
```

### Memory Count

```bash
python3 mem0_bridge.py list --json | jq '.count'
```

### API Performance

```bash
time python3 mem0_bridge.py search -q "test query"
```

## 🎯 Shell Functions (UPDATED!)

Shell functions have been created for easy access from anywhere:

```bash
# Health check
ccch

# Initialize project (NEW!)
ccci

# Add memory (simplified - no -c flag needed!)
ccca "I love Python and TypeScript"
ccca "Use PostgreSQL for main DB" -t decision

# Search memories (simplified - no -q flag needed!)
cccq "What programming languages?"
cccq "database decisions" -l 5

# Check consistency (NEW!)
ccck "Switch to MongoDB"

# List all memories
cccl
cccl -l 50

# Export to markdown
ccce
ccce -o ~/MEMORIES.md

# Add architectural decision
cccd "Use microservices" "Better scalability"

# Get help
ccc-help
ccca -h
cccq --help
```

**All commands support `-h` or `--help` for detailed usage!**

## 📊 Implementation Status

### ✅ Implemented Features

| Feature | Status | Command | Description |
|---------|--------|---------|-------------|
| **Core Operations** |
| Health Check | ✅ | `ccch` | Verify API connectivity |
| Project Init | ✅ | `ccci` | Initialize project with config |
| Add Memory | ✅ | `ccca "content"` | Add new memory with type |
| Search | ✅ | `cccq "query"` | Semantic search |
| Check Consistency | ✅ | `ccck "proposal"` | Detect conflicts |
| List All | ✅ | `cccl` | Get all memories |
| Export | ✅ | `ccce` | Export to markdown |
| Add Decision | ✅ | `cccd "d" "r"` | Save architectural decision |
| **Memory Types** |
| decision | ✅ | `-t decision` | Architectural decisions |
| pattern | ✅ | `-t pattern` | Code patterns |
| context | ✅ | `-t context` | Project context |
| issue | ✅ | `-t issue` | Known issues |
| general | ✅ | `-t general` | General info (default) |
| **Infrastructure** |
| VPS Deployment | ✅ | - | Remote access from anywhere |
| Docker Compose | ✅ | - | Containerized services |
| Qdrant Vector DB | ✅ | - | Semantic search backend |
| OpenAI Integration | ✅ | - | LLM + embeddings |
| API Documentation | ✅ | /docs | Swagger UI |
| **CLI Features** |
| Simplified Syntax | ✅ | `ccca "text"` | No flags required |
| Built-in Help | ✅ | `-h`, `--help` | All commands |
| JSON Output | ✅ | `--json` | For scripting |
| Project Isolation | ✅ | Auto-detect | By directory name |
| **Workflow Features** |
| .mem0/config.json | ✅ | `ccci` | Per-project configuration |
| Auto-export | ✅ | config setting | Auto-update CLAUDE.md |
| Conflict Detection | ✅ | `ccck` | Check consistency |

### ❌ Missing Features (Compared to Official Guide)

| Feature | Priority | Effort | Description |
|---------|----------|--------|-------------|
| `clear` command | 🟡 MEDIUM | 1h | Delete all project memories |
| MCP Integration | 🟡 MEDIUM | 3h | Native Claude Code integration |
| Delete by ID | 🟢 LOW | 1h | Remove specific memory |
| Update memory | 🟢 LOW | 1h | Edit existing memory |
| Web UI | 🟢 LOW | 4h | Visual memory management |

**Previously Missing (Now ✅ Implemented):**
- ~~`init` command~~ → `ccci`
- ~~`check` command~~ → `ccck`
- ~~`.mem0/config.json` support~~ → Fully supported
- ~~Auto-export~~ → Configurable per project

### 🏗️ Architecture Differences

**Our VPS Approach:**
- ✅ Remote access from any machine
- ✅ Centralized data storage
- ✅ Production-ready deployment
- ✅ Custom FastAPI endpoints
- ✅ Swagger API documentation

**Official Guide (Local):**
- Local Docker only
- Machine-specific data
- Official Mem0 library
- MCP native support
- Web UI included

### 📋 Roadmap

**✅ Phase 1 - Essential Workflow (COMPLETED!):**
1. ~~Add `init` command for project setup~~ → `ccci`
2. ~~Add `check` command for consistency~~ → `ccck`
3. ~~Add `.mem0/config.json` support~~ → Fully implemented
4. ~~Auto-export feature~~ → Configurable

**Phase 2 - Enhancements (Next):**
1. `clear` command - Delete all memories
2. MCP server integration
3. Memory management (delete by ID, update)

**Phase 3 - Advanced:**
4. Web UI for visualization
5. Team collaboration features
6. Git hooks integration

## 🔗 Claude Code Integration (Hooks)

### Automatic Memory Loading

Two hooks have been configured to automatically manage Mem0 memories with Claude Code:

#### Session Start Hook (`.claude/hooks/session-start.sh`)
**Automatically runs when you start a Claude Code session**

What it does:
- ✅ Exports all memories to `CLAUDE-MEMORIES.md`
- ✅ Displays total memory count
- ✅ Shows recent architectural decisions (last 3)
- ✅ Provides quick command tips

**You'll see:**
```
🧠 Mem0 - Loading Project Memory...

✅ Memory exported to CLAUDE-MEMORIES.md
📊 Total Memories: 16

📐 Recent Architectural Decisions:
- Decided to use VPS (31.220.104.244)...
- Decided to use custom FastAPI...
- Decided to use OpenAI (gpt-4o-mini)...

💡 Tip: Use 'cccq "query"' to search memories
💡 Context loaded from: CLAUDE-MEMORIES.md
```

#### Session End Hook (`.claude/hooks/session-end.sh`)
**Automatically runs when you end a Claude Code session**

What it does:
- ✅ Exports final memory state
- ✅ Reminds you to save important decisions
- ✅ Shows quick commands
- ✅ Provides checklist of what to memorize

**You'll see:**
```
🧠 Mem0 - Session Ending...

✅ Final memory state exported

💡 Quick Commands:
  ccca "decision"  - Save a decision before you go
  cccd "d" "r"     - Save architectural decision

📝 Don't forget to memorize:
  • Important decisions made
  • Code patterns established
  • Issues encountered
  • Context for next session
```

### How to Use with Claude Code/Windsurf

1. **Start your session** - Hook automatically loads context
2. **In Claude Code, reference the context:**
   ```
   "Read /path/to/CLAUDE-MEMORIES.md for project context"
   ```
   or
   ```
   "@CLAUDE-MEMORIES.md - use this for project decisions"
   ```

3. **During the session:**
   - Use `cccq "query"` in terminal to search memories
   - Use `ccck "proposal"` before making architectural changes
   - Use `ccca` or `cccd` to save new decisions

4. **End your session** - Hook reminds you to save

### Manual Hook Execution

You can also run hooks manually:
```bash
# Load context manually
./.claude/hooks/session-start.sh

# Before quitting
./.claude/hooks/session-end.sh
```

### Customizing Hooks

Edit the hooks to fit your workflow:
```bash
# Edit session start
nano .claude/hooks/session-start.sh

# Edit session end
nano .claude/hooks/session-end.sh
```

## 💡 Usage Examples

### Initialize a New Project

```bash
# Navigate to your project
cd /path/to/my-project

# Initialize Mem0
ccci

# Output:
# ✅ Initialized Mem0 for project 'my-project'
#    📁 .mem0 directory: /path/to/my-project/.mem0
#    ⚙️  Config file: /path/to/my-project/.mem0/config.json
#    📄 CLAUDE.md: /path/to/my-project/CLAUDE-MEMORIES.md
#
# 💡 Tip: Edit .mem0/config.json to customize settings
```

### Configure Auto-Export

```bash
# Edit .mem0/config.json
{
  "project_name": "my-project",
  "auto_export_to_claude_md": true,  # ← Enable auto-export
  "memory_types": ["decision", "pattern", "context", "issue", "general"],
  "isolation": "strict"
}

# Now every ccca or cccd will auto-export to CLAUDE-MEMORIES.md!
```

### Check for Conflicts Before Making Decisions

```bash
# Check if a proposal conflicts with past decisions
ccck "Switch to MongoDB for better scalability"

# Output:
# 🔍 Consistency Check for: 'Switch to MongoDB for better scalability'
# ============================================================
#
# ⚠️  Found 1 potential conflict(s):
#
# • Decided to use PostgreSQL instead of MongoDB
#   📅 Date: 2025-11-10
#
# 📚 Related memories (5):
# • [decision] PostgreSQL provides ACID transactions...
```

### Complete Workflow Example

```bash
# 1. Initialize project
cd ~/my-new-app
ccci

# 2. Add project context
ccca "This is a REST API using Node.js and PostgreSQL" -t context

# 3. Make architectural decisions
cccd "Use Express.js for API framework" "Mature ecosystem and good performance"
cccd "Use JWT for authentication" "Stateless and scalable"

# 4. Before making a change, check for conflicts
ccck "Switch to GraphQL"
# ⚠️  Found conflict with REST API decision!

# 5. Search past decisions
cccq "What authentication method?"
# Returns: JWT for authentication

# 6. List all memories
cccl

# 7. Export to markdown
ccce
```

## 🎯 Next Steps

1. **Use the shell functions:**
   ```bash
   # Functions are already loaded in ~/.zshrc
   source ~/.zshrc  # Or open new terminal

   # Try them out:
   ccch
   ccca "My first real memory"
   cccq "What did I just add?"
   ccc-help
   ```

2. **Start memorizing your project:**
   ```bash
   cd /path/to/your/project

   # Initialize if not already done
   ccci

   # Add context
   ccca "This project uses React with TypeScript" -t context

   # Make decisions
   cccd "Use Tailwind CSS" "Faster development"

   # Check before making changes
   ccck "Switch to styled-components"

   # Export when needed
   ccce  # Creates CLAUDE-MEMORIES.md
   ```

3. **Integrate with Claude Code workflows:**
   - Run `ccci` at project start
   - Use `ccck` before architectural changes
   - Reference CLAUDE-MEMORIES.md in sessions
   - Use `cccq` to search past decisions
   - Enable auto-export in `.mem0/config.json`

4. **Consider adding missing features** (see roadmap above)

## 🆘 Support & Resources

- **Mem0 Docs:** https://docs.mem0.ai/
- **Qdrant Docs:** https://qdrant.tech/documentation/
- **FastAPI Docs:** https://fastapi.tiangolo.com/

## 🔑 Summary

✅ **What's Working:**
- Mem0 API on VPS (http://31.220.104.244:8081)
- Qdrant vector database
- OpenAI integration (GPT-4o-mini + embeddings)
- Local CLI bridge (mem0_bridge.py)
- Semantic search
- Memory export to Markdown

✅ **Ready to Use:**
- Add memories from command line
- Search memories semantically
- Export to CLAUDE.md format
- Integrate with your workflow

🎉 **You're all set!** Start adding memories and let Mem0 remember everything for you across Claude Code sessions!

---

**Installation Date:** 2025-11-12
**VPS:** 31.220.104.244 (srv831341.hstgr.cloud)
**Project:** ClaudeCodeChampion
