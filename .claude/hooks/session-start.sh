#!/bin/bash
# Claude Code - Session Start Hook
# Auto-exports Mem0 memories and displays project context

MEM0_BRIDGE="/Users/marabook_m1/Documents/APP_HOME/CascadeProjects/windsurf-project/ClaudeCodeChampion/mem0_bridge.py"
PROJECT_DIR="$(pwd)"

# Color codes
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

echo -e "${BLUE}🧠 Mem0 - Loading Project Memory...${NC}"
echo ""

# Export memories to CLAUDE-MEMORIES.md
python3 "$MEM0_BRIDGE" export -o "$PROJECT_DIR/CLAUDE-MEMORIES.md" 2>/dev/null

if [ -f "$PROJECT_DIR/CLAUDE-MEMORIES.md" ]; then
    echo -e "${GREEN}✅ Memory exported to CLAUDE-MEMORIES.md${NC}"
    echo ""

    # Get total memories count
    TOTAL=$(python3 "$MEM0_BRIDGE" list --json 2>/dev/null | python3 -c "import sys, json; data = json.load(sys.stdin); print(len(data.get('memories', {}).get('results', [])))" 2>/dev/null)

    if [ -n "$TOTAL" ]; then
        echo -e "${BLUE}📊 Total Memories: ${TOTAL}${NC}"
    fi

    # Show recent decisions (last 3)
    echo ""
    echo -e "${YELLOW}📐 Recent Architectural Decisions:${NC}"
    grep -A 1 "^\- Decided" "$PROJECT_DIR/CLAUDE-MEMORIES.md" | head -6 | grep -v "^--$" || echo "  (No decisions yet)"

    echo ""
    echo -e "${BLUE}💡 Tip: Use 'cccq \"query\"' to search memories${NC}"
    echo -e "${BLUE}💡 Context loaded from: CLAUDE-MEMORIES.md${NC}"
    echo ""
else
    echo -e "${YELLOW}⚠️  No memories found. Use 'ccci' to initialize.${NC}"
    echo ""
fi

# =============================================================================
# PROJECT-INDEX (Protocol 4 - Anti-Duplication)
# =============================================================================

CCC_SCRIPT="$PROJECT_DIR/ccc"

if [ -f "$CCC_SCRIPT" ]; then
    echo -e "${BLUE}🔍 PROJECT-INDEX (Protocol 4)${NC}"
    echo ""

    "$CCC_SCRIPT" index stats 2>/dev/null | grep -E "(Total systems|By type)" | sed 's/^/  /' || \
        echo -e "  ${YELLOW}⚠️  PROJECT-INDEX not initialized${NC}"

    echo ""
    echo -e "${BLUE}💡 Tip: Check for duplicates before creating: ${GREEN}ccc index check \"description\"${NC}"
    echo ""
else
    echo -e "${YELLOW}⚠️  ccc not found in $PROJECT_DIR${NC}"
    echo ""
fi
