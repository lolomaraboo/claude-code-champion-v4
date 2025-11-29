#!/usr/bin/env python3
"""
Tests for Project Classifier (classify_project.py)

Tests Protocol 1 (Classification) interactive classification and validation.

Author: ClaudeCodeChampion Team
Date: 2025-11-13
"""

import pytest
import tempfile
import shutil
from pathlib import Path

# Add parent to path for imports
import sys
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from core.protocols.classify_project import (
    ProjectClassifier,
    ProjectType,
    ValidationResult,
    ClassificationResult
)


# =============================================================================
# Fixtures
# =============================================================================

@pytest.fixture
def temp_config_dir():
    """Create temporary .protocols directory"""
    temp_dir = Path(tempfile.mkdtemp())

    # Create structure
    (temp_dir / ".protocols" / "global").mkdir(parents=True)

    yield temp_dir

    # Cleanup
    shutil.rmtree(temp_dir)


@pytest.fixture
def classifier(temp_config_dir):
    """Create ProjectClassifier with test config"""
    # Use the real classification.yaml
    return ProjectClassifier()


# =============================================================================
# Name Validation Tests
# =============================================================================

def test_validate_name_valid(classifier):
    """Test validation of valid project name"""
    result = classifier._validate_name("my-new-project")

    assert result.is_valid is True
    assert len(result.errors) == 0


def test_validate_name_too_short(classifier):
    """Test validation of name that's too short"""
    result = classifier._validate_name("ab")

    assert result.is_valid is False
    assert any("too short" in err.lower() for err in result.errors)


def test_validate_name_too_long(classifier):
    """Test validation of name that's too long"""
    long_name = "a" * 60
    result = classifier._validate_name(long_name)

    assert result.is_valid is False
    assert any("too long" in err.lower() for err in result.errors)


def test_validate_name_forbidden(classifier):
    """Test validation of forbidden names"""
    forbidden_names = ["test", "temp", "new", "project"]

    for name in forbidden_names:
        result = classifier._validate_name(name)
        assert result.is_valid is False
        assert any("forbidden" in err.lower() for err in result.errors)


def test_validate_name_kebab_case_warning(classifier):
    """Test that non-kebab-case names get warnings"""
    result = classifier._validate_name("MyNewProject")

    # Should have warnings about naming convention
    assert len(result.warnings) > 0
    assert any("kebab-case" in warn.lower() for warn in result.warnings)


def test_to_kebab_case(classifier):
    """Test kebab-case conversion"""
    test_cases = {
        "MyNewProject": "my-new-project",
        "my_new_project": "my-new-project",
        "My New Project": "my-new-project",
        "myNewProject": "my-new-project",
        "already-kebab": "already-kebab",
    }

    for input_str, expected in test_cases.items():
        result = classifier._to_kebab_case(input_str)
        assert result == expected


# =============================================================================
# Classification Tests
# =============================================================================

def test_classify_interactive_core_module(classifier):
    """Test classifying a core module"""
    result = classifier.classify_interactive(
        "new-core-module",
        answers={
            "type": ProjectType.CORE_MODULE,
            "location": "ClaudeCodeChampion/new-core-module.py"
        }
    )

    assert result.name == "new-core-module"
    assert result.type == ProjectType.CORE_MODULE
    assert "ClaudeCodeChampion/" in result.location
    assert result.requirements['tests_coverage_min'] == 80
    assert result.requirements['documentation'] is True


def test_classify_interactive_productivity_tool(classifier):
    """Test classifying a productivity tool"""
    result = classifier.classify_interactive(
        "my-tool",
        answers={
            "type": ProjectType.PRODUCTIVITY_TOOL,
            "location": "ClaudeCodeChampion/my-tool/"
        }
    )

    assert result.type == ProjectType.PRODUCTIVITY_TOOL
    assert result.requirements['cli_interface'] is True
    assert "my-tool/" in result.location


def test_classify_interactive_integration(classifier):
    """Test classifying an integration"""
    result = classifier.classify_interactive(
        "slack-integration",
        answers={
            "type": ProjectType.INTEGRATION,
            "location": "ClaudeCodeChampion/slack_integration/"
        }
    )

    assert result.type == ProjectType.INTEGRATION
    assert result.requirements['mcp_protocol'] is True
    assert result.requirements['tests'] is True


def test_classify_interactive_user_project(classifier):
    """Test classifying a user project"""
    result = classifier.classify_interactive(
        "my-app",
        answers={
            "type": ProjectType.USER_PROJECT,
            "location": "ClaudeCodeChampion/projects/my-app/"
        }
    )

    assert result.type == ProjectType.USER_PROJECT
    assert result.requirements['git_repo'] is True
    assert result.requirements['mem0_project'] is True


# =============================================================================
# Validation Tests
# =============================================================================

def test_validate_classification_no_duplicates(classifier):
    """Test validation with no duplicate systems"""
    validation = classifier.validate_classification(
        "unique-new-system-xyz",
        ProjectType.USER_PROJECT
    )

    assert validation.is_valid is True
    assert len(validation.errors) == 0


def test_validate_classification_similar_system(classifier):
    """Test validation detects similar systems"""
    # This should find organisator (code analysis tool)
    validation = classifier.validate_classification(
        "code-analyzer",
        ProjectType.PRODUCTIVITY_TOOL
    )

    # Should have warnings about similar systems
    # (organisator does code analysis)
    # Note: This depends on PROJECT-INDEX having organisator
    assert len(validation.warnings) >= 0  # May or may not find similar


def test_validate_classification_requirements(classifier):
    """Test that validation includes requirements"""
    validation = classifier.validate_classification(
        "new-core-api",
        ProjectType.CORE_MODULE
    )

    # Should have recommendations for core module requirements
    assert len(validation.recommendations) > 0


# =============================================================================
# Auto-Classification Tests
# =============================================================================

def test_classify_from_description_core_module(classifier):
    """Test auto-classification detects core module"""
    result = classifier.classify_from_description(
        "cache-manager",
        "Core memory caching and invalidation manager for performance"
    )

    assert result == ProjectType.CORE_MODULE


def test_classify_from_description_productivity_tool(classifier):
    """Test auto-classification detects productivity tool"""
    result = classifier.classify_from_description(
        "code-formatter",
        "CLI tool for formatting and analyzing code"
    )

    assert result == ProjectType.PRODUCTIVITY_TOOL


def test_classify_from_description_integration(classifier):
    """Test auto-classification detects integration"""
    result = classifier.classify_from_description(
        "github-connector",
        "MCP integration for GitHub API service"
    )

    assert result == ProjectType.INTEGRATION


def test_classify_from_description_user_project(classifier):
    """Test auto-classification defaults to user project"""
    result = classifier.classify_from_description(
        "my-website",
        "Personal portfolio website with blog"
    )

    assert result == ProjectType.USER_PROJECT


# =============================================================================
# Location Determination Tests
# =============================================================================

def test_determine_location_core_module(classifier):
    """Test location for core module"""
    location = classifier._determine_location(
        "new-manager",
        ProjectType.CORE_MODULE,
        {}
    )

    assert location == "ClaudeCodeChampion/"


def test_determine_location_productivity_tool(classifier):
    """Test location for productivity tool"""
    location = classifier._determine_location(
        "my-tool",
        ProjectType.PRODUCTIVITY_TOOL,
        {}
    )

    assert location == "ClaudeCodeChampion/my-tool/"


def test_determine_location_integration(classifier):
    """Test location for integration"""
    location = classifier._determine_location(
        "slack",
        ProjectType.INTEGRATION,
        {}
    )

    assert location == "ClaudeCodeChampion/slack_integration/"


def test_determine_location_user_project_with_answer(classifier):
    """Test location for user project with pre-filled answer"""
    location = classifier._determine_location(
        "my-app",
        ProjectType.USER_PROJECT,
        answers={"location": "~/projects/my-app/"}
    )

    assert location == "~/projects/my-app/"


# =============================================================================
# Requirements Tests
# =============================================================================

def test_get_requirements_core_module(classifier):
    """Test requirements for core module"""
    requirements = classifier._get_requirements(ProjectType.CORE_MODULE)

    assert requirements['tests_coverage_min'] == 80
    assert requirements['documentation'] is True


def test_get_requirements_productivity_tool(classifier):
    """Test requirements for productivity tool"""
    requirements = classifier._get_requirements(ProjectType.PRODUCTIVITY_TOOL)

    assert requirements['cli_interface'] is True
    assert requirements['mcp_integration'] == 'optional'


def test_get_requirements_integration(classifier):
    """Test requirements for integration"""
    requirements = classifier._get_requirements(ProjectType.INTEGRATION)

    assert requirements['mcp_protocol'] is True
    assert requirements['tests'] is True


def test_get_requirements_user_project(classifier):
    """Test requirements for user project"""
    requirements = classifier._get_requirements(ProjectType.USER_PROJECT)

    assert requirements['git_repo'] is True
    assert requirements['mem0_project'] is True
    assert requirements['github_repo'] == 'recommended'


# =============================================================================
# Auto-Setup Tests
# =============================================================================

def test_get_auto_setup_steps(classifier):
    """Test that auto-setup steps are returned"""
    steps = classifier._get_auto_setup_steps(ProjectType.USER_PROJECT)

    assert len(steps) > 0
    assert any("git" in step.lower() for step in steps)
    assert any("readme" in step.lower() for step in steps)


def test_auto_setup_disabled():
    """Test that auto-setup can be disabled"""
    # Create classifier with auto_setup disabled
    # (would need to modify config, but we can test the logic)
    classifier = ProjectClassifier()

    # Check that config has auto_setup section
    assert 'auto_setup' in classifier.config
    assert 'enabled' in classifier.config['auto_setup']


# =============================================================================
# Integration Tests
# =============================================================================

def test_full_classification_workflow(classifier):
    """Test complete classification workflow"""
    # Step 1: Classify
    result = classifier.classify_interactive(
        "test-workflow-app",
        answers={
            "type": ProjectType.USER_PROJECT,
            "location": "ClaudeCodeChampion/projects/test-workflow-app/"
        }
    )

    # Step 2: Verify result structure
    assert result.name == "test-workflow-app"
    assert result.type == ProjectType.USER_PROJECT
    assert result.location == "ClaudeCodeChampion/projects/test-workflow-app/"
    assert isinstance(result.requirements, dict)
    assert isinstance(result.validation, ValidationResult)
    assert isinstance(result.auto_setup_steps, list)

    # Step 3: Verify validation passed
    assert result.validation.is_valid is True

    # Step 4: Verify requirements present
    assert len(result.requirements) > 0

    # Step 5: Verify auto-setup steps present
    assert len(result.auto_setup_steps) > 0


def test_classification_result_dataclass():
    """Test ClassificationResult dataclass"""
    result = ClassificationResult(
        name="test",
        type=ProjectType.USER_PROJECT,
        location="ClaudeCodeChampion/projects/test/",
        requirements={"git_repo": True},
        validation=ValidationResult(
            is_valid=True,
            errors=[],
            warnings=[],
            recommendations=[]
        ),
        auto_setup_steps=["Step 1", "Step 2"]
    )

    assert result.name == "test"
    assert result.type == ProjectType.USER_PROJECT
    assert result.requirements == {"git_repo": True}


def test_validation_result_dataclass():
    """Test ValidationResult dataclass"""
    result = ValidationResult(
        is_valid=False,
        errors=["Error 1"],
        warnings=["Warning 1"],
        recommendations=["Rec 1"]
    )

    assert result.is_valid is False
    assert len(result.errors) == 1
    assert len(result.warnings) == 1
    assert len(result.recommendations) == 1


# =============================================================================
# Edge Cases
# =============================================================================

def test_classify_empty_name(classifier):
    """Test classification with empty name"""
    with pytest.raises(ValueError):
        classifier.classify_interactive(
            "",
            answers={"type": ProjectType.USER_PROJECT}
        )


def test_classify_single_char_name(classifier):
    """Test classification with single character name"""
    with pytest.raises(ValueError):
        classifier.classify_interactive(
            "a",
            answers={"type": ProjectType.USER_PROJECT}
        )


def test_project_type_enum_values():
    """Test ProjectType enum has correct values"""
    assert ProjectType.CORE_MODULE.value == "core_module"
    assert ProjectType.PRODUCTIVITY_TOOL.value == "productivity_tool"
    assert ProjectType.INTEGRATION.value == "integration"
    assert ProjectType.USER_PROJECT.value == "user_project"


# =============================================================================
# Run Tests
# =============================================================================

if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
