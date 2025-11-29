#!/bin/bash
# ClaudeCodeChampion Shell Functions
# Convenience aliases for mem0_bridge.py commands

# Get the directory where this script is located
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"
MEM0_BRIDGE="$PROJECT_DIR/mem0_bridge.py"

# ============================================================================
# Core Commands
# ============================================================================

# Health check
ccch() {
    python3 "$MEM0_BRIDGE" health "$@"
}

# Add memory
ccca() {
    python3 "$MEM0_BRIDGE" add --content "$@"
}

# Search memories
cccq() {
    python3 "$MEM0_BRIDGE" search --query "$@"
}

# List memories
cccl() {
    python3 "$MEM0_BRIDGE" list "$@"
}

# Export to markdown
ccce() {
    python3 "$MEM0_BRIDGE" export "$@"
}

# Make a decision
cccd() {
    if [ $# -lt 2 ]; then
        echo "Usage: cccd <decision> <reason>"
        return 1
    fi
    python3 "$MEM0_BRIDGE" decide --content "$1" --reason "$2"
}

# ============================================================================
# Management Commands
# ============================================================================

# Initialize project
ccci() {
    python3 "$MEM0_BRIDGE" init "$@"
}

# Check consistency
ccck() {
    python3 "$MEM0_BRIDGE" check --content "$@"
}

# Clear all memories
ccclear() {
    python3 "$MEM0_BRIDGE" clear "$@"
}

# Delete memory
cccdel() {
    python3 "$MEM0_BRIDGE" delete --id "$@"
}

# Update memory
cccu() {
    if [ $# -lt 2 ]; then
        echo "Usage: cccu <memory_id> <new_content>"
        return 1
    fi
    python3 "$MEM0_BRIDGE" update --id "$1" --content "$2"
}

# ============================================================================
# Local Backup Commands
# ============================================================================

# Create local backup
cccbackup() {
    python3 "$MEM0_BRIDGE" backup --reason "$@"
}

# List local backups
cccb-list() {
    python3 "$MEM0_BRIDGE" backups "$@"
}

# Restore from local backup
cccrestore() {
    if [ -z "$1" ]; then
        echo "Usage: cccrestore <backup_file>"
        return 1
    fi
    python3 "$MEM0_BRIDGE" restore --backup-file "$1"
}

# ============================================================================
# VPS Backup Commands (NEW)
# ============================================================================

# Push backup to VPS
cccpush() {
    local reason="${1:-Manual VPS backup}"
    python3 "$MEM0_BRIDGE" vps-push --reason "$reason"
}

# Pull backup from VPS
cccpull() {
    if [ -z "$1" ]; then
        echo "Usage: cccpull <backup_id>"
        echo "Example: cccpull backup_20251112_120000"
        return 1
    fi
    python3 "$MEM0_BRIDGE" vps-pull --backup-file "$1"
}

# List VPS backups
cccvpsbackups() {
    python3 "$MEM0_BRIDGE" vps-backups "$@"
}

# Delete VPS backup
cccvpsdel() {
    if [ -z "$1" ]; then
        echo "Usage: cccvpsdel <backup_id>"
        echo "Example: cccvpsdel backup_20251112_120000"
        return 1
    fi
    python3 "$MEM0_BRIDGE" vps-delete --backup-file "$1" "$@"
}

# Compare local vs VPS backups
cccvpscmp() {
    python3 "$MEM0_BRIDGE" vps-compare "$@"
}

# Sync with VPS (bidirectional intelligent merge)
cccsync() {
    local strategy="${1:-merge}"
    shift
    python3 "$MEM0_BRIDGE" vps-sync --strategy "$strategy" "$@"
}

# Sync dry run (preview changes without applying)
cccsync-dry() {
    local strategy="${1:-merge}"
    shift
    python3 "$MEM0_BRIDGE" vps-sync --strategy "$strategy" --dry-run "$@"
}

# ============================================================================
# Helper Commands
# ============================================================================

# Help
ccc-help() {
    cat << 'EOF'
ClaudeCodeChampion (CCC) - Shell Commands

CORE COMMANDS:
  ccch                    - Health check
  ccca <content>          - Add memory
  cccq <query>            - Search memories
  cccl [options]          - List memories
  ccce                    - Export to markdown
  cccd <decision> <reason> - Make a decision

MANAGEMENT:
  ccci                    - Initialize project
  ccck <content>          - Check consistency
  ccclear                 - Clear all memories
  cccdel <memory_id>      - Delete memory
  cccu <id> <content>     - Update memory

LOCAL BACKUPS:
  cccbackup [reason]      - Create local backup
  cccb-list               - List local backups
  cccrestore <file>       - Restore from local backup

VPS BACKUPS & SYNC:
  cccpush [reason]        - Push backup to VPS
  cccpull <backup_id>     - Pull backup from VPS
  cccvpsbackups           - List VPS backups
  cccvpsdel <backup_id>   - Delete VPS backup
  cccvpscmp               - Compare local vs VPS backups
  cccsync [strategy]      - Bidirectional sync with VPS (merge|local_wins|vps_wins)
  cccsync-dry [strategy]  - Preview sync changes without applying

PROJECT MANAGEMENT:
  python3 mem0_bridge.py projects list
  python3 mem0_bridge.py projects create --project <name>
  python3 mem0_bridge.py projects switch --project <name>

TAGGING:
  python3 mem0_bridge.py tags list
  python3 mem0_bridge.py tags search --tags <tag1,tag2>
  python3 mem0_bridge.py add-tags --id <mem_id> --tags <tag1,tag2>

EXAMPLES:
  ccca "Implemented user authentication"
  cccq "how does auth work"
  cccd "Use PostgreSQL" "Better for relational data"
  cccbackup "Before major refactoring"
  cccpush "Daily backup to VPS"
  cccpull backup_20251112_120000
  cccsync merge               # Intelligent bidirectional sync
  cccsync-dry local_wins      # Preview local-wins sync without applying

For more help: cat $PROJECT_DIR/README.md
EOF
}

# Alias for help
ccc() {
    if [ -z "$1" ]; then
        ccc-help
    else
        echo "Unknown command: $1"
        echo "Run 'ccc' or 'ccc-help' for usage"
        return 1
    fi
}

# ============================================================================
# Auto-completion (optional)
# ============================================================================

# Enable bash completion for ccc commands (if bash-completion is installed)
if [ -n "$BASH_VERSION" ]; then
    complete -W "health add search list export decide init check clear delete update backup restore backups vps-push vps-pull vps-backups vps-delete vps-compare vps-sync projects tags add-tags auto-tag" ccc
fi

echo "✅ ClaudeCodeChampion shell functions loaded"
echo "   Run 'ccc-help' for available commands"
