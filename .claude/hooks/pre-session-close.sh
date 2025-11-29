#!/bin/bash
# pre-session-close.sh - Protocol 5 Hook
# Reminds to run @session-manager at end of session

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CCC_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"
cd "$CCC_ROOT" || exit 1

# Colors
YELLOW='\033[1;33m'
GREEN='\033[0;32m'
BLUE='\033[0;34m'
NC='\033[0m'

echo -e "\n${BLUE}⏸️  SESSION ENDING${NC}\n"

# Quick analysis
if [ -d ".git" ]; then
    files_changed=$(git status --porcelain | wc -l | tr -d ' ')
    commits_count=$(git log --since="8 hours ago" --oneline | wc -l | tr -d ' ')
else
    files_changed=0
    commits_count=0
fi

echo -e "${BLUE}📋 Quick Summary:${NC}"
echo -e "   Files modified: $files_changed"
echo -e "   Commits (last 8h): $commits_count"

# =============================================================================
# Protocol 5 - Documentation Recommendation
# =============================================================================

if [ "$files_changed" -ge 5 ] || [ "$commits_count" -ge 2 ]; then
    echo -e "\n${YELLOW}📝 Protocol 5: Documentation Recommended${NC}"
    echo ""
    echo -e "   ${BLUE}Significant changes detected!${NC}"
    echo ""
    echo -e "   ${GREEN}Option 1:${NC} Run agent for guided documentation"
    echo -e "      @session-manager"
    echo ""
    echo -e "   ${GREEN}Option 2:${NC} Use CLI for quick documentation"
    echo -e "      ccc doc update"
    echo ""
    echo -e "   ${GREEN}Option 3:${NC} Just update CHANGELOG"
    echo -e "      ccc doc changelog"
    echo ""
else
    echo -e "\n${GREEN}✅ Session looks small, documentation optional${NC}"
    echo -e "   ${BLUE}Files: $files_changed | Commits: $commits_count${NC}"
fi

# =============================================================================
# Protocol 6 - Adaptive Analysis Reminder
# =============================================================================

SESSION_COUNT_FILE=".mem0/session_count.txt"

if [ -f "$SESSION_COUNT_FILE" ]; then
    SESSION_COUNT=$(cat "$SESSION_COUNT_FILE")
else
    SESSION_COUNT=0
fi

SESSION_COUNT=$((SESSION_COUNT + 1))
echo "$SESSION_COUNT" > "$SESSION_COUNT_FILE"

if [ $((SESSION_COUNT % 5)) -eq 0 ]; then
    echo -e "\n${YELLOW}🤖 Protocol 6: Analysis Recommended${NC}"
    echo -e "   ${BLUE}5 sessions completed!${NC}"
    echo ""
    echo -e "   Run: ${GREEN}ccc protocols analyze${NC}"
    echo -e "   Check: ${GREEN}ccc protocols suggest${NC}"
fi

# =============================================================================
# Context Checkpoint - Save important conversations
# =============================================================================

if [ "$files_changed" -ge 3 ] || [ "$commits_count" -ge 2 ]; then
    # Significant session - create checkpoint
    if [ -f "$SCRIPT_DIR/checkpoint-context.sh" ]; then
        "$SCRIPT_DIR/checkpoint-context.sh"
    fi
fi

# =============================================================================
# Ideas Database Backup - Automatic safety backup
# =============================================================================

if [ -f "$SCRIPT_DIR/backup-ideas.sh" ]; then
    echo -e "\n${BLUE}💾 Creating ideas database backup...${NC}"
    "$SCRIPT_DIR/backup-ideas.sh"
fi

echo ""
echo -e "${BLUE}💡 Quick Reference:${NC}"
echo -e "   ccc doc update       ${BLUE}# Document this session${NC}"
echo -e "   ccc protocols analyze ${BLUE}# Learn from patterns${NC}"
echo -e "   ccc index export     ${BLUE}# Export PROJECT-INDEX${NC}"
echo ""

exit 0
