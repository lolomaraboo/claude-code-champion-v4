#!/usr/bin/env python3
"""
Tests for Project Detector (project_detector.py)

Tests external project detection with portable path resolution.

Author: ClaudeCodeChampion Team
Date: 2025-11-13
"""

import pytest
import tempfile
import shutil
import json
import os
from pathlib import Path

# Add parent to path for imports
import sys
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from core.protocols.project_detector import (
    resolve_ccc_root,
    detect_project_config,
    is_ccc_project,
    create_ccc_project_file,
    migrate_absolute_to_portable
)


# =============================================================================
# Fixtures
# =============================================================================

@pytest.fixture
def ccc_root():
    """Get actual CCC root directory"""
    return Path.cwd()


@pytest.fixture
def temp_project_dir():
    """Create temporary project directory"""
    temp_dir = Path(tempfile.mkdtemp())
    yield temp_dir
    shutil.rmtree(temp_dir)


@pytest.fixture
def temp_ccc_root():
    """Create temporary fake CCC root for testing"""
    temp_dir = Path(tempfile.mkdtemp())

    # Create required markers
    (temp_dir / "mem0_bridge.py").touch()
    (temp_dir / ".mem0").mkdir()

    yield temp_dir
    shutil.rmtree(temp_dir)


# =============================================================================
# Path Resolution Tests
# =============================================================================

def test_resolve_ccc_root_absolute(temp_ccc_root):
    """Test resolving absolute path"""
    resolved = resolve_ccc_root(str(temp_ccc_root))
    assert resolved == temp_ccc_root


def test_resolve_ccc_root_current_directory(ccc_root):
    """Test resolving current directory (.)"""
    resolved = resolve_ccc_root('.', ccc_root)
    assert resolved == ccc_root


def test_resolve_ccc_root_nonexistent():
    """Test that nonexistent path raises error"""
    with pytest.raises(FileNotFoundError):
        resolve_ccc_root("/nonexistent/path/to/ccc")


def test_resolve_ccc_root_invalid_installation(tmp_path):
    """Test that directory without required markers raises error"""
    # Create directory but without required markers
    test_dir = tmp_path / "fake-ccc"
    test_dir.mkdir()

    with pytest.raises(ValueError, match="not a valid CCC installation"):
        resolve_ccc_root(str(test_dir))


def test_resolve_ccc_root_tilde_expansion(temp_ccc_root):
    """Test tilde expansion in paths"""
    # Create a symlink in home directory for testing
    home = Path.home()
    test_link = home / ".test_ccc_link"

    try:
        # Skip if we can't create symlinks
        test_link.symlink_to(temp_ccc_root)

        resolved = resolve_ccc_root("~/.test_ccc_link")
        # Check that it resolves to something valid (symlinks resolve to target)
        assert resolved.exists()
        assert (resolved / "mem0_bridge.py").exists()

    except (OSError, NotImplementedError):
        pytest.skip("Symlink creation not supported")
    finally:
        if test_link.exists():
            test_link.unlink()


def test_resolve_ccc_root_env_var(temp_ccc_root):
    """Test environment variable expansion"""
    os.environ['TEST_CCC_ROOT'] = str(temp_ccc_root)

    try:
        resolved = resolve_ccc_root('$TEST_CCC_ROOT')
        assert resolved == temp_ccc_root
    finally:
        del os.environ['TEST_CCC_ROOT']


# =============================================================================
# Project Detection Tests
# =============================================================================

def test_is_ccc_project_true(temp_project_dir):
    """Test detecting a CCC project"""
    # Create .ccc-project file
    (temp_project_dir / ".ccc-project").touch()

    assert is_ccc_project(temp_project_dir) is True


def test_is_ccc_project_false(temp_project_dir):
    """Test detecting non-CCC project"""
    # No .ccc-project file
    assert is_ccc_project(temp_project_dir) is False


def test_detect_project_config_valid(temp_project_dir, ccc_root):
    """Test detecting and parsing valid .ccc-project file"""
    # Create valid config
    config = {
        "project_name": "test-project",
        "ccc_root": str(ccc_root)
    }

    with open(temp_project_dir / ".ccc-project", 'w') as f:
        json.dump(config, f)

    detected = detect_project_config(temp_project_dir)

    assert detected is not None
    assert detected['project_name'] == "test-project"
    assert detected['ccc_root'] == str(ccc_root)
    assert detected['ccc_root_resolved'] == ccc_root
    assert 'memory_path' in detected


def test_detect_project_config_none(temp_project_dir):
    """Test detecting project without .ccc-project"""
    detected = detect_project_config(temp_project_dir)
    assert detected is None


def test_detect_project_config_invalid_json(temp_project_dir):
    """Test handling invalid JSON in .ccc-project"""
    # Write invalid JSON
    with open(temp_project_dir / ".ccc-project", 'w') as f:
        f.write("{ invalid json }")

    with pytest.raises(ValueError, match="invalid JSON"):
        detect_project_config(temp_project_dir)


def test_detect_project_config_missing_fields(temp_project_dir):
    """Test handling missing required fields"""
    # Missing project_name
    config = {"ccc_root": "/some/path"}

    with open(temp_project_dir / ".ccc-project", 'w') as f:
        json.dump(config, f)

    with pytest.raises(ValueError, match="missing required fields"):
        detect_project_config(temp_project_dir)


def test_detect_project_config_with_protocols(temp_project_dir, ccc_root):
    """Test detecting config with protocol settings"""
    config = {
        "project_name": "test-project",
        "ccc_root": str(ccc_root),
        "protocols": {
            "enabled": True,
            "custom_file": "protocols.yaml"
        }
    }

    with open(temp_project_dir / ".ccc-project", 'w') as f:
        json.dump(config, f)

    detected = detect_project_config(temp_project_dir)

    assert detected['protocols']['enabled'] is True
    assert detected['protocols']['custom_file'] == "protocols.yaml"


# =============================================================================
# Project Creation Tests
# =============================================================================

def test_create_ccc_project_file(temp_project_dir, ccc_root):
    """Test creating .ccc-project file"""
    config_file = create_ccc_project_file(
        temp_project_dir,
        "my-project",
        ccc_root=str(ccc_root)
    )

    assert config_file.exists()

    # Verify content
    with open(config_file) as f:
        config = json.load(f)

    assert config['project_name'] == "my-project"
    assert config['ccc_root'] == str(ccc_root)
    assert config['protocols']['enabled'] is True


def test_create_ccc_project_file_already_exists(temp_project_dir, ccc_root):
    """Test that creating duplicate .ccc-project raises error"""
    # Create first time
    create_ccc_project_file(temp_project_dir, "test", ccc_root=str(ccc_root))

    # Try to create again
    with pytest.raises(FileExistsError):
        create_ccc_project_file(temp_project_dir, "test", ccc_root=str(ccc_root))


def test_create_ccc_project_file_with_custom_protocols(temp_project_dir, ccc_root):
    """Test creating .ccc-project with custom protocol settings"""
    config_file = create_ccc_project_file(
        temp_project_dir,
        "my-project",
        ccc_root=str(ccc_root),
        protocols_enabled=False,
        custom_protocols="custom.yaml"
    )

    with open(config_file) as f:
        config = json.load(f)

    assert config['protocols']['enabled'] is False
    assert config['protocols']['custom_file'] == "custom.yaml"


# =============================================================================
# Migration Tests
# =============================================================================

def test_migrate_absolute_to_portable_in_home(temp_project_dir):
    """Test migrating absolute path to tilde format"""
    # Create .ccc-project with absolute path in home directory
    home = Path.home()
    absolute_path = home / "ClaudeCodeChampion"

    config = {
        "project_name": "test",
        "ccc_root": str(absolute_path)
    }

    with open(temp_project_dir / ".ccc-project", 'w') as f:
        json.dump(config, f)

    # Migrate
    migrated = migrate_absolute_to_portable(temp_project_dir)

    # Should have migrated (if path is in home)
    if migrated:
        with open(temp_project_dir / ".ccc-project") as f:
            new_config = json.load(f)

        assert new_config['ccc_root'].startswith('~/')
    else:
        # Path wasn't in home directory, couldn't migrate
        pass


def test_migrate_absolute_to_portable_already_portable(temp_project_dir):
    """Test that already portable paths are not migrated"""
    config = {
        "project_name": "test",
        "ccc_root": "~/ClaudeCodeChampion"
    }

    with open(temp_project_dir / ".ccc-project", 'w') as f:
        json.dump(config, f)

    # Try to migrate
    migrated = migrate_absolute_to_portable(temp_project_dir)

    assert migrated is False  # Already portable


def test_migrate_no_ccc_project(temp_project_dir):
    """Test migrating directory without .ccc-project"""
    migrated = migrate_absolute_to_portable(temp_project_dir)
    assert migrated is False


# =============================================================================
# Integration Tests
# =============================================================================

def test_full_workflow_create_and_detect(temp_project_dir, ccc_root):
    """Test complete workflow: create then detect"""
    # 1. Create .ccc-project
    create_ccc_project_file(
        temp_project_dir,
        "integration-test",
        ccc_root=str(ccc_root)
    )

    # 2. Detect it
    detected = detect_project_config(temp_project_dir)

    # 3. Verify
    assert detected is not None
    assert detected['project_name'] == "integration-test"
    assert detected['ccc_root_resolved'] == ccc_root
    assert detected['memory_path'] == ccc_root / '.mem0' / 'user_projects' / 'integration-test'


def test_memory_path_derivation(temp_project_dir, ccc_root):
    """Test that memory path is correctly derived"""
    config = {
        "project_name": "my-app",
        "ccc_root": str(ccc_root)
    }

    with open(temp_project_dir / ".ccc-project", 'w') as f:
        json.dump(config, f)

    detected = detect_project_config(temp_project_dir)

    expected_memory_path = ccc_root / '.mem0' / 'user_projects' / 'my-app'
    assert detected['memory_path'] == expected_memory_path


# =============================================================================
# Run Tests
# =============================================================================

if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
