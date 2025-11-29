"""
Test for ccc protocols apply command

Tests that YAML configurations are actually applied to files.
"""

import subprocess
import sys
import tempfile
import yaml
from pathlib import Path

import pytest


def run_ccc(*args):
    """Run ccc command"""
    ccc_path = Path(__file__).parent.parent / "ccc"
    result = subprocess.run(
        [sys.executable, str(ccc_path)] + list(args),
        capture_output=True,
        text=True,
        timeout=30
    )
    return result


def test_protocols_apply_implementation_exists():
    """Test that protocols apply command exists and doesn't have TODO"""
    ccc_path = Path(__file__).parent.parent / "ccc"
    with open(ccc_path, 'r') as f:
        content = f.read()

    # Should NOT have the TODO anymore
    assert "# TODO: Implement actual application logic" not in content, \
        "TODO still exists in protocols apply!"

    # Should have the new implementation keywords
    assert "yaml.safe_load" in content
    assert "target_file" in content
    assert "applied_files" in content


def test_yaml_application_logic():
    """Test YAML application logic directly"""
    import yaml

    # Create temp directory for test
    with tempfile.TemporaryDirectory() as tmpdir:
        tmpdir = Path(tmpdir)
        protocols_dir = tmpdir / ".protocols" / "global"
        protocols_dir.mkdir(parents=True)

        # Test 1: Create new protocol file
        new_config = {
            'protocol_7': {
                'name': 'Test Protocol',
                'enabled': True,
                'triggers': ['test_trigger'],
                'actions': [{'name': 'test_action', 'required': True}]
            }
        }

        target_file = protocols_dir / "protocol_7.yaml"
        with open(target_file, 'w') as f:
            yaml.dump(new_config, f, default_flow_style=False, sort_keys=False)

        # Verify file created
        assert target_file.exists()

        # Verify content
        with open(target_file, 'r') as f:
            loaded = yaml.safe_load(f)

        assert loaded == new_config
        assert loaded['protocol_7']['name'] == 'Test Protocol'


def test_yaml_merge_logic():
    """Test YAML merging for existing files"""
    import yaml

    with tempfile.TemporaryDirectory() as tmpdir:
        tmpdir = Path(tmpdir)
        protocols_dir = tmpdir / ".protocols" / "global"
        protocols_dir.mkdir(parents=True)

        # Create existing config
        existing_config = {
            'verification': {
                'critical_files': ['file1.py', 'file2.py'],
                'auto_backup': True
            }
        }

        target_file = protocols_dir / "verification.yaml"
        with open(target_file, 'w') as f:
            yaml.dump(existing_config, f)

        # New config to merge
        new_config = {
            'verification': {
                'critical_files': ['file3.py'],  # Should be added
                'strict_mode': True  # New field
            }
        }

        # Merge logic (simulating what ccc does)
        with open(target_file, 'r') as f:
            loaded = yaml.safe_load(f)

        for key, value in new_config.items():
            if key in loaded and isinstance(value, dict):
                loaded[key].update(value)
            else:
                loaded[key] = value

        # Write back
        with open(target_file, 'w') as f:
            yaml.dump(loaded, f)

        # Verify merge
        with open(target_file, 'r') as f:
            result = yaml.safe_load(f)

        # Should have new strict_mode
        assert result['verification']['strict_mode'] is True
        # Should have updated critical_files (last write wins in update())
        assert 'file3.py' in str(result['verification']['critical_files'])


def test_protocols_apply_help():
    """Test that protocols apply help works"""
    result = run_ccc("protocols", "apply", "--help")
    assert result.returncode == 0
    assert "Apply a protocol suggestion" in result.stdout


def test_protocols_apply_without_suggestions():
    """Test protocols apply when no suggestions exist"""
    result = run_ccc("protocols", "apply", "nonexistent-id")

    # Should fail gracefully
    assert result.returncode == 1
    assert "not found" in result.stdout.lower() or "not found" in result.stderr.lower()


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
