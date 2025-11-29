# ⚡ Quick Start - NotebookLM Integrator

Get started in 60 seconds!

## 🚀 Installation

Dependencies are already installed! ✅
- beautifulsoup4
- lxml
- html5lib
- click
- rich
- pyyaml

## 📥 Step 1: Export from NotebookLM

**Option A - DevTools (30 seconds):**
1. Open NotebookLM → Press `F12`
2. Find `elements-container` in Elements tab
3. Right-click → Copy → Copy element
4. Paste into `my_export.html`

**Option B - Use Example:**
```bash
# We have a test file ready!
cd projects/notebooklm-integrator
# Use example_notebooklm.html
```

## 📊 Step 2: Import & Analyze

```bash
# From CCC root directory
./ccc notebooklm import projects/notebooklm-integrator/example_notebooklm.html
```

**What happens:**
- ✅ Parses HTML
- ✅ Extracts 3 notes
- ✅ Analyzes content
- ✅ Detects 15+ tools
- ✅ Creates 20+ ideas automatically
- ✅ Exports to JSON & Markdown
- ✅ Emits events to Event Bus

## 🎨 Step 3: View Dashboard

```bash
./ccc notebooklm dashboard
```

**You'll see:**
- 🌟 Quality Score (0-100)
- 📊 Idea Generation Stats
- 🔧 Top Tools Chart
- 🏷️  Topics Cloud
- 📅 Import Timeline

## 💡 Step 4: Review Generated Ideas

```bash
# View all NotebookLM ideas
./ccc ideas list --tags notebooklm

# View specific categories
./ccc ideas list --tags "notebooklm,high"
```

**What you'll find:**
- Integration ideas (Docker, Kubernetes, Notion, etc.)
- Feature suggestions (dashboards, automation, etc.)
- Performance optimizations
- Bug fixes

## 🧪 Step 5: Run Tests (Optional)

```bash
cd projects/notebooklm-integrator
python3 test_notebooklm.py
```

**Expected output:**
```
🧪 NotebookLM Integrator Test Suite
✅ PASS  Parser
✅ PASS  Analyzer
✅ PASS  Advanced Patterns
✅ PASS  Event Emitter
✅ PASS  Stats Visualizer
📊 Result: 5/5 tests passed
🎉 All tests passed!
```

## 📚 Step 6: Read Documentation

```bash
# French user guide
cat projects/notebooklm-integrator/GUIDE_FR.md

# Feature documentation
cat projects/notebooklm-integrator/FEATURES.md

# Technical README
cat projects/notebooklm-integrator/README.md
```

## 🎯 Common Commands

```bash
# Import
./ccc notebooklm import <file.html>

# List all imports
./ccc notebooklm list

# Show details
./ccc notebooklm show <IMPORT_ID>

# Dashboard
./ccc notebooklm dashboard

# Stats
./ccc notebooklm stats

# Auto-import hook
./.claude/hooks/notebooklm-auto-import.sh
```

## 🔧 Configuration

Edit `projects/notebooklm-integrator/config.yaml`:

```yaml
analyzer:
  auto_create_ideas: true        # Auto-generate ideas
  min_confidence: 0.3            # Confidence threshold
  max_ideas_per_import: 20       # Max ideas to create

integration:
  emit_events: true              # Send to Event Bus
  default_tags:
    - notebooklm
    - auto-generated
```

## 🪝 Setup Auto-Import

```bash
# Edit your session-close hook
echo 'source ./.claude/hooks/notebooklm-auto-import.sh' >> .claude/hooks/pre-session-close.sh

# Or run manually
./.claude/hooks/notebooklm-auto-import.sh
```

## 🎨 Example Workflow

```bash
# 1. Import your podcast transcription
./ccc notebooklm import ~/Downloads/podcast_ai_2025.html

# 2. View the dashboard
./ccc notebooklm dashboard

# 3. Check generated ideas (30+ ideas created!)
./ccc ideas list --tags notebooklm

# 4. Promote high-priority ideas
./ccc ideas update 123 --status todo

# 5. Start working on ideas
./ccc ideas board
```

## 📊 What Gets Detected?

**Tools & Technologies:**
- DevOps: Docker, Kubernetes, Terraform
- CI/CD: GitHub Actions, GitLab CI
- AI/LLM: Claude, OpenAI, MCP, LangChain
- Monitoring: Prometheus, Grafana
- Databases: Redis, PostgreSQL, MongoDB
- Productivity: Notion, Obsidian
- Frameworks: React, FastAPI, Next.js
- ... and 40+ more patterns!

**Ideas Generated:**
- Feature suggestions
- Integration opportunities
- Performance optimizations
- Architecture improvements
- Bug fixes

## 🎯 Next Steps

1. **Import your real data**: Replace example with your NotebookLM exports
2. **Customize config**: Adjust thresholds in `config.yaml`
3. **Review ideas**: Check `./ccc ideas list --tags notebooklm`
4. **Explore dashboard**: `./ccc notebooklm dashboard`
5. **Set up automation**: Configure the auto-import hook

## ❓ Need Help?

- **Full Guide**: `GUIDE_FR.md` (French, très détaillé)
- **Features**: `FEATURES.md` (All features explained)
- **Changelog**: `CHANGELOG.md` (What's new)
- **Tests**: `python3 test_notebooklm.py`

## 🎉 That's It!

You're ready to supercharge your idea generation with NotebookLM!

**Made with ❤️ by Claude Code**
