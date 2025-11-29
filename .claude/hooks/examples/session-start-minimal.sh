#!/bin/bash
# session-start-minimal.sh - Minimal Example
# Just shows PROJECT-INDEX stats

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CCC_ROOT="$(cd "$SCRIPT_DIR/../../.." && pwd)"
cd "$CCC_ROOT" || exit 1

# Colors
BLUE='\033[0;34m'
NC='\033[0m'

echo -e "${BLUE}📊 ClaudeCodeChampion Ready${NC}"
echo ""

# Just show quick stats
./ccc index stats 2>/dev/null || echo "PROJECT-INDEX not initialized"

echo ""
exit 0
