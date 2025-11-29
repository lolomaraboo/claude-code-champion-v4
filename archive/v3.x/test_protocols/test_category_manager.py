#!/usr/bin/env python3
"""
Tests for CategoryManager - Unlimited Categories System

Tests cover:
- CRUD operations (list, get, add, delete)
- Validation (duplicates, invalid IDs, reserved names)
- Auto-classification scoring
- System vs custom categories
- YAML persistence

Author: ClaudeCodeChampion Team
Date: 2025-11-19
"""

import pytest
import tempfile
import shutil
from pathlib import Path
from copy import deepcopy

# Add parent to path for imports
import sys
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from core.protocols.category_manager import (
    CategoryManager,
    CategoryDefinition,
    ValidationResult
)


# =============================================================================
# Fixtures
# =============================================================================

@pytest.fixture
def temp_ccc_root():
    """Create temporary CCC root directory with test YAML files"""
    temp_dir = Path(tempfile.mkdtemp())

    # Create .protocols/global/ structure
    protocols_dir = temp_dir / ".protocols" / "global"
    protocols_dir.mkdir(parents=True, exist_ok=True)

    # Create minimal classification.yaml
    classification_yaml = protocols_dir / "classification.yaml"
    classification_yaml.write_text("""base_categories:
  test_category:
    name: "Test Category"
    description: "Test category for unit tests"
    icon: "🧪"
    location: "test-projects/{name}/"
    requires:
      tests: true
      documentation: recommended
    auto_classification:
      keywords:
        name: ["test"]
        description: ["test", "testing"]
      patterns:
        - regex: "^test_.*"
          confidence: 0.9
    validation_rules:
      min_name_length: 3
    auto_setup_steps:
      - "Run tests"
    protocol_overrides: {}
    examples:
      - "test-project-1"
""")

    # Create empty custom_categories.yaml
    custom_yaml = protocols_dir / "custom_categories.yaml"
    custom_yaml.write_text("custom_categories: {}\n")

    yield temp_dir

    # Cleanup
    shutil.rmtree(temp_dir)


@pytest.fixture
def category_manager(temp_ccc_root):
    """Create CategoryManager instance with test environment"""
    # Temporarily set CCC_ROOT environment variable
    import os
    old_cwd = os.getcwd()
    os.chdir(temp_ccc_root)

    manager = CategoryManager(ccc_root=temp_ccc_root)

    yield manager

    os.chdir(old_cwd)


@pytest.fixture
def sample_category():
    """Sample custom category for testing"""
    return CategoryDefinition(
        id="ml-project",  # Use kebab-case
        name="Machine Learning Project",
        description="ML/AI project with models and datasets",
        icon="🤖",
        location_template="ml-projects/{name}/",
        requirements={
            "tests": True,
            "documentation": "recommended",
            "docker": "optional"
        },
        auto_classification={
            "keywords": {
                "name": ["ml", "ai", "model", "neural"],
                "description": ["machine learning", "deep learning", "model", "dataset"]
            },
            "patterns": [
                {"regex": ".*-ml$", "confidence": 0.8},
                {"regex": ".*_model$", "confidence": 0.7}
            ]
        },
        validation_rules={"min_name_length": 3},
        auto_setup_steps=["Create models/ directory", "Create datasets/ directory"],
        protocol_overrides={
            "verification": {
                "critical_files": [
                    {"pattern": "models/*.pkl", "risk_level": "HIGH"}
                ]
            }
        },
        examples=["my-ml-app", "sentiment-analyzer"],
        is_system=False
    )


# =============================================================================
# Test: Initialization
# =============================================================================

def test_category_manager_initialization(category_manager):
    """Test CategoryManager initializes correctly"""
    assert category_manager is not None
    assert category_manager.ccc_root is not None
    assert category_manager.custom_categories_yaml.exists()


# =============================================================================
# Test: List Categories
# =============================================================================

def test_list_categories_all(category_manager):
    """Test listing all categories (system + custom)"""
    categories = category_manager.list_categories()

    assert len(categories) >= 1  # At least test_category from fixture
    assert any(c.id == "test_category" for c in categories)
    assert all(isinstance(c, CategoryDefinition) for c in categories)


def test_list_categories_system_only(category_manager):
    """Test listing system categories only"""
    categories = category_manager.list_categories(
        include_custom=False,
        include_system=True
    )

    assert all(c.is_system for c in categories)


def test_list_categories_custom_only(category_manager, sample_category):
    """Test listing custom categories only"""
    # Add a custom category first
    category_manager.add_category(sample_category)

    categories = category_manager.list_categories(
        include_custom=True,
        include_system=False
    )

    assert len(categories) >= 1
    assert all(not c.is_system for c in categories)
    assert any(c.id == "ml-project" for c in categories)


def test_get_category_names(category_manager):
    """Test getting category name list"""
    names = category_manager.get_category_names()

    assert isinstance(names, list)
    assert len(names) >= 1
    assert "test_category" in names


# =============================================================================
# Test: Get Category
# =============================================================================

def test_get_category_exists(category_manager):
    """Test getting existing category"""
    category = category_manager.get_category("test_category")

    assert category is not None
    assert category.id == "test_category"
    assert category.name == "Test Category"
    assert category.icon == "🧪"
    assert category.is_system is True


def test_get_category_not_exists(category_manager):
    """Test getting non-existent category returns None"""
    category = category_manager.get_category("nonexistent")

    assert category is None


def test_category_exists(category_manager):
    """Test checking if category exists"""
    assert category_manager.category_exists("test_category") is True
    assert category_manager.category_exists("nonexistent") is False


# =============================================================================
# Test: Add Category
# =============================================================================

def test_add_category_valid(category_manager, sample_category):
    """Test adding valid custom category"""
    result = category_manager.add_category(sample_category)

    assert result.is_valid is True
    assert len(result.errors) == 0

    # Verify category was added
    category = category_manager.get_category("ml-project")
    assert category is not None
    assert category.name == "Machine Learning Project"
    assert category.is_system is False


def test_add_category_duplicate_id(category_manager, sample_category):
    """Test adding category with duplicate ID fails"""
    # Add once
    category_manager.add_category(sample_category)

    # Try adding again
    result = category_manager.add_category(sample_category)

    assert result.is_valid is False
    assert any("already exists" in err.lower() for err in result.errors)


def test_add_category_invalid_id_characters(category_manager):
    """Test adding category with invalid ID characters fails"""
    invalid_category = CategoryDefinition(
        id="Invalid Category!",  # Spaces and special chars
        name="Invalid",
        description="Test",
        icon="🚫",
        location_template="invalid/{name}/",
        requirements={},
        auto_classification={},
        validation_rules={},
        auto_setup_steps=[],
        protocol_overrides={},
        examples=[],
        is_system=False
    )

    result = category_manager.add_category(invalid_category)

    assert result.is_valid is False
    assert any("kebab-case" in err.lower() for err in result.errors)


def test_add_category_reserved_name(category_manager):
    """Test adding category with reserved ID fails"""
    reserved_category = CategoryDefinition(
        id="test_category",  # Already exists as system category
        name="Duplicate Test",
        description="Test",
        icon="🚫",
        location_template="test/{name}/",
        requirements={},
        auto_classification={},
        validation_rules={},
        auto_setup_steps=[],
        protocol_overrides={},
        examples=[],
        is_system=False
    )

    result = category_manager.add_category(reserved_category)

    assert result.is_valid is False


def test_add_category_no_name(category_manager):
    """Test adding category without name fails"""
    no_name_category = CategoryDefinition(
        id="valid_id",
        name="",  # Empty name
        description="Test",
        icon="🚫",
        location_template="test/{name}/",
        requirements={},
        auto_classification={},
        validation_rules={},
        auto_setup_steps=[],
        protocol_overrides={},
        examples=[],
        is_system=False
    )

    result = category_manager.add_category(no_name_category)

    assert result.is_valid is False
    assert any("name" in err.lower() for err in result.errors)


def test_add_category_persistence(category_manager, sample_category, temp_ccc_root):
    """Test that added categories are persisted to YAML"""
    category_manager.add_category(sample_category)

    # Create new manager instance to force reload
    import os
    old_cwd = os.getcwd()
    os.chdir(temp_ccc_root)
    new_manager = CategoryManager(ccc_root=temp_ccc_root)
    os.chdir(old_cwd)

    # Verify category exists in new instance
    category = new_manager.get_category("ml-project")
    assert category is not None
    assert category.name == "Machine Learning Project"


# =============================================================================
# Test: Update Category
# =============================================================================

def test_update_category_valid(category_manager, sample_category):
    """Test updating custom category"""
    # Add category
    category_manager.add_category(sample_category)

    # Update category with dict of updates
    updates = {
        "name": "Updated ML Project",
        "description": "Updated description"
    }

    result = category_manager.update_category("ml-project", updates)

    assert result.is_valid is True

    # Verify update
    category = category_manager.get_category("ml-project")
    assert category.name == "Updated ML Project"
    assert category.description == "Updated description"


def test_update_system_category_fails(category_manager):
    """Test updating system category fails"""
    updated_category = category_manager.get_category("test_category")

    result = category_manager.update_category("test_category", updated_category)

    assert result.is_valid is False
    assert any("system category" in err.lower() for err in result.errors)


def test_update_nonexistent_category(category_manager):
    """Test updating non-existent category fails"""
    updates = {"name": "Updated Name"}
    result = category_manager.update_category("nonexistent", updates)

    assert result.is_valid is False
    assert any("not found" in err.lower() or "does not exist" in err.lower() for err in result.errors)


# =============================================================================
# Test: Delete Category
# =============================================================================

def test_delete_category_valid(category_manager, sample_category):
    """Test deleting custom category"""
    # Add category
    category_manager.add_category(sample_category)

    # Delete category
    result = category_manager.delete_category("ml-project")

    assert result.is_valid is True

    # Verify deletion
    assert category_manager.get_category("ml-project") is None


def test_delete_system_category_fails(category_manager):
    """Test deleting system category fails"""
    result = category_manager.delete_category("test_category")

    assert result.is_valid is False
    assert any("system category" in err.lower() for err in result.errors)


def test_delete_nonexistent_category(category_manager):
    """Test deleting non-existent category fails"""
    result = category_manager.delete_category("nonexistent")

    assert result.is_valid is False
    assert any("not found" in err.lower() or "does not exist" in err.lower() for err in result.errors)


def test_delete_category_persistence(category_manager, sample_category, temp_ccc_root):
    """Test that deleted categories are removed from YAML"""
    # Add and delete category
    category_manager.add_category(sample_category)
    category_manager.delete_category("ml-project")

    # Create new manager instance to force reload
    new_manager = CategoryManager(ccc_root=temp_ccc_root)

    # Verify category doesn't exist
    assert new_manager.get_category("ml-project") is None


# =============================================================================
# Test: Auto-Classification
# =============================================================================

def test_classify_from_description_keyword_match(category_manager):
    """Test auto-classification with keyword match"""
    category_id = category_manager.classify_from_description(
        name="test-project",
        description="This is a test project for testing purposes"
    )

    assert category_id == "test_category"


def test_classify_from_description_pattern_match(category_manager):
    """Test auto-classification with regex pattern match"""
    category_id = category_manager.classify_from_description(
        name="test_my_app",
        description="Some application"
    )

    assert category_id == "test_category"


def test_classify_from_description_no_match(category_manager):
    """Test auto-classification when no match found returns fallback"""
    # Add a fallback category
    fallback = CategoryDefinition(
        id="general",
        name="General Project",
        description="Default category",
        icon="📦",
        location_template="projects/{name}/",
        requirements={},
        auto_classification={
            "keywords": {},
            "patterns": []
        },
        validation_rules={},
        auto_setup_steps=[],
        protocol_overrides={},
        examples=[],
        is_system=True
    )
    category_manager.add_category(fallback)

    category_id = category_manager.classify_from_description(
        name="random-project",
        description="Something completely different"
    )

    # Should return first available category or None
    assert category_id in category_manager.get_category_names() or category_id is None


def test_classify_with_high_confidence(category_manager, sample_category):
    """Test classification scoring with high confidence pattern"""
    category_manager.add_category(sample_category)

    category_id = category_manager.classify_from_description(
        name="my-ml-app",
        description="Machine learning project for image classification"
    )

    # Should match ml-project due to:
    # - name contains "ml" (keyword)
    # - name matches ".*-ml$" (pattern with 0.8 confidence)
    # - description contains "machine learning" (keyword)
    assert category_id == "ml-project"


# =============================================================================
# Test: Validation (via add_category)
# =============================================================================

def test_validate_invalid_location_template(category_manager):
    """Test validation fails for invalid location template (via add_category)"""
    invalid_category = CategoryDefinition(
        id="invalid-cat",
        name="Invalid",
        description="Test",
        icon="🚫",
        location_template="no-placeholder/",  # Missing {name}
        requirements={},
        auto_classification={},
        validation_rules={},
        auto_setup_steps=[],
        protocol_overrides={},
        examples=[],
        is_system=False
    )

    result = category_manager.add_category(invalid_category)

    assert result.is_valid is False
    assert any("{name}" in err.lower() for err in result.errors)


# =============================================================================
# Test: Edge Cases
# =============================================================================

def test_add_multiple_categories(category_manager):
    """Test adding multiple custom categories"""
    categories = [
        CategoryDefinition(
            id=f"test-cat-{i}",  # Use kebab-case
            name=f"Test {i}",
            description=f"Test category {i}",
            icon="🧪",
            location_template=f"test-{i}/{{name}}/",
            requirements={},
            auto_classification={},
            validation_rules={},
            auto_setup_steps=[],
            protocol_overrides={},
            examples=[],
            is_system=False
        )
        for i in range(5)
    ]

    for category in categories:
        result = category_manager.add_category(category)
        assert result.is_valid is True

    # Verify all were added
    custom_categories = category_manager.list_categories(
        include_system=False,
        include_custom=True
    )

    assert len(custom_categories) >= 5


def test_empty_custom_categories_file(category_manager):
    """Test handling of empty custom categories file"""
    categories = category_manager.list_categories(
        include_system=False,
        include_custom=True
    )

    # Should handle empty file gracefully
    assert isinstance(categories, list)


def test_category_with_protocol_overrides(category_manager, sample_category):
    """Test category with protocol overrides"""
    category_manager.add_category(sample_category)

    category = category_manager.get_category("ml-project")

    assert "verification" in category.protocol_overrides
    assert "critical_files" in category.protocol_overrides["verification"]
    assert category.protocol_overrides["verification"]["critical_files"][0]["pattern"] == "models/*.pkl"


# =============================================================================
# Run Tests
# =============================================================================

if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
