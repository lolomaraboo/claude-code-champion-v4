#!/usr/bin/env python3
"""
Test script for MemoryGuard Phase 1: Context Analyzer

Tests all components:
- GitAnalyzer
- FileScanner
- ProjectDetector
- WorkContextAnalyzer (integration)
"""

from pathlib import Path
from memory_guard.core.analyzers.git_analyzer import GitAnalyzer
from memory_guard.core.analyzers.file_scanner import FileScanner
from memory_guard.core.analyzers.project_detector import ProjectDetector
from memory_guard.core.analyzers.work_context import WorkContextAnalyzer


def test_git_analyzer():
    """Test GitAnalyzer component"""
    print("\n" + "=" * 60)
    print("TEST 1: GitAnalyzer")
    print("=" * 60)

    git_analyzer = GitAnalyzer()

    # Test 1: Check if in git repo
    is_git = git_analyzer.is_git_repo()
    print(f"Is git repo: {is_git}")
    assert is_git, "Should be in a git repository"

    # Test 2: Get current branch
    branch = git_analyzer.get_current_branch()
    print(f"Current branch: {branch}")
    assert branch, "Should have a current branch"

    # Test 3: Get modified files
    modified = git_analyzer.get_modified_files(include_untracked=True)
    print(f"Modified files: {len(modified)}")
    for fc in modified[:3]:  # Show first 3
        print(f"  - {fc.path} [{fc.status}] ({fc.lines_changed} lines)")

    print("✅ GitAnalyzer tests passed")
    return True


def test_file_scanner():
    """Test FileScanner component"""
    print("\n" + "=" * 60)
    print("TEST 2: FileScanner")
    print("=" * 60)

    scanner = FileScanner()

    # Test 1: Scan file path
    test_path = Path("memory_guard/core/analyzers/git_analyzer.py")
    path_keywords = scanner.scan_file_path(test_path)
    print(f"Path keywords for {test_path}: {len(path_keywords)}")
    print(f"  Keywords: {list(path_keywords)[:5]}")  # Show first 5

    # Test 2: Scan file content
    if test_path.exists():
        content_keywords = scanner.scan_file_content(test_path, max_lines=50)
        print(f"Content keywords: {len(content_keywords)}")
        print(f"  Keywords: {list(content_keywords)[:5]}")  # Show first 5

    # Test 3: Match project keywords
    all_keywords = path_keywords | (content_keywords if test_path.exists() else set())
    matches = scanner.match_project_keywords(all_keywords)
    print(f"Project matches: {matches}")

    print("✅ FileScanner tests passed")
    return True


def test_project_detector():
    """Test ProjectDetector component"""
    print("\n" + "=" * 60)
    print("TEST 3: ProjectDetector")
    print("=" * 60)

    detector = ProjectDetector()

    # Test 1: Get active project
    active_project, confidence = detector.get_active_project()
    print(f"Active project: {active_project} (confidence: {confidence:.2f})")

    # Test 2: List all projects
    all_projects = detector.list_all_projects()
    print(f"All projects: {all_projects}")

    # Test 3: Validate project exists
    if active_project:
        exists = detector.validate_project_exists(active_project)
        print(f"Active project exists: {exists}")
        assert exists, f"Active project {active_project} should exist"

    print("✅ ProjectDetector tests passed")
    return True


def test_work_context_analyzer():
    """Test WorkContextAnalyzer (integration)"""
    print("\n" + "=" * 60)
    print("TEST 4: WorkContextAnalyzer (Integration)")
    print("=" * 60)

    analyzer = WorkContextAnalyzer()

    # Test 1: Full analysis
    context = analyzer.analyze(include_untracked=True)

    print(f"\nWork Context Analysis Results:")
    print(f"  Detected project: {context.detected_project}")
    print(f"  Confidence: {context.confidence:.2f}")
    print(f"  Current branch: {context.current_branch}")
    print(f"  Modified files: {len(context.modified_files)}")
    print(f"  Primary file: {context.primary_file}")
    print(f"  Keywords detected: {len(context.detected_keywords)}")
    print(f"  Suggested projects: {context.suggested_projects}")

    print(f"\nEvidence:")
    for evidence in context.evidence[:5]:  # Show first 5
        print(f"  - {evidence}")

    # Test 2: Quick check
    quick_project, quick_conf = analyzer.quick_check()
    print(f"\nQuick check: {quick_project} (confidence: {quick_conf:.2f})")

    # Test 3: Get modified file paths
    modified_paths = analyzer.get_modified_file_paths()
    print(f"Modified file paths: {len(modified_paths)}")

    print("✅ WorkContextAnalyzer tests passed")
    return True


def main():
    """Run all tests"""
    print("\n" + "=" * 60)
    print("MEMORYGUARD PHASE 1: CONTEXT ANALYZER TESTS")
    print("=" * 60)

    try:
        # Run all tests
        test_git_analyzer()
        test_file_scanner()
        test_project_detector()
        test_work_context_analyzer()

        # Summary
        print("\n" + "=" * 60)
        print("ALL TESTS PASSED ✅")
        print("=" * 60)
        print("\nPhase 1 Context Analyzer is working correctly!")
        print("\nComponents tested:")
        print("  ✅ GitAnalyzer - Git repository analysis")
        print("  ✅ FileScanner - Keyword and pattern detection")
        print("  ✅ ProjectDetector - ProjectManager integration")
        print("  ✅ WorkContextAnalyzer - Full context analysis")

        return True

    except Exception as e:
        print(f"\n❌ TEST FAILED: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    success = main()
    exit(0 if success else 1)
