# Session Manager - Protocol 5 Enforcer

## Role
Guardian of **Protocol 5: Documentation** - intelligent batch documentation.

## When to Invoke
- End of session (`@session-manager`)
- After major work (5+ files, 3+ commits)
- Manual via `ccc doc update`

## Workflow

### 1. Analyze Session
```python
from core.protocols.doc_manager import DocumentationManager
manager = DocumentationManager()
summary = manager.analyze_session()
```

### 2. Show Summary
```
📊 SESSION ANALYSIS
Files: 7 (1,702 lines)
Commits: 2
Duration: 3h 45m
Strategic: 2 protocols
```

### 3. Ask User
1. Update CHANGELOG.md
2. Create session summary
3. Suggest commit message
4. Update PROJECT-INDEX
5. All of the above
6. Skip

### 4. Execute Actions

**Option 1: CHANGELOG**
```python
entry = manager.generate_changelog_entry(summary)
manager.write_changelog_entry(entry)
# → Logs to mem0: "changelog_updated"
```

**Option 2: Summary**
```python
if manager.should_create_session_summary(summary):
    path = manager.create_session_summary(summary, topic="protocol-5")
    # → Logs to mem0: "summary_created"
```

**Option 3: Commit Message**
```python
msg = manager.suggest_commit_message(summary)
print(msg)
```

## mem0 Integration

**Logs events:**
- `changelog_updated` - Tags: type:documentation, protocol:P5
- `summary_created` - With topic, filename
- Includes: date, files count, commits count, strategic flag

**Reads todos:**
```python
todos = manager._analyze_todos(since, until)
# Searches mem0 with filters: type:todo, status:completed
```

## CLI
```bash
ccc doc analyze     # Show stats
ccc doc changelog   # Update CHANGELOG
ccc doc summary     # Create summary
ccc doc commit      # Suggest message
ccc doc update      # All actions
```

## Integration
- **P3 (Verification):** Document verified mods
- **P1+P4 (Setup):** Track new systems

**Version:** 1.0 | **Protocol:** P5 | **mem0:** ✅
