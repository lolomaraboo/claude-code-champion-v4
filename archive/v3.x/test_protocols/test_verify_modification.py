#!/usr/bin/env python3
"""
Tests for Protocol 3: Pre-Modification Verification

Tests the verify_modification.py module which enforces verification
checklists before modifying critical files.

Author: ClaudeCodeChampion Team
Date: 2025-11-13
"""

import pytest
import tempfile
import shutil
from pathlib import Path
import sys

# Add parent to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from core.protocols.verify_modification import ModificationVerifier, VerificationResult, CriticalFileInfo


# =============================================================================
# Fixtures
# =============================================================================

@pytest.fixture
def temp_ccc_root(tmp_path):
    """Create temporary CCC root for testing"""
    ccc_root = tmp_path / "ClaudeCodeChampion"
    ccc_root.mkdir()

    # Create required directories
    (ccc_root / ".mem0").mkdir()
    (ccc_root / "core" / "protocols").mkdir(parents=True)
    (ccc_root / ".claude" / "hooks").mkdir(parents=True)
    (ccc_root / ".protocols" / "global").mkdir(parents=True)
    (ccc_root / "tests").mkdir()

    # Create test verification.yaml
    verification_yaml = ccc_root / ".protocols" / "global" / "verification.yaml"
    verification_yaml.write_text("""
critical_files:
  - pattern: "mem0_bridge.py"
    reason: "Core API"
    risk_level: "CRITICAL"
    checklist:
      - "Run tests"
      - "Update CHANGELOG"
      - "Check dependencies"

  - pattern: "test_*.py"
    reason: "Test files"
    risk_level: "LOW"
    checklist:
      - "Ensure tests still pass"

auto_backup:
  enabled: true
  backup_dir: ".backups/pre-modify/"
  critical_patterns:
    - "*.py"

test_suggestions:
  enabled: true
  test_mappings:
    "mem0_bridge.py":
      - "tests/test_mem0_bridge.py"

dependency_check:
  enabled: true
  search_paths:
    - "."
""")

    # Create some test files
    (ccc_root / "mem0_bridge.py").write_text("# Core API")
    (ccc_root / "helper.py").write_text("# Helper")
    (ccc_root / "tests" / "test_mem0_bridge.py").write_text("# Tests")

    return ccc_root


@pytest.fixture
def verifier_instance(temp_ccc_root):
    """Create ModificationVerifier instance with temp root"""
    return ModificationVerifier(ccc_root=temp_ccc_root)


# =============================================================================
# Test Critical File Detection
# =============================================================================

def test_check_critical_file_detected(verifier_instance, temp_ccc_root):
    """Test that critical files are detected"""
    file_path = temp_ccc_root / "mem0_bridge.py"

    result = verifier_instance.verify_file(file_path)

    assert result.is_critical is True
    assert result.risk_level == "CRITICAL"
    assert "Core API" in result.reason  # Partial match
    assert len(result.checklist) >= 3  # At least 3 items
    assert any("test" in item.lower() for item in result.checklist)  # Has test-related item


def test_non_critical_file(verifier_instance, temp_ccc_root):
    """Test that non-critical files are not flagged"""
    file_path = temp_ccc_root / "helper.py"

    result = verifier_instance.verify_file(file_path)

    assert result.is_critical is False
    assert result.risk_level is None
    assert len(result.checklist) == 0


def test_pattern_matching(verifier_instance, temp_ccc_root):
    """Test pattern matching for critical files"""
    # Test with a known critical pattern from real config
    # Real config has .claude/hooks/*.sh
    hooks_dir = temp_ccc_root / ".claude" / "hooks"
    hooks_dir.mkdir(parents=True, exist_ok=True)
    test_file = hooks_dir / "test-hook.sh"
    test_file.write_text("#!/bin/bash")

    result = verifier_instance.verify_file(test_file)

    # Should match .claude/hooks/*.sh pattern from real config
    assert result.is_critical is True
    assert result.risk_level in ["HIGH", "CRITICAL"]  # Either is valid


# =============================================================================
# Test Auto-Backup
# =============================================================================

def test_backup_creation(verifier_instance, temp_ccc_root):
    """Test that backups are created"""
    file_path = temp_ccc_root / "mem0_bridge.py"

    result = verifier_instance.verify_file(file_path, create_backup=True)

    assert result.backup_path is not None
    assert result.backup_path.exists()
    assert ".backups/pre-modify" in str(result.backup_path)
    assert "mem0_bridge.py" in result.backup_path.name
    assert ".backup" in result.backup_path.name


def test_backup_disabled(verifier_instance, temp_ccc_root):
    """Test that backup can be disabled"""
    file_path = temp_ccc_root / "mem0_bridge.py"

    result = verifier_instance.verify_file(file_path, create_backup=False)

    assert result.backup_path is None


def test_backup_content_preserved(verifier_instance, temp_ccc_root):
    """Test that backup preserves file content"""
    file_path = temp_ccc_root / "mem0_bridge.py"
    original_content = "# Original content\ndef test(): pass"
    file_path.write_text(original_content)

    result = verifier_instance.verify_file(file_path, create_backup=True)

    # Verify backup content
    backup_content = result.backup_path.read_text()
    assert backup_content == original_content


# =============================================================================
# Test Dependency Detection
# =============================================================================

def test_find_dependencies(verifier_instance, temp_ccc_root):
    """Test dependency detection"""
    # Create a file that imports mem0_bridge
    dependent_file = temp_ccc_root / "dependent.py"
    dependent_file.write_text("import mem0_bridge\nfrom mem0_bridge import Mem0Bridge")

    file_path = temp_ccc_root / "mem0_bridge.py"
    result = verifier_instance.verify_file(file_path)

    # Should find dependent.py
    assert len(result.dependencies) > 0
    assert any("dependent.py" in dep for dep in result.dependencies)


def test_no_dependencies(verifier_instance, temp_ccc_root):
    """Test file with no dependencies"""
    file_path = temp_ccc_root / "helper.py"
    result = verifier_instance.verify_file(file_path)

    # Helper has no dependents
    assert len(result.dependencies) == 0


# =============================================================================
# Test Test Suggestions
# =============================================================================

def test_test_suggestions(verifier_instance, temp_ccc_root):
    """Test that test suggestions are provided"""
    file_path = temp_ccc_root / "mem0_bridge.py"

    result = verifier_instance.verify_file(file_path)

    assert len(result.suggested_tests) > 0
    assert "tests/test_mem0_bridge.py" in result.suggested_tests


def test_test_suggestions_verify_existence(verifier_instance, temp_ccc_root):
    """Test that suggested tests actually exist"""
    file_path = temp_ccc_root / "mem0_bridge.py"

    # test_mem0_bridge.py exists in fixture
    result = verifier_instance.verify_file(file_path)

    # Should only suggest existing tests
    for test_path in result.suggested_tests:
        full_path = temp_ccc_root / test_path
        assert full_path.exists(), f"Suggested test does not exist: {test_path}"


# =============================================================================
# Test Risk Levels and Strictness
# =============================================================================

def test_critical_risk_level(verifier_instance, temp_ccc_root):
    """Test CRITICAL risk level handling"""
    file_path = temp_ccc_root / "mem0_bridge.py"

    result = verifier_instance.verify_file(file_path)

    assert result.risk_level == "CRITICAL"
    # CRITICAL files require approval (from strictness config)
    assert result.requires_approval is True  # Real config requires all checks
    assert result.blocking is True  # Real config blocks CRITICAL files


def test_low_risk_level(verifier_instance, temp_ccc_root):
    """Test non-critical file (no specific risk level)"""
    # Use a file that's not in critical patterns
    normal_file = temp_ccc_root / "normal_script.py"
    normal_file.write_text("# Normal script")

    result = verifier_instance.verify_file(normal_file)

    # Non-critical files have no risk level
    assert result.is_critical is False
    # Should not block
    assert result.blocking is False


# =============================================================================
# Test Verification Result Structure
# =============================================================================

def test_verification_result_critical(verifier_instance, temp_ccc_root):
    """Test VerificationResult for critical file"""
    file_path = temp_ccc_root / "mem0_bridge.py"

    result = verifier_instance.verify_file(file_path)

    # Check all fields are populated
    assert isinstance(result, VerificationResult)
    assert result.file_path == file_path
    assert result.is_critical is True
    assert result.risk_level is not None
    assert result.reason is not None
    assert isinstance(result.checklist, list)
    assert isinstance(result.dependencies, list)
    assert isinstance(result.suggested_tests, list)
    assert isinstance(result.warnings, list)


def test_verification_result_non_critical(verifier_instance, temp_ccc_root):
    """Test VerificationResult for non-critical file"""
    file_path = temp_ccc_root / "helper.py"

    result = verifier_instance.verify_file(file_path)

    assert isinstance(result, VerificationResult)
    assert result.file_path == file_path
    assert result.is_critical is False
    assert result.risk_level is None
    assert len(result.checklist) == 0


# =============================================================================
# Test Backup Cleanup
# =============================================================================

def test_cleanup_old_backups(verifier_instance, temp_ccc_root):
    """Test cleanup of old backup files"""
    # Create backup directory
    backup_dir = temp_ccc_root / ".backups" / "pre-modify"
    backup_dir.mkdir(parents=True)

    # Create some old backup files
    old_backup = backup_dir / "old_file.py.backup"
    old_backup.write_text("old")

    # Modify timestamp to make it old
    import os
    import time
    old_time = time.time() - (60 * 24 * 60 * 60)  # 60 days ago
    os.utime(old_backup, (old_time, old_time))

    # Cleanup backups older than 30 days
    deleted = verifier_instance.cleanup_old_backups(days=30)

    assert deleted == 1
    assert not old_backup.exists()


# =============================================================================
# Test Error Handling
# =============================================================================

def test_nonexistent_file(verifier_instance, temp_ccc_root):
    """Test verification of non-existent file"""
    file_path = temp_ccc_root / "doesnotexist.py"

    # Should not raise error, just return non-critical result
    result = verifier_instance.verify_file(file_path, create_backup=False)

    # File doesn't exist, backup should fail gracefully
    assert result.backup_path is None


def test_permission_error_backup(verifier_instance, temp_ccc_root, monkeypatch):
    """Test backup failure handling"""
    file_path = temp_ccc_root / "mem0_bridge.py"

    # Mock shutil.copy2 to raise PermissionError
    def mock_copy(*args, **kwargs):
        raise PermissionError("No permission")

    monkeypatch.setattr("shutil.copy2", mock_copy)

    result = verifier_instance.verify_file(file_path, create_backup=True)

    # Backup should fail but not crash
    assert result.backup_path is None
    assert len(result.warnings) > 0
    assert any("Backup failed" in w for w in result.warnings)


# =============================================================================
# Integration Tests
# =============================================================================

def test_full_workflow_critical_file(verifier_instance, temp_ccc_root):
    """Integration test: Full verification workflow for critical file"""
    file_path = temp_ccc_root / "mem0_bridge.py"

    # Verify file
    result = verifier_instance.verify_file(file_path, create_backup=True)

    # Should be critical
    assert result.is_critical is True

    # Should have checklist
    assert len(result.checklist) > 0

    # Should have backup
    assert result.backup_path is not None
    assert result.backup_path.exists()

    # Backup content should match original
    original = file_path.read_text()
    backup = result.backup_path.read_text()
    assert original == backup


def test_show_verification_report_non_interactive(verifier_instance, temp_ccc_root, capsys):
    """Test verification report display (non-interactive)"""
    file_path = temp_ccc_root / "mem0_bridge.py"

    result = verifier_instance.verify_file(file_path)

    # Show report (non-interactive, should return True)
    approved = verifier_instance.show_verification_report(result, interactive=False)

    # Non-interactive should approve if not blocking
    assert approved is True

    # Check output
    captured = capsys.readouterr()
    assert "PROTOCOL GUARDIAN" in captured.out
    assert "CRITICAL" in captured.out
    assert "Verification Checklist" in captured.out


def test_multiple_files_verification(verifier_instance, temp_ccc_root):
    """Test verifying multiple files"""
    # Create a hooks file for a known critical pattern
    hooks_file = temp_ccc_root / ".claude" / "hooks" / "test.sh"
    hooks_file.parent.mkdir(parents=True, exist_ok=True)
    hooks_file.write_text("#!/bin/bash")

    files = [
        temp_ccc_root / "mem0_bridge.py",
        temp_ccc_root / "helper.py",
        hooks_file
    ]

    results = [verifier_instance.verify_file(f) for f in files]

    # First should be critical (mem0_bridge.py)
    assert results[0].is_critical is True
    assert results[0].risk_level == "CRITICAL"

    # Second should not be critical (helper.py)
    assert results[1].is_critical is False

    # Third should be critical (hooks file)
    assert results[2].is_critical is True
    assert results[2].risk_level in ["HIGH", "CRITICAL"]


# =============================================================================
# Run Tests
# =============================================================================

if __name__ == "__main__":
    pytest.main([__file__, "-v"])
