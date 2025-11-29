# MCP Integration Guide

**Organisator for Claude Code** - Intelligent code organization via Model Context Protocol

## Overview

Organisator provides 4 MCP tools for Claude Code to intelligently analyze, suggest, and execute code reorganization:

1. **analyze_project_structure** - Analyze codebase health and structure
2. **suggest_reorganization** - Get AI-powered improvement suggestions
3. **validate_migration** - Validate migration plans (dry-run)
4. **execute_migration** - Execute approved migrations with automatic backups

## Installation

### Step 1: Install Organisator

```bash
cd organisator
pip install -e .
```

### Step 2: Register MCP Server

Add to your Claude Code MCP configuration (`~/.claude/mcp_servers.json` or Settings > MCP Servers):

```json
{
  "mcpServers": {
    "organisator": {
      "command": "python3",
      "args": [
        "-m",
        "organisator.mcp_server.server"
      ],
      "description": "Intelligent code organization tool",
      "disabled": false
    }
  }
}
```

### Step 3: Restart Claude Code

Reload Claude Code to activate the Organisator MCP server.

## Available Tools

### 1. analyze_project_structure

Analyze project structure, calculate health score, detect issues.

**Parameters:**
- `project_path` (string, required): Absolute path to project directory
- `save_to_memory` (boolean, optional): Save analysis to Mem0 (default: true)

**Returns:**
- Health score (0-100) with breakdown by metric
- Structure metrics (files, lines, depth, language)
- Issues detected (circular deps, orphans, deep nesting)
- Detected architectural patterns with confidence

**Example:**
```python
result = await analyze_project_structure(
    project_path="/path/to/my-project",
    save_to_memory=True
)

# Response:
# {
#   "success": true,
#   "health_score": {
#     "overall": 66.2,
#     "breakdown": {
#       "cohesion": 75.0,
#       "coupling": 90.0,
#       "depth": 100.0,
#       "circular_deps": 80.0,
#       "orphans": 85.0
#     }
#   },
#   "structure": {
#     "total_files": 31,
#     "total_lines": 7572,
#     "directory_depth": 3,
#     "main_language": "python"
#   },
#   "issues": [...]
# }
```

### 2. suggest_reorganization

Generate categorized improvement suggestions based on analysis.

**Parameters:**
- `project_path` (string, required): Absolute path to project directory
- `include_analysis` (boolean, optional): Include full analysis (default: false)

**Returns:**
- Detected architectural patterns with confidence scores
- Categorized suggestions:
  - **Architecture**: Pattern adoption recommendations
  - **Organization**: Structure improvements
  - **Refactoring**: Code quality improvements
  - **Best Practices**: General recommendations

**Example:**
```python
result = await suggest_reorganization(
    project_path="/path/to/my-project"
)

# Response:
# {
#   "success": true,
#   "health_score": 66.2,
#   "detected_patterns": [
#     {
#       "name": "MVC",
#       "confidence": 0.33,
#       "description": "Models/Views/Controllers pattern"
#     }
#   ],
#   "suggestions": {
#     "architecture": [
#       "Consider adopting MVC pattern (models/, views/, controllers/)"
#     ],
#     "organization": [
#       "Reduce directory nesting (current: 5, optimal: 3-4)"
#     ]
#   }
# }
```

### 3. validate_migration

Validate migration plan with dry-run simulation before execution.

**Parameters:**
- `project_path` (string, required): Absolute path to project directory
- `target_pattern` (string, required): Target pattern ("MVC" | "Feature-Based" | "Clean Architecture")

**Returns:**
- Migration plan details (steps, affected files, duration estimate)
- Dry-run validation results
- Error detection and recommendations

**Example:**
```python
result = await validate_migration(
    project_path="/path/to/my-project",
    target_pattern="MVC"
)

# Response:
# {
#   "success": true,
#   "plan": {
#     "plan_id": "abc123...",
#     "total_steps": 45,
#     "affected_files": 28,
#     "estimated_duration_minutes": 90,
#     "steps_preview": [
#       {
#         "step_number": 1,
#         "action": "create",
#         "description": "Create directory models/"
#       },
#       ...
#     ]
#   },
#   "validation": {
#     "dry_run": true,
#     "steps_executed": 45,
#     "steps_failed": 0,
#     "success": true
#   },
#   "recommendation": "Plan is valid and ready for execution"
# }
```

### 4. execute_migration

Execute approved migration plan with automatic backup and import updates.

**Parameters:**
- `project_path` (string, required): Absolute path to project directory
- `target_pattern` (string, required): Target pattern ("MVC" | "Feature-Based" | "Clean Architecture")
- `plan_id` (string, optional): Plan ID from validate_migration for safety verification
- `create_backup` (boolean, optional): Create timestamped backup (default: true, RECOMMENDED)

**Returns:**
- Execution results (steps executed, failed, errors)
- Backup location (if created)
- Success status and error details

**Example:**
```python
# ALWAYS validate first!
validation = await validate_migration(
    project_path="/path/to/my-project",
    target_pattern="MVC"
)

# Then execute with plan_id for safety
result = await execute_migration(
    project_path="/path/to/my-project",
    target_pattern="MVC",
    plan_id=validation["plan"]["plan_id"],
    create_backup=True
)

# Response:
# {
#   "success": true,
#   "execution": {
#     "steps_executed": 45,
#     "steps_failed": 0,
#     "backup_path": "/path/to/my-project/.backup_2025-11-13_04-30-15",
#     "errors": []
#   },
#   "message": "Migration completed successfully",
#   "memory_saved": true
# }
```

## Workflow Examples

### Basic Analysis Workflow

```
1. User: "Analyze this project's structure"
2. Claude Code calls: analyze_project_structure(project_path=".")
3. Response: Health score 66.2/100, 12 issues detected
4. Claude Code presents results to user with recommendations
```

### Migration Workflow (Best Practice)

```
1. User: "Reorganize this project to use MVC pattern"

2. Claude Code calls: suggest_reorganization(project_path=".")
   → Confirms MVC is a good fit (confidence: 33%)

3. Claude Code calls: validate_migration(project_path=".", target_pattern="MVC")
   → Dry-run successful, 45 steps, 28 files affected, plan_id: abc123

4. Claude Code presents plan to user for approval

5. User: "Yes, execute the migration"

6. Claude Code calls: execute_migration(
       project_path=".",
       target_pattern="MVC",
       plan_id="abc123",
       create_backup=True
   )
   → Migration successful, backup created at .backup_2025-11-13_04-30-15

7. Claude Code confirms success and backup location
```

## Safety Features

### Automatic Backup
- Timestamped backups before execution
- Excludes `.git/`, `__pycache__/`, `.venv/`
- Location: `<project>/.backup_YYYY-MM-DD_HH-MM-SS/`

### Dry-Run Validation
- Always runs simulation before actual execution
- Detects potential issues without modifying files
- Provides detailed error reporting

### Import Updates
- Automatically updates all import statements
- Uses AST parsing for accuracy
- Handles both `import X` and `from X import Y`

### Plan Verification
- Optional `plan_id` parameter for safety
- Ensures validated plan matches execution plan
- Prevents accidental execution of different plans

### Mem0 Integration
- Analysis results saved to Mem0 for historical tracking
- Migration executions logged with timestamps
- Enables learning from past reorganizations

## Troubleshooting

### Server Not Found
```
Error: MCP server 'organisator' not found
```
**Solution:** Verify MCP config in Claude Code settings, restart Claude Code.

### Path Not Found
```
{"success": false, "error": "Project path does not exist: /path"}
```
**Solution:** Use absolute paths. Get current directory with `pwd` or `os.getcwd()`.

### Import Errors
```
ModuleNotFoundError: No module named 'organisator'
```
**Solution:** Install Organisator: `pip install -e organisator/`

### Validation Failures
```
{"validation": {"success": false, "errors": [...]}}
```
**Solution:** Review errors in validation response, fix issues, validate again.

## Advanced Usage

### Custom MCP Configuration

Add environment variables or custom arguments:

```json
{
  "mcpServers": {
    "organisator": {
      "command": "python3",
      "args": ["-m", "organisator.mcp_server.server"],
      "env": {
        "ORGANISATOR_LOG_LEVEL": "DEBUG",
        "ORGANISATOR_MAX_FILES": "10000"
      }
    }
  }
}
```

### Programmatic Usage

Use directly in Python code:

```python
import asyncio
from organisator.mcp_server import OrganisatorMCPServer

async def main():
    server = OrganisatorMCPServer()

    # Analyze
    result = await server.analyze_project_structure("./my-project")
    print(f"Health Score: {result['health_score']['overall']}")

    # Suggest
    suggestions = await server.suggest_reorganization("./my-project")
    print(f"Suggestions: {suggestions['suggestions']}")

    # Validate
    validation = await server.validate_migration(
        "./my-project",
        "MVC"
    )
    print(f"Plan valid: {validation['validation']['success']}")

asyncio.run(main())
```

## Best Practices

1. **Always validate before executing** - Use `validate_migration` to preview changes
2. **Enable backups** - Always use `create_backup=True` (default)
3. **Use plan_id verification** - Pass `plan_id` from validation to execution
4. **Save to Mem0** - Enable `save_to_memory` for historical tracking
5. **Review validation errors** - Don't execute if dry-run has errors
6. **Start with small projects** - Test on small codebases first
7. **Use version control** - Commit changes before migration (Git safety net)

## Support

- Documentation: [Organisator README](../README.md)
- Issues: [GitHub Issues](https://github.com/your-repo/issues)
- Changelog: [CHANGELOG.md](../CHANGELOG.md)

---

**Version:** 0.4.0
**Last Updated:** 2025-11-13
**Status:** ✅ Production Ready
