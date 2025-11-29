#!/bin/bash
# pre-session-close-auto.sh - Automated Documentation Example
# Automatically runs Protocol 5 if significant changes detected

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CCC_ROOT="$(cd "$SCRIPT_DIR/../../.." && pwd)"
cd "$CCC_ROOT" || exit 1

# Colors
YELLOW='\033[1;33m'
GREEN='\033[0;32m'
BLUE='\033[0;34m'
CYAN='\033[0;36m'
MAGENTA='\033[0;35m'
NC='\033[0m'

echo ""
echo -e "${BLUE}╔══════════════════════════════════════════════════════╗${NC}"
echo -e "${BLUE}║  ⏸️  Session Ending - Auto-Documentation            ║${NC}"
echo -e "${BLUE}╚══════════════════════════════════════════════════════╝${NC}"
echo ""

# =============================================================================
# 1. ANALYZE SESSION
# =============================================================================

echo -e "${CYAN}[1/4]${NC} ${BLUE}📊 Analyzing session...${NC}"

if [ -d ".git" ]; then
    files_changed=$(git status --porcelain 2>/dev/null | wc -l | tr -d ' ')
    commits_count=$(git log --since="8 hours ago" --oneline 2>/dev/null | wc -l | tr -d ' ')
    lines_changed=$(git diff --stat 2>/dev/null | tail -1 | grep -oE '[0-9]+ insertion|[0-9]+ deletion' | \
                    grep -oE '[0-9]+' | awk '{sum+=$1} END {print sum}' || echo "0")
else
    files_changed=0
    commits_count=0
    lines_changed=0
fi

echo -e "      Files modified: $files_changed"
echo -e "      Commits (last 8h): $commits_count"
echo -e "      Lines changed: $lines_changed"

echo ""

# =============================================================================
# 2. DETERMINE ACTION
# =============================================================================

echo -e "${CYAN}[2/4]${NC} ${BLUE}🎯 Determining action...${NC}"

# Thresholds for auto-documentation
SIGNIFICANT_FILES=5
SIGNIFICANT_COMMITS=2
SIGNIFICANT_LINES=100

AUTO_DOC=false

if [ "$files_changed" -ge "$SIGNIFICANT_FILES" ] || \
   [ "$commits_count" -ge "$SIGNIFICANT_COMMITS" ] || \
   [ "$lines_changed" -ge "$SIGNIFICANT_LINES" ]; then
    AUTO_DOC=true
    echo -e "      ${YELLOW}⚡ Significant changes detected${NC}"
    echo -e "      Triggering auto-documentation (Protocol 5)..."
else
    echo -e "      ${GREEN}✅ Session looks small, documentation optional${NC}"
fi

echo ""

# =============================================================================
# 3. RUN PROTOCOL 5 (if needed)
# =============================================================================

if [ "$AUTO_DOC" = true ]; then
    echo -e "${CYAN}[3/4]${NC} ${MAGENTA}📝 Running Protocol 5 (Documentation)...${NC}"
    echo ""

    # Run doc update in non-interactive mode
    ./ccc doc update --non-interactive 2>&1 | sed 's/^/      /'

    echo ""
    echo -e "      ${GREEN}✅ Documentation updated automatically${NC}"
else
    echo -e "${CYAN}[3/4]${NC} ${GREEN}⏭️  Skipping auto-documentation (threshold not met)${NC}"
fi

echo ""

# =============================================================================
# 4. PROTOCOL 6 ANALYSIS (Optional)
# =============================================================================

echo -e "${CYAN}[4/4]${NC} ${BLUE}🤖 Protocol 6 check...${NC}"

# Check if it's time for protocol analysis (every 5 sessions)
SESSION_COUNT_FILE=".mem0/session_count.txt"

if [ -f "$SESSION_COUNT_FILE" ]; then
    SESSION_COUNT=$(cat "$SESSION_COUNT_FILE")
else
    SESSION_COUNT=0
fi

SESSION_COUNT=$((SESSION_COUNT + 1))
echo "$SESSION_COUNT" > "$SESSION_COUNT_FILE"

if [ $((SESSION_COUNT % 5)) -eq 0 ]; then
    echo -e "      ${YELLOW}⚡ 5 sessions completed - running workflow analysis${NC}"
    echo ""

    ./ccc protocols analyze --quiet 2>&1 | sed 's/^/      /'

    echo ""
    echo -e "      ${GREEN}✅ Protocol analysis complete${NC}"
    echo -e "      ${GREEN}💡 Check suggestions:${NC} ccc protocols suggest"
else
    echo -e "      Session $SESSION_COUNT/5 - Next analysis in $((5 - SESSION_COUNT % 5)) sessions"
fi

echo ""

# =============================================================================
# FINAL SUMMARY
# =============================================================================

echo -e "${GREEN}╔══════════════════════════════════════════════════════╗${NC}"
echo -e "${GREEN}║  ✨ Session Closed Successfully                      ║${NC}"
echo -e "${GREEN}╚══════════════════════════════════════════════════════╝${NC}"
echo ""

if [ "$AUTO_DOC" = true ]; then
    echo -e "${YELLOW}📝 Changes documented automatically${NC}"
    echo -e "${GREEN}💡 Review:${NC} git log -1"
fi

echo ""

exit 0
