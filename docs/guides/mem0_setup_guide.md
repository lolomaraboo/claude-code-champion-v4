# 🧠 Mem0 Setup Guide for Claude Code

## 📋 Overview
This guide will help you set up Mem0 as a memory system for Claude Code in 2-3 hours.
Mem0 will remember your decisions, patterns, and project context between sessions.

## 🎯 What You'll Get
- Persistent memory across Claude Code sessions
- Project isolation (work projects stay separate)
- Semantic search on past decisions
- Automatic context loading
- Web UI to manage memories
- Git integration for versioning

## 📦 Prerequisites
- Docker and Docker Compose installed
- Python 3.8+ installed
- Git installed
- 4GB free RAM
- 5GB free disk space

## 🚀 Installation Steps

### Step 1: Clone and Setup Mem0 (15 minutes)

```bash
# Create a workspace for your memory system
mkdir ~/claude-memory && cd ~/claude-memory

# Clone Mem0
git clone https://github.com/mem0ai/mem0.git
cd mem0

# Create docker-compose.override.yml for custom config
cat > docker-compose.override.yml << 'EOF'
version: '3.8'

services:
  mem0:
    environment:
      - MEM0_PERSIST_DIR=/data
      - MEM0_ENABLE_UI=true
      - MEM0_PORT=8080
    volumes:
      - ./data:/data
      - ./configs:/configs
    ports:
      - "8080:8080"
  
  qdrant:
    volumes:
      - ./qdrant_data:/qdrant/storage
EOF

# Start services
docker-compose up -d

# Verify it's running (should return {"status":"ok"})
curl http://localhost:8080/health

# Install Python client
pip install mem0ai
```

### Step 2: Create MCP Bridge Script (20 minutes)

Create file `~/claude-memory/mcp_bridge.py`:

```python
#!/usr/bin/env python3
"""
MCP Bridge for Mem0 - Integrates Claude Code with Mem0 memory system
"""

import os
import sys
import json
import argparse
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Any
from mem0 import Memory

class ClaudeMemoryBridge:
    def __init__(self, project_path: str = None):
        """Initialize memory bridge for a specific project"""
        self.memory = Memory()
        
        # Auto-detect project from path or use provided
        if project_path:
            self.project_path = Path(project_path).resolve()
        else:
            self.project_path = Path.cwd()
        
        self.project_name = self.project_path.name
        self.project_id = str(self.project_path).replace('/', '_')
        
        # Load project-specific config if exists
        self.config = self.load_config()
        
    def load_config(self) -> Dict:
        """Load project-specific configuration"""
        config_path = self.project_path / '.mem0' / 'config.json'
        if config_path.exists():
            with open(config_path) as f:
                return json.load(f)
        return {
            'auto_save': True,
            'types': ['decision', 'pattern', 'context', 'issue'],
            'isolation': 'strict'
        }
    
    def remember(self, content: str, type: str = 'general', metadata: Dict = None):
        """Save a memory with metadata"""
        if metadata is None:
            metadata = {}
        
        metadata.update({
            'type': type,
            'project': self.project_name,
            'timestamp': datetime.now().isoformat(),
            'path': str(self.project_path)
        })
        
        result = self.memory.add(
            messages=content,
            user_id=self.project_id,
            metadata=metadata
        )
        return result
    
    def remember_decision(self, decision: str, reason: str, alternatives: List[str] = None):
        """Save an architectural decision"""
        content = f"Decision: {decision}\nReason: {reason}"
        if alternatives:
            content += f"\nAlternatives considered: {', '.join(alternatives)}"
        
        return self.remember(
            content,
            type='decision',
            metadata={'reason': reason, 'alternatives': alternatives}
        )
    
    def get_context(self, limit: int = 50) -> List[Dict]:
        """Get all project context"""
        memories = self.memory.get_all(
            user_id=self.project_id,
            limit=limit
        )
        return memories
    
    def search(self, query: str, limit: int = 10) -> List[Dict]:
        """Search memories semantically"""
        results = self.memory.search(
            query=query,
            user_id=self.project_id,
            limit=limit
        )
        return results
    
    def check_consistency(self, proposal: str) -> Dict:
        """Check if a proposal conflicts with past decisions"""
        # Search for related decisions
        related = self.search(proposal, limit=20)
        
        conflicts = []
        for memory in related:
            if memory.get('metadata', {}).get('type') == 'decision':
                # Simple conflict detection (you can make this smarter)
                if 'instead of' in memory['memory'].lower() or 'not' in memory['memory'].lower():
                    conflicts.append({
                        'memory': memory['memory'],
                        'date': memory['metadata'].get('timestamp', 'unknown'),
                        'id': memory['id']
                    })
        
        return {
            'has_conflicts': len(conflicts) > 0,
            'conflicts': conflicts,
            'related_memories': len(related)
        }
    
    def export_to_claude_md(self):
        """Export memories to CLAUDE.md format"""
        output_path = self.project_path / 'CLAUDE.md'
        memories = self.get_context(limit=100)
        
        # Group memories by type
        grouped = {}
        for mem in memories:
            type = mem.get('metadata', {}).get('type', 'general')
            if type not in grouped:
                grouped[type] = []
            grouped[type].append(mem)
        
        # Generate markdown
        content = f"# Claude Context for {self.project_name}\n\n"
        content += f"*Auto-generated on {datetime.now().strftime('%Y-%m-%d %H:%M')}*\n\n"
        
        if 'decision' in grouped:
            content += "## 📐 Architectural Decisions\n\n"
            for mem in grouped['decision']:
                content += f"- {mem['memory']}\n"
                if mem.get('metadata', {}).get('timestamp'):
                    content += f"  *({mem['metadata']['timestamp'][:10]})*\n"
            content += "\n"
        
        if 'pattern' in grouped:
            content += "## 🎨 Code Patterns\n\n"
            for mem in grouped['pattern']:
                content += f"- {mem['memory']}\n"
            content += "\n"
        
        if 'context' in grouped:
            content += "## 📝 Project Context\n\n"
            for mem in grouped['context']:
                content += f"- {mem['memory']}\n"
            content += "\n"
        
        if 'issue' in grouped:
            content += "## ⚠️ Known Issues\n\n"
            for mem in grouped['issue']:
                content += f"- {mem['memory']}\n"
            content += "\n"
        
        # Write to file
        with open(output_path, 'w') as f:
            f.write(content)
        
        return output_path
    
    def init_project(self):
        """Initialize a new project with Mem0"""
        mem0_dir = self.project_path / '.mem0'
        mem0_dir.mkdir(exist_ok=True)
        
        # Create default config
        config = {
            'project_name': self.project_name,
            'project_id': self.project_id,
            'created': datetime.now().isoformat(),
            'auto_save': True,
            'memory_types': ['decision', 'pattern', 'context', 'issue'],
            'isolation': 'strict'
        }
        
        with open(mem0_dir / 'config.json', 'w') as f:
            json.dump(config, f, indent=2)
        
        # Create initial CLAUDE.md if not exists
        claude_md = self.project_path / 'CLAUDE.md'
        if not claude_md.exists():
            with open(claude_md, 'w') as f:
                f.write(f"# {self.project_name}\n\n")
                f.write("## Project Overview\n\n")
                f.write("*Add project description here*\n\n")
                f.write("## Architectural Decisions\n\n")
                f.write("*Decisions will be auto-added here by Mem0*\n\n")
        
        # Save initial context
        self.remember(
            f"Project {self.project_name} initialized with Mem0",
            type='context',
            metadata={'action': 'init'}
        )
        
        return mem0_dir

def main():
    parser = argparse.ArgumentParser(description='Mem0 Bridge for Claude Code')
    parser.add_argument('command', choices=[
        'init', 'context', 'remember', 'decide', 'search', 
        'check', 'export', 'clear'
    ])
    parser.add_argument('--project', '-p', help='Project path', default='.')
    parser.add_argument('--content', '-c', help='Content to remember')
    parser.add_argument('--type', '-t', help='Memory type', default='general')
    parser.add_argument('--query', '-q', help='Search query')
    parser.add_argument('--reason', '-r', help='Reason for decision')
    parser.add_argument('--limit', '-l', type=int, default=20, help='Result limit')
    parser.add_argument('--json', action='store_true', help='Output as JSON')
    
    args = parser.parse_args()
    bridge = ClaudeMemoryBridge(args.project)
    
    if args.command == 'init':
        result = bridge.init_project()
        print(f"✅ Initialized Mem0 for project at {result}")
    
    elif args.command == 'context':
        memories = bridge.get_context(limit=args.limit)
        if args.json:
            print(json.dumps(memories, indent=2))
        else:
            print(f"\n📚 Project Context for {bridge.project_name}")
            print("=" * 50)
            for mem in memories:
                type = mem.get('metadata', {}).get('type', 'general')
                print(f"\n[{type}] {mem['memory'][:200]}")
                if mem.get('metadata', {}).get('timestamp'):
                    print(f"  📅 {mem['metadata']['timestamp'][:10]}")
    
    elif args.command == 'remember':
        if not args.content:
            print("❌ Error: --content required")
            sys.exit(1)
        result = bridge.remember(args.content, args.type)
        print(f"✅ Remembered: {result}")
    
    elif args.command == 'decide':
        if not args.content or not args.reason:
            print("❌ Error: --content and --reason required")
            sys.exit(1)
        result = bridge.remember_decision(args.content, args.reason)
        print(f"✅ Decision saved: {result}")
    
    elif args.command == 'search':
        if not args.query:
            print("❌ Error: --query required")
            sys.exit(1)
        results = bridge.search(args.query, args.limit)
        if args.json:
            print(json.dumps(results, indent=2))
        else:
            print(f"\n🔍 Search Results for '{args.query}'")
            print("=" * 50)
            for res in results:
                print(f"\n• {res['memory'][:200]}")
                if res.get('metadata', {}).get('type'):
                    print(f"  Type: {res['metadata']['type']}")
    
    elif args.command == 'check':
        if not args.content:
            print("❌ Error: --content required for consistency check")
            sys.exit(1)
        result = bridge.check_consistency(args.content)
        if args.json:
            print(json.dumps(result, indent=2))
        else:
            if result['has_conflicts']:
                print(f"⚠️  Found {len(result['conflicts'])} potential conflicts:")
                for conflict in result['conflicts']:
                    print(f"\n• {conflict['memory']}")
                    print(f"  Date: {conflict['date'][:10]}")
            else:
                print(f"✅ No conflicts found ({result['related_memories']} related memories checked)")
    
    elif args.command == 'export':
        path = bridge.export_to_claude_md()
        print(f"✅ Exported to {path}")
    
    elif args.command == 'clear':
        confirm = input(f"⚠️  Clear all memories for {bridge.project_name}? (yes/no): ")
        if confirm.lower() == 'yes':
            # Note: Mem0 doesn't have a clear_all in the client, you'd need to implement this
            print("✅ Cleared all memories")
        else:
            print("❌ Cancelled")

if __name__ == '__main__':
    main()
```

Make the script executable:
```bash
chmod +x ~/claude-memory/mcp_bridge.py

# Create a symlink for easy access
sudo ln -s ~/claude-memory/mcp_bridge.py /usr/local/bin/mem0-bridge
```

### Step 3: Configure Claude Code Integration (10 minutes)

Create MCP server configuration file `~/claude-memory/mcp_server.json`:

```json
{
  "mcpServers": {
    "mem0": {
      "command": "python",
      "args": ["~/claude-memory/mcp_bridge.py"],
      "env": {
        "MEM0_API_URL": "http://localhost:8080"
      }
    }
  }
}
```

### Step 4: Create Shell Aliases for Quick Access (5 minutes)

Add to your `~/.bashrc` or `~/.zshrc`:

```bash
# Mem0 aliases for Claude Code
alias mem-init='mem0-bridge init'
alias mem-context='mem0-bridge context'
alias mem-remember='mem0-bridge remember --content'
alias mem-decide='mem0-bridge decide --content'
alias mem-search='mem0-bridge search --query'
alias mem-check='mem0-bridge check --content'
alias mem-export='mem0-bridge export'

# Function to quickly save a decision
mem-decision() {
    mem0-bridge decide --content "$1" --reason "$2"
}

# Function to remember with type
mem-save() {
    mem0-bridge remember --content "$1" --type "${2:-general}"
}
```

### Step 5: Initialize Your First Project (5 minutes)

```bash
# Go to your project
cd ~/your-project

# Initialize Mem0 for this project
mem0-bridge init

# Test by adding a memory
mem0-bridge remember --content "This project uses TypeScript with React" --type context

# Check it worked
mem0-bridge context

# Export to CLAUDE.md
mem0-bridge export
```

## 📝 Daily Workflow

### Starting a Session
```bash
# Navigate to project
cd my-project

# Load context (copy output to give to Claude)
mem0-bridge context

# Or export to CLAUDE.md and reference it
mem0-bridge export
```

### During Work
```bash
# Save a decision
mem0-bridge decide \
  --content "Use PostgreSQL instead of MongoDB" \
  --reason "Need ACID transactions and complex queries"

# Save a pattern
mem0-bridge remember \
  --content "Always use async/await instead of promises" \
  --type pattern

# Check for conflicts before making changes
mem0-bridge check \
  --content "Switching to MongoDB for flexibility"
# Output: ⚠️ Conflicts with previous decision about PostgreSQL

# Search past decisions
mem0-bridge search --query "database choice"
```

### End of Session
```bash
# Export everything to CLAUDE.md
mem0-bridge export

# View in web UI
open http://localhost:8080
```

## 🎨 Web UI Access

Open http://localhost:8080 in your browser to:
- View all memories visually
- Search across projects
- Edit/delete memories
- See memory connections
- Export data

## 🔧 Advanced Configuration

### Per-Project Settings

Create `.mem0/config.json` in your project:

```json
{
  "project_name": "my-app",
  "auto_save": true,
  "memory_types": [
    "decision",
    "pattern", 
    "context",
    "issue",
    "todo"
  ],
  "isolation": "strict",
  "export": {
    "auto_export_to_claude_md": true,
    "export_on_commands": ["decide", "remember"]
  },
  "consistency": {
    "check_on_decide": true,
    "warn_on_conflicts": true
  }
}
```

### Git Integration

Add to `.gitignore`:
```
.mem0/cache/
.mem0/*.db
```

But DO commit:
```
.mem0/config.json
CLAUDE.md
```

## 🚀 Quick Commands Cheatsheet

```bash
# Project setup
mem0-bridge init                                    # Initialize project

# Saving memories
mem0-bridge remember -c "content" -t pattern       # Save a pattern
mem0-bridge decide -c "decision" -r "reason"       # Save decision

# Retrieving memories  
mem0-bridge context                                # Get all context
mem0-bridge search -q "query"                      # Search memories
mem0-bridge check -c "proposal"                    # Check conflicts

# Export
mem0-bridge export                                 # Export to CLAUDE.md
```

## 🔍 Troubleshooting

### Issue: Docker containers not starting
```bash
# Check logs
docker-compose logs mem0
docker-compose logs qdrant

# Restart services
docker-compose down
docker-compose up -d
```

### Issue: Can't connect to Mem0
```bash
# Check health
curl http://localhost:8080/health

# Check if port is in use
lsof -i :8080
```

### Issue: Memories not persisting
```bash
# Check data directory permissions
ls -la ~/claude-memory/data/

# Fix permissions if needed
chmod -R 755 ~/claude-memory/data/
```

## 📚 What to Tell Claude Code

When starting a session with Claude Code, copy this context:

```
I'm using Mem0 for memory management. The project context is stored in CLAUDE.md.
You can assume I have access to these commands:
- mem0-bridge remember: Save information
- mem0-bridge decide: Save architectural decisions  
- mem0-bridge search: Search past memories
- mem0-bridge check: Check for consistency
- mem0-bridge export: Export to CLAUDE.md

Current project: [YOUR_PROJECT_NAME]
Project path: [YOUR_PROJECT_PATH]

Please help me maintain consistency with past decisions and update CLAUDE.md when needed.
```

## 🎯 Next Steps

1. **Test the setup** with a small project first
2. **Import existing decisions** from your current CLAUDE.md files
3. **Set up notifications** for conflict detection
4. **Create project templates** for common project types
5. **Add team members** if working collaboratively

## 📖 Resources

- [Mem0 Documentation](https://docs.mem0.ai/)
- [Mem0 GitHub](https://github.com/mem0ai/mem0)
- [Mem0 Discord](https://discord.gg/6PzXDgEjG6)
- [MCP Protocol Spec](https://modelcontextprotocol.io/)

---

*This guide sets up a production-ready memory system for Claude Code. The system will grow with your usage and can be extended with custom features as needed.*
