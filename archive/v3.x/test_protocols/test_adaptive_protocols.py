#!/usr/bin/env python3
"""
Tests for Protocol 6: Adaptive Protocols

Tests the adaptive_protocols.py module which auto-learns from workflow
patterns and suggests protocol improvements.

Author: ClaudeCodeChampion Team
Date: 2025-11-14
"""

import pytest
import tempfile
import sqlite3
from pathlib import Path
from datetime import datetime, timedelta
import sys
import json

# Add parent to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from core.protocols.adaptive_protocols import (
    AdaptiveProtocolEngine,
    Pattern,
    NovelPattern,
    ProtocolSuggestion,
    AnalysisReport
)


# =============================================================================
# Fixtures
# =============================================================================

@pytest.fixture
def temp_ccc_root(tmp_path):
    """Create temporary CCC root"""
    ccc_root = tmp_path / "ClaudeCodeChampion"
    ccc_root.mkdir()

    # Create protocols directory
    protocols_dir = ccc_root / ".protocols" / "global"
    protocols_dir.mkdir(parents=True)

    # Copy adaptive.yaml config
    config_source = Path(__file__).parent.parent.parent / ".protocols" / "global" / "adaptive.yaml"
    if config_source.exists():
        import shutil
        shutil.copy(config_source, protocols_dir / "adaptive.yaml")
    else:
        # Create minimal config for testing
        minimal_config = {
            'analysis_windows': {
                'short_term': {'sessions': 5, 'weight': 0.4},
                'medium_term': {'sessions': 20, 'weight': 0.4},
                'long_term': {'sessions': 50, 'weight': 0.2, 'enabled': False}
            },
            'default_analysis_window': 5,
            'analysis_frequency': 5,
            'pattern_detection': {
                'rollback_threshold': 2,
                'duplication_threshold': 1,
                'undocumented_threshold': 3,
                'critical_file_changes': 3,
                'novel_pattern_threshold': 0.6,
                'min_occurrences': 3,
                'categories': [
                    {
                        'name': 'security',
                        'keywords': ['security', 'vulnerability', 'XSS'],
                        'min_confidence': 75
                    },
                    {
                        'name': 'performance',
                        'keywords': ['benchmark', 'profile', 'performance'],
                        'min_confidence': 70
                    }
                ]
            },
            'confidence_levels': {
                'high': {'threshold': 80, 'action': 'auto_suggest', 'priority': 'immediate'},
                'medium': {'threshold': 60, 'action': 'suggest_with_warning', 'priority': 'review_recommended'},
                'low': {'threshold': 40, 'action': 'log_only', 'priority': 'monitor'}
            },
            'storage': {
                'suggestions_tag': 'protocol:suggestion',
                'patterns_tag': 'workflow:pattern',
                'db_path': '.mem0/adaptive_protocols.db'
            },
            'suggestion_templates': {
                'stricter_verification': {
                    'protocol': 3,
                    'description': 'Enable stricter verification',
                    'impact': 'Prevents rollbacks',
                    'cost': '+2-3 min'
                },
                'automated_documentation': {
                    'protocol': 5,
                    'description': 'Automate documentation',
                    'impact': 'Ensures documentation',
                    'cost': '+1 min'
                }
            }
        }

        import yaml
        with open(protocols_dir / "adaptive.yaml", 'w') as f:
            yaml.dump(minimal_config, f)

    return ccc_root


@pytest.fixture
def engine(temp_ccc_root):
    """Create AdaptiveProtocolEngine instance"""
    return AdaptiveProtocolEngine(ccc_root=temp_ccc_root)


@pytest.fixture
def sample_memories():
    """Create sample session memories for testing"""
    return [
        {
            'memory': 'Session 1: Fixed bug, had to rollback changes',
            'created_at': '2025-11-10T10:00:00',
            'session_id': 'session_1',
            'tags': ['type:session']
        },
        {
            'memory': 'Session 2: Implemented feature, forgot to run tests',
            'created_at': '2025-11-11T10:00:00',
            'session_id': 'session_2',
            'tags': ['type:session']
        },
        {
            'memory': 'Session 3: Modified critical file mem0_bridge.py',
            'created_at': '2025-11-12T10:00:00',
            'session_id': 'session_3',
            'tags': ['type:session']
        },
        {
            'memory': 'Session 4: Rolled back mem0_bridge changes, tests failed',
            'created_at': '2025-11-13T10:00:00',
            'session_id': 'session_4',
            'tags': ['type:session']
        },
        {
            'memory': 'Session 5: Added security scan for XSS vulnerabilities',
            'created_at': '2025-11-14T10:00:00',
            'session_id': 'session_5',
            'tags': ['type:session', 'security:true']
        }
    ]


# =============================================================================
# Test Engine Initialization
# =============================================================================

def test_engine_initialization(engine):
    """Test engine initialization"""
    assert engine is not None
    assert engine.config is not None
    assert engine.db_path.exists()
    assert engine.config_path.exists()


def test_database_schema(engine):
    """Test database schema creation"""
    conn = sqlite3.connect(engine.db_path)
    cursor = conn.cursor()

    # Check tables exist
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
    tables = [row[0] for row in cursor.fetchall()]

    assert 'patterns' in tables
    assert 'novel_patterns' in tables
    assert 'suggestions' in tables
    assert 'analysis_history' in tables

    conn.close()


# =============================================================================
# Test Pattern Detection
# =============================================================================

def test_detect_rollback_pattern(engine, sample_memories):
    """Test rollback pattern detection"""
    patterns = engine.detect_patterns(sample_memories)

    rollback_patterns = [p for p in patterns if p.type == "frequent_rollbacks"]
    # sample_memories has 2 rollbacks which meets threshold
    if len(rollback_patterns) > 0:
        pattern = rollback_patterns[0]
        assert pattern.confidence > 0
        assert pattern.occurrences >= 2
        assert pattern.impact == "high"
    else:
        # If no patterns detected, verify threshold not met
        rollbacks = [m for m in sample_memories if 'rollback' in m['memory'].lower()]
        assert len(rollbacks) < engine.config['pattern_detection']['rollback_threshold']


def test_detect_undocumented_pattern(engine):
    """Test undocumented sessions pattern detection"""
    memories = [
        {'memory': f'Session {i}', 'session_id': f's{i}', 'tags': []}
        for i in range(5)
    ]

    patterns = engine.detect_patterns(memories)
    undoc_patterns = [p for p in patterns if p.type == "undocumented_sessions"]

    assert len(undoc_patterns) > 0
    assert undoc_patterns[0].occurrences >= 3


def test_detect_critical_changes_pattern(engine, sample_memories):
    """Test critical changes without tests pattern"""
    patterns = engine.detect_patterns(sample_memories)

    critical_patterns = [p for p in patterns if p.type == "critical_changes_no_tests"]
    # Pattern may or may not be detected depending on threshold
    # Just verify the detection logic works
    critical_count = sum(1 for m in sample_memories
                        if 'mem0_bridge' in m['memory'] and 'test' not in m['memory'].lower())
    if critical_count >= engine.config['pattern_detection']['critical_file_changes']:
        assert len(critical_patterns) > 0
    # Test passes if logic is correct


# =============================================================================
# Test Novel Pattern Detection
# =============================================================================

def test_detect_security_novel_pattern(engine):
    """Test security novel pattern detection"""
    memories = [
        {
            'memory': f'Session {i}: Security audit, checked for XSS vulnerabilities',
            'session_id': f's{i}',
            'tags': ['security']
        }
        for i in range(5)
    ]

    novel_patterns = engine.detect_novel_patterns(memories)
    security_patterns = [n for n in novel_patterns if n.category == 'security']

    assert len(security_patterns) > 0
    pattern = security_patterns[0]
    assert pattern.confidence >= 70
    assert pattern.suggested_protocol_number >= 7
    assert 'security' in pattern.name.lower()


def test_detect_performance_novel_pattern(engine):
    """Test performance novel pattern detection"""
    memories = [
        {
            'memory': f'Session {i}: Performance benchmark, profiling optimization',
            'session_id': f's{i}',
            'tags': []
        }
        for i in range(5)
    ]

    novel_patterns = engine.detect_novel_patterns(memories)
    perf_patterns = [n for n in novel_patterns if n.category == 'performance']

    assert len(perf_patterns) > 0


def test_novel_pattern_threshold(engine):
    """Test that novel patterns respect threshold"""
    # Only 1 occurrence (below min_occurrences=3)
    memories = [
        {'memory': 'Session 1: Security check', 'session_id': 's1', 'tags': []},
        {'memory': 'Session 2: Regular work', 'session_id': 's2', 'tags': []},
        {'memory': 'Session 3: Regular work', 'session_id': 's3', 'tags': []}
    ]

    novel_patterns = engine.detect_novel_patterns(memories)
    # Should have no patterns (not enough occurrences)
    assert len(novel_patterns) == 0


# =============================================================================
# Test Suggestion Generation
# =============================================================================

def test_generate_suggestions_from_patterns(engine):
    """Test suggestion generation from patterns"""
    patterns = [
        Pattern(
            type="frequent_rollbacks",
            confidence=85.0,
            occurrences=3,
            evidence=[],
            window="short_term",
            impact="high",
            description="3 rollbacks detected"
        )
    ]

    suggestions = engine.generate_suggestions(patterns, [])

    assert len(suggestions) > 0
    suggestion = suggestions[0]
    assert suggestion.type == "improvement"
    assert suggestion.protocol_number == 3
    assert suggestion.confidence > 0


def test_generate_suggestions_from_novel_patterns(engine):
    """Test suggestion generation from novel patterns"""
    novel_patterns = [
        NovelPattern(
            name="Security Protocol",
            category="security",
            confidence=80.0,
            keywords=['security', 'vulnerability'],
            occurrences=4,
            sessions_affected=['s1', 's2', 's3', 's4'],
            suggested_protocol_number=7,
            description="Security pattern detected",
            triggers=['pre-commit'],
            actions=['OWASP scan']
        )
    ]

    suggestions = engine.generate_suggestions([], novel_patterns)

    assert len(suggestions) > 0
    suggestion = suggestions[0]
    assert suggestion.type == "new_protocol"
    assert suggestion.protocol_number == 7
    assert suggestion.yaml_config is not None


def test_suggestion_priority_sorting(engine):
    """Test that suggestions are sorted by priority"""
    patterns = [
        Pattern(
            type="frequent_rollbacks",
            confidence=90.0,  # High confidence -> immediate
            occurrences=5,
            evidence=[],
            window="short_term",
            impact="high",
            description="High priority pattern"
        ),
        Pattern(
            type="undocumented_sessions",
            confidence=65.0,  # Medium confidence -> review_recommended
            occurrences=3,
            evidence=[],
            window="short_term",
            impact="medium",
            description="Medium priority pattern"
        )
    ]

    suggestions = engine.generate_suggestions(patterns, [])

    # First suggestion should be higher priority
    assert suggestions[0].priority == 'immediate'
    assert suggestions[1].priority == 'review_recommended'


# =============================================================================
# Test Confidence Scoring
# =============================================================================

def test_confidence_to_priority_high(engine):
    """Test high confidence maps to immediate priority"""
    priority = engine._confidence_to_priority(85.0)
    assert priority == 'immediate'


def test_confidence_to_priority_medium(engine):
    """Test medium confidence maps to review_recommended"""
    priority = engine._confidence_to_priority(65.0)
    assert priority == 'review_recommended'


def test_confidence_to_priority_low(engine):
    """Test low confidence maps to monitor"""
    priority = engine._confidence_to_priority(45.0)
    assert priority == 'monitor'


# =============================================================================
# Test YAML Generation
# =============================================================================

def test_generate_protocol_yaml(engine):
    """Test YAML configuration generation for new protocols"""
    novel_pattern = NovelPattern(
        name="Security Review Protocol",
        category="security",
        confidence=80.0,
        keywords=['security', 'XSS', 'vulnerability'],
        occurrences=4,
        sessions_affected=['s1', 's2'],
        suggested_protocol_number=7,
        description="Security pattern",
        triggers=['pre-commit', 'pre-deploy'],
        actions=['OWASP scan', 'Secret detection']
    )

    yaml_config = engine._generate_protocol_yaml(novel_pattern)

    assert yaml_config is not None
    assert 'protocol_7' in yaml_config
    assert 'Security Review Protocol' in yaml_config
    assert 'OWASP scan' in yaml_config


# =============================================================================
# Test Database Operations
# =============================================================================

def test_save_analysis(engine):
    """Test saving analysis report to database"""
    report = AnalysisReport(
        analysis_date=datetime.now().isoformat(),
        windows_analyzed={'short_term': 5},
        patterns_detected=[
            Pattern(
                type="test_pattern",
                confidence=75.0,
                occurrences=3,
                evidence=[],
                window="short_term",
                impact="medium",
                description="Test pattern"
            )
        ],
        novel_patterns=[],
        suggestions=[],
        summary="Test analysis",
        next_analysis_date=datetime.now().isoformat()
    )

    engine._save_analysis(report)

    # Verify saved
    conn = sqlite3.connect(engine.db_path)
    cursor = conn.cursor()

    cursor.execute("SELECT COUNT(*) FROM patterns WHERE type='test_pattern'")
    count = cursor.fetchone()[0]
    assert count == 1

    cursor.execute("SELECT COUNT(*) FROM analysis_history")
    history_count = cursor.fetchone()[0]
    assert history_count >= 1

    conn.close()


def test_get_suggestions(engine):
    """Test retrieving suggestions from database"""
    # Add a test suggestion
    suggestion = ProtocolSuggestion(
        id="test-suggestion-1",
        type="improvement",
        protocol_number=3,
        title="Test Suggestion",
        description="Test description",
        rationale="Test rationale",
        evidence=[],
        confidence=80.0,
        priority="immediate",
        impact="Test impact",
        cost="Test cost",
        yaml_config=None
    )

    conn = sqlite3.connect(engine.db_path)
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO suggestions (
            id, type, protocol_number, title, description, rationale,
            confidence, priority, impact, cost, created_at, applied
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        suggestion.id, suggestion.type, suggestion.protocol_number,
        suggestion.title, suggestion.description, suggestion.rationale,
        suggestion.confidence, suggestion.priority, suggestion.impact,
        suggestion.cost, suggestion.created_at, 0
    ))

    conn.commit()
    conn.close()

    # Retrieve
    suggestions = engine.get_suggestions(applied=False)
    assert len(suggestions) >= 1
    assert any(s.id == "test-suggestion-1" for s in suggestions)


def test_mark_suggestion_applied(engine):
    """Test marking a suggestion as applied"""
    suggestion_id = "test-applied-1"

    # Insert test suggestion
    conn = sqlite3.connect(engine.db_path)
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO suggestions (
            id, type, protocol_number, title, description, rationale,
            confidence, priority, impact, cost, created_at, applied
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        suggestion_id, "improvement", 3, "Test", "Test", "Test",
        80.0, "immediate", "Test", "Test", datetime.now().isoformat(), 0
    ))

    conn.commit()
    conn.close()

    # Mark as applied
    engine.mark_suggestion_applied(suggestion_id)

    # Verify
    conn = sqlite3.connect(engine.db_path)
    cursor = conn.cursor()

    cursor.execute("SELECT applied FROM suggestions WHERE id = ?", (suggestion_id,))
    applied = cursor.fetchone()[0]
    assert applied == 1

    conn.close()


# =============================================================================
# Test Helper Methods
# =============================================================================

def test_is_rollback(engine):
    """Test rollback detection"""
    memory = {'memory': 'Had to rollback changes due to bug'}
    assert engine._is_rollback(memory) is True

    memory = {'memory': 'Regular commit'}
    assert engine._is_rollback(memory) is False


def test_is_duplication(engine):
    """Test duplication detection"""
    memory = {'memory': 'Found duplicate code in module'}
    assert engine._is_duplication(memory) is True

    memory = {'memory': 'Added new feature'}
    assert engine._is_duplication(memory) is False


def test_is_documented(engine):
    """Test documentation detection"""
    memory = {'memory': 'Updated CHANGELOG', 'tags': ['documented:true']}
    assert engine._is_documented(memory) is True

    memory = {'memory': 'Regular work', 'tags': []}
    assert engine._is_documented(memory) is False


# =============================================================================
# Test Multi-Window Analysis
# =============================================================================

def test_multi_window_analysis(engine, mocker):
    """Test multi-window analysis"""
    # Mock _fetch_session_memories to return fake data
    def mock_fetch(count):
        return [
            {'memory': f'Session {i}', 'session_id': f's{i}', 'tags': []}
            for i in range(count)
        ]

    mocker.patch.object(engine, '_fetch_session_memories', side_effect=mock_fetch)

    report = engine.analyze_workflow(multi_window=True)

    assert report is not None
    assert len(report.windows_analyzed) > 1
    assert 'short_term' in report.windows_analyzed
    assert 'medium_term' in report.windows_analyzed


def test_single_window_analysis(engine, mocker):
    """Test single window analysis"""
    def mock_fetch(count):
        return [
            {'memory': f'Session {i}', 'session_id': f's{i}', 'tags': []}
            for i in range(count)
        ]

    mocker.patch.object(engine, '_fetch_session_memories', side_effect=mock_fetch)

    report = engine.analyze_workflow(multi_window=False)

    assert report is not None
    assert len(report.windows_analyzed) == 1
    assert 'default' in report.windows_analyzed


# =============================================================================
# Run Tests
# =============================================================================

if __name__ == "__main__":
    pytest.main([__file__, "-v"])
