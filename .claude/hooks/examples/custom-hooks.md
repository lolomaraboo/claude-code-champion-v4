# Custom Hook Ideas

Collection of custom hook ideas for extending ClaudeCodeChampion.

---

## 1. Test Enforcement Hook

**File:** `pre-commit.sh`
**Purpose:** Ensure tests pass before committing
**Protocols:** None (Quality assurance)

```bash
#!/bin/bash
set -euo pipefail

echo "🧪 Running tests before commit..."

pytest tests/test_protocols/ -q || {
    echo "❌ Tests failed! Fix before committing."
    exit 1
}

echo "✅ All tests passed"
exit 0
```

**Usage:**
```bash
# Link to git hooks
ln -s .claude/hooks/pre-commit.sh .git/hooks/pre-commit
```

---

## 2. Duplicate Detection Hook

**File:** `pre-create-enhanced.sh`
**Purpose:** Auto-check for duplicates when creating new files
**Protocols:** P4 (Anti-Duplication)

```bash
#!/bin/bash
set -euo pipefail

# Get file being created (passed as argument)
NEW_FILE="$1"

# Extract description from filename/path
DESCRIPTION=$(basename "$NEW_FILE" | sed 's/[_-]/ /g' | sed 's/\.[^.]*$//')

echo "🔍 Checking for duplicates: $DESCRIPTION"

# Run duplicate check
./ccc index check "$DESCRIPTION" | grep -q "DUPLICATE DETECTED" && {
    echo ""
    echo "⚠️  WARNING: Similar system may already exist!"
    echo "Review duplicate check results before proceeding."
    echo ""
    read -p "Continue anyway? (y/N): " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        exit 1
    fi
}

exit 0
```

---

## 3. Performance Monitoring Hook

**File:** `session-end-perf.sh`
**Purpose:** Track session performance metrics
**Protocols:** Custom analytics

```bash
#!/bin/bash
set -euo pipefail

PERF_LOG=".mem0/session_performance.log"
SESSION_START_FILE=".mem0/session_start_time.txt"

if [ -f "$SESSION_START_FILE" ]; then
    START_TIME=$(cat "$SESSION_START_FILE")
    END_TIME=$(date +%s)
    DURATION=$((END_TIME - START_TIME))

    # Get metrics
    COMMITS=$(git log --since="$DURATION seconds ago" --oneline | wc -l)
    FILES=$(git diff --stat | tail -1 | grep -oE '[0-9]+ files changed' | grep -oE '[0-9]+' || echo "0")

    # Log performance
    echo "$(date +%Y-%m-%d-%H:%M:%S),$DURATION,$COMMITS,$FILES" >> "$PERF_LOG"

    # Show summary
    echo "📊 Session Performance:"
    echo "   Duration: $((DURATION / 60)) minutes"
    echo "   Commits: $COMMITS"
    echo "   Files: $FILES"
    echo "   Productivity: $(( COMMITS * 100 / (DURATION / 60 + 1) )) commits/hour"
fi

exit 0
```

---

## 4. Security Scan Hook

**File:** `pre-commit-security.sh`
**Purpose:** Scan for secrets/credentials before committing
**Protocols:** P3 (Verification - extended)

```bash
#!/bin/bash
set -euo pipefail

echo "🔐 Scanning for secrets..."

# Patterns to detect
PATTERNS=(
    "API_KEY"
    "SECRET_KEY"
    "password\s*="
    "token\s*="
    "-----BEGIN PRIVATE KEY-----"
)

FOUND_SECRETS=false

for file in $(git diff --cached --name-only); do
    for pattern in "${PATTERNS[@]}"; do
        if grep -qiE "$pattern" "$file" 2>/dev/null; then
            echo "❌ Potential secret found in $file: $pattern"
            FOUND_SECRETS=true
        fi
    done
done

if [ "$FOUND_SECRETS" = true ]; then
    echo ""
    echo "⚠️  Secrets detected! Review before committing."
    exit 1
fi

echo "✅ No secrets detected"
exit 0
```

---

## 5. Auto-Classification Hook

**File:** `post-create.sh`
**Purpose:** Auto-classify new projects
**Protocols:** P1 (Classification)

```bash
#!/bin/bash
set -euo pipefail

NEW_DIR="$1"

# Check if it's a new project directory
if [ -d "$NEW_DIR" ] && [ ! -f "$NEW_DIR/.ccc-classified" ]; then
    echo "🎯 New project detected: $NEW_DIR"
    echo ""

    # Extract project name
    PROJECT_NAME=$(basename "$NEW_DIR")

    # Auto-classify
    ./ccc classify "$PROJECT_NAME" --auto -d "Auto-detected project" || {
        echo "❌ Auto-classification failed. Please classify manually:"
        echo "   ccc classify $PROJECT_NAME"
    }

    # Mark as classified
    touch "$NEW_DIR/.ccc-classified"
fi

exit 0
```

---

## 6. Backup Rotation Hook

**File:** `session-end-backup.sh`
**Purpose:** Rotate backups and clean old ones
**Protocols:** P3 (Verification - extended)

```bash
#!/bin/bash
set -euo pipefail

BACKUP_DIR=".backups"
MAX_BACKUPS=10
MAX_AGE_DAYS=30

echo "💾 Managing backups..."

# Create new backup
TIMESTAMP=$(date +%Y-%m-%d-%H-%M-%S)
BACKUP_FILE="$BACKUP_DIR/project-$TIMESTAMP.tar.gz"

tar -czf "$BACKUP_FILE" \
    --exclude=".git" \
    --exclude="node_modules" \
    --exclude=".backups" \
    --exclude="__pycache__" \
    . 2>/dev/null

echo "✅ Backup created: $BACKUP_FILE"

# Rotate old backups
BACKUP_COUNT=$(ls -1 "$BACKUP_DIR"/*.tar.gz 2>/dev/null | wc -l)

if [ "$BACKUP_COUNT" -gt "$MAX_BACKUPS" ]; then
    echo "🗑️  Rotating backups (keeping last $MAX_BACKUPS)..."
    ls -1t "$BACKUP_DIR"/*.tar.gz | tail -n +$((MAX_BACKUPS + 1)) | xargs rm -f
fi

# Delete backups older than MAX_AGE_DAYS
find "$BACKUP_DIR" -name "*.tar.gz" -mtime +$MAX_AGE_DAYS -delete 2>/dev/null

exit 0
```

---

## 7. Notification Hook

**File:** `session-end-notify.sh`
**Purpose:** Send notifications about session summary
**Protocols:** P5 (Documentation - extended)

```bash
#!/bin/bash
set -euo pipefail

# Get session summary
COMMITS=$(git log --since="8 hours ago" --oneline | wc -l)
FILES=$(git status --porcelain | wc -l)

MESSAGE="Session complete: $COMMITS commits, $FILES files modified"

# Send notification (macOS)
if command -v osascript &> /dev/null; then
    osascript -e "display notification \"$MESSAGE\" with title \"ClaudeCodeChampion\""
fi

# Send notification (Linux)
if command -v notify-send &> /dev/null; then
    notify-send "ClaudeCodeChampion" "$MESSAGE"
fi

# Log to file
echo "$(date +%Y-%m-%d-%H:%M:%S) - $MESSAGE" >> .mem0/session_log.txt

exit 0
```

---

## 8. Dependency Update Check

**File:** `session-start-deps.sh`
**Purpose:** Check for outdated dependencies
**Protocols:** Maintenance

```bash
#!/bin/bash
set -euo pipefail

echo "📦 Checking dependencies..."

# Python dependencies
if [ -f "requirements.txt" ]; then
    OUTDATED=$(pip3 list --outdated --format=columns 2>/dev/null | tail -n +3 | wc -l)

    if [ "$OUTDATED" -gt 0 ]; then
        echo "⚠️  $OUTDATED outdated Python packages"
        echo "   Run: pip3 list --outdated"
    else
        echo "✅ Python packages up to date"
    fi
fi

# Node dependencies
if [ -f "package.json" ]; then
    if command -v npm &> /dev/null; then
        npm outdated 2>/dev/null | tail -n +2 | wc -l | grep -v "^0$" && {
            echo "⚠️  Outdated npm packages detected"
            echo "   Run: npm outdated"
        } || echo "✅ npm packages up to date"
    fi
fi

exit 0
```

---

## 9. Code Quality Hook

**File:** `pre-commit-quality.sh`
**Purpose:** Run linters and formatters
**Protocols:** Quality assurance

```bash
#!/bin/bash
set -euo pipefail

echo "🎨 Checking code quality..."

# Python files
PYTHON_FILES=$(git diff --cached --name-only --diff-filter=ACM | grep "\.py$" || true)

if [ -n "$PYTHON_FILES" ]; then
    echo "Formatting Python files..."

    # Black formatter
    if command -v black &> /dev/null; then
        echo "$PYTHON_FILES" | xargs black --check || {
            echo "❌ Run: black ."
            exit 1
        }
    fi

    # isort
    if command -v isort &> /dev/null; then
        echo "$PYTHON_FILES" | xargs isort --check-only || {
            echo "❌ Run: isort ."
            exit 1
        }
    fi

    # Flake8
    if command -v flake8 &> /dev/null; then
        echo "$PYTHON_FILES" | xargs flake8 || {
            echo "❌ Fix flake8 errors"
            exit 1
        }
    fi
fi

echo "✅ Code quality checks passed"
exit 0
```

---

## 10. Smart Context Loader

**File:** `session-start-context.sh`
**Purpose:** Load relevant context based on recent activity
**Protocols:** Mem0, P4, P6

```bash
#!/bin/bash
set -euo pipefail

echo "🧠 Loading smart context..."

# Analyze recent commits to determine focus area
RECENT_FILES=$(git log --since="7 days ago" --name-only --pretty=format: | sort | uniq -c | sort -rn | head -5)

echo "📊 Most active files (last 7 days):"
echo "$RECENT_FILES" | sed 's/^/   /'
echo ""

# Find related memories
echo "🔍 Related memories:"
echo "$RECENT_FILES" | awk '{print $2}' | while read -r file; do
    KEYWORD=$(basename "$file" | sed 's/\.[^.]*$//' | sed 's/[_-]/ /g')
    python3 mem0_bridge.py search "$KEYWORD" --limit 2 2>/dev/null | sed 's/^/   /'
done

# Check for pending protocol suggestions related to active files
echo ""
echo "🤖 Relevant protocol suggestions:"
./ccc protocols suggest --pending 2>/dev/null | head -3 | sed 's/^/   /'

exit 0
```

---

## Installation

Copy desired hook to `.claude/hooks/`:

```bash
cp .claude/hooks/examples/pre-commit.sh .claude/hooks/
chmod +x .claude/hooks/pre-commit.sh
```

Or create symlink for git hooks:

```bash
ln -s ../../.claude/hooks/pre-commit.sh .git/hooks/pre-commit
```

---

## Testing

Test any hook before deploying:

```bash
bash -x .claude/hooks/your-hook.sh
```

Check performance:

```bash
time .claude/hooks/your-hook.sh
```

---

**Note:** These are examples. Customize them to fit your workflow!
