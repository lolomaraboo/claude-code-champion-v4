"""
MemoryGuard Phase 4 Tests: CLI & Hooks Integration

Tests for:
- ConfigManager (.memoryguardrc YAML loading/saving)
- MemoryGuardLogger (JSON structured logging)
- MemoryGuardHook (pre-save hook integration)

All Phase 4 components tested independently and as integrated system.
"""

import pytest
import tempfile
import json
from pathlib import Path
from unittest.mock import Mock, MagicMock, patch

from memory_guard.core.config_manager import ConfigManager
from memory_guard.core.logging_manager import MemoryGuardLogger
from memory_guard.core.types import VerificationMode
from memory_guard.integration.mem0_hooks import MemoryGuardHook, install_hook, uninstall_hook


# ============================================================================
# 1. ConfigManager Tests
# ============================================================================


class TestConfigManager:
    """Tests for ConfigManager - .memoryguardrc YAML configuration"""

    def test_default_config(self):
        """Test default configuration values"""
        manager = ConfigManager()
        config = manager.load_config()

        assert config["mode"] == "manual"
        assert config["confidence_threshold"] == 0.7
        assert config["log_file"] is None
        assert config["log_level"] == "INFO"

    def test_load_config_from_explicit_path(self, tmp_path):
        """Test loading config from explicit path"""
        config_file = tmp_path / ".memoryguardrc"
        config_file.write_text(
            """
mode: semi_auto
confidence_threshold: 0.85
log_file: /tmp/test.log
log_level: DEBUG
"""
        )

        manager = ConfigManager(config_path=config_file)
        config = manager.load_config()

        assert config["mode"] == "semi_auto"
        assert config["confidence_threshold"] == 0.85
        assert config["log_file"] == "/tmp/test.log"
        assert config["log_level"] == "DEBUG"

    def test_config_precedence(self, tmp_path, monkeypatch):
        """Test config precedence: explicit > cwd > home"""
        # Create config in "home"
        home_config = tmp_path / "home" / ".memoryguardrc"
        home_config.parent.mkdir()
        home_config.write_text("mode: manual\nconfidence_threshold: 0.6")

        # Create config in "cwd"
        cwd_config = tmp_path / "cwd" / ".memoryguardrc"
        cwd_config.parent.mkdir()
        cwd_config.write_text("mode: semi_auto\nconfidence_threshold: 0.7")

        # Mock Path.home() and Path.cwd()
        monkeypatch.setattr(Path, "home", lambda: tmp_path / "home")
        monkeypatch.setattr(Path, "cwd", lambda: tmp_path / "cwd")

        # CWD should take precedence over home
        manager = ConfigManager()
        config = manager.load_config()
        assert config["mode"] == "semi_auto"
        assert config["confidence_threshold"] == 0.7

    def test_save_config(self, tmp_path):
        """Test saving configuration to file"""
        config_file = tmp_path / ".memoryguardrc"
        manager = ConfigManager(config_path=config_file)

        new_config = {
            "mode": "auto",
            "confidence_threshold": 0.9,
            "log_file": "~/.memoryguard/test.log",
            "log_level": "WARNING",
        }

        success = manager.save_config(new_config)
        assert success
        assert config_file.exists()

        # Reload and verify
        manager2 = ConfigManager(config_path=config_file)
        loaded = manager2.load_config()
        assert loaded["mode"] == "auto"
        assert loaded["confidence_threshold"] == 0.9

    def test_invalid_mode_validation(self, tmp_path):
        """Test that invalid mode gets replaced with default"""
        config_file = tmp_path / ".memoryguardrc"
        config_file.write_text("mode: invalid_mode\nconfidence_threshold: 0.7")

        manager = ConfigManager(config_path=config_file)
        config = manager.load_config()

        # Invalid mode should be replaced with default "manual"
        assert config["mode"] == "manual"

    def test_invalid_threshold_validation(self, tmp_path):
        """Test that invalid threshold gets replaced with default"""
        config_file = tmp_path / ".memoryguardrc"
        config_file.write_text("mode: auto\nconfidence_threshold: 1.5")

        manager = ConfigManager(config_path=config_file)
        config = manager.load_config()

        # Invalid threshold (>1.0) should be replaced with default 0.7
        assert config["confidence_threshold"] == 0.7

    def test_generate_example_config(self):
        """Test example config generation"""
        example = ConfigManager.generate_example_config()

        assert "mode:" in example
        assert "confidence_threshold:" in example
        assert "log_file:" in example
        assert "MANUAL" in example or "manual" in example
        assert "semi_auto" in example
        assert "auto" in example


# ============================================================================
# 2. MemoryGuardLogger Tests
# ============================================================================


class TestMemoryGuardLogger:
    """Tests for MemoryGuardLogger - JSON structured logging"""

    def test_logger_initialization(self, tmp_path):
        """Test logger initialization with file"""
        log_file = tmp_path / "test.log"
        logger = MemoryGuardLogger(log_file=log_file, log_level="INFO")

        assert logger.log_file == log_file
        assert logger.logger.name == "memoryguard"

    def test_log_auto_correction(self, tmp_path):
        """Test logging automatic corrections"""
        log_file = tmp_path / "corrections.log"
        logger = MemoryGuardLogger(log_file=log_file)

        logger.log_auto_correction(
            original_project="ProjectA",
            corrected_project="ProjectB",
            confidence=0.92,
            evidence=["Found git repo: ProjectB", "Working dir: /path/to/ProjectB"],
            context={"mode": "semi_auto"},
        )

        # Read and parse JSON log
        log_content = log_file.read_text()
        log_entry = json.loads(log_content.strip())

        assert log_entry["event"] == "auto_correction"
        assert log_entry["original_project"] == "ProjectA"
        assert log_entry["corrected_project"] == "ProjectB"
        assert log_entry["confidence"] == 0.92
        assert len(log_entry["evidence"]) == 2
        assert log_entry["context"]["mode"] == "semi_auto"
        assert "timestamp" in log_entry

    def test_log_verification(self, tmp_path):
        """Test logging verification decisions"""
        log_file = tmp_path / "verifications.log"
        logger = MemoryGuardLogger(log_file=log_file)

        logger.log_verification(
            project="ProjectB",
            confidence=0.85,
            action="keep",
            mode="manual",
            requires_confirmation=False,
        )

        log_content = log_file.read_text()
        log_entry = json.loads(log_content.strip())

        assert log_entry["event"] == "verification"
        assert log_entry["project"] == "ProjectB"
        assert log_entry["confidence"] == 0.85
        assert log_entry["action"] == "keep"
        assert log_entry["mode"] == "manual"

    def test_log_error(self, tmp_path):
        """Test logging errors"""
        log_file = tmp_path / "errors.log"
        logger = MemoryGuardLogger(log_file=log_file)

        logger.log_error(
            error_type="config_error",
            message="Failed to load .memoryguardrc",
            details={"path": "/invalid/path"},
        )

        log_content = log_file.read_text()
        log_entry = json.loads(log_content.strip())

        assert log_entry["event"] == "error"
        assert log_entry["error_type"] == "config_error"
        assert log_entry["message"] == "Failed to load .memoryguardrc"
        assert log_entry["details"]["path"] == "/invalid/path"

    def test_from_config_factory(self, tmp_path):
        """Test creating logger from config dict"""
        log_file = tmp_path / "from_config.log"
        config = {
            "log_file": str(log_file),
            "log_level": "DEBUG",
            "log_to_console": False,
        }

        logger = MemoryGuardLogger.from_config(config)

        assert logger.log_file == log_file
        logger.log_debug("test message", {"key": "value"})

        log_content = log_file.read_text()
        log_entry = json.loads(log_content.strip())
        assert log_entry["event"] == "debug"

    def test_default_log_path(self):
        """Test get_default_log_path returns correct path"""
        path = MemoryGuardLogger.get_default_log_path()
        assert path == Path.home() / ".memoryguard" / "auto_corrections.log"


# ============================================================================
# 3. MemoryGuardHook Tests
# ============================================================================


class TestMemoryGuardHook:
    """Tests for MemoryGuardHook - pre-save hook integration"""

    def test_hook_initialization(self, tmp_path):
        """Test hook initialization with config"""
        config_file = tmp_path / ".memoryguardrc"
        config_file.write_text("mode: semi_auto\nconfidence_threshold: 0.75")

        hook = MemoryGuardHook(config_path=config_file)

        assert hook.mode == VerificationMode.SEMI_AUTO
        assert hook.confidence_threshold == 0.75
        assert hook.stats["total_verifications"] == 0

    def test_hook_verify_keep_original(self, tmp_path):
        """Test hook keeps original when project is correct"""
        hook = MemoryGuardHook(mode=VerificationMode.MANUAL, auto_load_config=False)

        # Mock guardian to return "keep" action
        with patch.object(hook.guardian, "verify_attribution") as mock_verify:
            mock_verify.return_value = Mock(
                suggested_action="keep",
                confidence=0.95,
                correct_project="ProjectA",
                evidence=["Correct project detected"],
            )

            result = hook.verify_before_save(
                content="test memory", project_id="ProjectA"
            )

            assert result["approved"] is True
            assert result["project_id"] == "ProjectA"
            assert result["metadata"]["action"] == "keep"
            assert hook.stats["kept_original"] == 1

    def test_hook_auto_correction(self, tmp_path):
        """Test hook auto-corrects in AUTO mode"""
        log_file = tmp_path / "hook_auto.log"
        hook = MemoryGuardHook(
            mode=VerificationMode.AUTO,
            confidence_threshold=0.7,
            auto_load_config=False,
        )
        hook.logger = MemoryGuardLogger(log_file=log_file)

        # Mock guardian to suggest correction with high confidence
        with patch.object(hook.guardian, "verify_attribution") as mock_verify:
            mock_verify.return_value = Mock(
                suggested_action="change",
                confidence=0.92,
                correct_project="ProjectB",
                requires_confirmation=False,
                evidence=["Git repo points to ProjectB"],
            )

            result = hook.verify_before_save(
                content="test memory", project_id="ProjectA"
            )

            assert result["approved"] is True
            assert result["project_id"] == "ProjectB"
            assert result["metadata"]["action"] == "auto_corrected"
            assert result["metadata"]["original_project"] == "ProjectA"
            assert hook.stats["auto_corrections"] == 1

    def test_hook_manual_confirmation(self):
        """Test hook requires confirmation in MANUAL mode"""
        hook = MemoryGuardHook(mode=VerificationMode.MANUAL, auto_load_config=False)

        # Mock guardian to suggest change
        with patch.object(hook.guardian, "verify_attribution") as mock_verify:
            with patch.object(hook.guardian, "verify_and_prompt") as mock_prompt:
                mock_verify.return_value = Mock(
                    suggested_action="change",
                    confidence=0.85,
                    correct_project="ProjectB",
                    requires_confirmation=True,
                    evidence=["Evidence"],
                )
                mock_prompt.return_value = ("ProjectB", True)

                result = hook.verify_before_save(
                    content="test", project_id="ProjectA"
                )

                assert result["project_id"] == "ProjectB"
                assert result["metadata"]["user_confirmed"] is True
                assert hook.stats["manual_corrections"] == 1

    def test_hook_error_fallback(self):
        """Test hook falls back gracefully on error"""
        hook = MemoryGuardHook(mode=VerificationMode.AUTO, auto_load_config=False)

        # Mock guardian to raise exception
        with patch.object(
            hook.guardian, "verify_attribution", side_effect=Exception("Test error")
        ):
            result = hook.verify_before_save(
                content="test", project_id="ProjectA"
            )

            # Should fallback to original project
            assert result["approved"] is True
            assert result["project_id"] == "ProjectA"
            assert result["metadata"]["action"] == "fallback"
            assert "error" in result["metadata"]

    def test_hook_statistics(self):
        """Test hook statistics tracking"""
        hook = MemoryGuardHook(mode=VerificationMode.SEMI_AUTO, auto_load_config=False)

        stats = hook.get_stats()
        assert stats["total_verifications"] == 0
        assert stats["auto_corrections"] == 0
        assert stats["manual_corrections"] == 0
        assert stats["kept_original"] == 0

        hook.stats["total_verifications"] = 10
        hook.stats["auto_corrections"] = 5

        stats = hook.get_stats()
        assert stats["total_verifications"] == 10
        assert stats["auto_corrections"] == 5

        hook.reset_stats()
        stats = hook.get_stats()
        assert stats["total_verifications"] == 0

    def test_install_hook(self):
        """Test install_hook convenience function"""
        mock_bridge = Mock()
        mock_bridge.register_pre_save_hook = Mock()

        hook = install_hook(mock_bridge, mode=VerificationMode.SEMI_AUTO)

        assert isinstance(hook, MemoryGuardHook)
        mock_bridge.register_pre_save_hook.assert_called_once()

    def test_install_hook_no_support(self):
        """Test install_hook raises error if bridge doesn't support hooks"""
        mock_bridge = Mock(spec=[])  # No register_pre_save_hook method

        with pytest.raises(AttributeError, match="does not support pre_save_hook"):
            install_hook(mock_bridge)

    def test_uninstall_hook(self):
        """Test uninstall_hook convenience function"""
        mock_bridge = Mock()
        mock_bridge.unregister_pre_save_hook = Mock()

        uninstall_hook(mock_bridge)

        mock_bridge.unregister_pre_save_hook.assert_called_once()

    def test_uninstall_hook_no_support(self):
        """Test uninstall_hook raises error if not supported"""
        mock_bridge = Mock(spec=[])

        with pytest.raises(AttributeError, match="does not support hook unregistration"):
            uninstall_hook(mock_bridge)


# ============================================================================
# 4. Integration Tests
# ============================================================================


class TestPhase4Integration:
    """Integration tests for Phase 4 components working together"""

    def test_config_logger_integration(self, tmp_path):
        """Test ConfigManager + MemoryGuardLogger integration"""
        config_file = tmp_path / ".memoryguardrc"
        log_file = tmp_path / "integration.log"

        # Create config with log settings
        config = {
            "mode": "auto",
            "confidence_threshold": 0.8,
            "log_file": str(log_file),
            "log_level": "INFO",
        }

        manager = ConfigManager(config_path=config_file)
        manager.save_config(config)

        # Create logger from config
        loaded_config = manager.load_config()
        logger = MemoryGuardLogger.from_config(loaded_config)

        logger.log_auto_correction(
            original_project="A",
            corrected_project="B",
            confidence=0.85,
            evidence=["Test"],
            context={"test": True},
        )

        assert log_file.exists()
        log_content = log_file.read_text()
        assert "auto_correction" in log_content

    def test_hook_with_config_and_logger(self, tmp_path):
        """Test MemoryGuardHook with ConfigManager and Logger"""
        config_file = tmp_path / ".memoryguardrc"
        log_file = tmp_path / "hook_integration.log"

        # Setup config
        config_file.write_text(
            f"""
mode: auto
confidence_threshold: 0.75
log_file: {log_file}
log_level: INFO
"""
        )

        # Create hook with config
        hook = MemoryGuardHook(config_path=config_file)

        assert hook.mode == VerificationMode.AUTO
        assert hook.confidence_threshold == 0.75

    def test_full_workflow(self, tmp_path):
        """Test complete Phase 4 workflow: Config -> Hook -> Logger"""
        config_file = tmp_path / ".memoryguardrc"
        log_file = tmp_path / "workflow.log"

        # 1. Setup configuration
        config = {
            "mode": "semi_auto",
            "confidence_threshold": 0.7,
            "log_file": str(log_file),
            "log_level": "INFO",
        }
        manager = ConfigManager(config_path=config_file)
        manager.save_config(config)

        # 2. Create hook from config
        hook = MemoryGuardHook(config_path=config_file)

        # 3. Simulate memory save with auto-correction
        with patch.object(hook.guardian, "verify_attribution") as mock_verify:
            mock_verify.return_value = Mock(
                suggested_action="change",
                confidence=0.85,
                correct_project="CorrectProject",
                requires_confirmation=False,
                evidence=["Test evidence"],
            )

            result = hook.verify_before_save(
                content="test memory", project_id="WrongProject"
            )

            # Verify result
            assert result["approved"] is True
            assert result["project_id"] == "CorrectProject"

            # Verify log created
            assert log_file.exists()
            log_content = log_file.read_text()
            assert "auto_correction" in log_content


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
