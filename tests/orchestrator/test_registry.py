"""
Tests for ModuleRegistry - Phase 0 POC

Tests:
- Module discovery from .ccc-module manifests
- Module registration
- Registry persistence
- Module queries
"""

import pytest
import json
import tempfile
import shutil
from pathlib import Path

import sys
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from orchestrator.registry import ModuleRegistry, Module


@pytest.fixture
def temp_registry():
    """Create temporary registry for testing."""
    temp_file = tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.json')
    temp_file.close()

    registry = ModuleRegistry(registry_path=temp_file.name)

    yield registry

    # Cleanup
    Path(temp_file.name).unlink(missing_ok=True)


@pytest.fixture
def temp_projects_dir():
    """Create temporary projects directory with test module."""
    temp_dir = tempfile.mkdtemp()
    projects_path = Path(temp_dir) / "projects"
    projects_path.mkdir()

    # Create test module structure
    test_module = projects_path / "test-module"
    test_module.mkdir()

    # Create .ccc-module manifest
    manifest_content = """
name: test
version: 1.0.0
description: "Test module for POC"

cli:
  entry: "cli.py"
  commands:
    - add
    - list
    - delete

events:
  emit:
    - test.created
  listen:
    - test.updated

dependencies:
  python: ">=3.9"
  packages:
    - click>=8.0

config:
  database: "../../.mem0/test.db"

health:
  check_command: "stats"
  check_interval: 300
"""

    manifest_path = test_module / ".ccc-module"
    manifest_path.write_text(manifest_content)

    # Create dummy CLI file
    cli_path = test_module / "cli.py"
    cli_path.write_text("# Test CLI")

    yield projects_path

    # Cleanup
    shutil.rmtree(temp_dir)


def test_registry_initialization(temp_registry):
    """Test registry can be initialized."""
    assert temp_registry is not None
    assert temp_registry.modules == {}


def test_discover_modules(temp_registry, temp_projects_dir):
    """Test module discovery from .ccc-module files."""
    discovered = temp_registry.discover_modules(str(temp_projects_dir))

    assert len(discovered) == 1
    assert discovered[0].name == "test"
    assert discovered[0].version == "1.0.0"


def test_register_from_manifest(temp_registry, temp_projects_dir):
    """Test registering module from manifest."""
    manifest_path = temp_projects_dir / "test-module" / ".ccc-module"

    module = temp_registry.register_from_manifest(manifest_path)

    assert module.name == "test"
    assert module.version == "1.0.0"
    assert module.description == "Test module for POC"
    assert len(module.commands) == 3
    assert "add" in module.commands
    assert "list" in module.commands
    assert "delete" in module.commands


def test_module_metadata(temp_registry, temp_projects_dir):
    """Test module metadata is correctly parsed."""
    manifest_path = temp_projects_dir / "test-module" / ".ccc-module"
    module = temp_registry.register_from_manifest(manifest_path)

    assert module.cli_entry == "cli.py"
    assert module.events_emit == ["test.created"]
    assert module.events_listen == ["test.updated"]
    assert module.dependencies_python == ">=3.9"
    assert "click>=8.0" in module.dependencies_packages
    assert module.health_check_command == "stats"
    assert module.health_check_interval == 300


def test_get_module(temp_registry, temp_projects_dir):
    """Test retrieving module by name."""
    temp_registry.discover_modules(str(temp_projects_dir))

    module = temp_registry.get("test")

    assert module is not None
    assert module.name == "test"


def test_get_nonexistent_module(temp_registry):
    """Test retrieving nonexistent module returns None."""
    module = temp_registry.get("nonexistent")
    assert module is None


def test_has_module(temp_registry, temp_projects_dir):
    """Test checking if module exists."""
    temp_registry.discover_modules(str(temp_projects_dir))

    assert temp_registry.has("test") is True
    assert temp_registry.has("nonexistent") is False


def test_list_modules(temp_registry, temp_projects_dir):
    """Test listing all modules."""
    temp_registry.discover_modules(str(temp_projects_dir))

    modules = temp_registry.list_modules()

    assert len(modules) == 1
    assert modules[0].name == "test"


def test_unregister_module(temp_registry, temp_projects_dir):
    """Test unregistering a module."""
    temp_registry.discover_modules(str(temp_projects_dir))

    assert temp_registry.has("test") is True

    result = temp_registry.unregister("test")

    assert result is True
    assert temp_registry.has("test") is False


def test_unregister_nonexistent_module(temp_registry):
    """Test unregistering nonexistent module."""
    result = temp_registry.unregister("nonexistent")
    assert result is False


def test_registry_persistence(temp_registry, temp_projects_dir):
    """Test registry persists to JSON file."""
    temp_registry.discover_modules(str(temp_projects_dir))

    # Registry should be saved
    assert Path(temp_registry.registry_path).exists()

    # Load raw JSON to verify structure
    with open(temp_registry.registry_path) as f:
        data = json.load(f)

    assert "version" in data
    assert "modules" in data
    assert "test" in data["modules"]
    assert data["modules"]["test"]["name"] == "test"


def test_registry_load_from_file(temp_projects_dir):
    """Test loading registry from existing JSON file."""
    # Create temporary registry file
    temp_file = tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.json')
    temp_file.close()

    # Create first registry and save
    registry1 = ModuleRegistry(registry_path=temp_file.name)
    registry1.discover_modules(str(temp_projects_dir))

    # Create second registry from same file
    registry2 = ModuleRegistry(registry_path=temp_file.name)

    # Should load existing data
    assert registry2.has("test") is True
    assert len(registry2.list_modules()) == 1

    # Cleanup
    Path(temp_file.name).unlink()


def test_get_stats(temp_registry, temp_projects_dir):
    """Test registry statistics."""
    temp_registry.discover_modules(str(temp_projects_dir))

    stats = temp_registry.get_stats()

    assert stats["total_modules"] == 1
    assert stats["total_commands"] == 3
    assert stats["total_events_emit"] == 1
    assert stats["total_events_listen"] == 1
    assert "test" in stats["modules"]


def test_missing_manifest_file(temp_registry):
    """Test error handling for missing manifest."""
    with pytest.raises(FileNotFoundError):
        temp_registry.register_from_manifest(Path("nonexistent/.ccc-module"))


def test_invalid_manifest_missing_required_field(temp_registry, temp_projects_dir):
    """Test error handling for invalid manifest."""
    # Create invalid manifest (missing 'description')
    invalid_module = temp_projects_dir / "invalid-module"
    invalid_module.mkdir()

    manifest_content = """
name: invalid
version: 1.0.0
cli:
  entry: "cli.py"
  commands: []
"""
    manifest_path = invalid_module / ".ccc-module"
    manifest_path.write_text(manifest_content)

    with pytest.raises(ValueError, match="Missing required field"):
        temp_registry.register_from_manifest(manifest_path)


def test_discover_idea_capture_module(temp_registry):
    """Test discovering real idea-capture module."""
    # This assumes we're running from project root
    discovered = temp_registry.discover_modules("projects/")

    # Should find idea-capture
    module = temp_registry.get("ideas")

    if module:  # Only run if idea-capture exists
        assert module.name == "ideas"
        assert module.version == "1.0.0"
        assert len(module.commands) >= 15  # idea-capture has many commands
        assert "add" in module.commands
        assert "list" in module.commands
        assert "stats" in module.commands


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
