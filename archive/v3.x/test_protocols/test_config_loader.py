#!/usr/bin/env python3
"""
Tests for Config Loader (config_loader.py)

Tests YAML protocol configuration loading with intelligent merging.

Author: ClaudeCodeChampion Team
Date: 2025-11-13
"""

import pytest
import tempfile
import shutil
import yaml
from pathlib import Path

# Add parent to path for imports
import sys
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from core.protocols.config_loader import (
    load_yaml,
    load_protocol_config,
    deep_merge,
    validate_no_weakening,
    _get_merge_rules
)


# =============================================================================
# Fixtures
# =============================================================================

@pytest.fixture
def temp_protocols_dir():
    """Create temporary .protocols directory structure"""
    temp_dir = Path(tempfile.mkdtemp())

    # Create structure
    (temp_dir / ".protocols" / "global").mkdir(parents=True)
    (temp_dir / ".protocols" / "projects" / "test-project").mkdir(parents=True)

    # Create required CCC markers
    (temp_dir / "mem0_bridge.py").touch()
    (temp_dir / ".mem0").mkdir()
    (temp_dir / "core" / "protocols").mkdir(parents=True)

    yield temp_dir
    shutil.rmtree(temp_dir)


# =============================================================================
# YAML Loading Tests
# =============================================================================

def test_load_yaml_valid(tmp_path):
    """Test loading valid YAML file"""
    yaml_file = tmp_path / "test.yaml"

    data = {"key": "value", "number": 42, "list": [1, 2, 3]}

    with open(yaml_file, 'w') as f:
        yaml.dump(data, f)

    loaded = load_yaml(yaml_file)

    assert loaded == data


def test_load_yaml_nonexistent():
    """Test loading nonexistent YAML file"""
    with pytest.raises(FileNotFoundError):
        load_yaml("/nonexistent/file.yaml")


def test_load_yaml_invalid(tmp_path):
    """Test loading invalid YAML"""
    yaml_file = tmp_path / "invalid.yaml"

    with open(yaml_file, 'w') as f:
        f.write("invalid: yaml: syntax: [")

    with pytest.raises(ValueError, match="Invalid YAML"):
        load_yaml(yaml_file)


def test_load_yaml_empty(tmp_path):
    """Test loading empty YAML file"""
    yaml_file = tmp_path / "empty.yaml"
    yaml_file.touch()

    loaded = load_yaml(yaml_file)

    assert loaded == {}


# =============================================================================
# Deep Merge Tests
# =============================================================================

def test_deep_merge_append_lists():
    """Test merging with append strategy"""
    global_dict = {"files": ["a.py", "b.py"]}
    project_dict = {"files": ["c.py"]}
    merge_rules = {"files": "append"}

    merged = deep_merge(global_dict, project_dict, merge_rules)

    assert merged["files"] == ["a.py", "b.py", "c.py"]


def test_deep_merge_max_numbers():
    """Test merging with max strategy"""
    global_dict = {"coverage": 80}
    project_dict = {"coverage": 90}
    merge_rules = {"coverage": "max"}

    merged = deep_merge(global_dict, project_dict, merge_rules)

    assert merged["coverage"] == 90


def test_deep_merge_min_numbers():
    """Test merging with min strategy"""
    global_dict = {"threshold": 70}
    project_dict = {"threshold": 50}
    merge_rules = {"threshold": "min"}

    merged = deep_merge(global_dict, project_dict, merge_rules)

    assert merged["threshold"] == 50


def test_deep_merge_override():
    """Test merging with override strategy"""
    global_dict = {"format": "json"}
    project_dict = {"format": "yaml"}
    merge_rules = {"format": "override"}

    merged = deep_merge(global_dict, project_dict, merge_rules)

    assert merged["format"] == "yaml"


def test_deep_merge_and_boolean():
    """Test merging with AND strategy"""
    global_dict = {"enabled": True}
    project_dict = {"enabled": False}
    merge_rules = {"enabled": "and"}

    merged = deep_merge(global_dict, project_dict, merge_rules)

    assert merged["enabled"] is False  # True AND False = False


def test_deep_merge_recursive():
    """Test merging with recursive merge strategy"""
    global_dict = {"config": {"a": 1, "b": 2}}
    project_dict = {"config": {"b": 3, "c": 4}}
    merge_rules = {"config": "merge"}

    merged = deep_merge(global_dict, project_dict, merge_rules)

    assert merged["config"] == {"a": 1, "b": 3, "c": 4}


def test_deep_merge_new_keys():
    """Test that project can add new keys"""
    global_dict = {"existing": "value"}
    project_dict = {"new_key": "new_value"}
    merge_rules = {}

    merged = deep_merge(global_dict, project_dict, merge_rules)

    assert merged["existing"] == "value"
    assert merged["new_key"] == "new_value"


def test_deep_merge_default_override():
    """Test that default merge rule is override"""
    global_dict = {"field": "global"}
    project_dict = {"field": "project"}
    merge_rules = {}  # No rule specified

    merged = deep_merge(global_dict, project_dict, merge_rules)

    assert merged["field"] == "project"  # Default is override


def test_deep_merge_complex():
    """Test complex merge with multiple strategies"""
    global_dict = {
        "critical_files": ["a.py", "b.py"],
        "coverage": 80,
        "enabled": True,
        "config": {"backup_dir": ".backups/"}
    }

    project_dict = {
        "critical_files": ["c.py"],
        "coverage": 90,
        "enabled": True,
        "config": {"backup_dir": ".backups/project/"},
        "custom": "value"
    }

    merge_rules = {
        "critical_files": "append",
        "coverage": "max",
        "enabled": "and",
        "config": "merge"
    }

    merged = deep_merge(global_dict, project_dict, merge_rules)

    assert merged["critical_files"] == ["a.py", "b.py", "c.py"]
    assert merged["coverage"] == 90
    assert merged["enabled"] is True
    assert merged["config"]["backup_dir"] == ".backups/project/"
    assert merged["custom"] == "value"


# =============================================================================
# Validation Tests
# =============================================================================

def test_validate_no_weakening_pass():
    """Test validation passes for valid config"""
    global_config = {
        "tests_coverage_min": 80,
        "enabled": True
    }

    merged_config = {
        "tests_coverage_min": 90,  # Stricter (OK)
        "enabled": True
    }

    # Should not raise
    validate_no_weakening(global_config, merged_config, "test")


def test_validate_no_weakening_coverage_fail():
    """Test validation fails for reduced coverage"""
    global_config = {"tests_coverage_min": 80}
    merged_config = {"tests_coverage_min": 50}  # Weaker (BAD)

    with pytest.raises(ValueError, match="Cannot reduce test coverage"):
        validate_no_weakening(global_config, merged_config, "test")


def test_validate_no_weakening_similarity_threshold():
    """Test validation for similarity threshold"""
    global_config = {"similarity_block": 90}
    merged_config = {"similarity_block": 95}  # Looser (BAD)

    with pytest.raises(ValueError, match="Cannot loosen similarity_block"):
        validate_no_weakening(global_config, merged_config, "test")


def test_validate_no_weakening_disabled_flag():
    """Test validation fails for disabled protection"""
    global_config = {"enabled": True}
    merged_config = {"enabled": False}  # Disabled (BAD)

    with pytest.raises(ValueError, match="Cannot disable 'enabled'"):
        validate_no_weakening(global_config, merged_config, "test")


def test_validate_no_weakening_auto_backup():
    """Test validation for auto_backup flag"""
    global_config = {"auto_backup": True}
    merged_config = {"auto_backup": False}  # Disabled (BAD)

    with pytest.raises(ValueError, match="Cannot disable 'auto_backup'"):
        validate_no_weakening(global_config, merged_config, "test")


# =============================================================================
# Merge Rules Tests
# =============================================================================

def test_get_merge_rules_default():
    """Test getting default merge rules"""
    rules = _get_merge_rules("unknown_protocol")

    # Should have default rules
    assert rules["critical_files"] == "append"
    assert rules["tests_coverage_min"] == "max"
    assert rules["enabled"] == "and"


def test_get_merge_rules_verification():
    """Test getting verification-specific rules"""
    rules = _get_merge_rules("verification")

    # Should have default + verification-specific
    assert rules["critical_files"] == "append"
    assert rules["auto_backup"] == "merge"  # Verification override


def test_get_merge_rules_anti_duplication():
    """Test getting anti_duplication-specific rules"""
    rules = _get_merge_rules("anti_duplication")

    assert "search_patterns" in rules
    assert rules["search_patterns"] == "append"


# =============================================================================
# Integration Tests (requires .protocols structure)
# =============================================================================

def test_load_protocol_config_global_only(temp_protocols_dir):
    """Test loading global protocol config"""
    # Create global config
    global_config = {
        "critical_files": ["mem0_bridge.py"],
        "tests_coverage_min": 80
    }

    yaml_path = temp_protocols_dir / ".protocols" / "global" / "test_protocol.yaml"
    with open(yaml_path, 'w') as f:
        yaml.dump(global_config, f)

    # Change to temp directory
    import os
    old_cwd = os.getcwd()
    try:
        os.chdir(temp_protocols_dir)

        loaded = load_protocol_config("test_protocol")

        assert loaded == global_config

    finally:
        os.chdir(old_cwd)


def test_load_protocol_config_with_project_override(temp_protocols_dir):
    """Test loading with project override"""
    # Create global config
    global_config = {
        "critical_files": ["mem0_bridge.py"],
        "tests_coverage_min": 80
    }

    yaml_path = temp_protocols_dir / ".protocols" / "global" / "test_protocol.yaml"
    with open(yaml_path, 'w') as f:
        yaml.dump(global_config, f)

    # Create project config
    project_yaml = {
        "test_protocol": {
            "critical_files": ["custom.py"],
            "tests_coverage_min": 90
        }
    }

    project_path = temp_protocols_dir / ".protocols" / "projects" / "test-project" / "protocols.yaml"
    with open(project_path, 'w') as f:
        yaml.dump(project_yaml, f)

    # Change to temp directory
    import os
    old_cwd = os.getcwd()
    try:
        os.chdir(temp_protocols_dir)

        loaded = load_protocol_config("test_protocol", "test-project")

        # Should have merged
        assert "mem0_bridge.py" in loaded["critical_files"]
        assert "custom.py" in loaded["critical_files"]
        assert loaded["tests_coverage_min"] == 90

    finally:
        os.chdir(old_cwd)


def test_load_protocol_config_nonexistent():
    """Test loading nonexistent protocol"""
    with pytest.raises(FileNotFoundError):
        load_protocol_config("nonexistent_protocol")


# =============================================================================
# Edge Cases
# =============================================================================

def test_deep_merge_empty_dicts():
    """Test merging empty dictionaries"""
    merged = deep_merge({}, {}, {})
    assert merged == {}


def test_deep_merge_one_empty():
    """Test merging with one empty dict"""
    global_dict = {"key": "value"}
    project_dict = {}

    merged = deep_merge(global_dict, project_dict, {})

    assert merged == {"key": "value"}


def test_validate_no_weakening_no_protected_fields():
    """Test validation with no protected fields"""
    global_config = {"random_field": "value"}
    merged_config = {"random_field": "different"}

    # Should not raise (no protected fields)
    validate_no_weakening(global_config, merged_config, "test")


# =============================================================================
# Run Tests
# =============================================================================

if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
