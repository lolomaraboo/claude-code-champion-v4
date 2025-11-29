# Organisator

**Intelligent code organization tool for multi-language projects**

Organisator analyzes your codebase structure, detects organizational issues, suggests architectural improvements, and can automatically migrate files while updating all imports.

## Features

### Phase 1: Analysis (MVP)
- **Project Structure Analysis**: Scan and understand your codebase organization
- **Dependency Graph**: Visualize relationships between modules and files
- **Health Score**: Get a 0-100 score based on cohesion, coupling, complexity, and organization
- **Issue Detection**: Identify circular dependencies, orphaned files, deep nesting, and more
- **Multi-Language Support**: Python (with JavaScript/TypeScript/Bash coming soon)

### Phase 2: Suggestions ✅ COMPLETED
- **Architecture Patterns**: Detect patterns (Feature-Based, MVC, Clean Architecture) with confidence scoring
- **Smart Recommendations**: Get actionable suggestions in 4 categories (Architecture, Organization, Refactoring, Best Practices)
- **Pattern Matching**: Understand which architectural pattern fits your project best
- **CLI Integration**: Beautiful Rich-formatted `suggest` command with pattern detection tables

### Phase 3: Migration ✅ COMPLETED
- **Migration Planning**: Create detailed plans for MVC, Feature-Based, or Clean Architecture migrations
- **Dry-Run Mode**: Simulate migrations without touching files (default mode for safety)
- **Auto-Import Updates**: Automatically update all import statements using AST parsing when moving files
- **Automatic Backups**: Timestamped backup creation before execution
- **Safety Checks**: Confirmation prompts, error tracking, detailed execution reports
- **CLI Integration**: `migrate` command with `--pattern` option and `--execute` flag

### Phase 4: MCP Integration ✅ COMPLETED
- **Claude Code Integration**: Works seamlessly with Claude Code via MCP
- **4 MCP Tools**: analyze_project_structure, suggest_reorganization, validate_migration, execute_migration
- **Automated Analysis**: Auto-analyze on session start (passive mode)
- **Interactive Suggestions**: Get suggestions during development
- **Memory Integration**: Store analysis results in Mem0 for historical tracking
- **Hooks & Slash Commands**: Session-start/end hooks, /organize commands

## Installation

```bash
# From ClaudeCodeChampion directory
cd organisator
pip install -e ".[dev]"
```

## Quick Start

### Analyze a Project

```bash
organisator analyze ./my-project
```

Output:
```
📊 Project Analysis: my-project
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Health Score: 67/100

Metrics:
  • Module Cohesion: 0.72
  • Coupling: 0.45
  • Max Depth: 5
  • Circular Dependencies: 3
  • Orphan Files: 8

Issues Found: 12
  ⚠️  MEDIUM: Circular dependency detected (auth.py → user.py → auth.py)
  ⚠️  MEDIUM: File 'utils/helpers.py' is misplaced
  ⚠️  LOW: Deep nesting (6 levels) in 'services/api/v1/endpoints/users.py'
  ...

💡 Run 'organisator suggest' for improvement recommendations
```

### Get Suggestions

```bash
organisator suggest ./my-project
```

Output:
```
🔍 Detected Architectural Patterns:

┌─────────────────────┬────────────┬──────────────────────────────┐
│ Pattern             │ Confidence │ Description                  │
├─────────────────────┼────────────┼──────────────────────────────┤
│ MVC                 │   33.3%    │ Models/Views/Controllers     │
└─────────────────────┴────────────┴──────────────────────────────┘

💡 Improvement Suggestions:

🏗️  Architecture:
  • Consider adopting MVC pattern (models/, views/, controllers/)

📁 Organization:
  • Reduce directory nesting (current: 5, optimal: 3-4)
  • Move orphaned files to appropriate modules

🔧 Refactoring:
  • Improve module cohesion (current: 0.45, target: >0.7)
  • Reduce coupling between modules (current: 0.72, target: <0.5)
```

### Plan and Execute Migrations

```bash
# Preview migration plan (safe, dry-run mode)
organisator migrate ./my-project --pattern MVC

# Execute migration with automatic backup
organisator migrate ./my-project --pattern "Feature-Based" --execute
```

Output:
```
🚀 Migration to MVC

📋 Migration Plan: MVC Migration
Steps: 45 | Affected files: 28 | Est. duration: 90min

Steps to execute:
  1. Create directory models/
  2. Create directory views/
  3. Create directory controllers/
  4. Move src/user.py to models/user.py
  5. Move src/templates/user.html to views/user.html
  ...

🔍 DRY RUN MODE - No changes will be made

✓ Dry run completed successfully
Run with --execute to apply changes
```

## Architecture

```
organisator/
├── core/
│   ├── analyzer.py          # Main ProjectAnalyzer
│   ├── parsers/             # Language-specific parsers (Python, JS, etc.)
│   ├── graph/               # Dependency graph builder
│   ├── metrics/             # Health score calculator
│   ├── patterns/            # Architecture pattern detectors
│   └── engine/              # Migration planner & executor
├── mcp_server/              # MCP tools for Claude Code
├── automation/              # Passive/semi-auto/full-auto modes
├── integration/             # ProjectManager integration
└── cli/                     # Command-line interface
```

## Development Phases

- **Phase 1 (v0.1.0)**: ✅ Analysis, health scoring, CLI (2,103 lines, 40 files)
- **Phase 2 (v0.2.0)**: ✅ Pattern detection, suggestions (+490 lines, 4 new files)
- **Phase 3 (v0.3.0)**: ✅ Migration planning and execution (+605 lines, 4 new files)
- **Phase 4 (v0.4.0)**: ✅ MCP integration with Claude Code (+~600 lines, 4 new files)
- **Future Phases**: Multi-language support, web dashboard, AI-powered tagging

## Configuration

Create `.organisator/config.yaml` in your project:

```yaml
# Analysis settings
analysis:
  languages: [python]
  max_depth: 10
  ignore_patterns:
    - "*/tests/*"
    - "*/venv/*"
    - "*/__pycache__/*"

# Health score weights
health_score:
  weights:
    cohesion: 0.25
    coupling: 0.25
    depth: 0.15
    circular_deps: 0.20
    orphans: 0.15

# Automation mode
auto_mode:
  level: passive  # passive | semi-auto | full-auto
  watch_enabled: false
```

## Testing

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=organisator --cov-report=html

# Run specific test suite
pytest tests/test_analyzer.py
```

## Integration with ClaudeCodeChampion

Organisator is designed to work seamlessly with ClaudeCodeChampion's memory system:

```python
from organisator.integration.project_manager import ProjectManagerIntegration

# Analyze and save to memory
integration = ProjectManagerIntegration()
analysis = await integration.analyze_and_save()

# Retrieve historical analysis
history = integration.get_analysis_history()
```

## Contributing

This is part of the ClaudeCodeChampion project. See main project documentation for contribution guidelines.

## License

MIT License - See LICENSE file for details

## Links

- [ClaudeCodeChampion](../README.md)
- [Architecture Documentation](docs/ARCHITECTURE.md)
- [Development Guide](docs/DEVELOPMENT.md)
