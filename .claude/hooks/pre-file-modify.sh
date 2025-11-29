#!/bin/bash
#
# pre-file-modify.sh - Protocol 3 Enforcement Hook
#
# Triggers verification when user is about to modify critical files
#
# Trigger: Before file modification (if supported by Claude Code)
# Action: Auto-invoke @protocol-guardian for verification
#
# Date: 2025-11-13
# Protocol: P3 (Pre-Modification Verification)

set -euo pipefail

# =============================================================================
# Configuration
# =============================================================================

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CCC_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"

# Change to CCC root
cd "$CCC_ROOT" || {
    echo "❌ Cannot cd to $CCC_ROOT"
    exit 1
}

# Colors
RED='\033[0;31m'
YELLOW='\033[1;33m'
GREEN='\033[0;32m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# =============================================================================
# Helper Functions
# =============================================================================

log_info() {
    echo -e "${BLUE}ℹ️  $1${NC}"
}

log_warn() {
    echo -e "${YELLOW}⚠️  $1${NC}"
}

log_success() {
    echo -e "${GREEN}✅ $1${NC}"
}

log_error() {
    echo -e "${RED}❌ $1${NC}"
}

# =============================================================================
# Quick Critical File Check
# =============================================================================

check_if_critical() {
    local file="$1"

    # Known critical patterns (from verification.yaml)
    local critical_patterns=(
        "mem0_bridge.py"
        "project_manager.py"
        "cache_manager.py"
        "tag_manager.py"
        ".claude/hooks/*.sh"
        "core/protocols/*.py"
        "ccc"
        ".protocols/global/*.yaml"
        ".mem0/project_index.db"
    )

    for pattern in "${critical_patterns[@]}"; do
        # Simple pattern matching (not full fnmatch)
        if [[ "$file" == *"$pattern"* ]] || [[ "$file" == "$pattern" ]]; then
            return 0  # Is critical
        fi
    done

    return 1  # Not critical
}

# =============================================================================
# Show Verification Reminder
# =============================================================================

show_verification_reminder() {
    local file="$1"

    cat <<'EOF'

🛡️ PROTOCOL 3: Pre-Modification Verification

You are about to modify a critical file.

To verify this file before modification:

    @protocol-guardian

Or use CLI:

    ccc verify {file}

The agent will:
  • Show verification checklist
  • Find dependencies
  • Suggest tests to run
  • Create backup
  • Help you verify safely

---

💡 Quick tips:

1. Critical files (mem0_bridge.py, hooks, etc.):
   → ALWAYS verify before modifying
   → Run suggested tests
   → Check dependencies

2. Medium risk files:
   → Review checklist
   → Consider impact

3. If unsure:
   → Ask @protocol-guardian first
   → Better safe than sorry!

EOF

    echo "File: $file"
    echo ""
}

# =============================================================================
# Quick Checklist Preview
# =============================================================================

show_quick_checklist() {
    local file="$1"

    echo ""
    echo "📋 Quick Verification Checklist:"
    echo ""

    # Provide specific checklist based on file
    case "$file" in
        *mem0_bridge.py*)
            echo "  1. Run: pytest tests/test_mem0_bridge.py"
            echo "  2. Check: project_manager.py, cache_manager.py"
            echo "  3. Update: CHANGELOG.md if API changes"
            echo "  4. Test: With 2+ projects"
            ;;
        *.claude/hooks/*.sh*)
            echo "  1. Test hook: bash $file"
            echo "  2. Verify exit code: echo \$?"
            echo "  3. Check for undefined vars"
            echo "  4. Ensure non-blocking (<2s)"
            ;;
        *project_manager.py*)
            echo "  1. Run: pytest tests/test_project_manager.py"
            echo "  2. Test project switching"
            echo "  3. Backup: .mem0/projects.json"
            echo "  4. Verify isolation (no cross-contamination)"
            ;;
        *core/protocols/*.py*)
            echo "  1. Run: pytest tests/test_protocols/"
            echo "  2. Test CLI: ./ccc --help"
            echo "  3. Update: PROTOCOLS_ARCHITECTURE.md if design changes"
            echo "  4. Verify backward compatibility"
            ;;
        *)
            echo "  1. Run relevant tests"
            echo "  2. Check dependencies"
            echo "  3. Create backup"
            echo "  4. Verify no breaking changes"
            ;;
    esac

    echo ""
}

# =============================================================================
# Auto-Backup Suggestion
# =============================================================================

suggest_backup() {
    local file="$1"

    if [ -f "$file" ]; then
        local timestamp=$(date +%Y-%m-%d-%H-%M-%S)
        local backup_dir=".backups/pre-modify"
        local backup_file="$backup_dir/$(basename "$file").$timestamp.backup"

        echo ""
        echo "💾 Backup suggestion:"
        echo ""
        echo "  mkdir -p $backup_dir"
        echo "  cp \"$file\" \"$backup_file\""
        echo ""
        echo "Or use automatic backup:"
        echo ""
        echo "  ccc verify \"$file\"  # Creates backup automatically"
        echo ""
    fi
}

# =============================================================================
# Recent Modifications (Context)
# =============================================================================

show_recent_mods() {
    echo ""
    echo "📊 Recent critical file modifications:"
    echo ""

    # Show last 5 commits affecting critical files
    git log --oneline --all --no-merges --format="%h %s" \
        -- mem0_bridge.py project_manager.py cache_manager.py \
           .claude/hooks/ core/protocols/ \
        2>/dev/null | head -5 || echo "  (Git history not available)"

    echo ""
}

# =============================================================================
# Main Hook Logic
# =============================================================================

main() {
    # Get file being modified (if available)
    # NOTE: Claude Code hooks don't currently pass file arguments
    # This is a placeholder for future integration

    local file="${1:-}"

    # If no file specified, show general reminder
    if [ -z "$file" ]; then
        cat <<'EOF'

🛡️ PROTOCOL GUARDIAN: File Modification Detected

Before modifying critical files, remember to:

  1. Verify with: @protocol-guardian
  2. Or use: ccc verify <file>

Critical files to watch:
  • mem0_bridge.py
  • project_manager.py
  • cache_manager.py
  • .claude/hooks/*.sh
  • core/protocols/*.py

💡 Tip: Run 'ccc verify <file>' before editing

EOF
        exit 0
    fi

    # Check if file is critical
    if check_if_critical "$file"; then
        log_warn "Critical file detected: $file"

        show_verification_reminder "$file"
        show_quick_checklist "$file"
        suggest_backup "$file"
        show_recent_mods

        # Non-blocking (informational only)
        exit 0
    else
        # Not a critical file - silent pass
        exit 0
    fi
}

# =============================================================================
# Execute
# =============================================================================

# Only run if called directly or by Claude Code
if [ "${CLAUDE_SESSION:-}" = "true" ] || [ "$0" = "${BASH_SOURCE[0]}" ]; then
    main "$@"
fi
