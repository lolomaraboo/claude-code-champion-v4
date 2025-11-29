"""
Configuration Manager for MemoryGuard

Loads and manages configuration from .memoryguardrc files.
Supports YAML format with mode, threshold, and other settings.
"""

from pathlib import Path
from typing import Dict, Any, Optional
import yaml
import os


class ConfigManager:
    """
    Manages MemoryGuard configuration files (.memoryguardrc).

    Configuration precedence (highest to lowest):
    1. Explicitly provided config path
    2. Current directory .memoryguardrc
    3. Home directory ~/.memoryguardrc
    4. Default configuration (MANUAL mode, 0.7 threshold)
    """

    DEFAULT_CONFIG = {
        "mode": "manual",
        "confidence_threshold": 0.7,
        "log_file": None,  # For AUTO mode logging
        "log_level": "INFO",
    }

    CONFIG_FILENAMES = [".memoryguardrc"]

    def __init__(self, config_path: Optional[Path] = None):
        """
        Initialize ConfigManager.

        Args:
            config_path: Explicit path to config file (optional)
        """
        self.config_path = config_path
        self._config: Optional[Dict[str, Any]] = None

    def load_config(self) -> Dict[str, Any]:
        """
        Load configuration from file or use defaults.

        Returns:
            Dict with configuration values
        """
        if self._config is not None:
            return self._config

        # Try explicit path first
        if self.config_path:
            config = self._load_from_path(self.config_path)
            if config:
                self._config = self._merge_with_defaults(config)
                return self._config

        # Try current directory
        cwd = Path.cwd()
        for filename in self.CONFIG_FILENAMES:
            config_file = cwd / filename
            if config_file.exists():
                config = self._load_from_path(config_file)
                if config:
                    self.config_path = config_file
                    self._config = self._merge_with_defaults(config)
                    return self._config

        # Try home directory
        home = Path.home()
        for filename in self.CONFIG_FILENAMES:
            config_file = home / filename
            if config_file.exists():
                config = self._load_from_path(config_file)
                if config:
                    self.config_path = config_file
                    self._config = self._merge_with_defaults(config)
                    return self._config

        # No config file found, use defaults
        self._config = self.DEFAULT_CONFIG.copy()
        return self._config

    def _load_from_path(self, path: Path) -> Optional[Dict[str, Any]]:
        """
        Load configuration from a specific file path.

        Args:
            path: Path to config file

        Returns:
            Dict with config values or None if failed
        """
        try:
            with open(path, "r") as f:
                config = yaml.safe_load(f)
                if not isinstance(config, dict):
                    return None
                return config
        except Exception as e:
            # Silently fail and continue to next config location
            return None

    def _merge_with_defaults(self, config: Dict[str, Any]) -> Dict[str, Any]:
        """
        Merge loaded config with defaults.

        Args:
            config: Loaded configuration

        Returns:
            Merged configuration
        """
        merged = self.DEFAULT_CONFIG.copy()
        merged.update(config)

        # Validate mode
        if merged["mode"] not in ["manual", "semi_auto", "auto"]:
            merged["mode"] = "manual"

        # Validate threshold
        threshold = merged["confidence_threshold"]
        if not isinstance(threshold, (int, float)) or not 0.0 <= threshold <= 1.0:
            merged["confidence_threshold"] = 0.7

        return merged

    def save_config(self, config: Dict[str, Any], path: Optional[Path] = None) -> bool:
        """
        Save configuration to file.

        Args:
            config: Configuration to save
            path: Path to save to (defaults to current config_path or cwd)

        Returns:
            True if successful, False otherwise
        """
        save_path = path or self.config_path or (Path.cwd() / ".memoryguardrc")

        try:
            with open(save_path, "w") as f:
                yaml.safe_dump(config, f, default_flow_style=False, sort_keys=False)
            self.config_path = save_path
            self._config = config
            return True
        except Exception as e:
            return False

    @staticmethod
    def generate_example_config() -> str:
        """
        Generate an example .memoryguardrc file content.

        Returns:
            Example config file as string
        """
        return """# MemoryGuard Configuration File
# Place this file in your home directory or project root as .memoryguardrc

# Verification mode: manual, semi_auto, or auto
# - manual: Always ask for confirmation (safe default)
# - semi_auto: Auto-correct if confidence >= threshold, else ask
# - auto: Always auto-correct with silent logging
mode: manual

# Confidence threshold for SEMI_AUTO mode (0.0-1.0)
# Higher = more conservative (fewer auto-corrections)
# Lower = more aggressive (more auto-corrections)
confidence_threshold: 0.7

# Log file path for AUTO mode (null for no file logging)
# Logs all automatic corrections for later review
log_file: ~/.memoryguard/auto_corrections.log

# Log level: DEBUG, INFO, WARNING, ERROR
log_level: INFO

# Optional: Override attribution rules (advanced)
# rules_config: /path/to/custom_rules.yaml
"""

    def get(self, key: str, default: Any = None) -> Any:
        """
        Get a configuration value.

        Args:
            key: Configuration key
            default: Default value if key not found

        Returns:
            Configuration value
        """
        config = self.load_config()
        return config.get(key, default)

    def set(self, key: str, value: Any) -> None:
        """
        Set a configuration value (in memory only, call save_config to persist).

        Args:
            key: Configuration key
            value: Configuration value
        """
        config = self.load_config()
        config[key] = value
        self._config = config

    def __repr__(self):
        config = self.load_config()
        return (
            f"ConfigManager(mode={config['mode']}, "
            f"threshold={config['confidence_threshold']}, "
            f"path={self.config_path})"
        )
