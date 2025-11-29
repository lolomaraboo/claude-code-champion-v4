# Claude Code Hooks - Protocol Integration

**Complete guide to integrating ClaudeCodeChampion's 6 protocols with Claude Code hooks.**

---

## Overview

Claude Code hooks are shell scripts that run automatically at specific lifecycle events. This directory contains hooks that integrate all 6 protocols for maximum productivity.

### Available Hooks

| Hook | Trigger | Protocols Used | Purpose |
|------|---------|----------------|---------|
| `session-start.sh` | Session starts | P4 | Show system inventory, load context |
| `pre-session-close.sh` | Before session ends | P5, P6 | Auto-document, analyze patterns |
| `pre-file-modify.sh` | Before file edit | P3 | Verify critical files |
| `pre-create.sh` | Before creating file/dir | P1, P4 | Classify & check duplicates |

---

## Quick Start (5 minutes)

### 1. Verify Hooks Are Installed

```bash
ls -la .claude/hooks/
```

You should see:
- `session-start.sh` ✅
- `pre-session-close.sh` ✅
- `pre-file-modify.sh` ✅
- `pre-create.sh` ✅

### 2. Make Hooks Executable

```bash
chmod +x .claude/hooks/*.sh
```

### 3. Test a Hook

```bash
./.claude/hooks/session-start.sh
```

You should see PROJECT-INDEX stats and context loading.

### 4. Enable in Claude Code

Hooks are automatically detected by Claude Code. No configuration needed!

---

## Hook Details

### `session-start.sh` - Session Initialization

**Triggers:** When Claude Code session starts
**Protocols:** P4 (Anti-Duplication), Mem0 (Memory)
**Duration:** ~1-2 seconds

**What it does:**
1. Exports Mem0 memories to `CLAUDE-MEMORIES.md`
2. Shows PROJECT-INDEX statistics
3. Displays recent architectural decisions
4. Provides quick tips

**Example output:**
```
🧠 Mem0 - Loading Project Memory...

✅ Memory exported to CLAUDE-MEMORIES.md

📊 Total Memories: 45

📐 Recent Architectural Decisions:
- Decided to use SQLite FTS5 for semantic search
- Decided to implement 6-protocol system

💡 Tip: Use 'cccq "query"' to search memories
💡 Context loaded from: CLAUDE-MEMORIES.md

📊 PROJECT-INDEX Statistics

Total systems: 21

By type:
  core_module: 7
  integration: 2
  productivity_tool: 4
  user_project: 8
```

**Customization:**
Edit the hook to add/remove sections. Example:

```bash
# Add protocol suggestions
echo ""
echo "🤖 Protocol Suggestions:"
./ccc protocols suggest --pending | head -5
```

---

### `pre-session-close.sh` - Session Documentation

**Triggers:** Before Claude Code session ends
**Protocols:** P5 (Documentation), P6 (Adaptive)
**Duration:** ~2-3 seconds

**What it does:**
1. Analyzes session (files changed, commits)
2. Recommends documentation if significant changes
3. Optionally auto-runs `ccc doc update`

**Example output:**
```
⏸️  SESSION ENDING

📋 Quick Summary:
   Files modified: 12
   Commits (last 8h): 3

💡 Recommendation: Run @session-manager to document changes
   Or use: ccc doc update
```

**Auto-Documentation Mode:**

To enable automatic documentation, edit the hook:

```bash
# Add at end of pre-session-close.sh
if [ "$files_changed" -ge 5 ] || [ "$commits_count" -ge 2 ]; then
    echo "🤖 Auto-documenting session..."
    ./ccc doc update --non-interactive
fi
```

**⚠️ Warning:** This will auto-commit changes. Use with caution!

---

### `pre-file-modify.sh` - Verification Guardian

**Triggers:** Before modifying files (informational)
**Protocols:** P3 (Pre-Modification Verification)
**Duration:** ~1 second

**What it does:**
1. Detects if file is critical
2. Shows verification checklist
3. Suggests backup creation
4. Shows recent modifications

**Critical file patterns:**
- `mem0_bridge.py`
- `project_manager.py`
- `cache_manager.py`
- `.claude/hooks/*.sh`
- `core/protocols/*.py`
- `ccc`
- `.protocols/global/*.yaml`

**Example output:**
```
🛡️ PROTOCOL 3: Pre-Modification Verification

You are about to modify a critical file.

To verify this file before modification:

    @protocol-guardian

Or use CLI:

    ccc verify mem0_bridge.py

The agent will:
  • Show verification checklist
  • Find dependencies
  • Suggest tests to run
  • Create backup

📋 Quick Verification Checklist:

  1. Run: pytest tests/test_mem0_bridge.py
  2. Check: project_manager.py, cache_manager.py
  3. Update: CHANGELOG.md if API changes
  4. Test: With 2+ projects
```

**Customization:**
Add your own critical file patterns in the `critical_patterns` array.

---

### `pre-create.sh` - Smart Project Creation

**Triggers:** Before creating new files/directories (if invoked manually)
**Protocols:** P1 (Classification), P4 (Anti-Duplication)
**Duration:** ~2 seconds

**What it does:**
1. Detects if creating new project/module
2. Suggests using `ccc setup-project` instead
3. Checks for duplicate systems
4. Provides classification guidance

**Example output:**
```
🎯 CREATING NEW PROJECT/MODULE?

Before creating manually, consider:

    ccc setup-project my-new-app -d "Description"

This will:
  ✓ Check for duplicates (saves you time!)
  ✓ Classify properly (P1)
  ✓ Register in PROJECT-INDEX (P4)
  ✓ Create proper structure
  ✓ Initialize git repo

💡 Quick duplicate check:

    ccc index check "user authentication service"
```

---

## Protocol Integration Map

### Full Workflow with Hooks

```
┌─────────────────────────────────────────────────────────┐
│                   SESSION START                         │
│  Hook: session-start.sh                                 │
│  • Load CLAUDE-MEMORIES.md (Mem0)                       │
│  • Show PROJECT-INDEX stats (P4)                        │
│  • Display context and tips                             │
└─────────────────────────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────┐
│                  CREATE NEW PROJECT                      │
│  Hook: pre-create.sh (manual trigger)                   │
│  • Suggest: ccc setup-project (P1 + P4)                 │
│  • Check for duplicates (P4)                            │
│  • Classify project type (P1)                           │
└─────────────────────────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────┐
│                 MODIFY CRITICAL FILE                     │
│  Hook: pre-file-modify.sh                               │
│  • Detect critical file (P3)                            │
│  • Show verification checklist (P3)                     │
│  • Suggest: ccc verify <file> (P3)                      │
└─────────────────────────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────┐
│                   SESSION CLOSE                          │
│  Hook: pre-session-close.sh                             │
│  • Analyze session changes (P5)                         │
│  • Recommend documentation (P5)                         │
│  • Optional: Auto-run ccc doc update (P5)               │
│  • Optional: Run protocols analyze (P6)                 │
└─────────────────────────────────────────────────────────┘
```

---

## Configuration Levels

### Minimal (Default)

Current hooks are **informational only** - they remind you to use protocols but don't auto-execute.

**Pros:** Non-intrusive, fast, safe
**Cons:** Requires manual action

### Moderate (Recommended)

Enable selective automation:

```bash
# In pre-session-close.sh
if [ "$commits_count" -ge 3 ]; then
    ./ccc doc changelog  # Auto-update CHANGELOG only
fi
```

**Pros:** Some automation, still safe
**Cons:** Partial manual work

### Full Automation (Advanced)

Auto-execute all protocols:

```bash
# In pre-session-close.sh
./ccc doc update --non-interactive
./ccc protocols analyze --quiet

# In session-start.sh
./ccc protocols suggest --pending | head -3
```

**Pros:** Maximum productivity
**Cons:** May slow down session start/close

---

## Customization Examples

### Example 1: Add Protocol 6 Suggestions to Session Start

```bash
# Add to session-start.sh after PROJECT-INDEX stats

echo ""
echo "🤖 Protocol Suggestions (Auto-detected):"
./ccc protocols suggest --pending --priority high | head -3

if [ $? -eq 0 ]; then
    echo ""
    echo "💡 Apply with: ccc protocols apply <ID>"
fi
```

### Example 2: Auto-Backup Before Session Close

```bash
# Add to pre-session-close.sh

echo ""
echo "💾 Creating session backup..."
./ccc index export > ".backups/PROJECT-INDEX-$(date +%Y-%m-%d).md"
echo "✅ Backup saved to .backups/"
```

### Example 3: Smart File Verification Reminder

```bash
# Add to pre-file-modify.sh for specific file types

case "$file" in
    *.yaml)
        echo "💡 YAML file: Validate with: yamllint $file"
        ;;
    *.py)
        echo "💡 Python file: Format with: black $file"
        ;;
esac
```

### Example 4: Weekly Protocol Analysis

```bash
# Add to session-start.sh

# Check if last analysis was >7 days ago
LAST_ANALYSIS=$(./ccc protocols history | head -1 | cut -d' ' -f1)
DAYS_AGO=$(( ($(date +%s) - $(date -d "$LAST_ANALYSIS" +%s 2>/dev/null || echo 0)) / 86400 ))

if [ $DAYS_AGO -gt 7 ]; then
    echo ""
    echo "⏰ It's been $DAYS_AGO days since last protocol analysis"
    echo "💡 Suggestion: Run 'ccc protocols analyze' to learn from patterns"
fi
```

---

## Testing Hooks

### Test Individual Hook

```bash
# Test session-start
./.claude/hooks/session-start.sh

# Test pre-session-close
./.claude/hooks/pre-session-close.sh

# Test pre-file-modify with file argument
./.claude/hooks/pre-file-modify.sh mem0_bridge.py
```

### Test Hook Performance

```bash
time ./.claude/hooks/session-start.sh
```

**Target:** <2 seconds for session hooks, <1 second for file hooks

### Debug Mode

Add to any hook:

```bash
set -x  # Enable debug output
```

Or run with bash -x:

```bash
bash -x ./.claude/hooks/session-start.sh
```

---

## Troubleshooting

### Hook Not Running

1. **Check permissions:**
   ```bash
   ls -la .claude/hooks/
   # Should show -rwxr-xr-x (executable)
   ```

2. **Make executable:**
   ```bash
   chmod +x .claude/hooks/*.sh
   ```

3. **Check for errors:**
   ```bash
   bash -x ./.claude/hooks/session-start.sh
   ```

### Hook Too Slow

1. **Profile the hook:**
   ```bash
   time ./.claude/hooks/session-start.sh
   ```

2. **Common slow operations:**
   - `git log` with many commits
   - Large file searches
   - Network calls (avoid in hooks!)

3. **Optimize:**
   - Add timeouts: `timeout 1s command`
   - Limit output: `head -10`
   - Cache results

### ccc Command Not Found

```bash
# In hook, use full path
CCC_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
"$CCC_ROOT/ccc" index stats
```

---

## Best Practices

### DO ✅

- Keep hooks fast (<2 seconds)
- Use non-blocking operations
- Provide clear, actionable output
- Test hooks before deploying
- Use full paths for commands
- Add error handling (`set -euo pipefail`)
- Make hooks optional (non-breaking)

### DON'T ❌

- Don't make network calls (too slow)
- Don't modify user files without permission
- Don't block session start/close
- Don't use interactive prompts
- Don't ignore errors silently
- Don't hardcode paths (use relative)

---

## Advanced: Custom Hooks

### Create Your Own Hook

1. **Create hook file:**
   ```bash
   touch .claude/hooks/pre-commit.sh
   chmod +x .claude/hooks/pre-commit.sh
   ```

2. **Add standard header:**
   ```bash
   #!/bin/bash
   set -euo pipefail

   SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
   CCC_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"
   cd "$CCC_ROOT" || exit 1
   ```

3. **Add your logic:**
   ```bash
   # Run tests before commit
   echo "🧪 Running tests..."
   pytest tests/test_protocols/ -q || {
       echo "❌ Tests failed! Fix before committing."
       exit 1
   }
   ```

4. **Test it:**
   ```bash
   ./.claude/hooks/pre-commit.sh
   ```

---

## Examples Directory

The `examples/` directory contains reference implementations:

- `examples/session-start-minimal.sh` - Bare minimum
- `examples/session-start-full.sh` - All protocols integrated
- `examples/pre-session-close-auto.sh` - With automation
- `examples/custom-hooks.md` - Custom hook ideas

---

## Integration with Other Tools

### Git Hooks

```bash
# .git/hooks/pre-commit
#!/bin/bash
# Run Protocol 3 verification on staged files

for file in $(git diff --cached --name-only); do
    if [[ "$file" == *"mem0_bridge.py"* ]] || [[ "$file" == *"core/protocols/"* ]]; then
        echo "Verifying critical file: $file"
        ./ccc verify "$file" --non-interactive || exit 1
    fi
done
```

### CI/CD

```yaml
# .github/workflows/protocols.yml
name: Protocol Checks
on: [push]
jobs:
  verify:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v2
      - name: Run Protocol Verification
        run: |
          ./ccc index check "duplicate check"
          ./ccc protocols analyze --non-interactive
```

---

## Support

- **Documentation:** [QUICK_START.md](../../QUICK_START.md)
- **Architecture:** [docs/PROTOCOLS_ARCHITECTURE.md](../../docs/PROTOCOLS_ARCHITECTURE.md)
- **CLI Help:** `./ccc --help`

---

**Last Updated:** 2025-11-14
**Version:** 5.0.0
**Protocol System:** Phase 7 Complete
