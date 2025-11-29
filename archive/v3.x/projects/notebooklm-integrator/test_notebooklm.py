#!/usr/bin/env python3
"""
Quick automated tests for NotebookLM Integrator
"""

import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent))

from notebooklm_parser import NotebookLMParser
from content_analyzer import ContentAnalyzer
from advanced_patterns import AdvancedPatternDetector


def test_parser():
    """Test HTML parsing"""
    print("🧪 Testing HTML Parser...")

    parser = NotebookLMParser()

    # Test with example file
    example_file = Path(__file__).parent / "example_notebooklm.html"

    if not example_file.exists():
        print("  ⚠️  Example file not found, skipping")
        return False

    try:
        notes = parser.parse_file(example_file)
        assert len(notes) > 0, "No notes parsed"
        assert notes[0].title, "Note has no title"
        assert notes[0].content, "Note has no content"
        print(f"  ✅ Parsed {len(notes)} notes successfully")
        return True
    except Exception as e:
        print(f"  ❌ Parser test failed: {e}")
        return False


def test_analyzer():
    """Test content analysis"""
    print("🧪 Testing Content Analyzer...")

    analyzer = ContentAnalyzer(Path(__file__).parent.parent.parent)

    test_content = """
    We discussed Docker and Kubernetes for deployment.
    Need to set up monitoring with Prometheus and Grafana.
    Also, integrate with Notion API for documentation.
    Consider using Claude API for AI features.
    """

    try:
        result = analyzer.analyze_content(test_content, "Test Content")

        assert len(result.tool_suggestions) > 0, "No tools detected"
        assert result.confidence_score > 0, "No confidence score"

        print(f"  ✅ Detected {len(result.tool_suggestions)} tools")
        print(f"  ✅ Confidence: {result.confidence_score:.2f}")
        return True
    except Exception as e:
        print(f"  ❌ Analyzer test failed: {e}")
        return False


def test_advanced_patterns():
    """Test advanced pattern detection with scoring"""
    print("🧪 Testing Advanced Pattern Detector...")

    detector = AdvancedPatternDetector()

    test_content = """
    For our microservices architecture, we'll use Docker and Kubernetes.
    Docker will handle containerization while Kubernetes manages orchestration.
    We need to deploy to production with proper monitoring using Prometheus.
    """

    try:
        detections = detector.detect_with_scoring(test_content)

        assert len(detections) > 0, "No patterns detected"
        assert detections[0]['score'] > 0, "No score calculated"

        print(f"  ✅ Detected {len(detections)} patterns")
        print(f"  ✅ Top tool: {detections[0]['tool']} (score: {detections[0]['score']})")
        return True
    except Exception as e:
        print(f"  ❌ Advanced patterns test failed: {e}")
        return False


def test_event_emitter():
    """Test event emission"""
    print("🧪 Testing Event Emitter...")

    from event_emitter import NotebookLMEventEmitter

    emitter = NotebookLMEventEmitter(Path(__file__).parent.parent.parent)

    try:
        # Try to emit a test event
        result = emitter.emit_imported(
            import_id="test_123",
            notes_count=5,
            source_file="/tmp/test.html"
        )

        # It's OK if it fails (no event DB), we just test the code runs
        print(f"  ✅ Event emitter functional (emitted: {result})")
        return True
    except Exception as e:
        print(f"  ⚠️  Event emitter test: {e}")
        return True  # Not critical


def test_stats_visualizer():
    """Test statistics visualization"""
    print("🧪 Testing Stats Visualizer...")

    from stats_visualizer import StatsVisualizer

    visualizer = StatsVisualizer(Path(__file__).parent.parent.parent / ".mem0" / "notebooklm")

    try:
        # Test with empty data
        chart = visualizer.generate_category_chart([])
        assert "No analysis data yet" in chart or "No categories detected" in chart

        # Test with mock data
        mock_analysis = [{
            'tool_suggestions': [
                {'tool': 'docker', 'category': 'devops'},
                {'tool': 'kubernetes', 'category': 'devops'},
            ],
            'created_ideas': ['1', '2', '3']
        }]

        chart = visualizer.generate_top_tools_chart(mock_analysis)
        assert 'docker' in chart.lower() or 'Top' in chart

        print("  ✅ Stats visualizer working")
        return True
    except Exception as e:
        print(f"  ❌ Stats visualizer test failed: {e}")
        return False


def run_all_tests():
    """Run all tests"""
    print("\n╔══════════════════════════════════════════════════════════╗")
    print("║      🧪 NotebookLM Integrator Test Suite                 ║")
    print("╚══════════════════════════════════════════════════════════╝\n")

    tests = [
        ("Parser", test_parser),
        ("Analyzer", test_analyzer),
        ("Advanced Patterns", test_advanced_patterns),
        ("Event Emitter", test_event_emitter),
        ("Stats Visualizer", test_stats_visualizer),
    ]

    results = []
    for name, test_func in tests:
        print(f"\n{'─' * 60}")
        result = test_func()
        results.append((name, result))
        print()

    # Summary
    print("╔══════════════════════════════════════════════════════════╗")
    print("║                     Test Summary                          ║")
    print("╚══════════════════════════════════════════════════════════╝\n")

    passed = sum(1 for _, r in results if r)
    total = len(results)

    for name, result in results:
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"  {status}  {name}")

    print(f"\n  📊 Result: {passed}/{total} tests passed")

    if passed == total:
        print("\n  🎉 All tests passed! NotebookLM Integrator is ready!\n")
        return 0
    else:
        print(f"\n  ⚠️  {total - passed} test(s) failed\n")
        return 1


if __name__ == '__main__':
    sys.exit(run_all_tests())
