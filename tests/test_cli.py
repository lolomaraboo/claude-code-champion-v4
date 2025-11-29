"""
Tests for ccc CLI commands

Tests basic CLI functionality and command integration.
"""

import subprocess
import sys
from pathlib import Path

import pytest


# =============================================================================
# Test Helpers
# =============================================================================

def run_ccc(*args):
    """Run ccc command and return output"""
    ccc_path = Path(__file__).parent.parent / "ccc"
    result = subprocess.run(
        [sys.executable, str(ccc_path)] + list(args),
        capture_output=True,
        text=True,
        timeout=30
    )
    return result


# =============================================================================
# Basic CLI Tests
# =============================================================================

def test_cli_help():
    """Test ccc --help"""
    result = run_ccc("--help")
    assert result.returncode == 0
    assert "ClaudeCodeChampion CLI" in result.stdout
    assert "Commands:" in result.stdout


def test_cli_version():
    """Test ccc --version"""
    result = run_ccc("--version")
    assert result.returncode == 0
    assert "version" in result.stdout.lower()


def test_cli_no_args():
    """Test ccc with no arguments"""
    result = run_ccc()
    assert result.returncode == 0
    assert "Usage:" in result.stdout or "Commands:" in result.stdout


# =============================================================================
# Index Commands Tests
# =============================================================================

def test_index_help():
    """Test ccc index --help"""
    result = run_ccc("index", "--help")
    assert result.returncode == 0
    assert "PROJECT-INDEX" in result.stdout
    assert "Commands:" in result.stdout


def test_index_stats():
    """Test ccc index stats"""
    result = run_ccc("index", "stats")
    assert result.returncode == 0
    assert "PROJECT-INDEX Statistics" in result.stdout or "Total systems:" in result.stdout


def test_index_list():
    """Test ccc index list"""
    result = run_ccc("index", "list", "--format", "simple")
    assert result.returncode == 0
    # Should return 0 even if empty


def test_index_search():
    """Test ccc index search"""
    result = run_ccc("index", "search", "mem0")
    assert result.returncode == 0
    # May find results or not, but should not crash


def test_index_check():
    """Test ccc index check (duplicate detection)"""
    result = run_ccc("index", "check", "A test project")
    assert result.returncode == 0
    assert "Duplicate Check" in result.stdout or "Similar systems" in result.stdout


# =============================================================================
# Classify Commands Tests
# =============================================================================

def test_classify_help():
    """Test ccc classify --help"""
    result = run_ccc("classify", "--help")
    assert result.returncode == 0
    assert "Classify" in result.stdout or "Protocol 1" in result.stdout


# =============================================================================
# Verify Commands Tests
# =============================================================================

def test_verify_help():
    """Test ccc verify --help"""
    result = run_ccc("verify", "--help")
    assert result.returncode == 0
    assert "Verify" in result.stdout or "Protocol 3" in result.stdout


# =============================================================================
# Doc Commands Tests
# =============================================================================

def test_doc_help():
    """Test ccc doc --help"""
    result = run_ccc("doc", "--help")
    assert result.returncode == 0
    assert "Documentation" in result.stdout or "Protocol 5" in result.stdout


def test_doc_commands_exist():
    """Test that doc subcommands exist"""
    result = run_ccc("doc", "--help")
    assert result.returncode == 0
    assert "analyze" in result.stdout
    assert "changelog" in result.stdout
    assert "commit" in result.stdout


# =============================================================================
# Protocols Commands Tests
# =============================================================================

def test_protocols_help():
    """Test ccc protocols --help"""
    result = run_ccc("protocols", "--help")
    assert result.returncode == 0
    assert "Adaptive protocols" in result.stdout or "Protocol 6" in result.stdout


def test_protocols_analyze():
    """Test ccc protocols analyze"""
    result = run_ccc("protocols", "analyze")
    # Should complete without error (may have 0 patterns if no data)
    assert result.returncode == 0
    assert "Analyzing workflow patterns" in result.stdout


def test_protocols_suggest():
    """Test ccc protocols suggest"""
    result = run_ccc("protocols", "suggest")
    assert result.returncode == 0
    # May be empty, but should not crash


def test_protocols_history():
    """Test ccc protocols history"""
    result = run_ccc("protocols", "history")
    assert result.returncode == 0
    # May be empty, but should not crash


# =============================================================================
# Setup Commands Tests
# =============================================================================

def test_setup_project_help():
    """Test ccc setup-project --help"""
    result = run_ccc("setup-project", "--help")
    assert result.returncode == 0
    assert "setup" in result.stdout.lower() or "Protocol" in result.stdout


# =============================================================================
# Integration Tests
# =============================================================================

def test_cli_all_commands_listed():
    """Test that all main commands are listed in help"""
    result = run_ccc("--help")
    assert result.returncode == 0

    # Check all main commands exist
    commands = ["index", "classify", "setup-project", "verify", "doc", "protocols"]
    for cmd in commands:
        assert cmd in result.stdout, f"Command '{cmd}' not found in help"


def test_cli_version_format():
    """Test version format is correct"""
    result = run_ccc("--version")
    assert result.returncode == 0

    # Should contain version number
    assert any(char.isdigit() for char in result.stdout), "No version number found"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
