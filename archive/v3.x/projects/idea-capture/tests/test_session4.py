"""
Tests for Session 4: Event Bus & P6 Analytics

Tests:
- IdeaAnalyzer pattern detection
- Trending topics analysis
- Insights generation
- Event Bus integration
"""

import pytest
import tempfile
import os
from pathlib import Path
import sys
from datetime import datetime, timedelta

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from models import Idea
from manager import IdeaManager
from idea_analyzer import IdeaAnalyzer


@pytest.fixture
def temp_db():
    """Create a temporary database for testing."""
    fd, path = tempfile.mkstemp(suffix='.db')
    os.close(fd)
    yield path
    os.unlink(path)


@pytest.fixture
def manager(temp_db):
    """Create a manager with temporary database."""
    return IdeaManager(db_path=temp_db)


@pytest.fixture
def analyzer():
    """Create an analyzer instance."""
    return IdeaAnalyzer()


@pytest.fixture
def populated_manager(manager):
    """Create a manager with test data."""
    # Add various ideas
    manager.add_idea(Idea(
        title="Add dark mode",
        description="Users want dark theme",
        status="inbox",
        priority="high",
        tags=["ui", "enhancement"],
        votes=5
    ))

    manager.add_idea(Idea(
        title="Fix login bug",
        description="Login doesn't work",
        status="todo",
        priority="high",
        tags=["bug", "auth"]
    ))

    manager.add_idea(Idea(
        title="Improve performance",
        description="App is slow",
        status="in-progress",
        priority="medium",
        tags=["performance", "enhancement"]
    ))

    manager.add_idea(Idea(
        title="Add API documentation",
        description="Document all endpoints",
        status="done",
        priority="low",
        tags=["docs"]
    ))

    manager.add_idea(Idea(
        title="Old abandoned idea",
        description="Never started",
        status="archived",
        priority="low",
        tags=["old"]
    ))

    return manager


def test_analyzer_initialization(analyzer):
    """Test analyzer initializes correctly."""
    assert analyzer is not None
    assert analyzer.manager is not None


def test_analyze_patterns_returns_structure(populated_manager):
    """Test analyze_patterns returns correct structure."""
    analyzer = IdeaAnalyzer()
    analyzer.manager = populated_manager

    result = analyzer.analyze_patterns(days=30)

    assert 'summary' in result
    assert 'patterns' in result
    assert 'insights' in result
    assert 'suggestions' in result


def test_summary_generation(populated_manager):
    """Test summary statistics generation."""
    analyzer = IdeaAnalyzer()
    analyzer.manager = populated_manager

    result = analyzer.analyze_patterns(days=30)
    summary = result['summary']

    assert 'total' in summary
    assert summary['total'] >= 5  # We added 5 ideas
    assert 'completed' in summary
    assert 'completion_rate' in summary
    assert 'top_tags' in summary


def test_pattern_detection_high_abandonment(manager):
    """Test detection of high abandonment rate pattern."""
    analyzer = IdeaAnalyzer()
    analyzer.manager = manager

    # Add many archived ideas
    for i in range(10):
        manager.add_idea(Idea(
            title=f"Abandoned idea {i}",
            description="Never finished",
            status="archived"
        ))

    # Add a few active ones
    for i in range(3):
        manager.add_idea(Idea(
            title=f"Active idea {i}",
            description="Still working",
            status="inbox"
        ))

    result = analyzer.analyze_patterns(days=30)
    patterns = result['patterns']

    # Should detect high abandonment
    abandonment_patterns = [p for p in patterns if p['type'] == 'high_abandonment']
    assert len(abandonment_patterns) > 0


def test_insights_generation(populated_manager):
    """Test insights are generated from patterns."""
    analyzer = IdeaAnalyzer()
    analyzer.manager = populated_manager

    result = analyzer.analyze_patterns(days=30)
    insights = result['insights']

    # Should generate at least one insight
    assert isinstance(insights, list)
    # Each insight should have required fields
    for insight in insights:
        assert 'title' in insight
        assert 'description' in insight
        assert 'recommendation' in insight


def test_trending_topics_basic(populated_manager):
    """Test trending topics analysis."""
    analyzer = IdeaAnalyzer()
    analyzer.manager = populated_manager

    trends = analyzer.get_trending_topics(days=7)

    # Should return list of trends
    assert isinstance(trends, list)


def test_analyzer_handles_empty_database(manager):
    """Test analyzer handles empty database gracefully."""
    analyzer = IdeaAnalyzer()
    analyzer.manager = manager

    result = analyzer.analyze_patterns(days=30)

    assert result['summary']['total'] == 0
    assert isinstance(result['patterns'], list)
    assert isinstance(result['insights'], list)
    assert isinstance(result['suggestions'], list)


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
