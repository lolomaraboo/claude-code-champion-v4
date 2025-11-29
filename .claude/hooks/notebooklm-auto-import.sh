#!/bin/bash
#
# NotebookLM Auto-Import Hook
# Automatically check for new NotebookLM exports in a watched directory
#
# Usage: Configure in your pre-session-close.sh or run manually
#

NOTEBOOKLM_WATCH_DIR="${NOTEBOOKLM_WATCH_DIR:-$HOME/Downloads}"
NOTEBOOKLM_IMPORT_PATTERN="notebooklm*.html"
CCC_ROOT="$(cd "$(dirname "$0")/../.." && pwd)"

# Colors
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

echo -e "${BLUE}🔍 Checking for NotebookLM exports in: $NOTEBOOKLM_WATCH_DIR${NC}"

# Find new NotebookLM exports (modified in last 7 days)
new_exports=$(find "$NOTEBOOKLM_WATCH_DIR" -maxdepth 1 -name "$NOTEBOOKLM_IMPORT_PATTERN" -mtime -7 2>/dev/null)

if [ -z "$new_exports" ]; then
    echo -e "${YELLOW}  ℹ️  No recent NotebookLM exports found${NC}"
    exit 0
fi

count=$(echo "$new_exports" | wc -l | tr -d ' ')
echo -e "${GREEN}  ✅ Found $count recent NotebookLM export(s)${NC}"

# Ask user if they want to import
echo ""
echo -e "${BLUE}📥 Would you like to import these files?${NC}"
echo "$new_exports" | while read -r file; do
    echo "  • $(basename "$file")"
done

echo ""
read -p "Import now? [y/N] " -n 1 -r
echo
if [[ $REPLY =~ ^[Yy]$ ]]; then
    cd "$CCC_ROOT" || exit 1

    echo "$new_exports" | while read -r file; do
        echo -e "${BLUE}📥 Importing: $(basename "$file")${NC}"
        ./ccc notebooklm import "$file"
        echo ""
    done

    echo -e "${GREEN}✅ Import complete!${NC}"
    echo -e "${BLUE}💡 View generated ideas: ./ccc ideas list --tags notebooklm${NC}"
else
    echo -e "${YELLOW}  Skipped import${NC}"
fi
