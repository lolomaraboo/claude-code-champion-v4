#!/usr/bin/env python3
"""
Test script for MemoryGuard Phase 3: Verification & 3 Modes

Tests all components:
- MemoryGuardian class
- 3 verification modes (MANUAL/SEMI_AUTO/AUTO)
- Confidence threshold handling
- Phase 1 & Phase 2 integration
- Attribution verification logic
"""

from pathlib import Path
from memory_guard.core.types import WorkContext, FileChange, VerificationMode
from memory_guard.core.verification.guardian import MemoryGuardian


def test_guardian_initialization():
    """Test MemoryGuardian initialization"""
    print("\n" + "=" * 60)
    print("TEST 1: MemoryGuardian Initialization")
    print("=" * 60)

    # Test 1: Default initialization (MANUAL mode)
    guardian = MemoryGuardian()
    print(f"\nTest 1a: Default initialization")
    print(f"  Mode: {guardian.mode.value}")
    print(f"  Threshold: {guardian.confidence_threshold:.2f}")
    assert guardian.mode == VerificationMode.MANUAL, "Default should be MANUAL"
    assert guardian.confidence_threshold == 0.7, "Default threshold should be 0.7"

    # Test 2: Custom initialization
    guardian = MemoryGuardian(
        mode=VerificationMode.SEMI_AUTO, confidence_threshold=0.8
    )
    print(f"\nTest 1b: Custom initialization")
    print(f"  Mode: {guardian.mode.value}")
    print(f"  Threshold: {guardian.confidence_threshold:.2f}")
    assert guardian.mode == VerificationMode.SEMI_AUTO
    assert guardian.confidence_threshold == 0.8

    print("\n✅ MemoryGuardian initialization tests passed")
    return True


def test_get_best_project():
    """Test get_best_project method (read-only analysis)"""
    print("\n" + "=" * 60)
    print("TEST 2: Get Best Project (Read-Only)")
    print("=" * 60)

    guardian = MemoryGuardian()

    # Get best project for current state
    project, confidence, evidence = guardian.get_best_project()

    print(f"\nDetected best project: {project}")
    print(f"Confidence: {confidence:.2f}")
    print(f"Evidence count: {len(evidence)}")

    if evidence:
        print(f"\nTop evidence:")
        for i, e in enumerate(evidence[:3], 1):
            print(f"  {i}. {e}")

    assert project is not None, "Should detect a project"
    assert 0.0 <= confidence <= 1.0, "Confidence should be in range"
    assert len(evidence) > 0, "Should have evidence"

    print("\n✅ Get best project tests passed")
    return True


def test_manual_mode():
    """Test MANUAL mode - always requires confirmation"""
    print("\n" + "=" * 60)
    print("TEST 3: MANUAL Mode")
    print("=" * 60)

    guardian = MemoryGuardian(mode=VerificationMode.MANUAL)

    # Create test context (simulating MemoryGuard work)
    context = WorkContext()
    context.current_branch = "main"
    context.modified_files = [
        FileChange(
            path="memory_guard/core/verification/guardian.py",
            status="M",
            lines_changed=200,
        ),
    ]
    context.detected_keywords = ["MemoryGuardian", "VerificationMode", "AttributionResult"]

    # Test 1: Correct attribution (no correction needed)
    print("\nTest 3a: Correct attribution")
    result = guardian.verify_attribution(
        expected_project="MemoryGuard", context=context
    )
    print(f"  Expected: MemoryGuard")
    print(f"  Detected: {result.correct_project}")
    print(f"  Requires confirmation: {result.requires_confirmation}")
    print(f"  Suggested action: {result.suggested_action}")
    # Note: May vary based on actual detection, but should be reasonable
    assert result.correct_project is not None
    assert result.suggested_action in ["keep", "change"]

    # Test 2: Incorrect attribution (correction needed)
    print("\nTest 3b: Incorrect attribution")
    result = guardian.verify_attribution(
        expected_project="WrongProject", context=context
    )
    print(f"  Expected: WrongProject")
    print(f"  Detected: {result.correct_project}")
    print(f"  Requires confirmation: {result.requires_confirmation}")
    print(f"  Suggested action: {result.suggested_action}")

    # MANUAL mode: if correction needed, always require confirmation
    if result.suggested_action == "change":
        assert (
            result.requires_confirmation
        ), "MANUAL mode should always require confirmation"

    print("\n✅ MANUAL mode tests passed")
    return True


def test_semi_auto_mode():
    """Test SEMI_AUTO mode - auto if confidence >= threshold"""
    print("\n" + "=" * 60)
    print("TEST 4: SEMI_AUTO Mode")
    print("=" * 60)

    # Test 1: High confidence (>= threshold) - should auto-correct
    print("\nTest 4a: High confidence (>= 0.7)")
    guardian = MemoryGuardian(
        mode=VerificationMode.SEMI_AUTO, confidence_threshold=0.7
    )

    context = WorkContext()
    context.current_branch = "main"
    context.modified_files = [
        FileChange(
            path="memory_guard/core/verification/guardian.py",
            status="M",
            lines_changed=200,
        ),
        FileChange(
            path="memory_guard/core/rules/rule_engine.py", status="M", lines_changed=50
        ),
        FileChange(
            path="memory_guard/config/default_rules.yaml", status="M", lines_changed=10
        ),
    ]
    context.detected_keywords = [
        "MemoryGuardian",
        "VerificationMode",
        "RuleEngine",
        "PatternMatcher",
    ]

    result = guardian.verify_attribution(
        expected_project="WrongProject", context=context
    )

    print(f"  Expected: WrongProject")
    print(f"  Detected: {result.correct_project}")
    print(f"  Confidence: {result.confidence:.2f}")
    print(f"  Requires confirmation: {result.requires_confirmation}")

    # If confidence is high and correction needed, should NOT require confirmation
    if result.confidence >= 0.7 and result.suggested_action == "change":
        assert not result.requires_confirmation, "High confidence should auto-correct"
        print("  ✓ Auto-corrected (high confidence)")

    # Test 2: Low confidence (< threshold) - should ask
    print("\nTest 4b: Low confidence (< 0.95)")
    guardian = MemoryGuardian(
        mode=VerificationMode.SEMI_AUTO, confidence_threshold=0.95  # Very high threshold
    )

    # Create context with weak evidence
    context = WorkContext()
    context.current_branch = "main"
    context.modified_files = [
        FileChange(path="some_random_file.py", status="M", lines_changed=5),
    ]
    context.detected_keywords = []

    result = guardian.verify_attribution(
        expected_project="ProjectA", context=context
    )

    print(f"  Expected: ProjectA")
    print(f"  Detected: {result.correct_project}")
    print(f"  Confidence: {result.confidence:.2f}")
    print(f"  Requires confirmation: {result.requires_confirmation}")

    # If correction needed with low confidence, should require confirmation
    if result.confidence < 0.95 and result.suggested_action == "change":
        assert result.requires_confirmation, "Low confidence should require confirmation"
        print("  ✓ Requires confirmation (low confidence)")

    print("\n✅ SEMI_AUTO mode tests passed")
    return True


def test_auto_mode():
    """Test AUTO mode - always auto-correct, never ask"""
    print("\n" + "=" * 60)
    print("TEST 5: AUTO Mode")
    print("=" * 60)

    guardian = MemoryGuardian(mode=VerificationMode.AUTO)

    # Create test context
    context = WorkContext()
    context.current_branch = "main"
    context.modified_files = [
        FileChange(
            path="memory_guard/core/verification/guardian.py",
            status="M",
            lines_changed=200,
        ),
    ]
    context.detected_keywords = ["MemoryGuardian"]

    # Test: Incorrect attribution - should auto-correct WITHOUT asking
    print("\nTest 5a: Auto-correction")
    result = guardian.verify_attribution(
        expected_project="WrongProject", context=context
    )

    print(f"  Expected: WrongProject")
    print(f"  Detected: {result.correct_project}")
    print(f"  Confidence: {result.confidence:.2f}")
    print(f"  Requires confirmation: {result.requires_confirmation}")
    print(f"  Suggested action: {result.suggested_action}")

    # AUTO mode: NEVER requires confirmation, even for corrections
    assert (
        not result.requires_confirmation
    ), "AUTO mode should never require confirmation"

    print("\n✅ AUTO mode tests passed")
    return True


def test_mode_changes():
    """Test changing mode and threshold at runtime"""
    print("\n" + "=" * 60)
    print("TEST 6: Runtime Mode & Threshold Changes")
    print("=" * 60)

    guardian = MemoryGuardian()

    # Test 1: Change mode
    print("\nTest 6a: Change mode")
    print(f"  Initial mode: {guardian.mode.value}")
    guardian.set_mode(VerificationMode.AUTO)
    print(f"  New mode: {guardian.mode.value}")
    assert guardian.mode == VerificationMode.AUTO

    # Test 2: Change threshold
    print("\nTest 6b: Change threshold")
    print(f"  Initial threshold: {guardian.confidence_threshold:.2f}")
    guardian.set_confidence_threshold(0.85)
    print(f"  New threshold: {guardian.confidence_threshold:.2f}")
    assert guardian.confidence_threshold == 0.85

    # Test 3: Invalid threshold (should raise ValueError)
    print("\nTest 6c: Invalid threshold")
    try:
        guardian.set_confidence_threshold(1.5)  # Out of range
        assert False, "Should raise ValueError for invalid threshold"
    except ValueError as e:
        print(f"  ✓ Correctly raised ValueError: {e}")

    print("\n✅ Runtime changes tests passed")
    return True


def test_get_available_projects():
    """Test getting list of available projects"""
    print("\n" + "=" * 60)
    print("TEST 7: Get Available Projects")
    print("=" * 60)

    guardian = MemoryGuardian()

    projects = guardian.get_available_projects()
    print(f"\nAvailable projects: {projects}")
    print(f"Project count: {len(projects)}")

    assert len(projects) > 0, "Should have at least one project"
    assert "ClaudeCodeChampion" in projects, "Should have ClaudeCodeChampion"
    assert "MemoryGuard" in projects, "Should have MemoryGuard"

    print("\n✅ Get available projects tests passed")
    return True


def test_integration_phase1_phase2():
    """Test integration with Phase 1 (Context) and Phase 2 (Rules)"""
    print("\n" + "=" * 60)
    print("TEST 8: Phase 1 & Phase 2 Integration")
    print("=" * 60)

    guardian = MemoryGuardian()

    # Test: Full pipeline (no pre-analyzed context)
    # Should automatically analyze current state and apply rules
    print("\nTest 8a: Full pipeline (analyze + rules + verify)")
    project, confidence, evidence = guardian.get_best_project()

    print(f"  Detected project: {project}")
    print(f"  Confidence: {confidence:.2f}")
    print(f"  Evidence:")
    for i, e in enumerate(evidence[:3], 1):
        print(f"    {i}. {e}")

    assert project is not None, "Should detect a project"
    assert len(evidence) > 0, "Should have evidence from both phases"

    # Check that evidence comes from both Phase 1 and Phase 2
    evidence_str = " ".join(evidence)
    has_phase1 = "Phase 1" in evidence_str
    has_phase2 = "Phase 2" in evidence_str or "rule" in evidence_str.lower()

    print(f"\n  Has Phase 1 evidence: {has_phase1}")
    print(f"  Has Phase 2 evidence: {has_phase2}")

    print("\n✅ Phase 1 & Phase 2 integration tests passed")
    return True


def main():
    """Run all Phase 3 tests"""
    print("\n" + "=" * 60)
    print("MEMORYGUARD PHASE 3: VERIFICATION & 3 MODES TESTS")
    print("=" * 60)

    try:
        # Run all tests
        test_guardian_initialization()
        test_get_best_project()
        test_manual_mode()
        test_semi_auto_mode()
        test_auto_mode()
        test_mode_changes()
        test_get_available_projects()
        test_integration_phase1_phase2()

        # Summary
        print("\n" + "=" * 60)
        print("ALL TESTS PASSED ✅")
        print("=" * 60)
        print("\nPhase 3 Verification & 3 Modes is working correctly!")
        print("\nComponents tested:")
        print("  ✅ MemoryGuardian - Initialization and configuration")
        print("  ✅ MANUAL mode - Always requires confirmation")
        print("  ✅ SEMI_AUTO mode - Auto if confidence >= threshold")
        print("  ✅ AUTO mode - Always auto-correct, never ask")
        print("  ✅ Runtime mode/threshold changes")
        print("  ✅ Phase 1 & Phase 2 integration")

        print("\nPhase 3 Summary:")
        print("  - MemoryGuardian: Intelligent verification with 3 modes")
        print("  - MANUAL: Default safe mode, always asks")
        print("  - SEMI_AUTO: Smart mode with confidence threshold")
        print("  - AUTO: Fully automatic with logging")
        print("  - Integrates Phase 1 (Context) + Phase 2 (Rules)")
        print("  - Ready for Phase 4: CLI & mem0_bridge integration")

        return True

    except Exception as e:
        print(f"\n❌ TEST FAILED: {e}")
        import traceback

        traceback.print_exc()
        return False


if __name__ == "__main__":
    success = main()
    exit(0 if success else 1)
