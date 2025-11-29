# Quick Start Guide - ClaudeCodeChampion

**Get productive with CCC in 10 minutes**

## Prerequisites

- Python 3.9+
- ClaudeCodeChampion installed at `~/ClaudeCodeChampion` (or other location)

## 1. First Time Setup (2 minutes)

```bash
cd /path/to/ClaudeCodeChampion

# Make CLI executable
chmod +x ./ccc

# Add to PATH (optional but recommended)
echo 'export PATH="$PATH:/path/to/ClaudeCodeChampion"' >> ~/.zshrc
source ~/.zshrc

# Verify installation
./ccc --version
```

## 2. Your First Commands (3 minutes)

### Check the System Inventory

```bash
# See all registered systems
./ccc index list

# Get statistics
./ccc index stats

# Search for something
./ccc index search "mem0"
```

### Create a New Project (The Right Way)

```bash
# Step 1: Classify what you're building
./ccc classify my-awesome-app

# Interactive prompts will ask:
# - What type of project? (core_module, tool, integration, user_project)
# - Where should it live?
# - What requirements does it have?

# Step 2: Check for duplicates BEFORE creating
./ccc index check "REST API for managing todos"
# It will warn you if similar systems already exist!

# Step 3: Full setup (combines classification + duplicate check)
./ccc setup-project my-api --description "REST API for user management"
```

## 3. Daily Workflow (5 minutes)

### Before Modifying Critical Files

```bash
# Verify before touching important code
./ccc verify mem0_bridge.py

# You'll see:
# - Risk level (HIGH/MEDIUM/LOW)
# - Files that depend on this
# - Required tests to run
# - Auto-backup location
```

### At End of Day/Session

```bash
# Document everything you did
./ccc doc update

# It will:
# 1. Analyze your session (files changed, commits)
# 2. Update CHANGELOG.md
# 3. Create session summary (if significant changes)
# 4. Suggest commit message
```

### Weekly: Analyze Your Workflow

```bash
# Let the system learn from your patterns
./ccc protocols analyze

# It detects:
# - Frequent rollbacks → suggests stricter verification
# - Duplicate work → suggests better P4 usage
# - Undocumented sessions → suggests automation
```

## 4. Common Scenarios

### Scenario 1: "I want to create a new tool"

```bash
# DON'T: mkdir my-tool && cd my-tool
# DO THIS:

./ccc setup-project my-tool --description "CLI tool for analyzing logs"

# CCC will:
# ✓ Check if similar tool exists (saves you from duplicate work)
# ✓ Classify as productivity_tool
# ✓ Create proper directory structure
# ✓ Initialize git repo
# ✓ Register in PROJECT-INDEX
# ✓ Create README template
```

### Scenario 2: "I need to modify core code"

```bash
# DON'T: vim mem0_bridge.py (and hope for the best)
# DO THIS:

./ccc verify mem0_bridge.py

# CCC will:
# ✓ Show you what depends on this file
# ✓ Remind you to run tests
# ✓ Create automatic backup
# ✓ Check if CHANGELOG needs update
```

### Scenario 3: "End of coding session"

```bash
# DON'T: git add . && git commit -m "stuff" && forget to document
# DO THIS:

./ccc doc update

# CCC will:
# ✓ Analyze what you changed
# ✓ Generate CHANGELOG entry (keep-a-changelog format)
# ✓ Suggest semantic commit message
# ✓ Create session summary if significant
```

### Scenario 4: "Search for existing functionality"

```bash
# DON'T: grep -r "authentication" . (and miss semantic matches)
# DO THIS:

./ccc index search "user authentication"

# CCC will:
# ✓ Semantic search (not just keywords)
# ✓ Show similarity scores
# ✓ List related systems
# ✓ Show where code lives
```

## 5. All Available Commands

### Index Management (Protocol 4)
```bash
./ccc index list                      # List all systems
./ccc index list --type core_module   # Filter by type
./ccc index search "query"            # Semantic search
./ccc index check "description"       # Check for duplicates
./ccc index stats                     # Show statistics
./ccc index add <name> <type> "purpose"  # Add system manually
./ccc index update <name> --status deprecated  # Update system
./ccc index delete <name>             # Remove system
./ccc index export                    # Export to PROJECT-INDEX.md
```

### Project Classification (Protocol 1)
```bash
./ccc classify <name>                 # Interactive classification
./ccc classify <name> --auto -d "desc"  # Auto-classify from description
```

### Project Setup (Protocol 1 + 4)
```bash
./ccc setup-project <name> -d "description"  # Full setup
./ccc setup-project <name> --dry-run         # Preview actions
./ccc setup-project <name> --skip-duplicate-check  # Skip P4 (not recommended)
./ccc setup-project <name> --external /path  # Create external project
```

### Verification (Protocol 3)
```bash
./ccc verify <file>                   # Verify file before modification
./ccc verify <file> --no-backup       # Skip auto-backup
./ccc verify <file> --force --reason "Emergency fix"  # Override (logged)
./ccc verify <file> --non-interactive  # For CI/CD
```

### Documentation (Protocol 5)
```bash
./ccc doc analyze                     # Analyze current session
./ccc doc changelog                   # Update CHANGELOG.md only
./ccc doc summary --topic "feature"   # Create session summary
./ccc doc commit                      # Suggest commit message
./ccc doc update                      # Do all of the above (interactive)
./ccc doc update --non-interactive    # Do all (auto-mode)
```

### Adaptive Protocols (Protocol 6)
```bash
./ccc protocols analyze               # Analyze workflow patterns
./ccc protocols analyze --verbose     # Show detailed analysis
./ccc protocols suggest               # List all suggestions
./ccc protocols suggest --pending     # Show only pending
./ccc protocols suggest --applied     # Show only applied
./ccc protocols show <ID>             # Show suggestion details
./ccc protocols apply <ID>            # Apply a suggestion
./ccc protocols history               # Show analysis history
```

## 6. Integration with Claude Code

The protocols work seamlessly with your Claude Code workflow through hooks!

### Claude Code Hooks

ClaudeCodeChampion includes **production-ready hooks** that integrate all 6 protocols:

- **`session-start.sh`** - Loads Mem0 context + PROJECT-INDEX stats
- **`pre-session-close.sh`** - Recommends Protocol 5 documentation
- **`pre-file-modify.sh`** - Enforces Protocol 3 verification
- **`pre-create.sh`** - Suggests Protocol 1 classification

📖 **Full Hook Documentation:** [.claude/hooks/README.md](.claude/hooks/README.md)

### Quick Hook Setup

```bash
# 1. Hooks are already installed!
ls .claude/hooks/

# 2. Make executable (if needed)
chmod +x .claude/hooks/*.sh

# 3. Test a hook
./.claude/hooks/session-start.sh
```

### Hook Examples

The `examples/` directory contains reference implementations:

- **Minimal:** `session-start-minimal.sh` - Just the basics
- **Full-featured:** `session-start-full.sh` - All 6 protocols integrated
- **Auto-doc:** `pre-session-close-auto.sh` - Automatic Protocol 5
- **Custom ideas:** `custom-hooks.md` - 10+ hook templates

### Customization

Edit hooks to match your workflow:

```bash
# Example: Add Protocol 6 suggestions to session-start.sh
echo "🤖 Protocol Suggestions:"
./ccc protocols suggest --pending | head -3
```

📖 **Read:** [.claude/hooks/README.md](.claude/hooks/README.md) for complete guide

## 7. Tips & Best Practices

### DO ✅
- Always run `./ccc index check` before creating new systems
- Use `./ccc verify` for files matching patterns: `*_bridge.py`, `.claude/hooks/*`, `*_manager.py`
- Run `./ccc doc update` at end of every significant session
- Review `./ccc protocols analyze` output weekly
- Keep PROJECT-INDEX.md updated (auto-exported by CCC)

### DON'T ❌
- Don't create projects without classification
- Don't modify critical files without verification
- Don't skip documentation for strategic changes
- Don't ignore protocol suggestions (they learn from your mistakes!)
- Don't use `--skip-duplicate-check` unless you're sure

## 8. Troubleshooting

### "ccc: command not found"
```bash
# Use full path or add to PATH
/path/to/ClaudeCodeChampion/ccc --version

# Or add alias
echo 'alias ccc="/path/to/ClaudeCodeChampion/ccc"' >> ~/.zshrc
```

### "Database not found"
```bash
# First time? Initialize
./ccc index stats  # Creates database if needed
```

### "No suggestions"
```bash
# Need more data
./ccc protocols analyze
# Runs every 5 sessions automatically
# Or manually trigger analysis
```

### "Tests failing"
```bash
# Run test suite
pytest tests/test_protocols/ -v
pytest tests/test_cli.py -v
```

## 9. Next Steps

- 📖 Read [PROTOCOLS_ARCHITECTURE.md](docs/PROTOCOLS_ARCHITECTURE.md) for deep dive
- 🎯 Try a real project with full protocol workflow
- 🔧 Customize protocols in `.protocols/global/*.yaml`
- 📊 Check out [Performance Benchmarks](docs/PERFORMANCE.md)
- 🌐 Set up [Notion Integration](docs/NOTION_INTEGRATION_README.md)

## 10. Getting Help

```bash
# General help
./ccc --help

# Command-specific help
./ccc index --help
./ccc protocols analyze --help

# Check documentation
docs/PROTOCOLS_ARCHITECTURE.md  # Technical architecture
docs/PROTOCOLS_USAGE.md         # Detailed usage guide
README.md                        # Project overview
```

---

**🏆 You're ready to use ClaudeCodeChampion like a pro!**

Start with: `./ccc setup-project my-first-app -d "My awesome project"`
