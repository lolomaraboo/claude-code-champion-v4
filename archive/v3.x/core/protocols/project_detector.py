#!/usr/bin/env python3
"""
Project Detection Module (External Project Support)

Detects if a project has .ccc-project file (external user project).
Resolves portable paths for multi-machine compatibility.

Features:
- Tilde expansion: ~/ClaudeCodeChampion
- Environment variables: $CCC_ROOT or ${HOME}/ClaudeCodeChampion
- Relative paths: ../../ClaudeCodeChampion (from project dir)
- Absolute paths: /Users/user/ClaudeCodeChampion (fallback)

Author: ClaudeCodeChampion Team
Date: 2025-11-13
"""

import os
import json
from pathlib import Path
from typing import Optional, Dict
import logging

logger = logging.getLogger(__name__)


# =============================================================================
# Path Resolution
# =============================================================================

def resolve_ccc_root(ccc_root: str, project_dir: Path = None) -> Path:
    """
    Resolve CCC root path in portable way.

    Supports:
    - Tilde expansion: ~/ClaudeCodeChampion
    - Environment variables: $CCC_ROOT or ${HOME}/ClaudeCodeChampion
    - Relative paths: ../../ClaudeCodeChampion (from project dir)
    - Absolute paths: /Users/user/ClaudeCodeChampion (fallback)

    Args:
        ccc_root: Path specification from .ccc-project file
        project_dir: Project directory (default: current working directory)

    Returns:
        Absolute, normalized Path to CCC root

    Raises:
        FileNotFoundError: If CCC root doesn't exist
        ValueError: If directory exists but isn't a valid CCC installation
    """
    if project_dir is None:
        project_dir = Path.cwd()

    # 1. Expand environment variables
    expanded = os.path.expandvars(ccc_root)

    # 2. Expand tilde (~)
    expanded = os.path.expanduser(expanded)

    # 3. If still relative, resolve from project directory
    path = Path(expanded)
    if not path.is_absolute():
        path = (project_dir / path).resolve()

    # 4. Validate that CCC root exists
    if not path.exists():
        raise FileNotFoundError(
            f"CCC root not found: {path}\n"
            f"Original specification: {ccc_root}\n"
            f"Expanded to: {expanded}\n"
            f"Make sure ClaudeCodeChampion is installed and path is correct."
        )

    # 5. Validate it's actually a CCC installation
    required_markers = [path / "mem0_bridge.py", path / ".mem0"]
    missing = [str(m.relative_to(path)) for m in required_markers if not m.exists()]

    if missing:
        raise ValueError(
            f"Directory exists but is not a valid CCC installation: {path}\n"
            f"Missing required files/folders: {missing}\n"
            f"Expected structure:\n"
            f"  {path}/\n"
            f"    ├── mem0_bridge.py\n"
            f"    └── .mem0/\n"
        )

    logger.info(f"Resolved CCC root: {ccc_root} → {path}")
    return path


# =============================================================================
# Project Detection
# =============================================================================

def detect_project_config(project_dir: Path = None) -> Optional[Dict]:
    """
    Detect if project has .ccc-project file.

    Args:
        project_dir: Directory to check (default: current working directory)

    Returns:
        Parsed configuration dict with resolved paths, or None if not a CCC project

    Example return value:
    {
        "project_name": "my-app",
        "ccc_root": "~/ClaudeCodeChampion",  # Original from file
        "ccc_root_resolved": Path("/Users/user/ClaudeCodeChampion"),  # Resolved
        "memory_path": Path("/Users/user/ClaudeCodeChampion/.mem0/user_projects/my-app"),
        "protocols": {
            "enabled": true,
            "custom_file": "protocols.yaml"
        }
    }
    """
    if project_dir is None:
        project_dir = Path.cwd()
    else:
        project_dir = Path(project_dir)

    config_file = project_dir / ".ccc-project"

    if not config_file.exists():
        logger.debug(f"No .ccc-project file found in {project_dir}")
        return None

    # Load and parse JSON
    try:
        with open(config_file) as f:
            config = json.load(f)
    except json.JSONDecodeError as e:
        logger.error(f"Invalid JSON in .ccc-project: {e}")
        raise ValueError(f".ccc-project file has invalid JSON: {e}")

    # Validate required fields
    required_fields = ["project_name", "ccc_root"]
    missing = [f for f in required_fields if f not in config]
    if missing:
        raise ValueError(
            f".ccc-project missing required fields: {missing}\n"
            f"Required: {required_fields}\n"
            f"Found: {list(config.keys())}"
        )

    # Resolve portable path
    try:
        config['ccc_root_resolved'] = resolve_ccc_root(config['ccc_root'], project_dir)
    except (FileNotFoundError, ValueError) as e:
        logger.error(f"Failed to resolve CCC root: {e}")
        raise

    # Derive memory path from CCC root + project name
    config['memory_path'] = (
        config['ccc_root_resolved'] / '.mem0' / 'user_projects' / config['project_name']
    )

    logger.info(f"Detected CCC project: {config['project_name']} → {config['memory_path']}")
    return config


def is_ccc_project(project_dir: Path = None) -> bool:
    """
    Quick check if directory is a CCC-managed project.

    Args:
        project_dir: Directory to check (default: current)

    Returns:
        True if .ccc-project exists, False otherwise
    """
    if project_dir is None:
        project_dir = Path.cwd()
    else:
        project_dir = Path(project_dir)

    return (project_dir / ".ccc-project").exists()


# =============================================================================
# Project Setup Helper
# =============================================================================

def create_ccc_project_file(
    project_dir: Path,
    project_name: str,
    ccc_root: str = "~/ClaudeCodeChampion",
    protocols_enabled: bool = True,
    custom_protocols: str = None
) -> Path:
    """
    Create .ccc-project file for external project.

    Args:
        project_dir: Project directory
        project_name: Name for this project in CCC
        ccc_root: Path to CCC installation (portable format recommended)
        protocols_enabled: Enable protocols for this project
        custom_protocols: Path to custom protocols.yaml (relative to project)

    Returns:
        Path to created .ccc-project file

    Example:
        create_ccc_project_file(
            Path("/Users/user/my-app"),
            "my-app",
            ccc_root="~/ClaudeCodeChampion"  # Portable!
        )
    """
    project_dir = Path(project_dir)
    config_file = project_dir / ".ccc-project"

    if config_file.exists():
        logger.warning(f".ccc-project already exists: {config_file}")
        raise FileExistsError(f".ccc-project already exists: {config_file}")

    config = {
        "project_name": project_name,
        "ccc_root": ccc_root,
        "protocols": {
            "enabled": protocols_enabled
        }
    }

    if custom_protocols:
        config["protocols"]["custom_file"] = custom_protocols

    # Write JSON with nice formatting
    with open(config_file, 'w') as f:
        json.dump(config, f, indent=2)
        f.write('\n')  # Trailing newline

    logger.info(f"Created .ccc-project: {config_file}")
    return config_file


# =============================================================================
# Migration Helper
# =============================================================================

def migrate_absolute_to_portable(project_dir: Path) -> bool:
    """
    Migrate .ccc-project from absolute paths to portable format.

    Converts:
        "/Users/alice/ClaudeCodeChampion" → "~/ClaudeCodeChampion"

    Args:
        project_dir: Project directory with .ccc-project

    Returns:
        True if migrated, False if already portable or not found
    """
    config_file = project_dir / ".ccc-project"

    if not config_file.exists():
        logger.warning(f"No .ccc-project found in {project_dir}")
        return False

    with open(config_file) as f:
        config = json.load(f)

    ccc_root = config.get('ccc_root', '')

    # Check if already portable
    if ccc_root.startswith('~') or ccc_root.startswith('$'):
        logger.info(f"Already portable: {ccc_root}")
        return False

    # Convert absolute to tilde if possible
    ccc_root_path = Path(ccc_root)
    home = Path.home()

    if ccc_root_path.is_relative_to(home):
        # Convert to ~/...
        relative = ccc_root_path.relative_to(home)
        portable = f"~/{relative}"

        config['ccc_root'] = portable

        # Write back
        with open(config_file, 'w') as f:
            json.dump(config, f, indent=2)
            f.write('\n')

        logger.info(f"Migrated: {ccc_root} → {portable}")
        return True
    else:
        logger.warning(
            f"Cannot convert to portable format (not in home directory): {ccc_root}"
        )
        return False


# =============================================================================
# CLI Helper (for testing)
# =============================================================================

if __name__ == "__main__":
    import sys

    # Demo usage
    print("🔍 Project Detector Demo\n")

    # Test 1: Detect current directory
    print("Test 1: Current directory")
    config = detect_project_config()
    if config:
        print(f"✅ CCC Project detected: {config['project_name']}")
        print(f"   CCC Root: {config['ccc_root_resolved']}")
        print(f"   Memory Path: {config['memory_path']}")
    else:
        print("❌ Not a CCC project (no .ccc-project file)")

    print()

    # Test 2: Create sample .ccc-project
    if len(sys.argv) > 1 and sys.argv[1] == "create":
        print("Test 2: Creating .ccc-project in current directory")
        try:
            config_file = create_ccc_project_file(
                Path.cwd(),
                "test-project",
                ccc_root="~/ClaudeCodeChampion"
            )
            print(f"✅ Created: {config_file}")

            # Verify detection works
            config = detect_project_config()
            print(f"✅ Verified detection: {config['project_name']}")

        except FileExistsError as e:
            print(f"⚠️  {e}")
        except Exception as e:
            print(f"❌ Error: {e}")

    # Test 3: Path resolution examples
    print("\nTest 3: Path resolution examples")
    test_paths = [
        "~/ClaudeCodeChampion",
        "$HOME/ClaudeCodeChampion",
        "../../ClaudeCodeChampion",
    ]

    for path_spec in test_paths:
        try:
            resolved = resolve_ccc_root(path_spec)
            print(f"✅ {path_spec} → {resolved}")
        except Exception as e:
            print(f"❌ {path_spec} → Error: {e}")
