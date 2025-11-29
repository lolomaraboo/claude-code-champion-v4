#!/bin/bash
# Automatic Ideas Database Backup Hook
# Backs up ideas.db to markdown format
# Can be called manually or integrated into git hooks/cron jobs

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Get CCC root directory
CCC_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$CCC_ROOT"

# Check if ideas.db exists
if [ ! -f ".mem0/ideas.db" ]; then
    echo -e "${YELLOW}⚠️  No ideas.db found - skipping backup${NC}"
    exit 0
fi

# Check if ideas.db has been modified (if this is a git pre-commit hook)
if [ -n "$GIT_PRE_COMMIT" ]; then
    # Only backup if ideas.db has changes
    if ! git diff --cached --name-only | grep -q ".mem0/ideas.db"; then
        echo -e "${GREEN}✅ No changes to ideas.db - skipping backup${NC}"
        exit 0
    fi
fi

# Create backup
echo -e "${GREEN}💾 Creating ideas database backup...${NC}"

# Run backup command
if ./ccc ideas export-backup 2>&1 | grep -q "✅ Backup created"; then
    echo -e "${GREEN}✅ Ideas backup complete${NC}"

    # Show backup count
    BACKUP_COUNT=$(ls -1 .mem0/backups/IDEAS_BACKUP_*.md 2>/dev/null | wc -l)
    echo -e "${GREEN}📦 Total backups: ${BACKUP_COUNT}${NC}"

    # Cleanup old backups (keep last 10)
    if [ "$BACKUP_COUNT" -gt 10 ]; then
        echo -e "${YELLOW}🗑️  Cleaning up old backups (keeping last 10)...${NC}"
        ls -1t .mem0/backups/IDEAS_BACKUP_*.md | tail -n +11 | xargs rm -f
        echo -e "${GREEN}✅ Cleanup complete${NC}"
    fi
else
    echo -e "${RED}❌ Backup failed${NC}" >&2
    exit 1
fi

exit 0
