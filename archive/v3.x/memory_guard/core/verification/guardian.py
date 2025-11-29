"""
Memory Guardian - Verification & Attribution Correction

Implements 3 verification modes:
- MANUAL: Always ask for confirmation
- SEMI_AUTO: Auto-correct if confidence >= threshold, else ask
- AUTO: Automatic correction with silent logging

Integrates Phase 1 (Context Analysis) and Phase 2 (Rules Engine)
to provide intelligent project attribution verification.
"""

from pathlib import Path
from typing import Optional, Tuple, List
import logging

from memory_guard.core.types import WorkContext, AttributionResult, VerificationMode
from memory_guard.core.analyzers.work_context import WorkContextAnalyzer
from memory_guard.core.rules.rule_engine import RuleEngine


class MemoryGuardian:
    """
    Memory Attribution Guardian.

    Verifies and corrects project attribution for work sessions
    using intelligent analysis and configurable verification modes.

    Process:
    1. Analyze work context (Phase 1)
    2. Apply attribution rules (Phase 2)
    3. Determine final project based on mode and confidence
    4. Return AttributionResult with decision
    """

    def __init__(
        self,
        mode: VerificationMode = VerificationMode.MANUAL,
        confidence_threshold: float = 0.7,
        rules_config_path: Optional[Path] = None,
    ):
        """
        Initialize Memory Guardian.

        Args:
            mode: Verification mode (MANUAL/SEMI_AUTO/AUTO)
            confidence_threshold: Minimum confidence for auto-correction (0.0-1.0)
                                Used in SEMI_AUTO mode
            rules_config_path: Path to attribution rules YAML
                             If None, uses default rules
        """
        self.mode = mode
        self.confidence_threshold = confidence_threshold

        # Initialize analyzers
        self.context_analyzer = WorkContextAnalyzer()
        self.rule_engine = RuleEngine(config_path=rules_config_path)

        # Set up logging
        self.logger = logging.getLogger(__name__)

    def verify_attribution(
        self,
        expected_project: Optional[str] = None,
        context: Optional[WorkContext] = None,
    ) -> AttributionResult:
        """
        Verify project attribution for current work session.

        Args:
            expected_project: The project that memory will be attributed to
                            (e.g., from mem0_bridge current project)
            context: Pre-analyzed WorkContext (if None, analyzes current state)

        Returns:
            AttributionResult with verification decision
        """
        # Step 1: Analyze context if not provided
        if context is None:
            context = self.context_analyzer.analyze()

        # Step 2: Merge Phase 1 and Phase 2 results
        detected_project, confidence, evidence = self.rule_engine.merge_with_phase1(
            context
        )

        # Step 3: Determine if correction is needed
        needs_correction = (
            expected_project is not None
            and detected_project is not None
            and expected_project != detected_project
        )

        # Step 4: Decide action based on mode and confidence
        if not needs_correction:
            # No correction needed - attribution is correct
            return AttributionResult(
                correct_project=expected_project or detected_project,
                confidence=confidence,
                requires_confirmation=False,
                suggested_action="keep",
                evidence=evidence,
                original_project=expected_project,
            )

        # Correction is needed
        return self._handle_correction(
            expected_project=expected_project,
            detected_project=detected_project,
            confidence=confidence,
            evidence=evidence,
            context=context,
        )

    def _handle_correction(
        self,
        expected_project: str,
        detected_project: str,
        confidence: float,
        evidence: List[str],
        context: WorkContext,
    ) -> AttributionResult:
        """
        Handle project attribution correction based on verification mode.

        Args:
            expected_project: Current project (incorrect)
            detected_project: Detected correct project
            confidence: Detection confidence (0.0-1.0)
            evidence: Evidence supporting detection
            context: Work context

        Returns:
            AttributionResult with correction decision
        """
        # MANUAL mode: Always require confirmation
        if self.mode == VerificationMode.MANUAL:
            self.logger.info(
                f"MANUAL mode: Requesting confirmation to change {expected_project} → {detected_project}"
            )
            return AttributionResult(
                correct_project=detected_project,
                confidence=confidence,
                requires_confirmation=True,
                suggested_action="change",
                evidence=evidence,
                original_project=expected_project,
            )

        # SEMI_AUTO mode: Auto-correct if confidence >= threshold
        elif self.mode == VerificationMode.SEMI_AUTO:
            if confidence >= self.confidence_threshold:
                # High confidence: auto-correct
                self.logger.info(
                    f"SEMI_AUTO: Auto-correcting {expected_project} → {detected_project} "
                    f"(confidence={confidence:.2f} >= {self.confidence_threshold})"
                )
                return AttributionResult(
                    correct_project=detected_project,
                    confidence=confidence,
                    requires_confirmation=False,
                    suggested_action="change",
                    evidence=evidence,
                    original_project=expected_project,
                )
            else:
                # Low confidence: ask for confirmation
                self.logger.info(
                    f"SEMI_AUTO: Requesting confirmation for {expected_project} → {detected_project} "
                    f"(confidence={confidence:.2f} < {self.confidence_threshold})"
                )
                return AttributionResult(
                    correct_project=detected_project,
                    confidence=confidence,
                    requires_confirmation=True,
                    suggested_action="change",
                    evidence=evidence,
                    original_project=expected_project,
                )

        # AUTO mode: Always auto-correct, log only
        else:  # VerificationMode.AUTO
            self.logger.info(
                f"AUTO: Silent correction {expected_project} → {detected_project} "
                f"(confidence={confidence:.2f})"
            )
            return AttributionResult(
                correct_project=detected_project,
                confidence=confidence,
                requires_confirmation=False,
                suggested_action="change",
                evidence=evidence,
                original_project=expected_project,
            )

    def verify_and_prompt(
        self, expected_project: Optional[str] = None
    ) -> Tuple[str, bool]:
        """
        Verify attribution and prompt user if needed.

        Convenience method that:
        1. Verifies attribution
        2. Prompts user if requires_confirmation=True
        3. Returns final decision

        Args:
            expected_project: Current project to verify

        Returns:
            Tuple of (final_project, was_corrected)
        """
        result = self.verify_attribution(expected_project=expected_project)

        # If no confirmation needed, return result directly
        if not result.requires_confirmation:
            was_corrected = result.suggested_action == "change"
            return (result.correct_project, was_corrected)

        # Prompt user for confirmation
        print("\n" + "=" * 60)
        print("MEMORY ATTRIBUTION VERIFICATION")
        print("=" * 60)
        print(f"\nCurrent project: {result.original_project}")
        print(f"Detected project: {result.correct_project}")
        print(f"Confidence: {result.confidence:.1%}")

        if result.evidence:
            print("\nEvidence:")
            for i, e in enumerate(result.evidence[:5], 1):
                print(f"  {i}. {e}")

        print("\nSuggested action: Change project attribution")
        print(f"  {result.original_project} → {result.correct_project}")

        # Ask for confirmation
        while True:
            response = input("\nAccept suggested change? [Y/n]: ").strip().lower()

            if response in ["y", "yes", ""]:
                print(f"✓ Changed project to: {result.correct_project}")
                return (result.correct_project, True)
            elif response in ["n", "no"]:
                print(f"✓ Keeping current project: {result.original_project}")
                return (result.original_project, False)
            else:
                print("Please answer 'y' or 'n'")

    def get_best_project(
        self, context: Optional[WorkContext] = None
    ) -> Tuple[Optional[str], float, List[str]]:
        """
        Get best project match without verification.

        Useful for:
        - Initial project detection (no expected project yet)
        - Read-only analysis
        - Testing

        Args:
            context: Pre-analyzed WorkContext (if None, analyzes current state)

        Returns:
            Tuple of (project_id, confidence, evidence)
        """
        if context is None:
            context = self.context_analyzer.analyze()

        return self.rule_engine.merge_with_phase1(context)

    def set_mode(self, mode: VerificationMode):
        """
        Change verification mode at runtime.

        Args:
            mode: New verification mode
        """
        self.logger.info(f"Verification mode changed: {self.mode} → {mode}")
        self.mode = mode

    def set_confidence_threshold(self, threshold: float):
        """
        Change confidence threshold for SEMI_AUTO mode.

        Args:
            threshold: New confidence threshold (0.0-1.0)
        """
        if not 0.0 <= threshold <= 1.0:
            raise ValueError("Confidence threshold must be between 0.0 and 1.0")

        self.logger.info(
            f"Confidence threshold changed: {self.confidence_threshold} → {threshold}"
        )
        self.confidence_threshold = threshold

    def get_available_projects(self) -> List[str]:
        """
        Get list of projects with attribution rules.

        Returns:
            List of project IDs
        """
        return self.rule_engine.list_projects()

    def __repr__(self):
        return (
            f"MemoryGuardian(mode={self.mode.value}, "
            f"threshold={self.confidence_threshold:.2f})"
        )
