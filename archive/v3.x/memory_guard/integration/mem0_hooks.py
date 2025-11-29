"""
Mem0Bridge Integration Hooks for MemoryGuard

Provides pre-save hooks for automatic memory attribution verification.
Integrates with mem0_bridge to verify project attribution before saving memories.
"""

from typing import Optional, Dict, Any, Callable
from pathlib import Path
import logging

from memory_guard.core.verification.guardian import MemoryGuardian
from memory_guard.core.types import VerificationMode, AttributionResult
from memory_guard.core.config_manager import ConfigManager
from memory_guard.core.logging_manager import MemoryGuardLogger


class MemoryGuardHook:
    """
    Pre-save hook for mem0_bridge integration.

    Automatically verifies project attribution before saving memories
    to Mem0, with configurable verification modes.

    Usage:
        # Initialize hook
        hook = MemoryGuardHook()

        # Register with mem0_bridge
        bridge = Mem0Bridge(project_id="MyProject")
        bridge.register_pre_save_hook(hook.verify_before_save)

        # Now all memory saves are automatically verified
        bridge.add_memory(content="...", project_id="MyProject")
    """

    def __init__(
        self,
        mode: Optional[VerificationMode] = None,
        confidence_threshold: Optional[float] = None,
        config_path: Optional[Path] = None,
        auto_load_config: bool = True,
    ):
        """
        Initialize MemoryGuard hook.

        Args:
            mode: Verification mode (None = use config)
            confidence_threshold: Confidence threshold (None = use config)
            config_path: Path to .memoryguardrc (None = auto-discover)
            auto_load_config: Whether to automatically load config on init
        """
        self.config_manager = ConfigManager(config_path=config_path)

        # Load configuration
        if auto_load_config:
            config = self.config_manager.load_config()
        else:
            config = ConfigManager.DEFAULT_CONFIG

        # Override with explicit parameters
        self.mode = mode or VerificationMode(config.get("mode", "manual"))
        self.confidence_threshold = (
            confidence_threshold
            if confidence_threshold is not None
            else config.get("confidence_threshold", 0.7)
        )

        # Initialize guardian
        self.guardian = MemoryGuardian(
            mode=self.mode,
            confidence_threshold=self.confidence_threshold,
        )

        # Initialize logger (for AUTO mode)
        self.logger = MemoryGuardLogger.from_config(config)

        # Statistics
        self.stats = {
            "total_verifications": 0,
            "auto_corrections": 0,
            "manual_corrections": 0,
            "kept_original": 0,
        }

    def verify_before_save(
        self,
        content: str,
        project_id: str,
        memory_type: str = "context",
        tags: Optional[list] = None,
        **kwargs,
    ) -> Dict[str, Any]:
        """
        Pre-save hook function for mem0_bridge.

        Verifies project attribution before saving memory.

        Args:
            content: Memory content
            project_id: Current project ID (to be verified)
            memory_type: Type of memory
            tags: Optional tags
            **kwargs: Additional arguments

        Returns:
            Dict with:
                - approved: bool (whether to proceed with save)
                - project_id: str (potentially corrected project ID)
                - metadata: dict (additional metadata)
        """
        self.stats["total_verifications"] += 1

        try:
            # Run verification
            result = self.guardian.verify_attribution(expected_project=project_id)

            # Handle result based on mode
            if result.suggested_action == "keep":
                # No correction needed
                self.stats["kept_original"] += 1
                return {
                    "approved": True,
                    "project_id": project_id,
                    "metadata": {
                        "verified_by": "memoryguard",
                        "confidence": result.confidence,
                        "action": "keep",
                    },
                }

            # Correction suggested
            if result.requires_confirmation:
                # MANUAL or SEMI_AUTO with low confidence - ask user
                final_project, was_corrected = self.guardian.verify_and_prompt(
                    expected_project=project_id
                )

                if was_corrected:
                    self.stats["manual_corrections"] += 1
                    self.logger.log_auto_correction(
                        original_project=project_id,
                        corrected_project=final_project,
                        confidence=result.confidence,
                        evidence=result.evidence,
                        context={"user_confirmed": True},
                    )
                else:
                    self.stats["kept_original"] += 1

                return {
                    "approved": True,
                    "project_id": final_project,
                    "metadata": {
                        "verified_by": "memoryguard",
                        "confidence": result.confidence,
                        "action": "change" if was_corrected else "keep",
                        "user_confirmed": True,
                    },
                }
            else:
                # AUTO mode or SEMI_AUTO with high confidence - auto-correct
                self.stats["auto_corrections"] += 1
                self.logger.log_auto_correction(
                    original_project=project_id,
                    corrected_project=result.correct_project,
                    confidence=result.confidence,
                    evidence=result.evidence,
                    context={"mode": self.mode.value},
                )

                return {
                    "approved": True,
                    "project_id": result.correct_project,
                    "metadata": {
                        "verified_by": "memoryguard",
                        "confidence": result.confidence,
                        "action": "auto_corrected",
                        "original_project": project_id,
                    },
                }

        except Exception as e:
            # Log error but don't block save
            self.logger.log_error(
                error_type="verification_error",
                message=str(e),
                details={"project_id": project_id, "content_preview": content[:100]},
            )

            # Fallback: allow save with original project
            return {
                "approved": True,
                "project_id": project_id,
                "metadata": {
                    "verified_by": "memoryguard",
                    "error": str(e),
                    "action": "fallback",
                },
            }

    def get_stats(self) -> Dict[str, int]:
        """
        Get hook statistics.

        Returns:
            Dict with verification statistics
        """
        return self.stats.copy()

    def reset_stats(self):
        """Reset statistics counters"""
        self.stats = {
            "total_verifications": 0,
            "auto_corrections": 0,
            "manual_corrections": 0,
            "kept_original": 0,
        }

    def __repr__(self):
        return (
            f"MemoryGuardHook(mode={self.mode.value}, "
            f"threshold={self.confidence_threshold:.2f}, "
            f"verifications={self.stats['total_verifications']})"
        )


def install_hook(
    bridge_instance: Any,
    mode: Optional[VerificationMode] = None,
    config_path: Optional[Path] = None,
) -> MemoryGuardHook:
    """
    Convenience function to install MemoryGuard hook on a Mem0Bridge instance.

    Args:
        bridge_instance: Mem0Bridge instance
        mode: Verification mode (None = use config)
        config_path: Path to config file (None = auto-discover)

    Returns:
        MemoryGuardHook instance

    Example:
        bridge = Mem0Bridge(project_id="MyProject")
        hook = install_hook(bridge, mode=VerificationMode.SEMI_AUTO)
    """
    hook = MemoryGuardHook(mode=mode, config_path=config_path)

    # Register hook with bridge
    if hasattr(bridge_instance, "register_pre_save_hook"):
        bridge_instance.register_pre_save_hook(hook.verify_before_save)
    else:
        raise AttributeError(
            "Mem0Bridge instance does not support pre_save_hook. "
            "Please upgrade mem0_bridge to latest version."
        )

    return hook


def uninstall_hook(bridge_instance: Any):
    """
    Remove MemoryGuard hook from Mem0Bridge instance.

    Args:
        bridge_instance: Mem0Bridge instance
    """
    if hasattr(bridge_instance, "unregister_pre_save_hook"):
        bridge_instance.unregister_pre_save_hook()
    else:
        raise AttributeError(
            "Mem0Bridge instance does not support hook unregistration."
        )
