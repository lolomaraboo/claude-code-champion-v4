#!/bin/bash
# checkpoint-context.sh - Create context checkpoint before information loss
# Can be called manually or integrated into session hooks

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CCC_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"
cd "$CCC_ROOT" || exit 1

# Colors
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m'

# =============================================================================
# Context Checkpoint Creation
# =============================================================================

echo -e "\n${BLUE}💾 CONTEXT CHECKPOINT${NC}\n"

# Check if context_manager.py exists
if [ ! -f "core/context_manager.py" ]; then
    echo -e "${RED}❌ context_manager.py not found${NC}"
    exit 1
fi

# Get conversation context (from git log and changes)
CONVERSATION=""

# Add recent commits
if [ -d ".git" ]; then
    echo -e "${BLUE}📋 Analyzing recent activity...${NC}"

    COMMITS=$(git log --since="8 hours ago" --pretty=format:"%h %s" | head -10)
    if [ -n "$COMMITS" ]; then
        CONVERSATION+="RECENT COMMITS:\n$COMMITS\n\n"
    fi

    # Add files changed
    FILES_CHANGED=$(git status --porcelain | head -20)
    if [ -n "$FILES_CHANGED" ]; then
        CONVERSATION+="FILES CHANGED:\n$FILES_CHANGED\n\n"
    fi

    # Add recent diff (summary)
    DIFF_STATS=$(git diff --stat | tail -20)
    if [ -n "$DIFF_STATS" ]; then
        CONVERSATION+="CHANGES SUMMARY:\n$DIFF_STATS\n\n"
    fi
fi

# Add ideas from last 8 hours
if [ -f "ccc" ]; then
    echo -e "${BLUE}💡 Checking recent ideas...${NC}"

    RECENT_IDEAS=$(./ccc ideas list --json 2>/dev/null | python3 -c "
import sys, json
from datetime import datetime, timedelta

try:
    data = json.load(sys.stdin)
    ideas = data.get('ideas', [])
    cutoff = datetime.now() - timedelta(hours=8)

    recent = []
    for idea in ideas[:10]:  # Last 10 ideas
        created = idea.get('created_at', '')
        if created:
            try:
                idea_time = datetime.fromisoformat(created.replace('Z', '+00:00'))
                if idea_time > cutoff:
                    recent.append(f\"#{idea['id']}: {idea['title']}\")
            except:
                pass

    if recent:
        print('\n'.join(recent))
except:
    pass
" 2>/dev/null)

    if [ -n "$RECENT_IDEAS" ]; then
        CONVERSATION+="RECENT IDEAS:\n$RECENT_IDEAS\n\n"
    fi
fi

# If conversation is substantial, create checkpoint
CONV_LENGTH=${#CONVERSATION}

if [ "$CONV_LENGTH" -lt 100 ]; then
    echo -e "${YELLOW}⚠️  Not enough activity to checkpoint (${CONV_LENGTH} chars)${NC}"
    echo -e "${BLUE}💡 Checkpoint manually: ./ccc context checkpoint \"your notes\"${NC}"
    echo ""
    exit 0
fi

echo -e "${GREEN}✅ Found ${CONV_LENGTH} chars of activity${NC}"
echo ""

# Create checkpoint using Python
CHECKPOINT_ID=$(python3 - <<EOF
import sys
sys.path.insert(0, '${CCC_ROOT}')

from core.context_manager import get_context_manager

conversation = """${CONVERSATION}"""

try:
    manager = get_context_manager()
    checkpoint_id = manager.create_checkpoint(conversation)
    print(checkpoint_id)
except Exception as e:
    print(f"ERROR: {e}", file=sys.stderr)
    sys.exit(1)
EOF
)

if [ $? -eq 0 ] && [ -n "$CHECKPOINT_ID" ]; then
    echo -e "${GREEN}✅ Checkpoint created: ${CHECKPOINT_ID}${NC}"
    echo ""

    # Show checkpoint details
    python3 - <<EOF
import sys
sys.path.insert(0, '${CCC_ROOT}')

from core.context_manager import get_context_manager

try:
    manager = get_context_manager()
    checkpoint = manager.restore('${CHECKPOINT_ID}')

    if checkpoint:
        print(f"   Category: {checkpoint['category']}")
        print(f"   Importance: {checkpoint['importance']}")
        print(f"   Summary: {checkpoint['summary'][:100]}...")

        if checkpoint.get('tags'):
            print(f"   Tags: {', '.join(checkpoint['tags'][:5])}")
except Exception as e:
    pass
EOF

    echo ""
    echo -e "${BLUE}💡 Restore later: ./ccc context restore ${CHECKPOINT_ID}${NC}"
    echo -e "${BLUE}💡 Search: ./ccc context search \"query\"${NC}"
    echo ""
else
    echo -e "${RED}❌ Failed to create checkpoint${NC}"
    exit 1
fi

exit 0
