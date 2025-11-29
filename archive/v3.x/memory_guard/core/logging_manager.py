"""
Logging Manager for MemoryGuard

Provides structured logging for AUTO mode with JSON format.
Logs all automatic corrections for auditing and debugging.
"""

from pathlib import Path
from typing import Optional, Dict, Any
import logging
import json
from datetime import datetime
import os


class MemoryGuardLogger:
    """
    Structured logger for MemoryGuard AUTO mode operations.

    Logs all automatic corrections with:
    - Timestamp
    - Original and corrected projects
    - Confidence score
    - Evidence
    - Context information
    """

    def __init__(
        self,
        log_file: Optional[Path] = None,
        log_level: str = "INFO",
        console_output: bool = False,
    ):
        """
        Initialize MemoryGuard logger.

        Args:
            log_file: Path to log file (None for no file logging)
            log_level: Logging level (DEBUG, INFO, WARNING, ERROR)
            console_output: Whether to also log to console
        """
        self.log_file = log_file
        self.log_level = getattr(logging, log_level.upper(), logging.INFO)
        self.console_output = console_output

        # Create logger
        self.logger = logging.getLogger("memoryguard")
        self.logger.setLevel(self.log_level)
        self.logger.handlers.clear()  # Clear existing handlers

        # Add file handler if log_file provided
        if self.log_file:
            self._setup_file_handler()

        # Add console handler if requested
        if self.console_output:
            self._setup_console_handler()

    def _setup_file_handler(self):
        """Setup file handler with JSON formatting"""
        # Ensure log directory exists
        log_dir = self.log_file.parent
        log_dir.mkdir(parents=True, exist_ok=True)

        # Create file handler
        handler = logging.FileHandler(self.log_file, mode="a")
        handler.setLevel(self.log_level)

        # Simple format for file (we'll write JSON manually)
        formatter = logging.Formatter("%(message)s")
        handler.setFormatter(formatter)

        self.logger.addHandler(handler)

    def _setup_console_handler(self):
        """Setup console handler with readable formatting"""
        handler = logging.StreamHandler()
        handler.setLevel(self.log_level)

        formatter = logging.Formatter(
            "%(asctime)s - %(name)s - %(levelname)s - %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )
        handler.setFormatter(formatter)

        self.logger.addHandler(handler)

    def log_auto_correction(
        self,
        original_project: str,
        corrected_project: str,
        confidence: float,
        evidence: list,
        context: Optional[Dict[str, Any]] = None,
    ):
        """
        Log an automatic project correction.

        Args:
            original_project: Original (incorrect) project
            corrected_project: Corrected project
            confidence: Detection confidence (0.0-1.0)
            evidence: List of evidence strings
            context: Optional additional context
        """
        log_entry = {
            "timestamp": datetime.now().isoformat(),
            "event": "auto_correction",
            "level": "INFO",
            "original_project": original_project,
            "corrected_project": corrected_project,
            "confidence": round(confidence, 3),
            "evidence": evidence[:5],  # Limit to top 5 evidence items
            "context": context or {},
        }

        # Write JSON to log file
        if self.log_file:
            self.logger.info(json.dumps(log_entry))

        # Also log to console if enabled
        if self.console_output:
            self.logger.info(
                f"Auto-correction: {original_project} → {corrected_project} "
                f"(confidence={confidence:.1%})"
            )

    def log_verification(
        self,
        project: str,
        confidence: float,
        action: str,
        mode: str,
        requires_confirmation: bool,
    ):
        """
        Log a verification decision.

        Args:
            project: Detected/verified project
            confidence: Detection confidence
            action: Action taken ("keep" or "change")
            mode: Verification mode used
            requires_confirmation: Whether confirmation was required
        """
        log_entry = {
            "timestamp": datetime.now().isoformat(),
            "event": "verification",
            "level": "INFO",
            "project": project,
            "confidence": round(confidence, 3),
            "action": action,
            "mode": mode,
            "requires_confirmation": requires_confirmation,
        }

        if self.log_file:
            self.logger.info(json.dumps(log_entry))

        if self.console_output:
            self.logger.info(
                f"Verification: project={project}, action={action}, mode={mode}"
            )

    def log_error(
        self,
        error_type: str,
        message: str,
        details: Optional[Dict[str, Any]] = None,
    ):
        """
        Log an error.

        Args:
            error_type: Type of error
            message: Error message
            details: Optional error details
        """
        log_entry = {
            "timestamp": datetime.now().isoformat(),
            "event": "error",
            "level": "ERROR",
            "error_type": error_type,
            "message": message,
            "details": details or {},
        }

        if self.log_file:
            self.logger.error(json.dumps(log_entry))

        if self.console_output:
            self.logger.error(f"Error: {error_type} - {message}")

    def log_debug(self, message: str, data: Optional[Dict[str, Any]] = None):
        """
        Log a debug message.

        Args:
            message: Debug message
            data: Optional debug data
        """
        log_entry = {
            "timestamp": datetime.now().isoformat(),
            "event": "debug",
            "level": "DEBUG",
            "message": message,
            "data": data or {},
        }

        if self.log_file:
            self.logger.debug(json.dumps(log_entry))

        if self.console_output:
            self.logger.debug(message)

    @staticmethod
    def get_default_log_path() -> Path:
        """
        Get default log file path.

        Returns:
            Path to default log file
        """
        # Use ~/.memoryguard/auto_corrections.log by default
        log_dir = Path.home() / ".memoryguard"
        return log_dir / "auto_corrections.log"

    @classmethod
    def from_config(cls, config: Dict[str, Any]) -> "MemoryGuardLogger":
        """
        Create logger from configuration dict.

        Args:
            config: Configuration dictionary

        Returns:
            MemoryGuardLogger instance
        """
        log_file = config.get("log_file")
        if log_file:
            # Expand ~ to home directory
            log_file = Path(log_file).expanduser()

        log_level = config.get("log_level", "INFO")
        console_output = config.get("log_to_console", False)

        return cls(
            log_file=log_file,
            log_level=log_level,
            console_output=console_output,
        )

    def __repr__(self):
        return (
            f"MemoryGuardLogger(log_file={self.log_file}, "
            f"level={logging.getLevelName(self.log_level)})"
        )
