# Protocols Architecture - ClaudeCodeChampion V2

**Date:** 2025-11-13
**Version:** 1.0
**Status:** Architecture Design (Phase 0)

---

## 🎯 Vision

**Goal:** Port V1 APP_HOME's 6 proven protocols to ClaudeCodeChampion V2 while leveraging V2's modern architecture (mem0, MCP, Python).

**Approach:** **Multi-Layer Integration**
- **Storage:** Mem0 (dynamic) + YAML files (static configuration)
- **Enforcement:** Hooks (automatic) + Agents (intelligent) + Scripts (manual)
- **Hierarchy:** Global protocols (CCC-wide) + Per-Project protocols (optional)

---

## 📐 Core Principles

### 1. Separation of Concerns

**TodoWrite (Claude Code built-in)** ≠ **TODO.md (persistent todos)**

- **TodoWrite:** Session-scoped, managed by Claude Code, disappears after session
- **TODO.md:** Git-versioned, persistent across sessions, displayed in SEPARATE terminal
- **Why separate?** V1 experience showed mixing them causes confusion

**Solution:** `scripts/todo_watcher.py` - Rich TUI dashboard in separate terminal window

---

### 2. Hybrid Project Architecture

**ClaudeCodeChampion supports 3 types of projects:**

| Type | Location | Memory | Example |
|------|----------|--------|---------|
| **System Projects** | `ClaudeCodeChampion/{organisator,memory_guard,etc}` | `.mem0/system_projects/` | organisator |
| **Internal User Projects** | `ClaudeCodeChampion/projects/my-app/` | `.mem0/user_projects/` | Internal tools |
| **External User Projects** | `~/projects/my-app/` (anywhere) | `.mem0/user_projects/` | Client work |

**Detection:** If `.ccc-project` file exists in project root → External project, otherwise → Internal

**`.ccc-project` file format (portable):**
```json
{
  "project_name": "my-app",
  "ccc_root": "~/ClaudeCodeChampion",  // Supports: ~/, relative, $ENV_VAR, absolute
  "protocols": {
    "enabled": true,
    "custom_file": "protocols.yaml"
  }
}
```

**Path Resolution (multi-machine support):**
```python
# core/protocols/project_detector.py

def resolve_ccc_root(ccc_root: str) -> Path:
    """
    Resolve CCC root path in portable way.

    Supports:
    - Tilde expansion: ~/ClaudeCodeChampion
    - Environment variables: $CCC_ROOT or ${HOME}/ClaudeCodeChampion
    - Relative paths: ../../ClaudeCodeChampion (from project dir)
    - Absolute paths: /Users/user/ClaudeCodeChampion (fallback)

    Returns absolute, normalized Path.
    """
    # 1. Expand environment variables
    expanded = os.path.expandvars(ccc_root)

    # 2. Expand tilde (~)
    expanded = os.path.expanduser(expanded)

    # 3. If still relative, resolve from project directory
    path = Path(expanded)
    if not path.is_absolute():
        project_dir = Path.cwd()  # Assumes run from project root
        path = (project_dir / path).resolve()

    # 4. Validate that CCC root exists
    if not path.exists():
        raise FileNotFoundError(
            f"CCC root not found: {path}\n"
            f"Original specification: {ccc_root}\n"
            f"Make sure ClaudeCodeChampion is installed and path is correct."
        )

    # 5. Validate it's actually a CCC installation
    required_markers = [path / "mem0_bridge.py", path / ".mem0"]
    if not all(m.exists() for m in required_markers):
        raise ValueError(
            f"Directory exists but is not a valid CCC installation: {path}\n"
            f"Missing: {[str(m) for m in required_markers if not m.exists()]}"
        )

    return path


def detect_project_config(project_dir: Path = None) -> Optional[dict]:
    """
    Detect if project has .ccc-project file.

    Returns parsed config or None if not a CCC project.
    """
    if not project_dir:
        project_dir = Path.cwd()

    config_file = project_dir / ".ccc-project"
    if not config_file.exists():
        return None

    with open(config_file) as f:
        config = json.load(f)

    # Resolve portable path
    config['ccc_root_resolved'] = resolve_ccc_root(config['ccc_root'])

    # Derive memory path from CCC root + project name
    config['memory_path'] = (
        config['ccc_root_resolved'] / '.mem0' / 'user_projects' / config['project_name']
    )

    return config
```

**Recommended Patterns by Environment:**

| Environment | Recommended `ccc_root` | Example |
|-------------|------------------------|---------|
| **Same machine** | Relative path | `../../ClaudeCodeChampion` |
| **Multi-machine (same user)** | Tilde expansion | `~/ClaudeCodeChampion` |
| **Multi-machine (Docker/CI)** | Environment variable | `$CCC_ROOT` |
| **Shared team setup** | Environment variable | `${WORKSPACE}/ClaudeCodeChampion` |
| **Fallback** | Absolute path | `/Users/user/ClaudeCodeChampion` |

**Migration from absolute paths:**
```bash
# scripts/migrate_ccc_project_paths.py
# Converts absolute paths to portable format

# Before: "/Users/alice/ClaudeCodeChampion"
# After:  "~/ClaudeCodeChampion"  (portable across Alice's machines)
```

---

### 3. Multi-Layer Protocol Implementation

Each protocol uses **3 layers:**

```
┌─────────────────────────────────────────────────────────────┐
│ Layer 1: STORAGE (Knowledge Base)                           │
│ - Mem0 memories (dynamic, searchable)                       │
│ - YAML config files (static, version-controlled)            │
└─────────────────────────────────────────────────────────────┘
                           ↓
┌─────────────────────────────────────────────────────────────┐
│ Layer 2: LOGIC (Python Modules)                             │
│ - core/protocols/*.py (business logic)                      │
│ - Validation, analysis, suggestions                         │
└─────────────────────────────────────────────────────────────┘
                           ↓
┌─────────────────────────────────────────────────────────────┐
│ Layer 3: ENFORCEMENT (Hooks, Agents, CLI)                   │
│ - Hooks: Automatic triggers (pre-session-start, etc.)       │
│ - Agents: Intelligent assistants (@systems-checker, etc.)   │
│ - CLI: Manual commands (ccc classify, etc.)                 │
└─────────────────────────────────────────────────────────────┘
```

**Example - P4 Anti-Duplication:**

- **Layer 1:** `PROJECT-INDEX.md` (storage) + mem0 memories (tag: `system:inventory`)
- **Layer 2:** `core/protocols/project_index.py` (search, update, validation)
- **Layer 3:** `@systems-checker` agent (auto-invoked before creation) + `.claude/hooks/pre-create.sh`

---

## 🚀 Quick Start Guide

**Goal:** Get value from protocols in 10 minutes.

### Scenario: Creating a New User Project

**Without protocols (risky):**
```bash
mkdir my-app && cd my-app
# ... start coding ... (might duplicate existing work, break things, forget to document)
```

**With protocols (safe):**
```bash
# Step 1: Classify (30 seconds)
$ ccc classify my-app
> Type: User Project
> Location: ~/projects/my-app
> ✅ Validated

# Step 2: Check for duplicates (30 seconds)
$ ccc check-duplicate "REST API for user management"
> ⚠️  SIMILAR SYSTEM: existing-auth-service (75% match)
> Recommendation: Extend existing OR justify new
> Choice: Extend existing ✓

# Step 3: Make changes safely (5 minutes)
$ vim existing-auth-service/api.py
> ⚠️  CRITICAL FILE: Verification checklist required
> [ ] Run tests
> [ ] Update CHANGELOG
> Proceed? y

# Step 4: Document (3 minutes, at end of session)
$ ccc doc update --auto
> ✅ CHANGELOG.md updated
> ✅ PROJECT-INDEX.md updated
> 📝 Commit message generated

# Total time: ~10 minutes
# Value: Prevented duplication, safe modification, auto-documented
```

**Key Benefits:**
- **P4 Anti-Duplication:** Saved ~4 hours of duplicate work
- **P3 Verification:** Prevented potential breakage (saved ~2 hours debugging)
- **P5 Documentation:** Saved ~30 minutes of manual changelog updates
- **Total ROI:** ~6.5 hours saved in first use

**Progressive Adoption:**
1. **Week 1:** Use P4 (check-duplicate) before creating anything
2. **Week 2:** Add P3 (verification) for critical files
3. **Week 3:** Enable P5 (doc automation) at session end
4. **Week 4+:** Let P6 (adaptive) suggest custom protocols

---

## 🗂️ Directory Structure

### Complete V2 Structure After Migration

```
ClaudeCodeChampion/
│
├── .protocols/                          # NEW: Protocol Configuration
│   ├── global/                          # CCC-wide protocols (mandatory)
│   │   ├── classification.yaml          # P1: Project types, validation rules
│   │   ├── verification.yaml            # P3: Critical files, checklists
│   │   ├── anti_duplication.yaml        # P4: Search patterns, exclusions
│   │   ├── documentation.yaml           # P5: CHANGELOG format, frequency
│   │   └── adaptive.yaml                # P6: Pattern detection settings
│   │
│   └── projects/                        # Per-project protocols (optional)
│       ├── my-saas-app/
│       │   └── protocols.yaml           # Custom rules for this project
│       └── client-website/
│           └── protocols.yaml
│
├── core/
│   └── protocols/                       # NEW: Protocol Logic (Python)
│       ├── __init__.py
│       ├── classify_project.py          # P1: Interactive classification
│       ├── verify_modification.py       # P3: Pre-modification checks
│       ├── project_index.py             # P4: PROJECT-INDEX.md management
│       ├── doc_manager.py               # P5: CHANGELOG, session summaries
│       ├── adaptive_protocols.py        # P6: Workflow analysis & suggestions
│       └── setup_project.py             # Full project scaffolding
│
├── .claude/                             # NEW: Claude Code Integration
│   ├── agents/                          # Intelligent assistants
│   │   ├── systems-checker.md           # P4 enforcer (ported from V1)
│   │   ├── session-manager.md           # P5 enforcer (ported from V1)
│   │   ├── protocol-guardian.md         # P3 enforcer (NEW)
│   │   └── brutal-critic.md             # Enhanced with P6 (protocol suggestions)
│   │
│   └── hooks/                           # Automatic triggers
│       ├── pre-session-start.sh         # Load active project, remind TODO watcher
│       ├── pre-session-close.sh         # Trigger @session-manager, suggest commit
│       └── pre-file-modify.sh           # Trigger @protocol-guardian for critical files
│
├── .mem0/                               # Memory Storage (UPDATED)
│   ├── projects.json                    # All projects registry
│   ├── active_project                   # Current project
│   │
│   ├── system_projects/                 # CCC's own modules
│   │   ├── organisator/
│   │   ├── memory_guard/
│   │   └── notification_system/
│   │
│   └── user_projects/                   # User work projects
│       ├── my-app/
│       │   ├── config.json
│       │   ├── tags.json
│       │   ├── backups/
│       │   └── .todowrite-state.json    # TodoWrite sync state
│       └── client-website/
│
├── mem0_bridge.py                       # Core API (enhanced with protocol hooks)
├── project_manager.py                   # Multi-project manager (enhanced)
├── cache_manager.py
├── tag_manager.py
│
├── organisator/                         # Existing tools
├── memory_guard/
├── notification_system/
├── vps_api/
│
├── scripts/
│   ├── todo_watcher.py                  # NEW: Terminal TODO.md dashboard
│   └── setup_protocols.sh               # NEW: One-time protocol installation
│
├── ccc                                  # NEW: CLI Wrapper (executable)
│
├── PROJECT-INDEX.md                     # NEW: System inventory (ported from V1)
├── CHANGELOG.md                         # Enhanced with P5 automation
├── TODO.md                              # NEW: Persistent todos (viewed in separate terminal)
│
├── docs/
│   ├── PROTOCOLS_ARCHITECTURE.md        # This file
│   ├── PROTOCOLS.md                     # User guide (ported + adapted from V1)
│   ├── PROTOCOLS_USAGE.md               # How to use protocols daily
│   ├── MIGRATION_FROM_V1.md             # V1 → V2 migration guide
│   └── ...
│
└── tests/
    └── test_protocols/                  # Protocol-specific tests
        ├── test_classify.py
        ├── test_verify.py
        ├── test_project_index.py
        └── test_adaptive.py
```

---

## 📋 The 6 Protocols - Implementation Details

### Protocol 1: Classification

**Principle:** ALWAYS classify before creating (AGENT/HOOK/TOOL/PROJECT/etc.)

**V1 Implementation:** Shell script `classify-project.sh` (9,851 lines)

**V2 Adaptation:**

**Layer 1 - Storage:**
```yaml
# .protocols/global/classification.yaml
project_types:
  core_module:
    description: "Core CCC functionality (mem0_bridge, cache_manager, etc.)"
    location: "ClaudeCodeChampion/"
    requires:
      - tests_coverage_min: 80
      - documentation: true

  productivity_tool:
    description: "Standalone tools (organisator, memory_guard, etc.)"
    location: "ClaudeCodeChampion/{name}/"
    requires:
      - cli_interface: true
      - mcp_integration: optional

  integration:
    description: "External service integrations (Notion MCP, Perplexity, etc.)"
    location: "ClaudeCodeChampion/{name}_integration/"
    requires:
      - mcp_protocol: true
      - tests: true

  user_project:
    description: "User's work projects"
    location: ["ClaudeCodeChampion/projects/{name}/", "~/{anywhere}/{name}/"]
    requires:
      - git_repo: true
      - github_repo: recommended
      - mem0_project: true

validation_rules:
  naming_convention: "kebab-case"
  forbidden_names: ["test", "temp", "new", "project"]
  max_name_length: 50
```

**Layer 2 - Logic:**
```python
# core/protocols/classify_project.py

class ProjectClassifier:
    def __init__(self, config_path: str = ".protocols/global/classification.yaml"):
        self.config = load_yaml(config_path)
        self.mem0 = Mem0Bridge()

    def classify_interactive(self, name: str) -> ProjectType:
        """Interactive CLI classification"""
        # Ask user questions
        # Validate against config
        # Store classification in mem0
        # Return ProjectType enum

    def validate_classification(self, name: str, type: ProjectType) -> ValidationResult:
        """Check if classification makes sense"""
        # Check existing similar projects
        # Validate naming convention
        # Check requirements met
```

**Layer 3 - Enforcement:**
- **CLI:** `ccc classify my-new-thing` (manual)
- **Hook:** `pre-create.sh` auto-invokes classifier
- **Mem0:** Stores classification as memory (tag: `classification:{name}`)

**Usage:**
```bash
# Interactive
$ ccc classify my-new-feature

🎯 Classify: my-new-feature

What type of project?
1. Core Module (mem0_bridge, cache_manager style)
2. Productivity Tool (organisator, memory_guard style)
3. Integration (Notion MCP, Perplexity style)
4. User Project (your work)

Choice (1-4): 4

✅ Classified as: User Project
📁 Recommended location: ~/projects/my-new-feature/
📝 Requirements:
   - Git repo: Required
   - GitHub repo: Recommended
   - Mem0 project: Required

Proceed with setup? (y/n): y
```

---

### Protocol 2: New Project Creation

**NOTE:** Not a standalone protocol in V2, but integrated into Protocol 1 (Classification) workflow.

**Functionality absorbed by:** `core/protocols/setup_project.py` (see Phase 6)

---

### Protocol 3: Pre-Modification Verification

**Principle:** "If it works, don't touch it" - ALWAYS verify before modifying critical files

**V1 Implementation:** Mindset/checklist (not automated)

**V2 Enhancement:** AUTOMATED verification!

**Layer 1 - Storage:**
```yaml
# .protocols/global/verification.yaml
critical_files:
  - pattern: "mem0_bridge.py"
    reason: "Core API - affects all projects"
    checklist:
      - "Run full test suite (pytest tests/)"
      - "Update CHANGELOG.md if API changes"
      - "Check dependent modules: project_manager.py, cache_manager.py"

  - pattern: ".claude/hooks/*.sh"
    reason: "Runs every session - bugs affect all users"
    checklist:
      - "Test hook manually: bash .claude/hooks/pre-session-start.sh"
      - "Verify exit codes (must be 0)"
      - "Check for undefined variables (set -u)"

  - pattern: "project_manager.py"
    reason: "Multi-project isolation - data loss risk"
    checklist:
      - "Test with 2+ projects"
      - "Verify isolation (no cross-contamination)"
      - "Backup .mem0/projects.json before commit"

auto_backup:
  enabled: true
  critical_patterns: ["*.py", ".claude/hooks/*"]
  backup_dir: ".backups/pre-modify/"

dependency_check:
  enabled: true
  methods:
    - "grep -r 'import {filename}' ."
    - "grep -r 'from {filename} import' ."
```

**Layer 2 - Logic:**
```python
# core/protocols/verify_modification.py

class ModificationVerifier:
    def check_file(self, file_path: str) -> VerificationResult:
        """Check if file is critical and needs verification"""
        # Load .protocols/global/verification.yaml
        # Check if file matches critical_patterns
        # Return checklist if critical

    def find_dependencies(self, file_path: str) -> List[str]:
        """Find all files that depend on this file"""
        # grep for imports
        # parse Python AST
        # return list of dependent files

    def suggest_tests(self, file_path: str) -> List[str]:
        """Suggest which tests to run"""
        # Find test files for this module
        # Check if tests exist
        # return test commands
```

**Layer 3 - Enforcement:**
- **Agent:** `@protocol-guardian` - Shows checklist before modifying critical files
- **Hook:** `pre-file-modify.sh` - Auto-triggers guardian for critical files
- **CLI:** `ccc verify {file}` - Manual verification

**Usage:**
```bash
# Automatic (via hook)
$ vim mem0_bridge.py

⚠️  PROTOCOL GUARDIAN: Critical File Detected

File: mem0_bridge.py
Risk: HIGH (Core API affects all projects)

📋 Checklist before modification:
  [ ] Run full test suite (pytest tests/)
  [ ] Update CHANGELOG.md if API changes
  [ ] Check dependent modules: project_manager.py, cache_manager.py

Dependencies found (3 files will be affected):
  - project_manager.py (imports Mem0Bridge)
  - cache_manager.py (imports Mem0Bridge)
  - tests/test_mem0_bridge.py

✅ Auto-backup created: .backups/pre-modify/mem0_bridge.py.2025-11-13-14-30

Proceed with edit? (y/n):
```

---

### Protocol 4: Anti-Duplication

**Principle:** "REUSE before CREATE" - Verify PROJECT-INDEX.md before creating anything

**V1 Implementation:**
- `PROJECT-INDEX.md` (inventory)
- `@systems-checker` agent (13,968 lines)

**V2 Adaptation:** Port + enhance with mem0 search

**Layer 1 - Storage:**
```yaml
# .protocols/global/anti_duplication.yaml
search_sources:
  - "PROJECT-INDEX.md"          # Primary inventory
  - "mem0 memories"              # Dynamic system knowledge
  - "README.md"                  # High-level description
  - "docs/**/*.md"               # Documentation

search_patterns:
  code_similarity:
    - "grep -r 'class {name}' ."
    - "grep -r 'def {name}' ."

  documentation:
    - "grep -i '{keyword}' PROJECT-INDEX.md"
    - "grep -i '{keyword}' README.md"

thresholds:
  similarity_warning: 70    # % similarity triggers warning
  similarity_block: 90      # % similarity blocks creation
```

**PROJECT-INDEX Database (SQLite) - Replaces markdown for performance:**

**Schema:**
```sql
-- .mem0/project_index.db

CREATE TABLE systems (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT UNIQUE NOT NULL,
    type TEXT NOT NULL, -- core_module, productivity_tool, integration, user_project
    purpose TEXT NOT NULL,
    location TEXT NOT NULL,
    dependencies TEXT, -- JSON array
    used_by TEXT, -- JSON array
    loc INTEGER,
    created_date TEXT NOT NULL,
    status TEXT NOT NULL, -- active, deprecated, archived
    metadata TEXT, -- JSON for flexible extensions
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE patterns (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT UNIQUE NOT NULL,
    location TEXT NOT NULL, -- File paths implementing this pattern
    when_to_use TEXT NOT NULL,
    how_to_use TEXT NOT NULL,
    examples TEXT, -- JSON array of example system IDs
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE dependencies (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    system_id INTEGER NOT NULL,
    depends_on_id INTEGER NOT NULL,
    dependency_type TEXT, -- imports, calls, extends, etc.
    FOREIGN KEY (system_id) REFERENCES systems(id),
    FOREIGN KEY (depends_on_id) REFERENCES systems(id),
    UNIQUE(system_id, depends_on_id)
);

-- Full-text search for semantic similarity
CREATE VIRTUAL TABLE systems_fts USING fts5(
    name, purpose, content='systems', content_rowid='id'
);

-- Triggers to keep FTS in sync
CREATE TRIGGER systems_ai AFTER INSERT ON systems BEGIN
  INSERT INTO systems_fts(rowid, name, purpose) VALUES (new.id, new.name, new.purpose);
END;

CREATE TRIGGER systems_ad AFTER DELETE ON systems BEGIN
  DELETE FROM systems_fts WHERE rowid = old.id;
END;

CREATE TRIGGER systems_au AFTER UPDATE ON systems BEGIN
  UPDATE systems_fts SET name = new.name, purpose = new.purpose WHERE rowid = new.id;
END;

-- Indexes for performance
CREATE INDEX idx_systems_type ON systems(type);
CREATE INDEX idx_systems_status ON systems(status);
CREATE INDEX idx_systems_name ON systems(name);
```

**Example Data:**
```sql
INSERT INTO systems (name, type, purpose, location, dependencies, status, created_date) VALUES
('mem0_bridge.py', 'core_module', 'Main API for mem0 persistent memory',
 'ClaudeCodeChampion/mem0_bridge.py', '["requests", "mem0"]', 'active', '2025-10-15'),

('organisator', 'productivity_tool', 'Code analysis and reorganization (AST parsing, architecture detection)',
 'ClaudeCodeChampion/organisator/', '["ast", "click", "rich"]', 'active', '2025-09-01');

INSERT INTO patterns (name, location, when_to_use, how_to_use) VALUES
('MCP Server Integration', 'notion_integration.py, mem0_mcp_server.py',
 'Adding new external service integration',
 'Implement MCP protocol, register with Claude Code');
```

**Why SQLite over Markdown:**
- **Performance:** FTS5 full-text search ~100x faster than grep
- **Relationships:** Native foreign keys for dependencies
- **Queries:** Complex searches (e.g., "find all systems using mem0_bridge AND type=tool")
- **Scalability:** Handles 1000+ systems without degradation
- **Atomic Updates:** ACID transactions prevent corruption
- **Backward Compatibility:** Export to markdown on demand for human reading

**Migration Strategy:**
1. Parse existing PROJECT-INDEX.md (one-time)
2. Populate SQLite database
3. Keep markdown as VIEW-ONLY (generated from DB)
4. All updates go through `project_index.py` → SQLite → regenerate markdown

**Layer 2 - Logic:**
```python
# core/protocols/project_index.py

class ProjectIndex:
    def __init__(self, index_path: str = "PROJECT-INDEX.md"):
        self.index_path = index_path
        self.mem0 = Mem0Bridge()

    def search(self, query: str) -> List[SearchResult]:
        """Search for similar systems/code"""
        # Parse PROJECT-INDEX.md
        # Search mem0 memories (tag: system:inventory)
        # grep codebase
        # Return ranked results with similarity scores

    def add_entry(self, name: str, type: str, metadata: dict):
        """Add new system to PROJECT-INDEX.md"""
        # Validate format
        # Insert in correct section
        # Update mem0 with tag system:inventory

    def detect_duplicates(self, description: str) -> DuplicationReport:
        """Detect if similar system exists"""
        # Semantic search via mem0
        # Keyword search in PROJECT-INDEX.md
        # Calculate similarity scores
        # Return report with recommendations
```

**Layer 3 - Enforcement:**
- **Agent:** `@systems-checker` - Auto-invoked before creation
- **Hook:** `pre-create.sh` - Blocks creation if high similarity
- **CLI:** `ccc check-duplicate "{description}"`

**Usage:**
```bash
# Automatic (via @systems-checker)
User: "I want to create a CLI for TODO management"

@systems-checker: 🔍 Checking for existing systems...

⚠️ SIMILAR SYSTEM DETECTED

What you want: CLI for TODO management

✅ Existing System: scripts/todo_watcher.py
   Type: Productivity Tool
   Purpose: Terminal TODO.md dashboard with Rich TUI
   Similarity: 85%

💡 Recommendation: REUSE
   - Extend todo_watcher.py with CLI commands
   - Add to ccc wrapper: `ccc todo add`, `ccc todo complete`

Alternative: Create new if significantly different
   - Requires justification
   - Must update PROJECT-INDEX.md

Proceed with creation? (y/n):
```

---

### Protocol 5: Documentation Systématique

**Principle:** "Document intelligently" - Batch documentation at end of session

**V1 Implementation:**
- Option C (Batch end of session)
- `@session-manager` agent
- `pre-session-close.sh` hook

**V2 Adaptation:** Port + integrate mem0 for session memory

**Layer 1 - Storage:**
```yaml
# .protocols/global/documentation.yaml
changelog_format: "keep-a-changelog"  # https://keepachangelog.com

sections:
  - name: "Added"
    trigger_keywords: ["create", "add", "new", "implement"]
  - name: "Changed"
    trigger_keywords: ["update", "modify", "refactor", "enhance"]
  - name: "Fixed"
    trigger_keywords: ["fix", "bug", "resolve", "patch"]
  - name: "Removed"
    trigger_keywords: ["delete", "remove", "deprecate"]

session_summary_triggers:
  - changes_count_min: 5           # Create summary if 5+ changes
  - strategic_changes: true        # Always if strategic (new protocol, major refactor)
  - commits_count_min: 3           # Create if 3+ commits

project_index_update_triggers:
  - new_system_created: true       # Always update if new system
  - system_deleted: true           # Always update if system removed

automation:
  batch_mode: true                 # Batch at end of session (not real-time)
  auto_commit_suggest: true        # Suggest git commit message
  sync_notion: true                # Sync to Notion if configured
```

**Layer 2 - Logic:**
```python
# core/protocols/doc_manager.py

class DocumentationManager:
    def __init__(self):
        self.mem0 = Mem0Bridge()
        self.config = load_yaml(".protocols/global/documentation.yaml")

    def analyze_session(self) -> SessionSummary:
        """Analyze current session memories"""
        # Get all memories with tag: session:{date}
        # Extract: files changed, todos completed, new systems
        # Categorize changes (Added/Changed/Fixed/Removed)
        # Return structured summary

    def generate_changelog_entry(self, summary: SessionSummary) -> str:
        """Generate CHANGELOG.md entry"""
        # Format according to keep-a-changelog
        # Group by category
        # Add links to commits if available

    def should_create_session_summary(self, summary: SessionSummary) -> bool:
        """Decide if session summary needed"""
        # Check triggers in config
        # Return True if any trigger met

    def update_project_index(self, changes: List[SystemChange]):
        """Update PROJECT-INDEX.md"""
        # Add new systems
        # Remove deleted systems
        # Update metadata
```

**Layer 3 - Enforcement:**
- **Agent:** `@session-manager` - Called at end of session
- **Hook:** `pre-session-close.sh` - Reminds to run @session-manager
- **CLI:** `ccc doc update` - Manual documentation

**Usage:**
```bash
# End of session
$ exit  # Triggers pre-session-close.sh

⏸️  SESSION ENDING

📋 Session Summary:
   - Todos completed: 3
   - Files modified: 7
   - Commits: 2
   - New systems: 0

💡 Recommendation: Run @session-manager to document changes

Continue exit? (y/n): n

# User runs session manager
@session-manager --close

📊 SESSION MANAGER: Analyzing Session

Session Analysis:
- Duration: 3h 45min
- Completed todos:
  ✓ P0-2: Document VPS costs (SUSTAINABILITY.md)
  ✓ P0-5: Implement cache invalidation
  ✓ Analyze V1 protocols

- Files modified (7):
  • SUSTAINABILITY.md (+57 lines)
  • mem0_bridge.py (+12 lines)
  • tests/test_cache_invalidation.py (+2 lines - fixes)
  • docs/PROTOCOLS_ARCHITECTURE.md (+850 lines - NEW)

- Commits (2):
  • eae3dca: "feat: P0-2 and P0-5 complete"
  • [unstaged changes]

📝 Generated CHANGELOG.md entry:

## [2025-11-13]

### Added
- **VPS Cost Documentation** - Documented Hostinger hosting (€4-8/month) in SUSTAINABILITY.md
- **Protocol Architecture** - Created comprehensive architecture doc for V1→V2 migration (850 lines)

### Changed
- **Cache Invalidation** - Implemented invalidation calls in mem0_bridge.py (4 methods: add, update, delete, add_tags)
- **Test Fixes** - Fixed cache invalidation test signatures

Would you like to:
1. ✅ Update CHANGELOG.md with this entry
2. Update PROJECT-INDEX.md (no new systems)
3. Create session summary (3 strategic changes detected)
4. Suggest commit message
5. All of the above

Choice (1-5): 5

✅ CHANGELOG.md updated
⏭️  PROJECT-INDEX.md (no changes needed)
✅ Session summary created: session-summaries/2025-11-13-protocols-planning.md
📝 Suggested commit message:

feat: Complete P0-2, P0-5 and design protocol architecture

- Document VPS costs (Hostinger €4-8/month)
- Implement cache invalidation in mem0_bridge.py
- Create comprehensive PROTOCOLS_ARCHITECTURE.md (850 lines)
- Fix cache invalidation tests

Strategic session: V1→V2 protocol migration planning complete

git add SUSTAINABILITY.md mem0_bridge.py tests/ docs/PROTOCOLS_ARCHITECTURE.md CHANGELOG.md session-summaries/
git commit -m "feat: Complete P0-2, P0-5 and design protocol architecture

- Document VPS costs (Hostinger €4-8/month)
- Implement cache invalidation in mem0_bridge.py
- Create comprehensive PROTOCOLS_ARCHITECTURE.md (850 lines)
- Fix cache invalidation tests

Strategic session: V1→V2 protocol migration planning complete"

Copy and paste? (y/n): y
```

---

### Protocol 6: Adaptive Protocols (NEW!)

**Principle:** "Learn and suggest" - brutal-critic analyzes workflow and proposes protocol improvements

**V1 Equivalent:** None (brand new for V2)

**Innovation:** Protocols that EVOLVE based on user behavior

**Layer 1 - Storage:**
```yaml
# .protocols/global/adaptive.yaml
analysis_frequency: 5  # Analyze every 5 sessions

pattern_detection:
  rollback_threshold: 2        # 2+ rollbacks in 5 sessions → suggest stricter P3
  duplication_threshold: 1     # 1+ duplication in 5 sessions → suggest P4 review
  undocumented_threshold: 3    # 3+ undocumented sessions → suggest P5 automation

confidence_levels:
  high: 80    # >80% confidence → auto-suggest
  medium: 60  # 60-80% → suggest with warning
  low: 40     # <40% → log only

storage:
  suggestions_mem0_tag: "protocol:suggestion"
  pattern_mem0_tag: "workflow:pattern"
  retention_days: 90
```

**Layer 2 - Logic:**
```python
# core/protocols/adaptive_protocols.py

class AdaptiveProtocolEngine:
    def __init__(self):
        self.mem0 = Mem0Bridge()
        self.config = load_yaml(".protocols/global/adaptive.yaml")

    def analyze_workflow(self, sessions: int = 5) -> AnalysisReport:
        """Analyze last N sessions"""
        # Get session memories from mem0
        # Detect patterns: rollbacks, duplications, undocumented changes
        # Calculate confidence scores
        # Return report with suggestions

    def detect_patterns(self, memories: List[Memory]) -> List[Pattern]:
        """Detect workflow patterns"""
        patterns = []

        # Pattern 1: Frequent rollbacks
        rollbacks = [m for m in memories if 'rollback' in m.content or 'revert' in m.content]
        if len(rollbacks) >= self.config['pattern_detection']['rollback_threshold']:
            patterns.append(Pattern(
                type="frequent_rollbacks",
                confidence=len(rollbacks) / sessions * 100,
                suggestion="Enable stricter Protocol 3 (Verification)",
                evidence=rollbacks
            ))

        # Pattern 2: Code duplication
        duplications = [m for m in memories if 'duplicate' in m.content or 'similar' in m.content]
        # ... similar logic

        # Pattern 3: Undocumented sessions
        documented = [m for m in memories if m.has_tag('documented:true')]
        # ... similar logic

        return patterns

    def generate_suggestions(self, patterns: List[Pattern]) -> List[ProtocolSuggestion]:
        """Convert patterns to actionable protocol suggestions"""
        # Filter by confidence
        # Generate custom protocol YAML if needed
        # Store suggestions in mem0
```

**Layer 3 - Enforcement:**
- **Agent:** Enhanced `@brutal-critic` with `--suggest-protocols` mode
- **Hook:** `pre-session-close.sh` triggers analysis every 5 sessions
- **CLI:** `ccc protocols analyze`, `ccc protocols apply-suggestion {id}`

**Usage:**
```bash
# Automatic (every 5 sessions, at session close)
$ exit

⏸️  SESSION 15 ENDING

🤖 ADAPTIVE PROTOCOL ENGINE: Analysis Triggered

Analyzing last 5 sessions...

🔍 PATTERNS DETECTED:

1. ⚠️  HIGH CONFIDENCE (85%) - Frequent Rollbacks

   Evidence (3 rollbacks in 5 sessions):
   • 2025-11-10: Reverted broken hook (pre-session-start.sh)
   • 2025-11-11: Rollback cache_manager changes (tests failed)
   • 2025-11-12: Revert mem0_bridge update (API breaking change)

   📊 Root Cause Analysis:
   • All 3 rollbacks: Critical files modified without full testing
   • Files involved: .claude/hooks/, cache_manager.py, mem0_bridge.py

   💡 SUGGESTION: Enable Stricter Protocol 3 (Verification)

   Proposed custom protocol for this project:
   ```yaml
   # .protocols/projects/ClaudeCodeChampion/protocols.yaml
   verification:
     strict_mode: true
     critical_files:
       - ".claude/hooks/*"
       - "cache_manager.py"
       - "mem0_bridge.py"
     mandatory_steps:
       - "Run pytest tests/ --cov before commit"
       - "Manual test for hooks: bash {hook_file}"
       - "API changes require CHANGELOG.md update"
     block_commit_if_tests_fail: true
   ```

   Impact: Prevents 85% of rollback scenarios
   Cost: +2-3 min per commit (test execution)

   Apply this suggestion? (y/n/customize):

---

2. 💡 MEDIUM CONFIDENCE (65%) - Inconsistent Documentation

   Evidence:
   • 2/5 sessions: CHANGELOG.md not updated
   • 1/5 sessions: Forgot to run @session-manager

   💡 SUGGESTION: Automate Protocol 5 (Documentation)

   Proposed enhancement:
   • Add mandatory hook: pre-session-close.sh REQUIRES @session-manager
   • Auto-generate CHANGELOG.md draft (approve before commit)
   • Notion sync for session summaries

   Apply? (y/n):

---

3. ℹ️  LOW CONFIDENCE (45%) - Possible Pattern: Late-night commits

   Evidence:
   • 40% of commits: After 11 PM
   • Higher rollback rate: 60% of rollbacks from late commits

   💡 SUGGESTION: Consider "Late Commit Warning" protocol

   Proposed custom rule:
   • If commit time > 11 PM → Show warning
   • Suggest: Review in morning before push
   • Optional: Block push after midnight (configurable)

   This is exploratory. Add to watchlist? (y/n): n

---

Summary:
• 2 high-value suggestions detected
• 1 experimental suggestion logged
• Suggestions stored in mem0 (tag: protocol:suggestion:2025-11-13)

View full report: ccc protocols report 2025-11-13
Apply all high-confidence suggestions: ccc protocols apply-batch --confidence high

Continue exit? (y/n):
```

---

## 🌐 Global vs Per-Project Protocols

### Hierarchy

```
Global Protocols (.protocols/global/)
         ↓ (Apply to ALL of ClaudeCodeChampion)
         ├─ Core modules (mem0_bridge, cache_manager, etc.)
         ├─ Tools (organisator, memory_guard, etc.)
         └─ User projects (my-app, client-website, etc.)
                   ↓ (Can have custom protocols)
              Per-Project Protocols (.protocols/projects/{name}/)
```

### Global Protocols (Mandatory)

**Location:** `.protocols/global/*.yaml`

**Scope:** Entire ClaudeCodeChampion ecosystem

**Cannot be disabled** (foundational rules)

**Examples:**
- All projects must have Git repos
- Core modules require 80%+ test coverage
- Critical files need verification checklist
- PROJECT-INDEX.md must be updated for new systems

### Per-Project Protocols (Optional)

**Location:** `.protocols/projects/{project-name}/protocols.yaml`

**Scope:** Specific user project

**Can override/extend global** (with justification)

**Examples:**

```yaml
# .protocols/projects/my-saas-app/protocols.yaml

# Extend P3 Verification with project-specific rules
verification:
  critical_files:
    - "src/api/auth.py"              # Project-specific critical file
    - "src/database/migrations/*"
  custom_checklist:
    - "auth.py changes require security review"
    - "Migrations tested on staging DB first"

# Extend P5 Documentation with project-specific format
documentation:
  changelog_format: "semantic-versioning"  # Override global
  extra_sections:
    - name: "Security"
      trigger_keywords: ["auth", "security", "vulnerability"]

# Project-specific MCP preferences
integrations:
  notion:
    auto_sync: true
    database_id: "abc123"
    sync_on: ["session_end", "significant_change"]

  perplexity:
    use_for: ["competitive_research", "latest_tech_trends"]
    auto_cite: true

# Custom workflows
workflows:
  - name: "Pre-Deploy"
    triggers: ["tag:release-*"]
    steps:
      - "Run E2E tests"
      - "Update API docs in Notion"
      - "Generate changelog"
      - "Create GitHub release"
```

### Protocol Resolution (Global + Per-Project)

**Rules:**
1. Global protocols ALWAYS apply
2. Per-project can EXTEND (add rules)
3. Per-project can CUSTOMIZE (change format/frequency)
4. Per-project CANNOT WEAKEN (e.g., can't reduce test coverage below global minimum)

**YAML Merge Algorithm:**

```python
# core/protocols/config_loader.py

def load_protocol_config(protocol_name: str, project_name: str = None) -> dict:
    """
    Load and merge protocol configuration.

    Merge order: Global → Per-Project (extends/overrides)

    Args:
        protocol_name: e.g., "verification", "anti_duplication"
        project_name: e.g., "my-app" (None for global only)

    Returns:
        Merged configuration dict
    """
    # 1. Load global protocol
    global_path = f".protocols/global/{protocol_name}.yaml"
    global_config = load_yaml(global_path)

    # 2. If no project context, return global
    if not project_name:
        return global_config

    # 3. Load per-project protocol (if exists)
    project_path = f".protocols/projects/{project_name}/protocols.yaml"
    if not os.path.exists(project_path):
        return global_config

    project_yaml = load_yaml(project_path)
    project_config = project_yaml.get(protocol_name, {})

    # 4. Merge configurations
    merged = deep_merge(global_config, project_config, merge_rules={
        # List fields: APPEND (extend)
        'critical_files': 'append',
        'search_sources': 'append',
        'custom_checklist': 'append',

        # Numeric fields: MAX (cannot weaken)
        'tests_coverage_min': 'max',
        'similarity_warning': 'min',  # Lower threshold = stricter
        'similarity_block': 'min',

        # String fields: OVERRIDE (customize)
        'changelog_format': 'override',
        'backup_dir': 'override',

        # Boolean fields: AND (cannot weaken global=true)
        'enabled': 'and',
        'auto_backup': 'and',
        'block_commit_if_tests_fail': 'and',

        # Dict fields: RECURSIVE MERGE
        'auto_backup': 'merge',
        'dependency_check': 'merge'
    })

    # 5. Validate merged config (ensure no weakening)
    validate_no_weakening(global_config, merged, protocol_name)

    return merged


def deep_merge(global_dict: dict, project_dict: dict, merge_rules: dict) -> dict:
    """
    Deep merge two dicts according to merge rules.

    Merge rules:
    - 'append': Concatenate lists
    - 'max': Take maximum of numbers
    - 'min': Take minimum of numbers
    - 'override': Project value replaces global
    - 'and': Logical AND for booleans
    - 'merge': Recursively merge dicts
    """
    result = global_dict.copy()

    for key, project_value in project_dict.items():
        if key not in result:
            # New key from project - just add it
            result[key] = project_value
            continue

        global_value = result[key]
        merge_rule = merge_rules.get(key, 'override')  # Default: override

        if merge_rule == 'append' and isinstance(global_value, list):
            result[key] = global_value + project_value

        elif merge_rule == 'max':
            result[key] = max(global_value, project_value)

        elif merge_rule == 'min':
            result[key] = min(global_value, project_value)

        elif merge_rule == 'and' and isinstance(global_value, bool):
            result[key] = global_value and project_value

        elif merge_rule == 'merge' and isinstance(global_value, dict):
            result[key] = deep_merge(global_value, project_value, merge_rules)

        else:  # 'override'
            result[key] = project_value

    return result


def validate_no_weakening(global_config: dict, merged_config: dict, protocol_name: str):
    """
    Ensure per-project config didn't weaken global requirements.

    Raises ValueError if weakening detected.
    """
    # Check test coverage not reduced
    if 'tests_coverage_min' in global_config:
        global_coverage = global_config['tests_coverage_min']
        merged_coverage = merged_config.get('tests_coverage_min', 0)
        if merged_coverage < global_coverage:
            raise ValueError(
                f"{protocol_name}: Cannot reduce test coverage "
                f"({merged_coverage}% < {global_coverage}% global minimum)"
            )

    # Check critical protections not disabled
    protected_flags = ['enabled', 'auto_backup', 'block_commit_if_tests_fail']
    for flag in protected_flags:
        if global_config.get(flag) is True and merged_config.get(flag) is False:
            raise ValueError(
                f"{protocol_name}: Cannot disable '{flag}' "
                f"(required by global protocol)"
            )
```

**Example - P3 Verification Merge:**

```yaml
# Global (.protocols/global/verification.yaml)
critical_files:
  - "mem0_bridge.py"
  - ".claude/hooks/*"
auto_backup:
  enabled: true
  backup_dir: ".backups/pre-modify/"
block_commit_if_tests_fail: true

# Per-Project (.protocols/projects/my-app/protocols.yaml)
verification:
  critical_files:
    - "src/auth.py"  # APPENDED
  auto_backup:
    backup_dir: ".backups/my-app/"  # OVERRIDDEN (customization)
  mandatory_steps:
    - "Run security scan"  # NEW (extension)
  # Note: block_commit_if_tests_fail NOT specified → inherits true

# Result for my-app (after merge):
critical_files:
  - "mem0_bridge.py"         # From global
  - ".claude/hooks/*"        # From global
  - "src/auth.py"            # From project (appended)
auto_backup:
  enabled: true              # From global (cannot disable)
  backup_dir: ".backups/my-app/"  # From project (customized)
block_commit_if_tests_fail: true  # From global (inherited)
mandatory_steps:
  - "Run security scan"      # From project (new field)
```

**Validation Examples:**

```python
# ✅ VALID: Extending global
project_config = {
    'verification': {
        'critical_files': ['src/auth.py'],  # Adds to global list
        'tests_coverage_min': 90  # Stricter than global 80
    }
}

# ❌ INVALID: Weakening global
project_config = {
    'verification': {
        'tests_coverage_min': 50,  # REJECTED: Less than global 80
        'auto_backup': {'enabled': False}  # REJECTED: Global requires true
    }
}
# Raises: ValueError("verification: Cannot reduce test coverage (50% < 80% global minimum)")
```

---

## 🔄 Data Flow

### Protocol Execution Flow

```
┌─────────────────────────────────────────────────────────────────┐
│ USER ACTION                                                      │
│ (Create project, Modify file, End session, etc.)                │
└───────────────────────────┬─────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────────────┐
│ TRIGGER DETECTION                                                │
│ • Hook (automatic)                                               │
│ • Agent (intelligent)                                            │
│ • CLI (manual)                                                   │
└───────────────────────────┬─────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────────────┐
│ PROTOCOL LOADING                                                 │
│ 1. Load global protocol (.protocols/global/{protocol}.yaml)     │
│ 2. Load per-project (if exists: .protocols/projects/{}/...)     │
│ 3. Merge rules (global + project)                               │
│ 4. Retrieve mem0 memories (tag: protocol:*)                     │
└───────────────────────────┬─────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────────────┐
│ PROTOCOL EXECUTION (Python Module)                              │
│ • Validation logic                                               │
│ • Analysis/Search                                                │
│ • Suggestions generation                                         │
└───────────────────────────┬─────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────────────┐
│ ENFORCEMENT                                                      │
│ • Show warnings/errors                                           │
│ • Block action (if critical)                                    │
│ • Suggest alternatives                                           │
│ • Store outcome in mem0                                          │
└───────────────────────────┬─────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────────────┐
│ USER DECISION                                                    │
│ • Proceed (if approved)                                          │
│ • Modify approach (if blocked)                                   │
│ • Learn from suggestions                                         │
└─────────────────────────────────────────────────────────────────┘
```

### Example - P4 Anti-Duplication Flow

```
User: "I want to create a TODO CLI"
    ↓
Hook: pre-create.sh detects new system creation
    ↓
Trigger: Invoke @systems-checker agent
    ↓
Load Protocol:
  • .protocols/global/anti_duplication.yaml
  • PROJECT-INDEX.md
  • mem0 memories (tag: system:inventory)
    ↓
Execute: core/protocols/project_index.py
  • search("TODO CLI")
  • find_similar_code("todo", "cli")
  • calculate_similarity()
    ↓
Result: 85% similarity with scripts/todo_watcher.py
    ↓
Enforcement: @systems-checker shows warning
  • "SIMILAR SYSTEM DETECTED"
  • Recommends: Extend todo_watcher.py
  • Allows: Create new (requires justification)
    ↓
User Decision:
  • Option A: Extend todo_watcher.py (reuse)
  • Option B: Justify new system + update PROJECT-INDEX.md
```

---

## 🧪 Testing Strategy

### Unit Tests (Per Protocol)

```python
# tests/test_protocols/test_classify.py
def test_classify_user_project():
    classifier = ProjectClassifier()
    result = classifier.classify_interactive("my-app", answers={"type": "user_project"})
    assert result.type == ProjectType.USER_PROJECT
    assert result.location in ["ClaudeCodeChampion/projects/", "external"]

# tests/test_protocols/test_verify.py
def test_critical_file_detection():
    verifier = ModificationVerifier()
    result = verifier.check_file("mem0_bridge.py")
    assert result.is_critical == True
    assert len(result.checklist) >= 3

# tests/test_protocols/test_project_index.py
def test_duplicate_detection():
    index = ProjectIndex()
    result = index.detect_duplicates("CLI for TODO management")
    assert result.similarity_score > 80  # Should find todo_watcher.py
    assert "todo_watcher.py" in result.similar_systems

# tests/test_protocols/test_adaptive.py
def test_pattern_detection_rollbacks():
    engine = AdaptiveProtocolEngine()
    # Mock 3 rollback memories
    memories = [...]
    patterns = engine.detect_patterns(memories)
    assert any(p.type == "frequent_rollbacks" for p in patterns)
    assert patterns[0].confidence > 80
```

### Integration Tests (Full Workflow)

```python
# tests/test_integration/test_protocol_workflow.py
def test_full_project_creation_workflow():
    """Test complete P1 + P4 workflow"""
    # 1. Classify project
    ccc classify my-new-app
    # 2. Check for duplicates (@systems-checker auto-invoked)
    # 3. Setup project (Git + GitHub + mem0)
    ccc setup-project my-new-app "My app description"
    # 4. Verify PROJECT-INDEX.md updated
    assert "my-new-app" in read_file("PROJECT-INDEX.md")
    # 5. Verify mem0 project created
    assert project_manager.get_project("my-new-app") is not None
```

### Hook Tests (Mock Claude Code)

```bash
# tests/test_hooks/test_pre_session_start.sh
#!/bin/bash
# Mock Claude Code environment
export CLAUDE_SESSION=true
export CLAUDE_PROJECT=test-project

# Run hook
bash .claude/hooks/pre-session-start.sh

# Verify output
if [ $? -ne 0 ]; then
  echo "Hook failed!"
  exit 1
fi

# Verify TODO reminder shown
if ! grep -q "Launch TODO watcher" /tmp/hook_output; then
  echo "TODO reminder not shown!"
  exit 1
fi
```

---

## 📚 Documentation Plan

### User-Facing Docs

1. **docs/PROTOCOLS.md** (Ported from V1, adapted for V2)
   - Overview of 6 protocols
   - When to use each
   - Examples

2. **docs/PROTOCOLS_USAGE.md** (NEW)
   - Daily workflow with protocols
   - CLI commands reference
   - Troubleshooting

3. **docs/PROTOCOLS_ARCHITECTURE.md** (This file)
   - Technical architecture
   - Design decisions
   - Implementation details

4. **docs/MIGRATION_FROM_V1.md** (NEW)
   - V1 → V2 migration guide
   - Mapping V1 concepts to V2
   - What changed, what stayed

### Developer Docs

5. **core/protocols/README.md** (NEW)
   - How to add new protocols
   - How to customize existing
   - API reference

6. **Inline documentation**
   - Docstrings in all Python modules
   - Comments in YAML configs
   - Examples in code

---

## 🎯 Success Criteria

### Phase 0 (Architecture) - ✅ COMPLETE

- [x] PROTOCOLS_ARCHITECTURE.md created (this file)
- [x] Design validated by user
- [x] Directory structure defined
- [x] Data flow documented

### Phase 1-7 (Implementation)

- [ ] All 6 protocols implemented
- [ ] 95%+ test coverage
- [ ] Documentation complete
- [ ] CLI wrapper functional
- [ ] Hooks working in Claude Code
- [ ] Agents ported and adapted
- [ ] PROJECT-INDEX.md maintained
- [ ] TODO.md dashboard working (separate terminal)

### Validation

**Protocol works if:**
1. Prevents bad outcomes (duplication, breaking changes, undocumented work)
2. Doesn't slow down workflow significantly
3. Users actually use it (not bypassed)
4. Adapts over time (P6 suggestions improve workflow)

---

## 🚧 Risks & Mitigations

### Risk 1: Protocol Fatigue

**Risk:** Too many protocols → Users bypass them

**Mitigation:**
- Only enforce HIGH priority (P3, P4)
- Make MEDIUM priority (P1, P5) suggestive
- LOW priority (P6) adaptive only
- Allow per-project disable (with justification)

### Risk 2: Hook Compatibility

**Risk:** Claude Code updates break hooks

**Mitigation:**
- Version lock Claude Code (test before update)
- Graceful degradation (hooks fail silently if possible)
- Alternative: MCP-based triggers (more stable API)

### Risk 3: Complexity Creep

**Risk:** System becomes too complex to maintain

**Mitigation:**
- Keep protocols simple (YAML configs, not code)
- Extensive documentation
- Clear separation of concerns
- Community contributions welcome

---

## 📅 Timeline Reminder

**Total:** 6 weeks, 152 hours

**Phases:**
- Phase 0: 2h (Architecture) ✅ COMPLETE
- Phase 1: 20h (Infrastructure)
- Phase 2: 25h (P1 & P4)
- Phase 3: 15h (P3)
- Phase 4: 30h (P5 & TODO)
- Phase 5: 25h (P6 Adaptatif)
- Phase 6: 20h (Setup & CLI)
- Phase 7: 15h (Docs & Tests)

---

## 💰 ROI Calculation - Is 152 Hours Worth It?

**Investment:** 152 hours (6 weeks @ 25h/week)

**Returns:** Time saved and quality improvements over next 12 months

### Scenario 1: Single Developer (Solo Project)

**Baseline Usage:** 20 hours/week on CCC projects (1,040 hours/year)

**Without Protocols (Typical Issues):**
- Duplicate work: 2 instances/year × 4h = **8h wasted**
- Breaking changes: 4 rollbacks/year × 2h = **8h wasted**
- Debugging undocumented code: 3 instances/year × 3h = **9h wasted**
- Manual documentation: 50 sessions × 15min = **12.5h wasted**
- Total: **37.5 hours/year wasted**

**With Protocols (Prevention):**
- P4 prevents duplication: **8h saved**
- P3 prevents breaking changes: **8h saved**
- P5 automates documentation: **12.5h saved**
- P6 suggests improvements: **5h saved** (workflow optimization)
- Total: **33.5 hours/year saved**

**ROI for Solo:**
- Year 1: 33.5h saved - 152h invested = **-118.5h** (payback after 4.5 years)
- **Verdict:** ❌ **NOT WORTH IT** for solo developers

### Scenario 2: Power User (Multiple Projects)

**Baseline Usage:** 40 hours/week on CCC projects (2,080 hours/year), 5+ active projects

**Without Protocols:**
- Duplicate work: 6 instances/year × 4h = **24h wasted**
- Breaking changes: 12 rollbacks/year × 2h = **24h wasted**
- Cross-project contamination: 8 instances/year × 1h = **8h wasted**
- Debugging undocumented code: 10 instances/year × 3h = **30h wasted**
- Manual documentation: 100 sessions × 15min = **25h wasted**
- Context switching overhead: 50 times/year × 30min = **25h wasted**
- Total: **136 hours/year wasted**

**With Protocols:**
- P4 prevents duplication: **24h saved**
- P3 prevents breaking changes: **24h saved**
- P1 prevents cross-contamination: **8h saved**
- P5 automates documentation: **25h saved**
- P6 suggests improvements: **15h saved** (adaptive learning)
- Multi-project isolation: **20h saved** (faster context switching)
- Total: **116 hours/year saved**

**ROI for Power User:**
- Year 1: 116h saved - 152h invested = **-36h** (payback after 1.3 years)
- Year 2: 116h saved = **+80h cumulative**
- Year 3: 116h saved = **+196h cumulative**
- **Verdict:** ✅ **WORTH IT** if you plan to use CCC for 2+ years with multiple projects

### Scenario 3: Team/Community (Multiple Contributors)

**Baseline Usage:** 3 contributors × 20h/week = 60h/week (3,120 hours/year)

**Without Protocols:**
- Duplicate work (uncoordinated): 15 instances/year × 4h = **60h wasted**
- Breaking changes (conflicting): 20 rollbacks/year × 2h = **40h wasted**
- Onboarding time: 2 new contributors × 8h = **16h wasted**
- Code review overhead: 50 PRs × 30min = **25h wasted**
- Debugging undocumented changes: 20 instances/year × 3h = **60h wasted**
- Manual documentation: 150 sessions × 15min = **37.5h wasted**
- Total: **238.5 hours/year wasted**

**With Protocols:**
- P4 prevents duplicate work: **60h saved**
- P3 prevents breaking changes: **40h saved**
- P1+P4 speed up onboarding: **12h saved** (clear structure)
- P5 reduces review time: **15h saved** (auto-documented)
- P6 enforces team standards: **20h saved** (consistency)
- PROJECT-INDEX.md coordination: **30h saved**
- Total: **177 hours/year saved**

**ROI for Team:**
- Year 1: 177h saved - 152h invested = **+25h** (payback immediately!)
- Year 2: 177h saved = **+202h cumulative**
- **Verdict:** ✅ **DEFINITELY WORTH IT** for teams

### Non-Quantifiable Benefits

**Quality Improvements (hard to measure in hours):**
- **Fewer bugs:** P3 verification catches issues before they ship
- **Better documentation:** P5 ensures nothing is forgotten
- **Knowledge retention:** PROJECT-INDEX.md + mem0 = institutional memory
- **Adaptive learning:** P6 improves workflow over time
- **Team alignment:** Shared protocols = consistent practices

**Strategic Value:**
- ClaudeCodeChampion becomes **production-ready** for public release
- Differentiation: "Only platform with built-in workflow methodology"
- Community growth: Contributors have clear guidelines (CONTRIBUTING.md)
- Long-term maintainability: New maintainers can understand system

### Recommendation by User Type

| User Type | Projects | Usage | Recommendation | Payback |
|-----------|----------|-------|----------------|---------|
| **Hobbyist** | 1-2 | <10h/week | ⚠️ Optional (use P4 only) | Never |
| **Solo Pro** | 2-4 | 20h/week | ⚠️ Maybe (P4+P5 only) | 4+ years |
| **Power User** | 5+ | 40h/week | ✅ Yes (all protocols) | 1.3 years |
| **Team** | Any | 60h+/week | ✅ Absolutely (all protocols) | Immediate |
| **Open Source** | Public | Contributors | ✅ Essential (governance) | Immediate |

### MVP Alternative (Reduced Scope)

**If 152 hours feels too much, consider MVP:**

**Phase 1-2 Only: P4 Anti-Duplication (45 hours)**
- **Investment:** 20h (Phase 1) + 25h (Phase 2 partial) = 45h
- **Delivers:** PROJECT-INDEX + @systems-checker + duplicate detection
- **Returns:** ~50-60h/year saved (just P4 benefits)
- **Payback:** ~9 months for power users

**Add P5 Later:** (+30h in Phase 4)
- Total investment: 75h
- Total returns: ~90h/year
- Payback: ~10 months

**Decision Matrix:**
- ❌ Solo hobbyist → Skip protocols (or P4 only)
- ✅ Solo pro with 2+ year commitment → MVP (P4+P5)
- ✅ Power user (5+ projects) → Full implementation
- ✅ Team/Community → Full implementation (critical)

### Conclusion

**Full protocol implementation (152h) is worth it IF:**
1. You manage 5+ projects in CCC
2. You plan to use CCC for 2+ years
3. You have a team or community contributors
4. You value quality and long-term maintainability

**Otherwise:**
- Start with MVP (P4 Anti-Duplication) = 45h
- Add P5 (Documentation) later = +30h
- Skip P6 (Adaptive) unless you become a power user

**This architecture doc helps you make informed decision before committing 152 hours.**

---

## 🎉 Conclusion

This architecture enables:

1. **V1's discipline** (protocols) + **V2's power** (mem0, MCP, Python)
2. **Automation** (hooks) + **Intelligence** (agents) + **Flexibility** (CLI)
3. **Global consistency** + **Per-project customization**
4. **Adaptive improvement** via workflow analysis

**Result:** ClaudeCodeChampion becomes not just a memory platform, but a **productivity methodology** for Claude Code power users.

---

**Architecture Status:** ✅ COMPLETE
**Ready for:** Phase 1 Implementation
**Next Step:** Create `core/protocols/` package and implement `project_index.py`

---

**Document Version:** 1.0
**Last Updated:** 2025-11-13
**Author:** Claude Code (Sonnet 4.5)
**Approved By:** User (2025-11-13)
