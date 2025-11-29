#!/usr/bin/env python3
"""
Protocol Configuration Loader

Loads and merges protocol YAML configurations (global + per-project).

Merge order: Global → Per-Project (extends/overrides according to rules)

Features:
- YAML loading with validation
- Deep merge with configurable rules
- Validation prevents weakening global requirements
- Support for: append, max, min, override, and, merge strategies

Author: ClaudeCodeChampion Team
Date: 2025-11-13
"""

import os
import yaml
from pathlib import Path
from typing import Dict, Any, Optional
from copy import deepcopy
import logging

logger = logging.getLogger(__name__)


# =============================================================================
# YAML Loading
# =============================================================================

def load_yaml(file_path: Path) -> Dict:
    """
    Load YAML file safely.

    Args:
        file_path: Path to YAML file

    Returns:
        Parsed YAML as dict

    Raises:
        FileNotFoundError: If file doesn't exist
        yaml.YAMLError: If YAML is invalid
    """
    file_path = Path(file_path)

    if not file_path.exists():
        raise FileNotFoundError(f"YAML file not found: {file_path}")

    try:
        with open(file_path) as f:
            data = yaml.safe_load(f)
            return data if data is not None else {}
    except yaml.YAMLError as e:
        raise ValueError(f"Invalid YAML in {file_path}: {e}")


# =============================================================================
# Protocol Configuration Loading
# =============================================================================

def load_protocol_config(
    protocol_name: str,
    project_name: Optional[str] = None,
    category_id: Optional[str] = None
) -> Dict:
    """
    Load and merge protocol configuration.

    Merge order:
    - If category_id: Global → Category → Per-Project
    - If no category_id: Global → Per-Project (backward compatible)

    Args:
        protocol_name: Protocol name (e.g., "verification", "anti_duplication")
        project_name: Project name (e.g., "my-app"). None for global only.
        category_id: Category ID (e.g., "integration"). None for no category overrides.

    Returns:
        Merged configuration dict

    Raises:
        FileNotFoundError: If global protocol file not found
        ValueError: If config weakens global requirements

    Example:
        # Load global only
        config = load_protocol_config("verification")

        # Load with project override
        config = load_protocol_config("verification", "my-app")

        # Load with category override (NEW!)
        config = load_protocol_config("verification", category_id="integration")

        # Load with category + project override (NEW!)
        config = load_protocol_config("verification", "my-app", "integration")
    """
    # NEW: If category_id provided, use ProtocolResolver
    if category_id:
        from core.protocols.protocol_resolver import resolve_protocol_for_category
        return resolve_protocol_for_category(protocol_name, category_id, project_name)

    # Otherwise, use existing logic (backward compatible)
    # Determine CCC root
    # Try to find it from current directory structure
    ccc_root = _find_ccc_root()

    # 1. Load global protocol
    global_path = ccc_root / ".protocols" / "global" / f"{protocol_name}.yaml"

    if not global_path.exists():
        raise FileNotFoundError(
            f"Global protocol not found: {global_path}\n"
            f"Expected structure: .protocols/global/{protocol_name}.yaml"
        )

    global_config = load_yaml(global_path)
    logger.info(f"Loaded global protocol: {protocol_name}")

    # 2. If no project context, return global
    if not project_name:
        return global_config

    # 3. Load per-project protocol (if exists)
    project_path = ccc_root / ".protocols" / "projects" / project_name / "protocols.yaml"

    if not project_path.exists():
        logger.debug(f"No custom protocols for project: {project_name}")
        return global_config

    project_yaml = load_yaml(project_path)
    project_config = project_yaml.get(protocol_name, {})

    if not project_config:
        logger.debug(f"Project {project_name} doesn't override protocol: {protocol_name}")
        return global_config

    # 4. Merge configurations
    merge_rules = _get_merge_rules(protocol_name)
    merged = deep_merge(global_config, project_config, merge_rules)

    # 5. Validate merged config (ensure no weakening)
    validate_no_weakening(global_config, merged, protocol_name)

    logger.info(f"Merged protocol {protocol_name} for project {project_name}")
    return merged


# =============================================================================
# Deep Merge Algorithm
# =============================================================================

def deep_merge(global_dict: Dict, project_dict: Dict, merge_rules: Dict) -> Dict:
    """
    Deep merge two dicts according to merge rules.

    Merge rules:
    - 'append': Concatenate lists
    - 'max': Take maximum of numbers
    - 'min': Take minimum of numbers
    - 'override': Project value replaces global
    - 'and': Logical AND for booleans
    - 'merge': Recursively merge dicts

    Args:
        global_dict: Global configuration
        project_dict: Per-project configuration
        merge_rules: Dict mapping field names to merge strategies

    Returns:
        Merged dictionary

    Example:
        merged = deep_merge(
            {"critical_files": ["a.py"], "coverage": 80},
            {"critical_files": ["b.py"], "coverage": 90},
            {"critical_files": "append", "coverage": "max"}
        )
        # Result: {"critical_files": ["a.py", "b.py"], "coverage": 90}
    """
    result = deepcopy(global_dict)

    for key, project_value in project_dict.items():
        if key not in result:
            # New key from project - just add it
            result[key] = project_value
            continue

        global_value = result[key]
        merge_rule = merge_rules.get(key, 'override')  # Default: override

        if merge_rule == 'append' and isinstance(global_value, list):
            # Append lists
            result[key] = global_value + project_value

        elif merge_rule == 'max':
            # Take maximum
            result[key] = max(global_value, project_value)

        elif merge_rule == 'min':
            # Take minimum
            result[key] = min(global_value, project_value)

        elif merge_rule == 'and' and isinstance(global_value, bool):
            # Logical AND
            result[key] = global_value and project_value

        elif merge_rule == 'merge' and isinstance(global_value, dict):
            # Recursive merge for nested dicts
            result[key] = deep_merge(global_value, project_value, merge_rules)

        else:  # 'override'
            # Project value replaces global
            result[key] = project_value

    return result


# =============================================================================
# Validation
# =============================================================================

def validate_no_weakening(global_config: Dict, merged_config: Dict, protocol_name: str):
    """
    Ensure per-project config didn't weaken global requirements.

    Raises ValueError if weakening detected.

    Args:
        global_config: Global protocol configuration
        merged_config: Merged configuration
        protocol_name: Protocol name (for error messages)

    Raises:
        ValueError: If config weakens global requirements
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

    # Check similarity thresholds not loosened
    if 'similarity_block' in global_config:
        global_threshold = global_config['similarity_block']
        merged_threshold = merged_config.get('similarity_block', 100)
        if merged_threshold > global_threshold:
            raise ValueError(
                f"{protocol_name}: Cannot loosen similarity_block "
                f"({merged_threshold}% > {global_threshold}% global maximum)"
            )

    # Check critical protections not disabled
    protected_flags = ['enabled', 'auto_backup', 'block_commit_if_tests_fail']
    for flag in protected_flags:
        if global_config.get(flag) is True and merged_config.get(flag) is False:
            raise ValueError(
                f"{protocol_name}: Cannot disable '{flag}' "
                f"(required by global protocol)"
            )

    logger.debug(f"Validation passed for {protocol_name}")


# =============================================================================
# Merge Rules Configuration
# =============================================================================

def _get_merge_rules(protocol_name: str) -> Dict[str, str]:
    """
    Get merge rules for a specific protocol.

    Returns dict mapping field names to merge strategies.
    """
    # Default rules (apply to all protocols)
    default_rules = {
        # List fields: APPEND (extend)
        'critical_files': 'append',
        'search_sources': 'append',
        'custom_checklist': 'append',
        'mandatory_steps': 'append',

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
        'auto_backup_config': 'merge',
        'dependency_check': 'merge',
        'integrations': 'merge',
        'workflows': 'merge',
    }

    # Protocol-specific overrides
    protocol_specific = {
        'verification': {
            # Verification has stricter rules
            'mandatory_steps': 'append',
            'auto_backup': 'merge',  # Nested dict
        },
        'anti_duplication': {
            'search_patterns': 'append',
            'thresholds': 'merge',
        },
        'documentation': {
            'sections': 'append',
            'session_summary_triggers': 'merge',
        },
        'adaptive': {
            'pattern_detection': 'merge',
            'confidence_levels': 'merge',
        }
    }

    # Merge default + protocol-specific
    rules = default_rules.copy()
    if protocol_name in protocol_specific:
        rules.update(protocol_specific[protocol_name])

    return rules


# =============================================================================
# Helper Functions
# =============================================================================

def _find_ccc_root() -> Path:
    """
    Find CCC root directory from current location.

    Searches upward from current directory for markers.

    Returns:
        Path to CCC root

    Raises:
        FileNotFoundError: If CCC root not found
    """
    # Start from current directory
    current = Path.cwd()

    # Check if we're already in CCC root
    markers = ["mem0_bridge.py", ".mem0", "core/protocols"]
    if all((current / m).exists() for m in markers):
        return current

    # Search upward (max 5 levels)
    for _ in range(5):
        current = current.parent
        if all((current / m).exists() for m in markers):
            return current

    # Try environment variable
    if 'CCC_ROOT' in os.environ:
        env_path = Path(os.environ['CCC_ROOT'])
        if all((env_path / m).exists() for m in markers):
            return env_path

    raise FileNotFoundError(
        "Could not find CCC root directory.\n"
        "Make sure you're running from within a CCC project or set CCC_ROOT environment variable."
    )


# =============================================================================
# CLI Helper (for testing)
# =============================================================================

if __name__ == "__main__":
    import sys

    print("🔧 Config Loader Demo\n")

    # Test merge algorithm
    print("Test 1: Deep merge with different rules\n")

    global_config = {
        "critical_files": ["mem0_bridge.py", "cache_manager.py"],
        "tests_coverage_min": 80,
        "auto_backup": {"enabled": True, "backup_dir": ".backups/"},
        "block_commit_if_tests_fail": True
    }

    project_config = {
        "critical_files": ["src/auth.py"],  # Should APPEND
        "tests_coverage_min": 90,  # Should take MAX
        "auto_backup": {"backup_dir": ".backups/my-project/"},  # Should MERGE
        "custom_rule": "new value"  # New field, should ADD
    }

    merge_rules = {
        "critical_files": "append",
        "tests_coverage_min": "max",
        "auto_backup": "merge",
        "block_commit_if_tests_fail": "and",
    }

    merged = deep_merge(global_config, project_config, merge_rules)

    print("Global config:")
    for k, v in global_config.items():
        print(f"  {k}: {v}")

    print("\nProject config:")
    for k, v in project_config.items():
        print(f"  {k}: {v}")

    print("\nMerged config:")
    for k, v in merged.items():
        print(f"  {k}: {v}")

    # Test validation
    print("\n\nTest 2: Validation\n")

    # Valid merge
    try:
        validate_no_weakening(global_config, merged, "test")
        print("✅ Validation passed (valid merge)")
    except ValueError as e:
        print(f"❌ Validation failed: {e}")

    # Invalid merge (weakening)
    invalid_merged = merged.copy()
    invalid_merged['tests_coverage_min'] = 50  # Less than global 80

    try:
        validate_no_weakening(global_config, invalid_merged, "test")
        print("❌ Should have failed validation!")
    except ValueError as e:
        print(f"✅ Validation correctly rejected weakening: {e}")
