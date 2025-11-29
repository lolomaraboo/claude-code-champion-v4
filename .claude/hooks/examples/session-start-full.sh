#!/bin/bash
# session-start-full.sh - Full-Featured Example
# Integrates ALL 6 protocols with maximum context

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CCC_ROOT="$(cd "$SCRIPT_DIR/../../.." && pwd)"
cd "$CCC_ROOT" || exit 1

MEM0_BRIDGE="$CCC_ROOT/mem0_bridge.py"

# Colors
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
CYAN='\033[0;36m'
MAGENTA='\033[0;35m'
NC='\033[0m'

echo ""
echo -e "${BLUE}╔══════════════════════════════════════════════════════╗${NC}"
echo -e "${BLUE}║  🚀 ClaudeCodeChampion - Session Starting          ║${NC}"
echo -e "${BLUE}╚══════════════════════════════════════════════════════╝${NC}"
echo ""

# =============================================================================
# 1. MEM0 MEMORY EXPORT
# =============================================================================

echo -e "${CYAN}[1/6]${NC} ${BLUE}🧠 Loading Mem0 Memories...${NC}"

if [ -f "$MEM0_BRIDGE" ]; then
    python3 "$MEM0_BRIDGE" export -o "$CCC_ROOT/CLAUDE-MEMORIES.md" 2>/dev/null

    if [ -f "$CCC_ROOT/CLAUDE-MEMORIES.md" ]; then
        TOTAL=$(python3 "$MEM0_BRIDGE" list --json 2>/dev/null | \
                python3 -c "import sys, json; data = json.load(sys.stdin); print(len(data.get('memories', {}).get('results', [])))" 2>/dev/null || echo "0")

        echo -e "      ${GREEN}✅ $TOTAL memories loaded${NC}"

        # Show recent context
        echo -e "      ${YELLOW}📐 Recent Decisions:${NC}"
        grep -A 1 "^\- Decided" "$CCC_ROOT/CLAUDE-MEMORIES.md" 2>/dev/null | head -4 | grep -v "^--$" | \
            sed 's/^/         /' || echo "         (No decisions yet)"
    else
        echo -e "      ${YELLOW}⚠️  No memories found${NC}"
    fi
else
    echo -e "      ${YELLOW}⚠️  mem0_bridge.py not found${NC}"
fi

echo ""

# =============================================================================
# 2. PROJECT-INDEX (Protocol 4 - Anti-Duplication)
# =============================================================================

echo -e "${CYAN}[2/6]${NC} ${BLUE}🔍 PROJECT-INDEX Statistics...${NC}"

./ccc index stats 2>/dev/null | grep -E "(Total systems|By type|By status)" | sed 's/^/      /' || \
    echo -e "      ${YELLOW}⚠️  PROJECT-INDEX not initialized${NC}"

echo ""

# =============================================================================
# 3. RECENT ACTIVITY
# =============================================================================

echo -e "${CYAN}[3/6]${NC} ${BLUE}📈 Recent Activity...${NC}"

if [ -d ".git" ]; then
    commits_today=$(git log --since="24 hours ago" --oneline 2>/dev/null | wc -l | tr -d ' ')
    files_modified=$(git status --porcelain 2>/dev/null | wc -l | tr -d ' ')

    echo -e "      Commits (24h): $commits_today"
    echo -e "      Files modified: $files_modified"

    if [ "$commits_today" -gt 0 ]; then
        echo -e "      ${YELLOW}Last commit:${NC}"
        git log -1 --oneline 2>/dev/null | sed 's/^/         /' || echo "         (none)"
    fi
else
    echo -e "      ${YELLOW}⚠️  Not a git repository${NC}"
fi

echo ""

# =============================================================================
# 4. PROTOCOL 6 SUGGESTIONS (Adaptive Protocols)
# =============================================================================

echo -e "${CYAN}[4/6]${NC} ${MAGENTA}🤖 Protocol Suggestions...${NC}"

pending_suggestions=$(./ccc protocols suggest --pending 2>/dev/null | grep -c "^\[" || echo "0")

if [ "$pending_suggestions" -gt 0 ]; then
    echo -e "      ${YELLOW}⚡ $pending_suggestions pending suggestions${NC}"
    echo ""
    ./ccc protocols suggest --pending --priority high 2>/dev/null | head -5 | sed 's/^/      /' || true
    echo ""
    echo -e "      ${GREEN}💡 Apply with:${NC} ccc protocols apply <ID>"
else
    echo -e "      ${GREEN}✅ No pending suggestions${NC}"
fi

echo ""

# =============================================================================
# 5. CRITICAL FILES REMINDER (Protocol 3)
# =============================================================================

echo -e "${CYAN}[5/6]${NC} ${BLUE}🛡️  Critical Files Reminder...${NC}"

critical_files=(
    "mem0_bridge.py"
    "ccc"
    "core/protocols/*.py"
)

echo -e "      ${YELLOW}Remember to verify before modifying:${NC}"
for pattern in "${critical_files[@]}"; do
    echo -e "         • $pattern"
done
echo -e "      ${GREEN}💡 Use:${NC} ccc verify <file>"

echo ""

# =============================================================================
# 6. QUICK TIPS
# =============================================================================

echo -e "${CYAN}[6/6]${NC} ${BLUE}💡 Quick Tips...${NC}"

# Random tip selection
TIPS=(
    "Run 'ccc index check \"description\"' before creating new projects"
    "Use 'ccc verify <file>' before modifying critical code"
    "Document your session with 'ccc doc update' at end of day"
    "Weekly workflow analysis: 'ccc protocols analyze'"
    "Search for existing systems: 'ccc index search \"query\"'"
    "Check duplicates: 'ccc index check \"what you want to build\"'"
)

RANDOM_TIP=${TIPS[$RANDOM % ${#TIPS[@]}]}
echo -e "      ${CYAN}💡 ${RANDOM_TIP}${NC}"

echo ""
echo -e "${GREEN}✨ Session ready! All protocols loaded.${NC}"
echo ""

exit 0
