"""
Tests for ModuleLoader - Phase 0 POC

Tests:
- Module loading from registry
- Command execution via subprocess
- Error handling (module not found, command not found)
- Execution timing and metrics
"""

import pytest
import tempfile
import shutil
from pathlib import Path

import sys
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from orchestrator.registry import ModuleRegistry
from orchestrator.module_loader import (
    ModuleLoader,
    ModuleNotFoundError,
    CommandNotFoundError,
    LoadedModule
)


@pytest.fixture
def temp_projects_dir():
    """Create temporary projects directory with working test module."""
    temp_dir = tempfile.mkdtemp()
    projects_path = Path(temp_dir) / "projects"
    projects_path.mkdir()

    # Create test module
    test_module = projects_path / "test-module"
    test_module.mkdir()

    # Create .ccc-module manifest
    manifest_content = """
name: testmod
version: 1.0.0
description: "Test module for loader"

cli:
  entry: "cli.py"
  commands:
    - echo
    - error
    - slow

events:
  emit: []
  listen: []

dependencies:
  python: ">=3.9"

config: {}
"""
    (test_module / ".ccc-module").write_text(manifest_content)

    # Create functional CLI that we can actually execute
    cli_content = '''#!/usr/bin/env python3
import sys
import time

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: cli.py <command> [args]")
        sys.exit(1)

    command = sys.argv[1]

    if command == "echo":
        # Echo back arguments
        args = sys.argv[2:] if len(sys.argv) > 2 else []
        print(" ".join(args))
        sys.exit(0)

    elif command == "error":
        # Intentionally fail
        print("Error: Something went wrong", file=sys.stderr)
        sys.exit(1)

    elif command == "slow":
        # Slow command for timeout testing
        time.sleep(2)
        print("Done")
        sys.exit(0)

    else:
        print(f"Unknown command: {command}", file=sys.stderr)
        sys.exit(1)
'''
    cli_path = test_module / "cli.py"
    cli_path.write_text(cli_content)
    cli_path.chmod(0o755)

    yield projects_path

    # Cleanup
    shutil.rmtree(temp_dir)


@pytest.fixture
def loader_with_test_module(temp_projects_dir):
    """Create loader with test module registered."""
    temp_file = tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.json')
    temp_file.close()

    registry = ModuleRegistry(registry_path=temp_file.name)
    registry.discover_modules(str(temp_projects_dir))

    loader = ModuleLoader(registry)

    yield loader

    # Cleanup
    Path(temp_file.name).unlink(missing_ok=True)


def test_loader_initialization(loader_with_test_module):
    """Test loader can be initialized."""
    assert loader_with_test_module is not None
    assert loader_with_test_module.loaded_modules == {}


def test_load_module(loader_with_test_module):
    """Test loading a module."""
    loaded = loader_with_test_module.load("testmod")

    assert loaded is not None
    assert isinstance(loaded, LoadedModule)
    assert loaded.module.name == "testmod"
    assert loaded.cli_path.exists()


def test_load_nonexistent_module(loader_with_test_module):
    """Test loading nonexistent module raises error."""
    with pytest.raises(ModuleNotFoundError, match="Module 'nonexistent' not found"):
        loader_with_test_module.load("nonexistent")


def test_load_module_caching(loader_with_test_module):
    """Test loaded modules are cached."""
    loaded1 = loader_with_test_module.load("testmod")
    loaded2 = loader_with_test_module.load("testmod")

    # Should return same instance
    assert loaded1 is loaded2
    assert loader_with_test_module.is_loaded("testmod") is True


def test_execute_successful_command(loader_with_test_module):
    """Test executing a successful command."""
    result = loader_with_test_module.execute("testmod", "echo", ["Hello", "World"])

    assert result.success is True
    assert result.returncode == 0
    assert "Hello World" in result.stdout
    assert result.execution_time_ms > 0
    assert result.module_name == "testmod"
    assert result.command == "echo"


def test_execute_failing_command(loader_with_test_module):
    """Test executing a command that fails."""
    result = loader_with_test_module.execute("testmod", "error", [])

    assert result.success is False
    assert result.returncode == 1
    assert "Error: Something went wrong" in result.stderr


def test_execute_nonexistent_command(loader_with_test_module):
    """Test executing nonexistent command raises error."""
    with pytest.raises(CommandNotFoundError, match="Command 'invalid' not found"):
        loader_with_test_module.execute("testmod", "invalid", [])


def test_execute_with_timeout(loader_with_test_module):
    """Test command execution timeout."""
    result = loader_with_test_module.execute("testmod", "slow", [], timeout=0.5)

    assert result.success is False
    assert "timed out" in result.stderr.lower()


def test_execution_timing(loader_with_test_module):
    """Test that execution timing is measured."""
    result = loader_with_test_module.execute("testmod", "echo", ["test"])

    # Should complete quickly (< 1000ms)
    assert result.execution_time_ms < 1000
    assert result.execution_time_ms > 0


def test_loaded_module_has_command(loader_with_test_module):
    """Test checking if loaded module has command."""
    loaded = loader_with_test_module.load("testmod")

    assert loaded.has_command("echo") is True
    assert loaded.has_command("error") is True
    assert loaded.has_command("invalid") is False


def test_loaded_module_get_commands(loader_with_test_module):
    """Test getting commands from loaded module."""
    loaded = loader_with_test_module.load("testmod")

    commands = loaded.get_commands()

    assert "echo" in commands
    assert "error" in commands
    assert "slow" in commands


def test_unload_module(loader_with_test_module):
    """Test unloading a module."""
    # Load first
    loader_with_test_module.load("testmod")
    assert loader_with_test_module.is_loaded("testmod") is True

    # Unload
    result = loader_with_test_module.unload("testmod")

    assert result is True
    assert loader_with_test_module.is_loaded("testmod") is False


def test_unload_nonexistent_module(loader_with_test_module):
    """Test unloading nonexistent module."""
    result = loader_with_test_module.unload("nonexistent")
    assert result is False


def test_get_loaded_modules(loader_with_test_module):
    """Test getting list of loaded modules."""
    # Initially empty
    assert loader_with_test_module.get_loaded_modules() == []

    # Load module
    loader_with_test_module.load("testmod")

    # Should appear in list
    loaded = loader_with_test_module.get_loaded_modules()
    assert "testmod" in loaded


def test_execute_ideas_module_if_available():
    """Test executing real idea-capture module if available."""
    try:
        registry = ModuleRegistry()
        registry.discover_modules("projects/")

        if registry.has("ideas"):
            loader = ModuleLoader(registry)

            # Test stats command (should always work)
            result = loader.execute("ideas", "stats", [])

            assert result.success is True
            assert "Total Ideas" in result.stdout or "Idea Statistics" in result.stdout

    except Exception as e:
        # Skip test if idea-capture not available
        pytest.skip(f"idea-capture not available: {e}")


def test_execution_result_string_repr(loader_with_test_module):
    """Test ExecutionResult string representation."""
    result = loader_with_test_module.execute("testmod", "echo", ["test"])

    result_str = str(result)

    assert "testmod" in result_str
    assert "echo" in result_str
    assert "ms" in result_str


def test_execute_with_no_args(loader_with_test_module):
    """Test executing command with no arguments."""
    result = loader_with_test_module.execute("testmod", "echo", None)

    assert result.success is True
    assert result.returncode == 0


def test_module_not_found_error_message(loader_with_test_module):
    """Test ModuleNotFoundError has helpful message."""
    try:
        loader_with_test_module.load("nonexistent")
        assert False, "Should have raised ModuleNotFoundError"
    except ModuleNotFoundError as e:
        error_msg = str(e)
        assert "nonexistent" in error_msg
        assert "Available modules" in error_msg


def test_command_not_found_error_message(loader_with_test_module):
    """Test CommandNotFoundError has helpful message."""
    try:
        loader_with_test_module.execute("testmod", "invalid", [])
        assert False, "Should have raised CommandNotFoundError"
    except CommandNotFoundError as e:
        error_msg = str(e)
        assert "invalid" in error_msg
        assert "testmod" in error_msg
        assert "Available commands" in error_msg


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
