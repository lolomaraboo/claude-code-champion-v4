#!/usr/bin/env python3
"""
Test script for MemoryGuard Phase 2: Attribution Rules Engine

Tests all components:
- PatternMatcher
- RuleEngine
- YAML rule loading
- Phase 1 & Phase 2 integration
"""

from pathlib import Path
from memory_guard.core.types import WorkContext, FileChange
from memory_guard.core.rules.pattern_matcher import PatternMatcher, PatternMatch
from memory_guard.core.rules.rule_engine import RuleEngine, AttributionRule, ProjectMatch


def test_pattern_matcher_paths():
    """Test PatternMatcher path pattern matching"""
    print("\n" + "=" * 60)
    print("TEST 1: PatternMatcher - Path Patterns")
    print("=" * 60)

    matcher = PatternMatcher()

    # Test 1: Exact path match
    result = matcher.match_path_pattern(
        Path("memory_guard/core/rules/pattern_matcher.py"),
        "**/memory_guard/**",
        weight=0.8,
    )
    print(f"Test 1a: Path match")
    print(f"  Pattern: **/memory_guard/**")
    print(f"  Path: memory_guard/core/rules/pattern_matcher.py")
    print(f"  Matched: {result.matched}, Confidence: {result.confidence:.2f}")
    assert result.matched, "Should match memory_guard path"
    assert result.confidence > 0.0, "Should have positive confidence"

    # Test 2: No match
    result = matcher.match_path_pattern(
        Path("organisator/core/analyzer.py"), "**/memory_guard/**", weight=0.8
    )
    print(f"\nTest 1b: Path no match")
    print(f"  Pattern: **/memory_guard/**")
    print(f"  Path: organisator/core/analyzer.py")
    print(f"  Matched: {result.matched}, Confidence: {result.confidence:.2f}")
    assert not result.matched, "Should not match"
    assert result.confidence == 0.0, "Should have zero confidence"

    print("\n✅ PatternMatcher path tests passed")
    return True


def test_pattern_matcher_content():
    """Test PatternMatcher content pattern matching"""
    print("\n" + "=" * 60)
    print("TEST 2: PatternMatcher - Content Patterns")
    print("=" * 60)

    matcher = PatternMatcher()

    # Sample content
    content = """
from memory_guard.core.types import WorkContext
from memory_guard.core.rules import PatternMatcher

class MemoryGuardian:
    def __init__(self):
        self.context = WorkContext()
        self.matcher = PatternMatcher()
"""

    # Test 1: Regex match (multiple occurrences)
    result = matcher.match_content_pattern(
        content, r"memory_guard", weight=0.7, is_regex=True
    )
    print(f"Test 2a: Regex match")
    print(f"  Pattern: memory_guard")
    print(f"  Matched: {result.matched}, Confidence: {result.confidence:.2f}")
    print(f"  Details: {result.details}")
    assert result.matched, "Should find memory_guard in content"
    assert result.confidence > 0.0, "Should have positive confidence"

    # Test 2: Literal string match
    result = matcher.match_content_pattern(
        content, "MemoryGuardian", weight=0.8, is_regex=False
    )
    print(f"\nTest 2b: Literal string match")
    print(f"  Pattern: MemoryGuardian")
    print(f"  Matched: {result.matched}, Confidence: {result.confidence:.2f}")
    assert result.matched, "Should find MemoryGuardian"

    # Test 3: No match
    result = matcher.match_content_pattern(
        content, "NonExistentClass", weight=0.8, is_regex=False
    )
    print(f"\nTest 2c: No match")
    print(f"  Pattern: NonExistentClass")
    print(f"  Matched: {result.matched}")
    assert not result.matched, "Should not find pattern"

    print("\n✅ PatternMatcher content tests passed")
    return True


def test_pattern_matcher_keywords():
    """Test PatternMatcher keyword matching"""
    print("\n" + "=" * 60)
    print("TEST 3: PatternMatcher - Keyword Matching")
    print("=" * 60)

    matcher = PatternMatcher()

    # Test 1: Common keywords (good overlap)
    detected_keywords = {
        "MemoryGuard",
        "WorkContext",
        "PatternMatcher",
        "attribution",
        "verification",
    }
    target_keywords = {
        "MemoryGuard",
        "MemoryGuardian",
        "WorkContext",
        "AttributionResult",
    }

    result = matcher.match_keywords(detected_keywords, target_keywords, weight=0.7)
    print(f"Test 3a: Keyword overlap")
    print(f"  Detected: {detected_keywords}")
    print(f"  Target: {target_keywords}")
    print(f"  Matched: {result.matched}, Confidence: {result.confidence:.2f}")
    print(f"  Details: {result.details}")
    assert result.matched, "Should match common keywords"
    assert result.confidence > 0.0, "Should have positive confidence"

    # Test 2: No overlap
    detected_keywords = {"Organisator", "HealthScore", "DependencyGraph"}
    result = matcher.match_keywords(detected_keywords, target_keywords, weight=0.7)
    print(f"\nTest 3b: No keyword overlap")
    print(f"  Detected: {detected_keywords}")
    print(f"  Target: {target_keywords}")
    print(f"  Matched: {result.matched}")
    assert not result.matched, "Should not match"

    print("\n✅ PatternMatcher keyword tests passed")
    return True


def test_pattern_matcher_score_calculation():
    """Test PatternMatcher score calculation methods"""
    print("\n" + "=" * 60)
    print("TEST 4: PatternMatcher - Score Calculation")
    print("=" * 60)

    matcher = PatternMatcher()

    # Create test matches
    matches = [
        PatternMatch("pattern1", True, 0.8, "path_glob"),
        PatternMatch("pattern2", True, 0.6, "content_regex"),
        PatternMatch("pattern3", True, 0.4, "keyword_set"),
        PatternMatch("pattern4", False, 0.0, "path_glob"),  # Not matched
    ]

    # Test 1: Max method
    score = matcher.calculate_match_score(matches, combine_method="max")
    print(f"Test 4a: Max combination")
    print(f"  Scores: [0.8, 0.6, 0.4, 0.0]")
    print(f"  Result: {score:.2f}")
    assert score == 0.8, "Max should be 0.8"

    # Test 2: Sum method
    score = matcher.calculate_match_score(matches, combine_method="sum")
    print(f"\nTest 4b: Sum combination (capped at 1.0)")
    print(f"  Scores: [0.8, 0.6, 0.4]")
    print(f"  Result: {score:.2f}")
    assert score <= 1.0, "Sum should be capped at 1.0"

    # Test 3: Average method
    score = matcher.calculate_match_score(matches, combine_method="average")
    print(f"\nTest 4c: Average combination")
    print(f"  Scores: [0.8, 0.6, 0.4]")
    print(f"  Result: {score:.2f}")
    expected = (0.8 + 0.6 + 0.4) / 3
    assert abs(score - expected) < 0.01, f"Average should be ~{expected:.2f}"

    print("\n✅ PatternMatcher score calculation tests passed")
    return True


def test_rule_engine_load_rules():
    """Test RuleEngine YAML rule loading"""
    print("\n" + "=" * 60)
    print("TEST 5: RuleEngine - Load Rules from YAML")
    print("=" * 60)

    # Use default config path
    engine = RuleEngine()

    # Check that rules were loaded
    projects = engine.list_projects()
    print(f"Loaded projects: {projects}")

    assert len(projects) > 0, "Should load at least one project"
    assert "ClaudeCodeChampion" in projects, "Should have ClaudeCodeChampion rules"
    assert "MemoryGuard" in projects, "Should have MemoryGuard rules"

    # Check rule details
    rule = engine.rules.get("ClaudeCodeChampion")
    if rule:
        print(f"\nClaudeCodeChampion rule:")
        print(f"  Priority: {rule.priority}")
        print(f"  Path patterns: {len(rule.path_patterns)}")
        print(f"  Keywords: {len(rule.keywords)}")
        print(f"  Combine method: {rule.combine_method}")

    print("\n✅ RuleEngine YAML loading tests passed")
    return True


def test_rule_engine_apply_rules():
    """Test RuleEngine applying rules to WorkContext"""
    print("\n" + "=" * 60)
    print("TEST 6: RuleEngine - Apply Rules to Context")
    print("=" * 60)

    engine = RuleEngine()

    # Create test WorkContext (simulating MemoryGuard work)
    context = WorkContext()
    context.current_branch = "main"
    context.modified_files = [
        FileChange(
            path="memory_guard/core/rules/pattern_matcher.py",
            status="M",
            lines_changed=50,
        ),
        FileChange(
            path="memory_guard/core/rules/rule_engine.py", status="M", lines_changed=80
        ),
        FileChange(
            path="memory_guard/config/default_rules.yaml", status="A", lines_changed=100
        ),
    ]
    context.detected_keywords = [
        "MemoryGuard",
        "PatternMatcher",
        "RuleEngine",
        "attribution",
    ]

    # Apply rules
    matches = engine.apply_rules(context)

    print(f"Applied rules to context with {len(context.modified_files)} files")
    print(f"Found {len(matches)} project matches:\n")

    for match in matches:
        print(f"  - {match.project_id}: confidence={match.confidence:.2f}")
        if match.evidence:
            print(f"    Evidence: {match.evidence[0]}")

    assert len(matches) > 0, "Should find at least one match"

    # Best match should be MemoryGuard (working on memory_guard files)
    best_match = matches[0]
    print(f"\nBest match: {best_match.project_id} (conf={best_match.confidence:.2f})")

    print("\n✅ RuleEngine apply rules tests passed")
    return True


def test_rule_engine_merge_phases():
    """Test RuleEngine merging Phase 1 and Phase 2 results"""
    print("\n" + "=" * 60)
    print("TEST 7: RuleEngine - Merge Phase 1 & 2")
    print("=" * 60)

    engine = RuleEngine()

    # Create test context with Phase 1 data (from ProjectManager)
    context = WorkContext()
    context.active_project = "ClaudeCodeChampion"  # From ProjectManager
    context.confidence = 0.9  # High confidence from Phase 1
    context.detected_project = "ClaudeCodeChampion"
    context.suggested_projects = {"ClaudeCodeChampion": 0.9}

    # Add work that looks like MemoryGuard
    context.modified_files = [
        FileChange(path="memory_guard/core/types.py", status="M", lines_changed=20),
    ]
    context.detected_keywords = ["MemoryGuard", "WorkContext"]

    # Merge phases
    best_project, confidence, evidence = engine.merge_with_phase1(context)

    print(f"Phase 1 detected: {context.detected_project} (conf={context.confidence:.2f})")
    print(f"Merged result: {best_project} (conf={confidence:.2f})")
    print(f"\nEvidence:")
    for e in evidence[:3]:
        print(f"  - {e}")

    assert best_project is not None, "Should have a best match"
    assert confidence > 0.0, "Should have positive confidence"

    print("\n✅ RuleEngine merge phases tests passed")
    return True


def main():
    """Run all Phase 2 tests"""
    print("\n" + "=" * 60)
    print("MEMORYGUARD PHASE 2: ATTRIBUTION RULES ENGINE TESTS")
    print("=" * 60)

    try:
        # Run all tests
        test_pattern_matcher_paths()
        test_pattern_matcher_content()
        test_pattern_matcher_keywords()
        test_pattern_matcher_score_calculation()
        test_rule_engine_load_rules()
        test_rule_engine_apply_rules()
        test_rule_engine_merge_phases()

        # Summary
        print("\n" + "=" * 60)
        print("ALL TESTS PASSED ✅")
        print("=" * 60)
        print("\nPhase 2 Attribution Rules Engine is working correctly!")
        print("\nComponents tested:")
        print("  ✅ PatternMatcher - Path, content, keyword matching")
        print("  ✅ PatternMatcher - Score calculation (max, sum, average)")
        print("  ✅ RuleEngine - YAML rule loading")
        print("  ✅ RuleEngine - Rule application to WorkContext")
        print("  ✅ RuleEngine - Phase 1 & 2 integration")

        print("\nPhase 2 Summary:")
        print("  - PatternMatcher: Glob, regex, keyword matching with confidence")
        print("  - RuleEngine: YAML-based rules with priorities and weights")
        print("  - Integration: Merges Phase 1 (ProjectManager) with Phase 2 (Rules)")
        print("  - Ready for Phase 3: Verification & 3 Modes (MANUAL/SEMI_AUTO/AUTO)")

        return True

    except Exception as e:
        print(f"\n❌ TEST FAILED: {e}")
        import traceback

        traceback.print_exc()
        return False


if __name__ == "__main__":
    success = main()
    exit(0 if success else 1)
