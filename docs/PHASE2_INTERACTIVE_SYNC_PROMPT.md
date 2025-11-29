# Phase 2: Interactive Sync Prompt Implementation

**Status:** 📋 Planned (Not Yet Implemented)
**Priority:** 🟡 Medium
**Estimated Effort:** 1-2 hours
**Dependencies:** Phase 1 (Hybrid-Safe Config) ✅ Complete

---

## 📋 Overview

Phase 2 adds interactive conflict resolution prompts to the auto-sync system, giving users fine-grained control when conflicts are detected while maintaining full automation for simple cases.

### Current State (Phase 1)

```json
{
  "sync": {
    "auto_sync_enabled": true,
    "sync_on_startup": true,
    "sync_interval_minutes": 240,
    "conflict_resolution": "timestamp"  // ← Always uses timestamp
  }
}
```

**Behavior:**
- ✅ Auto-sync every 4 hours
- ✅ Sync on startup
- ✅ Timestamp resolution (newer wins)
- ❌ No user prompt on conflicts

### Target State (Phase 2)

```json
{
  "sync": {
    "auto_sync_enabled": true,
    "sync_on_startup": true,
    "sync_interval_minutes": 240,
    "conflict_resolution": "prompt_on_conflict",  // ← NEW
    "dry_run_before_sync": true,                  // ← NEW
    "show_preview_on_changes": true,              // ← NEW
    "auto_approve_simple_adds": true,             // ← NEW
    "defer_prompts_until_idle": true              // ← NEW
  }
}
```

**Behavior:**
- ✅ Auto-sync every 4 hours
- ✅ Sync on startup
- ✅ Dry-run before each sync
- ✅ **Prompt user if conflicts detected**
- ✅ Auto-approve if only simple additions
- ✅ Defer prompts if user is busy

---

## 🎯 Goals

### Must Have
1. **Interactive prompt** when conflicts detected
2. **Dry-run preview** before sync execution
3. **Choice menu** for conflict resolution
4. **Logging** of user decisions

### Nice to Have
1. **Defer prompts** until user idle
2. **Auto-approve simple adds** (no conflicts)
3. **Rich terminal UI** with colors/tables
4. **Notification system** (desktop notifications)

---

## 🏗️ Technical Design

### 1. Conflict Detection Enhancement

**File:** `mem0_bridge.py`

**Current Implementation:**
```python
def sync_with_vps(self, strategy: str = "merge", dry_run: bool = False):
    # ... existing code ...

    # Conflict resolution is automatic
    if strategy == "merge":
        # Uses timestamp, no prompt
        final_memories = self._resolve_conflicts_by_timestamp(conflicts)
```

**New Implementation:**
```python
def sync_with_vps(self, strategy: str = "merge", dry_run: bool = False):
    # Load config
    config = self._load_config()
    conflict_mode = config.get("sync", {}).get("conflict_resolution", "timestamp")

    # Run dry-run first if configured
    if config.get("sync", {}).get("dry_run_before_sync", False) and not dry_run:
        print("🔍 Running dry-run preview...")
        preview_result = self.sync_with_vps(strategy=strategy, dry_run=True)

        # Check if user wants to proceed
        if preview_result.get("conflicts"):
            if conflict_mode == "prompt_on_conflict":
                if not self._prompt_for_sync_approval(preview_result):
                    print("❌ Sync cancelled by user")
                    return {"success": False, "cancelled": True}

    # ... existing sync logic ...

    # Handle conflicts based on mode
    if conflicts:
        if conflict_mode == "prompt_on_conflict":
            resolved = self._interactive_conflict_resolution(conflicts)
        elif conflict_mode == "timestamp":
            resolved = self._resolve_conflicts_by_timestamp(conflicts)
        else:
            resolved = conflicts  # Manual mode
```

### 2. Interactive Prompt UI

**New Method:** `_interactive_conflict_resolution()`

```python
def _interactive_conflict_resolution(self, conflicts: List[Dict]) -> List[Dict]:
    """
    Interactive CLI for conflict resolution.

    Args:
        conflicts: List of conflicting memories

    Returns:
        List of resolved memories
    """
    print(f"\n⚠️  {len(conflicts)} conflict(s) detected\n")

    resolved = []
    for idx, conflict in enumerate(conflicts, 1):
        print(f"Conflict {idx}/{len(conflicts)}")
        print("=" * 60)

        # Display conflict details
        self._display_conflict(conflict)

        # Get user choice
        choice = self._prompt_conflict_choice(conflict)

        # Apply choice
        resolved_memory = self._apply_conflict_choice(conflict, choice)
        resolved.append(resolved_memory)

        print()  # Spacing

    return resolved

def _display_conflict(self, conflict: Dict):
    """Display conflict in readable format."""
    local = conflict['local']
    vps = conflict['vps']

    print(f"\n📝 Memory ID: {local['id'][:8]}...")
    print(f"\n┌─ LOCAL (updated: {local['updated_at']})")
    print(f"│  {local['memory'][:80]}...")
    print(f"├─ VPS (updated: {vps['updated_at']})")
    print(f"│  {vps['memory'][:80]}...")
    print(f"└─ Difference:")

    # Show timestamp comparison
    local_time = datetime.fromisoformat(local['updated_at'])
    vps_time = datetime.fromisoformat(vps['updated_at'])

    if local_time > vps_time:
        print(f"   ℹ️  Local is NEWER ({(local_time - vps_time).seconds}s)")
    elif vps_time > local_time:
        print(f"   ℹ️  VPS is NEWER ({(vps_time - local_time).seconds}s)")
    else:
        print(f"   ℹ️  Same timestamp (content differs)")

def _prompt_conflict_choice(self, conflict: Dict) -> str:
    """Prompt user for resolution choice."""
    print("\nOptions:")
    print("  1. Keep LOCAL version")
    print("  2. Keep VPS version")
    print("  3. Keep BOTH (create new ID for VPS version)")
    print("  4. SKIP this memory (no changes)")
    print("  5. Edit manually (open in editor)")
    print("  A. Auto-resolve remaining (use timestamp)")
    print("  Q. QUIT sync (cancel all)")

    while True:
        choice = input("\nYour choice [1]: ").strip().lower() or "1"

        if choice in ["1", "2", "3", "4", "5", "a", "q"]:
            return choice
        else:
            print("❌ Invalid choice. Please enter 1-5, A, or Q")

def _apply_conflict_choice(self, conflict: Dict, choice: str) -> Dict:
    """Apply user's conflict resolution choice."""
    local = conflict['local']
    vps = conflict['vps']

    if choice == "1":
        print("✅ Keeping LOCAL version")
        return local

    elif choice == "2":
        print("✅ Keeping VPS version")
        return vps

    elif choice == "3":
        print("✅ Keeping BOTH versions")
        # Create new ID for VPS version
        vps_copy = vps.copy()
        vps_copy['id'] = str(uuid.uuid4())
        vps_copy['metadata']['original_id'] = vps['id']
        vps_copy['metadata']['conflict_resolution'] = 'kept_both'
        return [local, vps_copy]  # Return both

    elif choice == "4":
        print("⏭️  Skipping memory")
        return None

    elif choice == "5":
        # Open in editor
        edited = self._open_in_editor(local, vps)
        return edited

    # Should not reach here
    return local
```

### 3. Dry-Run Preview

**New Method:** `_prompt_for_sync_approval()`

```python
def _prompt_for_sync_approval(self, preview_result: Dict) -> bool:
    """
    Show sync preview and ask for approval.

    Args:
        preview_result: Result from dry-run sync

    Returns:
        True if user approves, False otherwise
    """
    summary = preview_result.get('summary', {})
    conflicts = preview_result.get('conflicts', [])

    print("\n" + "=" * 60)
    print("📊 Sync Preview")
    print("=" * 60)

    # Show summary
    print(f"\nLocal memories: {summary.get('local_count', 0)}")
    print(f"VPS memories: {summary.get('vps_count', 0)}")

    print(f"\nChanges to apply:")
    print(f"  → Add to VPS: {summary.get('only_local', 0)}")
    print(f"  → Add to Local: {summary.get('only_vps', 0)}")
    print(f"  → In both (unchanged): {summary.get('in_both', 0)}")

    if conflicts:
        print(f"\n⚠️  Conflicts detected: {len(conflicts)}")
        print(f"   (You will be prompted to resolve each one)")

    print("\n" + "=" * 60)

    # Prompt for approval
    response = input("\nProceed with sync? [Y/n]: ").strip().lower()

    return response in ["", "y", "yes"]
```

### 4. Auto-Approve Simple Adds

**New Method:** `_should_auto_approve()`

```python
def _should_auto_approve(self, sync_result: Dict) -> bool:
    """
    Check if sync can be auto-approved (no conflicts, only additions).

    Args:
        sync_result: Result from dry-run

    Returns:
        True if safe to auto-approve
    """
    # Check config
    config = self._load_config()
    if not config.get("sync", {}).get("auto_approve_simple_adds", False):
        return False

    # Check for conflicts
    if sync_result.get("conflicts"):
        return False

    # Check for deletions or updates
    summary = sync_result.get("summary", {})
    if summary.get("deleted", 0) > 0:
        return False
    if summary.get("updated", 0) > 0:
        return False

    # Only additions are safe to auto-approve
    additions = summary.get("only_local", 0) + summary.get("only_vps", 0)

    return additions > 0
```

### 5. Defer Prompts Until Idle

**New Method:** `_is_user_idle()`

```python
def _is_user_idle(self, idle_minutes: int = 5) -> bool:
    """
    Check if user has been idle (no keyboard/mouse activity).

    Args:
        idle_minutes: Minutes of inactivity to consider idle

    Returns:
        True if user is idle
    """
    try:
        # macOS
        import subprocess
        result = subprocess.run(
            ["ioreg", "-c", "IOHIDSystem"],
            capture_output=True,
            text=True
        )

        # Parse idle time from output
        for line in result.stdout.split('\n'):
            if 'HIDIdleTime' in line:
                idle_ns = int(line.split('=')[1].strip())
                idle_seconds = idle_ns / 1000000000
                idle_mins = idle_seconds / 60

                return idle_mins >= idle_minutes

        return False

    except Exception as e:
        # If can't detect idle, assume user is active (safe default)
        return False

def sync_with_vps(self, strategy: str = "merge", dry_run: bool = False):
    # ... existing code ...

    # Check if we should defer prompts
    config = self._load_config()
    if config.get("sync", {}).get("defer_prompts_until_idle", False):
        if not self._is_user_idle():
            print("ℹ️  User is active - deferring sync until idle")
            return {"success": False, "deferred": True}
```

---

## 📊 User Experience Examples

### Example 1: Simple Additions (Auto-Approved)

```bash
# Auto-sync triggers after 4 hours

🔄 Auto-sync scheduled...
📋 Running dry-run preview...

Preview:
  Local: 208 memories
  VPS: 205 memories
  Changes:
    → 3 new memories to push to VPS
    → 0 conflicts detected
    → 0 updates or deletions

✅ Simple additions detected - auto-approving...
💾 Backup created: backup_20251113_150000.json
🔄 Syncing...
✅ Sync complete in 2.1s
   Added to VPS: 3
```

### Example 2: Conflict Resolution (Interactive)

```bash
# Auto-sync triggers

🔄 Auto-sync scheduled...
📋 Running dry-run preview...

Preview:
  Local: 210 memories
  VPS: 209 memories
  Changes:
    → 2 new memories to push to VPS
    → 1 conflict detected

⚠️  Conflicts detected
   (You will be prompted to resolve each one)

Proceed with sync? [Y/n]: y

💾 Backup created: backup_20251113_150000.json

⚠️  1 conflict(s) detected

Conflict 1/1
============================================================

📝 Memory ID: abc12345...

┌─ LOCAL (updated: 2025-11-13 14:30:00)
│  Feature X completed with full test coverage
├─ VPS (updated: 2025-11-13 14:25:00)
│  Feature X completed
└─ Difference:
   ℹ️  Local is NEWER (300s)

Options:
  1. Keep LOCAL version
  2. Keep VPS version
  3. Keep BOTH (create new ID for VPS version)
  4. SKIP this memory (no changes)
  5. Edit manually (open in editor)
  A. Auto-resolve remaining (use timestamp)
  Q. QUIT sync (cancel all)

Your choice [1]: 1

✅ Keeping LOCAL version

🔄 Syncing...
✅ Sync complete
   Added to VPS: 2
   Conflicts resolved: 1 (kept local)

📝 Logged to: ~/.mem0/sync_decisions.log
```

### Example 3: Deferred (User Busy)

```bash
# Auto-sync triggers while user is typing

🔄 Auto-sync scheduled...
ℹ️  User is active - deferring sync until idle

# ... 5 minutes later, user stops typing ...

🔄 Auto-sync resuming (user idle)...
📋 Running dry-run preview...
...
```

---

## 🔧 Configuration Reference

### Phase 2 Config Options

```json
{
  "sync": {
    // Phase 1 (existing)
    "auto_sync_enabled": true,
    "default_strategy": "merge",
    "sync_on_startup": true,
    "sync_interval_minutes": 240,

    // Phase 2 (new)
    "conflict_resolution": "prompt_on_conflict",
    "dry_run_before_sync": true,
    "show_preview_on_changes": true,
    "auto_approve_simple_adds": true,
    "defer_prompts_until_idle": true,
    "idle_threshold_minutes": 5,
    "prompt_timeout_seconds": 300,
    "log_decisions": true,
    "decision_log_file": "~/.mem0/sync_decisions.log"
  }
}
```

### Config Option Details

| Option | Type | Default | Description |
|--------|------|---------|-------------|
| `conflict_resolution` | string | "timestamp" | "timestamp" \| "prompt_on_conflict" \| "manual" |
| `dry_run_before_sync` | bool | false | Always run dry-run before actual sync |
| `show_preview_on_changes` | bool | false | Show preview even if no conflicts |
| `auto_approve_simple_adds` | bool | false | Skip prompt if only additions (no updates/deletes) |
| `defer_prompts_until_idle` | bool | false | Wait until user is idle before prompting |
| `idle_threshold_minutes` | int | 5 | Minutes of inactivity to consider idle |
| `prompt_timeout_seconds` | int | 300 | Auto-choose default after timeout |
| `log_decisions` | bool | true | Log all conflict resolution decisions |
| `decision_log_file` | string | "~/.mem0/sync_decisions.log" | Path to decision log |

---

## 📝 Implementation Checklist

### Core Features
- [ ] Add `_interactive_conflict_resolution()` method
- [ ] Add `_display_conflict()` method
- [ ] Add `_prompt_conflict_choice()` method
- [ ] Add `_apply_conflict_choice()` method
- [ ] Add `_prompt_for_sync_approval()` method
- [ ] Add `_should_auto_approve()` method
- [ ] Add `_is_user_idle()` method (macOS)
- [ ] Add `_is_user_idle()` method (Linux)
- [ ] Add `_is_user_idle()` method (Windows)

### Configuration
- [ ] Add new config options to schema
- [ ] Add config validation
- [ ] Update default config
- [ ] Add config migration (v3.0 → v3.1)

### UI/UX
- [ ] Rich terminal formatting (colors, tables)
- [ ] Progress indicators
- [ ] Keyboard shortcuts (j/k for navigation)
- [ ] Desktop notifications (optional)

### Logging
- [ ] Decision log format (JSON)
- [ ] Decision log rotation
- [ ] Decision statistics
- [ ] Decision replay (for debugging)

### Testing
- [ ] Unit tests for conflict resolution
- [ ] Integration tests for prompts
- [ ] Mock user input tests
- [ ] Idle detection tests
- [ ] Auto-approve logic tests

### Documentation
- [ ] Update README.md
- [ ] Update VPS-SYNC-GUIDE.md
- [ ] Add conflict resolution guide
- [ ] Add FAQ section
- [ ] Add troubleshooting section

---

## 🧪 Testing Strategy

### Unit Tests

```python
def test_should_auto_approve_simple_adds():
    """Test auto-approval of simple additions."""
    bridge = Mem0Bridge()

    # Only additions - should approve
    result = {
        "summary": {
            "only_local": 3,
            "only_vps": 2,
            "deleted": 0,
            "updated": 0
        },
        "conflicts": []
    }
    assert bridge._should_auto_approve(result) == True

    # Has deletions - should NOT approve
    result["summary"]["deleted"] = 1
    assert bridge._should_auto_approve(result) == False

def test_apply_conflict_choice_keep_local():
    """Test keeping local version."""
    bridge = Mem0Bridge()

    conflict = {
        "local": {"id": "123", "memory": "Local version"},
        "vps": {"id": "123", "memory": "VPS version"}
    }

    result = bridge._apply_conflict_choice(conflict, "1")
    assert result["memory"] == "Local version"

def test_apply_conflict_choice_keep_both():
    """Test keeping both versions."""
    bridge = Mem0Bridge()

    conflict = {
        "local": {"id": "123", "memory": "Local version"},
        "vps": {"id": "123", "memory": "VPS version"}
    }

    result = bridge._apply_conflict_choice(conflict, "3")
    assert isinstance(result, list)
    assert len(result) == 2
    assert result[0]["id"] == "123"
    assert result[1]["id"] != "123"  # New ID generated
```

### Integration Tests

```python
def test_interactive_sync_with_mock_input():
    """Test interactive sync with mocked user input."""
    bridge = Mem0Bridge()

    # Mock user input: "1" (keep local)
    with mock.patch('builtins.input', return_value="1"):
        result = bridge.sync_with_vps(strategy="merge")

    assert result["success"] == True
    assert result["conflicts_resolved"] == 1

def test_deferred_sync_when_user_active():
    """Test sync deferral when user is active."""
    bridge = Mem0Bridge()

    # Mock user as active
    with mock.patch.object(bridge, '_is_user_idle', return_value=False):
        result = bridge.sync_with_vps()

    assert result["success"] == False
    assert result["deferred"] == True
```

---

## 📈 Performance Considerations

### Idle Detection Overhead

```python
# Idle detection is fast but should be cached
_idle_cache = {
    "last_check": None,
    "last_result": None,
    "ttl_seconds": 30  # Cache for 30s
}

def _is_user_idle(self, idle_minutes: int = 5) -> bool:
    # Check cache
    now = time.time()
    if (self._idle_cache["last_check"] and
        now - self._idle_cache["last_check"] < self._idle_cache["ttl_seconds"]):
        return self._idle_cache["last_result"]

    # Perform actual check
    result = self._check_idle_actual(idle_minutes)

    # Update cache
    self._idle_cache["last_check"] = now
    self._idle_cache["last_result"] = result

    return result
```

### Prompt Timeout

```python
# Avoid blocking forever if user doesn't respond
import signal

def _prompt_with_timeout(self, prompt: str, timeout: int = 300) -> str:
    """Prompt with timeout, returns default after timeout."""

    def timeout_handler(signum, frame):
        raise TimeoutError()

    # Set timeout
    signal.signal(signal.SIGALRM, timeout_handler)
    signal.alarm(timeout)

    try:
        response = input(prompt)
        signal.alarm(0)  # Cancel timeout
        return response
    except TimeoutError:
        print(f"\n⏱️  No response after {timeout}s - using default")
        return "1"  # Default: keep local
```

---

## 🚀 Rollout Plan

### Week 1: Core Implementation
- Day 1-2: Conflict detection & display
- Day 3-4: Interactive prompts
- Day 5: Dry-run integration

### Week 2: Enhancement & Testing
- Day 1-2: Auto-approve logic
- Day 3: Idle detection
- Day 4-5: Testing & bug fixes

### Week 3: Polish & Documentation
- Day 1-2: Rich UI formatting
- Day 3: Documentation
- Day 4-5: User testing & feedback

---

## 📚 Related Documentation

- [VPS-SYNC-GUIDE.md](../VPS-SYNC-GUIDE.md) - Existing sync documentation
- [RAPPORT_COMPLET.md](../RAPPORT_COMPLET.md) - Project overview
- [.mem0/config.json](../.mem0/config.json) - Configuration file

---

## ✅ Acceptance Criteria

Phase 2 is complete when:

1. ✅ Interactive prompts work for conflicts
2. ✅ Dry-run preview displays before sync
3. ✅ Auto-approve works for simple additions
4. ✅ Idle detection works on macOS/Linux/Windows
5. ✅ All decisions are logged
6. ✅ Tests pass (>90% coverage)
7. ✅ Documentation updated
8. ✅ User feedback positive

---

**Status:** 📋 Ready for Implementation
**Next Action:** Schedule development sprint
**Estimated Completion:** 2-3 weeks from start

---

**Last Updated:** 2025-11-13
**Author:** ClaudeCodeChampion Team
