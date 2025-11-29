#!/usr/bin/env python3
"""
Integration Tests for Unlimited Categories System (v3.0)

Tests the complete end-to-end workflow:
1. CategoryManager (CRUD operations)
2. ProtocolResolver (category-aware protocol merging)
3. config_loader integration
4. Auto-classification
5. Protocol overrides application

Author: ClaudeCodeChampion Team
Date: 2025-11-19
"""

import pytest
import tempfile
import shutil
import yaml
from pathlib import Path
from copy import deepcopy

# Add parent to path for imports
import sys
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from core.protocols.category_manager import CategoryManager, CategoryDefinition
from core.protocols.protocol_resolver import ProtocolResolver, get_resolver
from core.protocols.config_loader import load_protocol_config


# =============================================================================
# Fixtures
# =============================================================================

@pytest.fixture
def integration_env():
    """
    Create a complete test environment with:
    - CCC root directory
    - Global protocols (verification.yaml, anti_duplication.yaml)
    - Classification with multiple categories
    - Custom categories
    """
    temp_dir = Path(tempfile.mkdtemp())

    # Create CCC root markers (so _find_ccc_root() works)
    (temp_dir / "mem0_bridge.py").touch()
    (temp_dir / ".mem0").mkdir(exist_ok=True)
    (temp_dir / "core" / "protocols").mkdir(parents=True, exist_ok=True)

    # Create directory structure
    protocols_dir = temp_dir / ".protocols" / "global"
    protocols_dir.mkdir(parents=True, exist_ok=True)

    # 1. Create classification.yaml with diverse categories
    classification_yaml = protocols_dir / "classification.yaml"
    classification_yaml.write_text("""base_categories:
  web_app:
    name: "Web Application"
    description: "Full-stack web application"
    icon: "🌐"
    location: "web-apps/{name}/"
    requires:
      tests: true
      documentation: recommended
    auto_classification:
      keywords:
        name: ["web", "app", "frontend", "backend"]
        description: ["web", "http", "api", "server"]
      patterns:
        - regex: ".*-web$"
          confidence: 0.8
    validation_rules:
      min_name_length: 3
    auto_setup_steps:
      - "Create src/ directory"
      - "Create tests/ directory"
    protocol_overrides:
      verification:
        tests_coverage_min: 85
        critical_files:
          - pattern: "src/api/*.py"
            risk_level: "HIGH"
            description: "API endpoints"

  ml_project:
    name: "Machine Learning Project"
    description: "ML/AI project with models"
    icon: "🤖"
    location: "ml-projects/{name}/"
    requires:
      tests: true
      documentation: true
    auto_classification:
      keywords:
        name: ["ml", "ai", "model", "neural"]
        description: ["machine learning", "deep learning", "model", "dataset"]
      patterns:
        - regex: ".*-ml$"
          confidence: 0.9
        - regex: ".*_model$"
          confidence: 0.7
    validation_rules:
      min_name_length: 3
    auto_setup_steps:
      - "Create models/ directory"
      - "Create datasets/ directory"
    protocol_overrides:
      verification:
        tests_coverage_min: 90
        critical_files:
          - pattern: "models/*.pkl"
            risk_level: "CRITICAL"
            description: "ML models"
          - pattern: "training/*.py"
            risk_level: "HIGH"
            description: "Training scripts"

  cli_tool:
    name: "CLI Tool"
    description: "Command-line interface tool"
    icon: "⚡"
    location: "cli-tools/{name}/"
    requires:
      tests: true
    auto_classification:
      keywords:
        name: ["cli", "tool", "command"]
        description: ["command line", "cli", "terminal"]
      patterns:
        - regex: ".*-cli$"
          confidence: 0.9
    validation_rules: {}
    auto_setup_steps:
      - "Create cli.py entry point"
    protocol_overrides:
      verification:
        tests_coverage_min: 75
        critical_files:
          - pattern: "cli.py"
            risk_level: "HIGH"
            description: "CLI entry point"
""")

    # 2. Create custom_categories.yaml (empty initially)
    custom_yaml = protocols_dir / "custom_categories.yaml"
    custom_yaml.write_text("custom_categories: {}\n")

    # 3. Create global verification protocol
    verification_yaml = protocols_dir / "verification.yaml"
    verification_yaml.write_text("""enabled: true
tests_coverage_min: 80
auto_backup: true
block_commit_if_tests_fail: true

critical_files:
  - pattern: "mem0_bridge.py"
    risk_level: "CRITICAL"
    description: "Core memory bridge"
  - pattern: "*.config.py"
    risk_level: "MEDIUM"
    description: "Configuration files"

mandatory_steps:
  - "Run tests"
  - "Check formatting"

changelog_format: "markdown"
""")

    # 4. Create global anti_duplication protocol
    anti_dup_yaml = protocols_dir / "anti_duplication.yaml"
    anti_dup_yaml.write_text("""enabled: true
similarity_warning: 70
similarity_block: 85

search_sources:
  - "core/"
  - "projects/"

search_patterns:
  - "*.py"
  - "*.js"
""")

    yield temp_dir

    # Cleanup
    shutil.rmtree(temp_dir)


# =============================================================================
# Test: End-to-End Workflow
# =============================================================================

def test_complete_workflow_create_and_use_category(integration_env):
    """
    Test complete workflow:
    1. Create custom category via CategoryManager
    2. Load it via ProtocolResolver
    3. Verify protocol overrides are applied
    """
    # Step 1: Initialize CategoryManager
    import os
    old_cwd = os.getcwd()
    os.chdir(integration_env)

    try:
        manager = CategoryManager(ccc_root=integration_env)

        # Step 2: Create custom category
        custom_category = CategoryDefinition(
            id="custom-api",
            name="Custom API Service",
            description="REST API service with custom rules",
            icon="🔌",
            location_template="api-services/{name}/",
            requirements={"tests": True, "documentation": True},
            auto_classification={
                "keywords": {
                    "name": ["api", "service"],
                    "description": ["rest", "api", "service"]
                }
            },
            validation_rules={},
            auto_setup_steps=["Create api/ directory"],
            protocol_overrides={
                "verification": {
                    "tests_coverage_min": 95,  # Stricter than global (80)
                    "critical_files": [
                        {
                            "pattern": "api/*.py",
                            "risk_level": "CRITICAL",
                            "description": "API routes"
                        }
                    ]
                }
            },
            examples=["user-api", "payment-api"],
            is_system=False
        )

        result = manager.add_category(custom_category)
        assert result.is_valid, f"Failed to add category: {result.errors}"

        # Step 3: Verify category exists
        loaded_category = manager.get_category("custom-api")
        assert loaded_category is not None
        assert loaded_category.name == "Custom API Service"

        # Step 4: Use ProtocolResolver to load protocol with category
        resolver = ProtocolResolver(category_manager=manager)

        config = resolver.resolve("verification", "custom-api")

        # Step 5: Verify protocol overrides were applied correctly
        assert config["tests_coverage_min"] == 95  # Custom category override (max merge)

        # Critical files should have: 2 global + 1 custom = 3 total
        assert len(config["critical_files"]) >= 3

        patterns = [cf["pattern"] for cf in config["critical_files"]]
        assert "api/*.py" in patterns  # Custom category override
        assert "mem0_bridge.py" in patterns  # Global protocol

        # Step 6: Verify global settings are preserved
        assert config["auto_backup"] is True
        assert config["block_commit_if_tests_fail"] is True
        assert "mandatory_steps" in config

        print("✅ Complete workflow test passed!")

    finally:
        os.chdir(old_cwd)


def test_auto_classification_integration(integration_env):
    """
    Test auto-classification with multiple categories.
    Verify highest confidence match is selected.
    """
    import os
    old_cwd = os.getcwd()
    os.chdir(integration_env)

    try:
        manager = CategoryManager(ccc_root=integration_env)

        # Test 1: Strong ML match
        category_id = manager.classify_from_description(
            name="sentiment-ml-model",
            description="Deep learning model for sentiment analysis"
        )

        assert category_id == "ml_project", f"Expected 'ml_project', got '{category_id}'"

        # Test 2: Web app match
        category_id = manager.classify_from_description(
            name="ecommerce-web",
            description="Full-stack web application with REST API"
        )

        assert category_id == "web_app", f"Expected 'web_app', got '{category_id}'"

        # Test 3: CLI tool match
        category_id = manager.classify_from_description(
            name="deploy-cli",
            description="Command line tool for deployment automation"
        )

        assert category_id == "cli_tool", f"Expected 'cli_tool', got '{category_id}'"

        print("✅ Auto-classification integration test passed!")

    finally:
        os.chdir(old_cwd)


def test_multiple_protocol_overrides(integration_env):
    """
    Test that different categories produce different protocol configurations.
    Verify isolation between categories.
    """
    import os
    old_cwd = os.getcwd()
    os.chdir(integration_env)

    try:
        manager = CategoryManager(ccc_root=integration_env)
        resolver = ProtocolResolver(category_manager=manager)

        # Load verification protocol for different categories
        web_config = resolver.resolve("verification", "web_app")
        ml_config = resolver.resolve("verification", "ml_project")
        cli_config = resolver.resolve("verification", "cli_tool")

        # Verify different coverage requirements
        # Note: merge strategy is 'max', so values can't be weaker than global (80)
        assert web_config["tests_coverage_min"] == 85  # web_app override (85 > 80)
        assert ml_config["tests_coverage_min"] == 90   # ml_project override (90 > 80)
        assert cli_config["tests_coverage_min"] == 80  # cli_tool tried 75, but max(80,75)=80 (global wins)

        # Verify different critical files
        web_patterns = [cf["pattern"] for cf in web_config["critical_files"]]
        ml_patterns = [cf["pattern"] for cf in ml_config["critical_files"]]
        cli_patterns = [cf["pattern"] for cf in cli_config["critical_files"]]

        assert "src/api/*.py" in web_patterns
        assert "models/*.pkl" in ml_patterns
        assert "cli.py" in cli_patterns

        # Verify isolation (web config shouldn't have ML patterns)
        assert "models/*.pkl" not in web_patterns
        assert "src/api/*.py" not in ml_patterns

        print("✅ Multiple protocol overrides test passed!")

    finally:
        os.chdir(old_cwd)


def test_config_loader_integration_with_category(integration_env):
    """
    Test that load_protocol_config() correctly routes to ProtocolResolver
    when category_id is provided.
    """
    import os
    old_cwd = os.getcwd()
    os.chdir(integration_env)

    try:
        # Override singleton to use test environment
        from core.protocols import protocol_resolver
        from core.protocols.category_manager import CategoryManager

        category_manager = CategoryManager(ccc_root=integration_env)
        old_instance = protocol_resolver._resolver_instance
        protocol_resolver._resolver_instance = ProtocolResolver(category_manager=category_manager)

        # Test load_protocol_config with category_id
        config = load_protocol_config(
            "verification",
            project_name=None,
            category_id="ml_project"
        )

        # Verify ML project overrides were applied
        assert config["tests_coverage_min"] == 90

        patterns = [cf["pattern"] for cf in config["critical_files"]]
        assert "models/*.pkl" in patterns

        print("✅ config_loader integration test passed!")

        # Restore
        protocol_resolver._resolver_instance = old_instance

    finally:
        os.chdir(old_cwd)


def test_backward_compatibility_type_property(integration_env):
    """
    Test that CategoryDefinition.type property works for backward compatibility.
    """
    import os
    import warnings
    old_cwd = os.getcwd()
    os.chdir(integration_env)

    try:
        manager = CategoryManager(ccc_root=integration_env)
        category = manager.get_category("web_app")

        assert category is not None

        # Test .type property (backward compatibility)
        with warnings.catch_warnings(record=True) as w:
            warnings.simplefilter("always")

            type_value = category.type

            # Should return same as .id
            assert type_value == category.id
            assert type_value == "web_app"

            # Should emit DeprecationWarning
            assert len(w) == 1
            assert issubclass(w[0].category, DeprecationWarning)
            assert "deprecated" in str(w[0].message).lower()

        print("✅ Backward compatibility test passed!")

    finally:
        os.chdir(old_cwd)


def test_crud_operations_persistence(integration_env):
    """
    Test CRUD operations with persistence across manager instances.
    """
    import os
    old_cwd = os.getcwd()
    os.chdir(integration_env)

    try:
        # Step 1: Create category
        manager1 = CategoryManager(ccc_root=integration_env)

        new_category = CategoryDefinition(
            id="test-persistence",
            name="Test Persistence",
            description="Testing YAML persistence",
            icon="💾",
            location_template="test/{name}/",
            requirements={},
            auto_classification={},
            validation_rules={},
            auto_setup_steps=[],
            protocol_overrides={},
            examples=[],
            is_system=False
        )

        result = manager1.add_category(new_category)
        assert result.is_valid

        # Step 2: Create new manager instance (forces reload from YAML)
        manager2 = CategoryManager(ccc_root=integration_env)

        # Step 3: Verify category persisted
        loaded = manager2.get_category("test-persistence")
        assert loaded is not None
        assert loaded.name == "Test Persistence"

        # Step 4: Update category
        updates = {"name": "Updated Name"}
        result = manager2.update_category("test-persistence", updates)
        assert result.is_valid

        # Step 5: Create third manager instance
        manager3 = CategoryManager(ccc_root=integration_env)

        # Step 6: Verify update persisted
        updated = manager3.get_category("test-persistence")
        assert updated.name == "Updated Name"

        # Step 7: Delete category
        result = manager3.delete_category("test-persistence")
        assert result.is_valid

        # Step 8: Create fourth manager instance
        manager4 = CategoryManager(ccc_root=integration_env)

        # Step 9: Verify deletion persisted
        deleted = manager4.get_category("test-persistence")
        assert deleted is None

        print("✅ CRUD persistence test passed!")

    finally:
        os.chdir(old_cwd)


def test_validation_prevents_weakening(integration_env):
    """
    Test that validation prevents weakening global requirements.
    """
    import os
    old_cwd = os.getcwd()
    os.chdir(integration_env)

    try:
        manager = CategoryManager(ccc_root=integration_env)

        # Try to create category that weakens global coverage (80% → 50%)
        weak_category = CategoryDefinition(
            id="weak-category",
            name="Weak Category",
            description="Attempts to weaken requirements",
            icon="⚠️",
            location_template="weak/{name}/",
            requirements={},
            auto_classification={},
            validation_rules={},
            auto_setup_steps=[],
            protocol_overrides={
                "verification": {
                    "tests_coverage_min": 50  # Less than global 80
                }
            },
            examples=[],
            is_system=False
        )

        # Add category (should succeed - validation happens at resolve time)
        result = manager.add_category(weak_category)
        assert result.is_valid

        # Try to resolve - merge strategy is 'max' so it should take global value
        resolver = ProtocolResolver(category_manager=manager)

        config = resolver.resolve("verification", "weak-category")

        # Should use max(80, 50) = 80 (global value)
        assert config["tests_coverage_min"] == 80, \
            "Merge strategy should prevent weakening (max strategy)"

        print("✅ Validation test passed!")

    finally:
        os.chdir(old_cwd)


# =============================================================================
# Test: Performance and Caching
# =============================================================================

def test_resolver_caching_performance(integration_env):
    """
    Test that ProtocolResolver caching improves performance.
    """
    import os
    import time
    old_cwd = os.getcwd()
    os.chdir(integration_env)

    try:
        manager = CategoryManager(ccc_root=integration_env)
        resolver = ProtocolResolver(category_manager=manager)

        # First call (no cache)
        start = time.time()
        config1 = resolver.resolve("verification", "web_app")
        time1 = time.time() - start

        # Second call (cached)
        start = time.time()
        config2 = resolver.resolve("verification", "web_app")
        time2 = time.time() - start

        # Verify same object from cache
        assert config1 is config2

        # Cached call should be significantly faster
        # (or very fast in general)
        assert time2 < time1 or time2 < 0.001

        print(f"✅ Caching test passed! (uncached: {time1:.4f}s, cached: {time2:.4f}s)")

    finally:
        os.chdir(old_cwd)


# =============================================================================
# Run Tests
# =============================================================================

if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
