#!/bin/bash
# Claude Code - Session End Hook
# Prompts to save decisions and exports final state

MEM0_BRIDGE="/Users/marabook_m1/Documents/APP_HOME/CascadeProjects/windsurf-project/ClaudeCodeChampion/mem0_bridge.py"
PROJECT_DIR="$(pwd)"

# Color codes
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

echo ""
echo -e "${BLUE}🧠 Mem0 - Session Ending...${NC}"
echo ""

# Export final state
python3 "$MEM0_BRIDGE" export -o "$PROJECT_DIR/CLAUDE-MEMORIES.md" 2>/dev/null

if [ $? -eq 0 ]; then
    echo -e "${GREEN}✅ Final memory state exported${NC}"
else
    echo -e "${RED}❌ Failed to export memories${NC}"
fi

echo ""
echo -e "${YELLOW}💡 Quick Commands:${NC}"
echo -e "  ${BLUE}ccca \"decision\"${NC}  - Save a decision before you go"
echo -e "  ${BLUE}cccd \"d\" \"r\"${NC}     - Save architectural decision"
echo -e "  ${BLUE}cccl${NC}            - List all memories"
echo -e "  ${BLUE}cccq \"query\"${NC}    - Search memories"
echo ""

# Reminder
echo -e "${YELLOW}📝 Don't forget to memorize:${NC}"
echo "  • Important decisions made"
echo "  • Code patterns established"
echo "  • Issues encountered"
echo "  • Context for next session"
echo ""
