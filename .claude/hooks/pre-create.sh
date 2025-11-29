#!/bin/bash
#
# pre-create.sh - Protocol 4 Enforcement Hook
#
# Detects when user wants to create new system and invokes @systems-checker
#
# Trigger: User says keywords like "create", "new", "build", "make"
# Action: Auto-invoke @systems-checker agent for duplicate detection
#
# Date: 2025-11-13
# Protocol: P4 (Anti-Duplication)

set -euo pipefail

# =============================================================================
# Configuration
# =============================================================================

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CCC_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"

# Change to CCC root (Protocol P0-1 compliance)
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
# Detect Creation Intent
# =============================================================================

detect_creation_keywords() {
    # Check if user message contains creation keywords
    # NOTE: In real Claude Code hooks, we'd have access to user input
    # For now, this is a placeholder for integration

    local keywords=(
        "create new"
        "create a"
        "make a new"
        "build a new"
        "implement new"
        "add new"
        "new project"
        "new tool"
        "new module"
        "new system"
        "new integration"
    )

    # In production, this would analyze user's last message
    # For now, return 0 (true) to demonstrate workflow
    return 0
}

# =============================================================================
# Invoke @systems-checker
# =============================================================================

invoke_systems_checker() {
    log_info "Protocol 4: Checking for duplicates..."

    cat <<'EOF'

🔍 PROTOCOL 4: Anti-Duplication Check

Before creating a new system, let's check the PROJECT-INDEX for duplicates.

To invoke @systems-checker agent:

    @systems-checker

The agent will:
1. Ask you what you want to create
2. Search PROJECT-INDEX database
3. Show similar systems (if any)
4. Recommend REUSE/EXTEND/CREATE_NEW
5. Update PROJECT-INDEX if approved

---

Or use CLI directly:

    # Check for duplicates
    ccc index check "your system description"

    # Full workflow (classify + check + setup)
    ccc setup-project <name> --description "your description"

---

📖 Protocol 4 Documentation:
   .claude/agents/systems-checker.md

EOF

    log_success "Reminder displayed"
}

# =============================================================================
# Quick Check (Non-blocking)
# =============================================================================

quick_check_recent_additions() {
    # Show recently added systems for reference
    if [ -f "$CCC_ROOT/.mem0/project_index.db" ]; then
        log_info "Recently added to PROJECT-INDEX:"

        python3 - <<'PYTHON'
import sys
import os
sys.path.insert(0, os.getcwd())

try:
    from core.protocols.project_index import ProjectIndex

    index = ProjectIndex()
    systems = index.list_systems()

    # Show last 5 systems
    recent = sorted(systems, key=lambda s: s.created_at or "", reverse=True)[:5]

    if recent:
        for sys in recent:
            print(f"  • {sys.name} ({sys.type})")
            print(f"    {sys.purpose[:60]}{'...' if len(sys.purpose) > 60 else ''}")
    else:
        print("  (No systems in index yet)")

except Exception as e:
    print(f"  (Unable to query index: {e})")
PYTHON

        echo ""
    fi
}

# =============================================================================
# Main Hook Logic
# =============================================================================

main() {
    # Only run if this looks like a creation session
    # (In practice, hooks don't have access to user input, so this is informational)

    # Show quick reference
    quick_check_recent_additions

    # Show reminder about Protocol 4
    invoke_systems_checker

    # Non-blocking exit (always succeed)
    exit 0
}

# =============================================================================
# Execute
# =============================================================================

# Only run if sourced by Claude Code hooks system
if [ "${CLAUDE_SESSION:-}" = "true" ] || [ "$0" = "${BASH_SOURCE[0]}" ]; then
    main "$@"
fi
