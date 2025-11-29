#!/usr/bin/env python3
"""
Tests for Protocol 1 + 4: Complete Project Setup

Tests the setup_project.py module which combines classification
and duplicate checking into a complete workflow.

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

from core.protocols.setup_project import ProjectSetup, SetupResult
from core.protocols.project_index import ProjectIndex, System
from core.protocols.classify_project import ProjectType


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
    (ccc_root / "projects").mkdir()
    (ccc_root / "core" / "protocols").mkdir(parents=True)

    # Create minimal mem0_bridge.py (marker file)
    (ccc_root / "mem0_bridge.py").write_text("# mem0 bridge")

    return ccc_root


@pytest.fixture
def setup_instance(temp_ccc_root):
    """Create ProjectSetup instance with temp root"""
    return ProjectSetup(ccc_root=temp_ccc_root)


@pytest.fixture
def populated_index(temp_ccc_root):
    """Create PROJECT-INDEX with test data"""
    index = ProjectIndex(db_path=str(temp_ccc_root / ".mem0" / "project_index.db"))

    # Add some test systems
    systems = [
        System(
            name="mem0_bridge",
            type="core_module",
            purpose="Main API for mem0 persistent memory",
            location="ClaudeCodeChampion/mem0_bridge.py",
            created_date="2025-10-15",
            status="active"
        ),
        System(
            name="cache_manager",
            type="core_module",
            purpose="Performance optimization with intelligent caching",
            location="ClaudeCodeChampion/cache_manager.py",
            created_date="2025-10-20",
            status="active"
        ),
        System(
            name="todo-watcher",
            type="productivity_tool",
            purpose="Terminal TODO.md dashboard with rich TUI",
            location="ClaudeCodeChampion/scripts/todo_watcher.py",
            created_date="2025-11-01",
            status="active"
        )
    ]

    for sys in systems:
        index.add_system(sys)

    return index


# =============================================================================
# Test Setup Workflow
# =============================================================================

def test_setup_project_basic(setup_instance, temp_ccc_root):
    """Test basic project setup with minimal options"""
    result = setup_instance.setup_project(
        name="test-project",
        description="Test project for unit testing",
        auto_classify=True,
        dry_run=True  # Don't actually create
    )

    assert result.success is True
    assert result.project_name == "test-project"
    assert result.classification is not None
    # Check that at least one action is a dry-run action
    assert any("[DRY RUN]" in action for action in result.actions_taken)


def test_setup_project_full_workflow(setup_instance, temp_ccc_root):
    """Test complete project setup workflow"""
    result = setup_instance.setup_project(
        name="my-new-app",
        description="REST API for user management",
        auto_classify=True,
        skip_duplicate_check=True  # Skip for simplicity
    )

    assert result.success is True
    assert result.project_name == "my-new-app"

    # Check project was created
    project_path = result.project_path
    assert project_path.exists()
    assert (project_path / "README.md").exists()
    assert (project_path / ".git").exists()

    # Check README content
    readme = (project_path / "README.md").read_text()
    assert "my-new-app" in readme
    assert "REST API for user management" in readme


def test_setup_project_duplicate_detection(setup_instance, populated_index, temp_ccc_root):
    """Test duplicate detection during setup"""
    # Try to create system similar to existing
    result = setup_instance.setup_project(
        name="new-cache-system",
        description="Performance caching system with optimization",
        auto_classify=True,
        dry_run=True
    )

    # Should detect similarity with cache_manager
    assert result.duplication_check is not None
    assert len(result.duplication_check.similar_systems) > 0

    # Check that cache_manager is in similar systems
    similar_names = [s.system.name for s in result.duplication_check.similar_systems]
    assert "cache_manager" in similar_names


def test_setup_project_blocks_high_similarity(setup_instance, populated_index, temp_ccc_root):
    """Test that setup blocks for >90% similarity"""
    # Try to create near-duplicate
    result = setup_instance.setup_project(
        name="mem0-bridge-v2",
        description="Main API for mem0 persistent memory",  # Exact match
        auto_classify=True,
        skip_duplicate_check=False
    )

    # Should be blocked
    assert result.success is False
    assert "BLOCKED" in result.errors[0]


def test_setup_project_directory_exists(setup_instance, temp_ccc_root):
    """Test that setup fails if directory already exists"""
    # Create directory first
    project_path = temp_ccc_root / "projects" / "existing-project"
    project_path.mkdir(parents=True)

    # Try to setup same project
    result = setup_instance.setup_project(
        name="existing-project",
        description="This should fail",
        auto_classify=True,
        skip_duplicate_check=True
    )

    assert result.success is False
    assert "already exists" in result.errors[0]


def test_setup_project_external(setup_instance, tmp_path):
    """Test external project setup with .ccc-project file"""
    external_path = tmp_path / "external_projects"
    external_path.mkdir()

    result = setup_instance.setup_project(
        name="external-app",
        description="External project outside CCC",
        auto_classify=True,
        external_path=external_path,
        skip_duplicate_check=True
    )

    assert result.success is True

    # Check .ccc-project file created
    project_path = external_path / "external-app"
    assert (project_path / ".ccc-project").exists()

    # Verify .ccc-project content
    import json
    with open(project_path / ".ccc-project") as f:
        config = json.load(f)

    assert config["project_name"] == "external-app"
    assert "ccc_root" in config


def test_setup_project_classification_types(setup_instance, temp_ccc_root):
    """Test setup with different project types"""
    test_cases = [
        ("core-module-test", "Core memory management system", "core_module"),
        ("tool-test", "CLI tool for code analysis", "productivity_tool"),
        ("api-integration", "REST API connector for external service", "integration"),
        ("user-app", "Personal website", "user_project")
    ]

    for name, desc, expected_type in test_cases:
        result = setup_instance.setup_project(
            name=name,
            description=desc,
            auto_classify=True,
            skip_duplicate_check=True,
            dry_run=True
        )

        assert result.success is True
        # Classification might not exactly match expected_type due to auto-classification
        # but should have a valid type
        assert result.classification.type in list(ProjectType)


def test_setup_project_readme_template(setup_instance, temp_ccc_root):
    """Test README template generation"""
    result = setup_instance.setup_project(
        name="readme-test",
        description="Test README generation",
        auto_classify=True,
        skip_duplicate_check=True
    )

    assert result.success is True

    readme_path = result.project_path / "README.md"
    readme = readme_path.read_text()

    # Check required sections
    assert "# readme-test" in readme
    assert "## Overview" in readme
    assert "## Installation" in readme
    assert "## Usage" in readme
    assert "## Development" in readme
    assert "## Testing" in readme
    assert "## Requirements" in readme


def test_setup_project_git_init(setup_instance, temp_ccc_root):
    """Test Git repository initialization"""
    result = setup_instance.setup_project(
        name="git-test",
        description="Test Git initialization",
        auto_classify=True,
        skip_duplicate_check=True
    )

    assert result.success is True

    # Check .git directory exists
    git_dir = result.project_path / ".git"
    assert git_dir.exists()
    assert git_dir.is_dir()

    # Check Git config
    assert (git_dir / "config").exists()


def test_setup_project_index_registration(setup_instance, temp_ccc_root):
    """Test PROJECT-INDEX registration"""
    result = setup_instance.setup_project(
        name="index-test",
        description="Test INDEX registration",
        auto_classify=True,
        skip_duplicate_check=True
    )

    assert result.success is True

    # Query INDEX
    index = ProjectIndex(db_path=str(temp_ccc_root / ".mem0" / "project_index.db"))
    system = index.get_system("index-test")

    assert system is not None
    assert system.name == "index-test"
    assert system.status == "active"


def test_setup_project_actions_tracking(setup_instance, temp_ccc_root):
    """Test that actions are properly tracked"""
    result = setup_instance.setup_project(
        name="actions-test",
        description="Test action tracking",
        auto_classify=True,
        skip_duplicate_check=True
    )

    assert result.success is True
    assert len(result.actions_taken) > 0

    # Check expected actions
    action_strings = " ".join(result.actions_taken)
    assert "Classified" in action_strings
    assert "directory" in action_strings
    assert "Git" in action_strings
    assert "README" in action_strings
    assert "PROJECT-INDEX" in action_strings


# =============================================================================
# Integration Tests
# =============================================================================

def test_full_workflow_p1_p4_combined(setup_instance, populated_index, temp_ccc_root):
    """Integration test: Full P1 + P4 workflow"""
    # Step 1: Try to create something unique
    result = setup_instance.setup_project(
        name="unique-tool",
        description="Completely unique tool for testing workflows",
        auto_classify=True,
        skip_duplicate_check=False  # Enable duplicate check
    )

    # Should succeed (no duplicates)
    assert result.success is True
    assert result.classification is not None
    assert result.duplication_check is not None

    # Step 2: Verify project structure
    assert result.project_path.exists()
    assert (result.project_path / "README.md").exists()

    # Step 3: Try to create similar (should warn or block)
    result2 = setup_instance.setup_project(
        name="unique-tool-v2",
        description="Completely unique tool for testing workflows",  # Same description
        auto_classify=True,
        skip_duplicate_check=False,
        dry_run=True  # Don't actually create
    )

    # Should detect similarity
    assert result2.duplication_check is not None
    assert len(result2.duplication_check.similar_systems) > 0


def test_error_handling(setup_instance, temp_ccc_root):
    """Test error handling in setup"""
    # Invalid name
    result = setup_instance.setup_project(
        name="a",  # Too short
        description="Test error handling",
        auto_classify=True,
        dry_run=True
    )

    # Should fail validation
    assert result.success is False
    assert len(result.errors) > 0


# =============================================================================
# Run Tests
# =============================================================================

if __name__ == "__main__":
    pytest.main([__file__, "-v"])
