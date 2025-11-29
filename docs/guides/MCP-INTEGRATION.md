# Mem0 MCP Integration

**Model Context Protocol (MCP)** integration for native Claude Code access to Mem0 memories.

## Overview

The MCP server provides Claude Code with direct access to all Mem0 functionality without requiring shell commands. Claude can now autonomously search, add, and manage memories during conversations.

## Features

### Available Tools

Claude Code can now use these tools directly:

1. **mem0_add_memory** - Add new memories (decisions, patterns, context, issues, general)
2. **mem0_search_memories** - Semantic search with natural language
3. **mem0_list_memories** - List all memories for the project
4. **mem0_add_decision** - Add architectural decisions with reasoning
5. **mem0_check_consistency** - Check proposals against past decisions
6. **mem0_create_backup** - Create memory backups
7. **mem0_list_backups** - List available backups
8. **mem0_delete_memory** - Delete specific memory (with auto-backup)
9. **mem0_update_memory** - Update memory content
10. **mem0_health_check** - Check API health status

## Setup

### Files Created

1. **mem0_mcp_server.py** - Main MCP server implementation
2. **run_mem0_mcp.sh** - Wrapper script (handles Python 3.10+ requirement)
3. **pyproject.toml** - Project dependencies definition

### Configuration

The MCP server is configured in:
```
~/Library/Application Support/Claude/claude_desktop_config.json
```

Current configuration:
```json
{
  "mcpServers": {
    "mem0": {
      "command": "/Users/marabook_m1/Documents/APP_HOME/CascadeProjects/windsurf-project/ClaudeCodeChampion/run_mem0_mcp.sh",
      "args": [],
      "env": {
        "PROJECT_DIR": "/Users/marabook_m1/Documents/APP_HOME/CascadeProjects/windsurf-project/ClaudeCodeChampion",
        "MEM0_API_URL": "http://31.220.104.244:8081"
      }
    }
  }
}
```

## How It Works

1. **Isolated Environment**: Server runs via `uv` with Python 3.10+ in isolated environment
2. **Automatic Project Detection**: Uses PROJECT_DIR environment variable
3. **VPS Connection**: Connects to Mem0 API at 31.220.104.244:8081
4. **stdio Communication**: MCP protocol via stdin/stdout

## Usage

### Activating the Server

1. **Restart Claude Code** (or Claude Desktop app)
2. The MCP server will start automatically
3. Check the MCP status in Claude Code settings

### Using from Claude Code

Claude can now autonomously use Mem0 tools. Examples:

**User:** "Remember that we're using PostgreSQL for this project"
**Claude:** *Automatically calls mem0_add_memory*

**User:** "What database decisions have we made?"
**Claude:** *Automatically calls mem0_search_memories with "database"*

**User:** "Before we switch to MongoDB, check for conflicts"
**Claude:** *Automatically calls mem0_check_consistency*

### Shell Commands Still Available

You can still use shell commands directly:
```bash
ccca "content"              # Add memory
cccq "query"                # Search
cccl                        # List all
cccd "decision" "reason"    # Add decision
ccck "proposal"             # Check consistency
cccbackup                   # Backup
cccb-list                   # List backups
cccrestore                  # Restore
```

## Technical Details

### Requirements

- **Python**: 3.10+ (handled by uv automatically)
- **MCP SDK**: Installed via uv in isolated environment
- **Dependencies**: mcp>=1.0.0, requests>=2.31.0

### Architecture

```
Claude Code
    ↓
MCP Protocol (stdio)
    ↓
mem0_mcp_server.py (Python 3.10+)
    ↓
mem0_bridge.py (REST client)
    ↓
VPS API (31.220.104.244:8081)
    ↓
Mem0 + Qdrant Vector DB
```

### Error Handling

- Automatic backup before destructive operations
- Clear error messages returned to Claude
- Graceful fallback if API is unavailable

## Testing

### Manual Test

Test the server health:
```bash
# From Claude Code, ask:
"Check the health of the Mem0 API"
```

Claude will use `mem0_health_check` tool automatically.

### Shell Test

Verify API is reachable:
```bash
ccch  # Check health via shell
```

## Troubleshooting

### MCP Server Not Starting

1. Check Claude Code logs:
   - macOS: `~/Library/Logs/Claude/`

2. Test uv installation:
   ```bash
   uv --version
   ```

3. Test script manually:
   ```bash
   /Users/marabook_m1/Documents/APP_HOME/CascadeProjects/windsurf-project/ClaudeCodeChampion/run_mem0_mcp.sh
   ```

### Tools Not Appearing

1. Restart Claude Code completely
2. Check MCP configuration:
   ```bash
   cat ~/Library/Application\ Support/Claude/claude_desktop_config.json
   ```

### Connection Errors

1. Verify VPS is accessible:
   ```bash
   curl http://31.220.104.244:8081/health
   ```

2. Check firewall settings
3. Verify API is running on VPS

## Benefits

### Before MCP (Shell Commands Only)
- User had to manually run commands
- No automatic memory management
- Claude couldn't proactively remember
- Interrupt workflow to use shell

### After MCP (Native Integration)
- ✅ Claude automatically remembers decisions
- ✅ Proactive consistency checking
- ✅ Seamless memory search
- ✅ No workflow interruption
- ✅ Autonomous memory management

## Phase Summary

**Phase 2.3 - MCP Integration** ✅ Completed

- Created MCP server with 10 tools
- Configured Claude Code integration
- Maintained backward compatibility with shell commands
- Zero-friction memory management for Claude

## Next Steps

Future enhancements:
- Add memory analytics tools
- Implement memory tagging
- Add batch operations
- Memory visualization tools
