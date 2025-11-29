"""
Tests for Context Manager - Protocol for preventing information loss during context compaction.

Tests cover:
- Category detection
- Importance detection
- Checkpoint creation
- Search and restoration
- Cleanup with retention policies
- Event Bus integration
"""

import pytest
import json
import tempfile
from pathlib import Path
from datetime import datetime, timedelta

from core.context_manager import ContextManager, get_context_manager
from core.event_bus import EventBus


@pytest.fixture
def temp_checkpoints_dir():
    """Create a temporary checkpoints directory for testing."""
    with tempfile.TemporaryDirectory() as tmpdir:
        yield tmpdir


@pytest.fixture
def context_manager(temp_checkpoints_dir):
    """Create a ContextManager instance for testing."""
    return ContextManager(checkpoints_dir=temp_checkpoints_dir)


@pytest.fixture
def temp_event_db():
    """Create a temporary event database for testing."""
    with tempfile.NamedTemporaryFile(suffix='.db', delete=False) as f:
        db_path = f.name
    yield db_path
    Path(db_path).unlink(missing_ok=True)


class TestCategoryDetection:
    """Test automatic category detection."""

    def test_architecture_detection(self, context_manager):
        conversation = """
        We need to design the CCC v3 orchestrator architecture.
        The system will have multiple components: ModuleRegistry, EventRouter, and CLIWrapper.
        This refactor will transform CCC into a modular platform.
        """
        result = context_manager.detect_important(conversation)
        assert result['category'] == 'architecture'

    def test_bug_detection(self, context_manager):
        conversation = """
        Found a critical bug in the duplicate detection logic.
        Error occurs when checking ideas with special characters.
        Root cause: regex pattern not escaping properly.
        """
        result = context_manager.detect_important(conversation)
        assert result['category'] == 'bug'

    def test_planning_detection(self, context_manager):
        conversation = """
        Roadmap for Q1: implement idea-capture v2, add Notion integration.
        TODO: prioritize brutal-critic recommendations.
        Timeline: 8 weeks total, 3 phases.
        """
        result = context_manager.detect_important(conversation)
        assert result['category'] == 'planning'

    def test_review_detection(self, context_manager):
        conversation = """
        Brutal-critic review score: 7.8/10
        Recommendations: add integration tests, improve performance.
        Quality assessment shows excellent architecture but missing tests.
        """
        result = context_manager.detect_important(conversation)
        assert result['category'] == 'review'

    def test_feature_detection(self, context_manager):
        conversation = """
        Implementing new dark mode feature for the TUI.
        This functionality will allow users to toggle between themes.
        Building the color scheme configuration system.
        """
        result = context_manager.detect_important(conversation)
        assert result['category'] == 'feature'


class TestImportanceDetection:
    """Test automatic importance level detection."""

    def test_critical_importance(self, context_manager):
        conversation = """
        CRITICAL: Data loss occurring during context compaction.
        This is a blocker for production deployment.
        Architecture decision needed immediately.
        """
        result = context_manager.detect_important(conversation)
        assert result['importance'] == 'critical'

    def test_high_importance(self, context_manager):
        conversation = """
        HIGH priority: Performance optimization needed for 1000+ ideas.
        This is important for scalability.
        Security review shows significant improvements needed.
        """
        result = context_manager.detect_important(conversation)
        assert result['importance'] == 'high'

    def test_medium_importance_by_length(self, context_manager):
        # Long conversation without specific importance markers
        conversation = "Regular discussion about implementation. " * 300
        result = context_manager.detect_important(conversation)
        assert result['importance'] == 'medium'

    def test_low_importance_by_length(self, context_manager):
        conversation = "Quick note about minor change."
        result = context_manager.detect_important(conversation)
        assert result['importance'] == 'low'


class TestTagExtraction:
    """Test tag extraction from conversations."""

    def test_extract_ccc_tags(self, context_manager):
        conversation = "Working on CCC v3 orchestrator with P6 protocol integration"
        result = context_manager.detect_important(conversation)
        tags = result['tags']
        assert 'ccc v3' in tags
        assert 'orchestrator' in tags or 'orchestrat' in tags
        assert 'p6' in tags

    def test_extract_technical_tags(self, context_manager):
        conversation = "Performance optimization for scalability. Bug fix for architecture refactor."
        result = context_manager.detect_important(conversation)
        tags = result['tags']
        assert 'performance' in tags
        assert 'bug' in tags or 'fix' in tags


class TestCheckpointCreation:
    """Test checkpoint creation and storage."""

    def test_create_basic_checkpoint(self, context_manager):
        conversation = "Important architecture discussion about CCC v3 design"
        checkpoint_id = context_manager.create_checkpoint(conversation)

        assert checkpoint_id is not None
        assert '2025-11-14' in checkpoint_id or datetime.now().strftime('%Y-%m-%d') in checkpoint_id

        # Verify file was created
        checkpoint_file = Path(context_manager.checkpoints_dir) / f"{checkpoint_id}.json"
        assert checkpoint_file.exists()

    def test_checkpoint_with_override(self, context_manager):
        conversation = "Regular discussion"
        checkpoint_id = context_manager.create_checkpoint(
            conversation,
            category='planning',
            importance='critical'
        )

        checkpoint = context_manager.restore(checkpoint_id)
        assert checkpoint['category'] == 'planning'
        assert checkpoint['importance'] == 'critical'

    def test_checkpoint_structure(self, context_manager):
        conversation = "Test conversation with important details"
        checkpoint_id = context_manager.create_checkpoint(conversation)
        checkpoint = context_manager.restore(checkpoint_id)

        # Verify required fields
        assert 'id' in checkpoint
        assert 'timestamp' in checkpoint
        assert 'category' in checkpoint
        assert 'importance' in checkpoint
        assert 'summary' in checkpoint
        assert 'tags' in checkpoint
        assert 'conversation' in checkpoint
        assert 'metadata' in checkpoint


class TestCheckpointSearch:
    """Test checkpoint search and listing."""

    def test_list_checkpoints(self, context_manager):
        # Create multiple checkpoints
        context_manager.create_checkpoint("Architecture discussion", category='architecture')
        context_manager.create_checkpoint("Bug investigation", category='bug')

        checkpoints = context_manager.list_checkpoints()
        assert len(checkpoints) >= 2

    def test_filter_by_category(self, context_manager):
        context_manager.create_checkpoint("Architecture discussion", category='architecture')
        context_manager.create_checkpoint("Bug investigation", category='bug')

        arch_checkpoints = context_manager.list_checkpoints(category='architecture')
        assert all(cp['category'] == 'architecture' for cp in arch_checkpoints)

    def test_filter_by_importance(self, context_manager):
        context_manager.create_checkpoint("Critical issue", importance='critical')
        context_manager.create_checkpoint("Minor update", importance='low')

        critical_checkpoints = context_manager.list_checkpoints(importance='critical')
        assert all(cp['importance'] == 'critical' for cp in critical_checkpoints)

    def test_search_checkpoints(self, context_manager):
        context_manager.create_checkpoint("CCC v3 orchestrator design discussion")
        context_manager.create_checkpoint("Bug in idea-capture module")

        results = context_manager.search_checkpoints("orchestrator")
        assert len(results) >= 1
        assert any('orchestrator' in cp['summary'].lower() or
                  'orchestrator' in str(cp.get('tags', [])).lower()
                  for cp in results)


class TestCheckpointRestoration:
    """Test checkpoint restoration."""

    def test_restore_existing_checkpoint(self, context_manager):
        conversation = "Important discussion to restore"
        checkpoint_id = context_manager.create_checkpoint(conversation)

        restored = context_manager.restore(checkpoint_id)
        assert restored is not None
        assert restored['id'] == checkpoint_id
        assert restored['conversation'] == conversation

    def test_restore_nonexistent_checkpoint(self, context_manager):
        restored = context_manager.restore('nonexistent-checkpoint-id')
        assert restored is None


class TestCheckpointCleanup:
    """Test cleanup with retention policies."""

    def test_cleanup_respects_critical(self, context_manager):
        # Create critical checkpoint
        context_manager.create_checkpoint(
            "Critical architecture decision",
            importance='critical'
        )

        stats = context_manager.cleanup_old(dry_run=False)
        assert stats['kept_critical'] >= 1
        assert stats['deleted'] == 0

    def test_cleanup_old_low_importance(self, context_manager, temp_checkpoints_dir):
        # Create checkpoint and manually set old timestamp
        checkpoint_id = context_manager.create_checkpoint(
            "Old routine work",
            importance='low'
        )

        # Modify timestamp to be 10 days old
        checkpoint_file = Path(temp_checkpoints_dir) / f"{checkpoint_id}.json"
        with open(checkpoint_file, 'r') as f:
            checkpoint = json.load(f)

        old_time = datetime.now() - timedelta(days=10)
        checkpoint['timestamp'] = old_time.isoformat()

        with open(checkpoint_file, 'w') as f:
            json.dump(checkpoint, f)

        # Cleanup should delete it (retention: 7 days for low)
        stats = context_manager.cleanup_old(dry_run=False)
        assert stats['deleted'] >= 1

    def test_cleanup_dry_run(self, context_manager):
        context_manager.create_checkpoint("Test", importance='low')

        stats_before = context_manager.cleanup_old(dry_run=True)
        checkpoints_before = context_manager.list_checkpoints()

        stats_after = context_manager.cleanup_old(dry_run=False)
        checkpoints_after = context_manager.list_checkpoints()

        # Dry run should not delete anything
        assert len(checkpoints_before) == len(checkpoints_after)


class TestEventBusIntegration:
    """Test Event Bus integration."""

    def test_checkpoint_created_event(self, context_manager, temp_event_db):
        # Create event bus with temp DB
        event_bus = EventBus(db_path=temp_event_db)
        context_manager.event_bus = event_bus

        checkpoint_id = context_manager.create_checkpoint(
            "Test conversation",
            category='architecture',
            importance='high'
        )

        # Check event was emitted
        events = event_bus.query(event_type='context.checkpoint_created', limit=10)
        assert len(events) >= 1

        latest_event = events[0]
        assert latest_event['type'] == 'context.checkpoint_created'
        assert latest_event['data']['checkpoint_id'] == checkpoint_id
        assert latest_event['data']['category'] == 'architecture'
        assert latest_event['data']['importance'] == 'high'

    def test_checkpoint_restored_event(self, context_manager, temp_event_db):
        event_bus = EventBus(db_path=temp_event_db)
        context_manager.event_bus = event_bus

        checkpoint_id = context_manager.create_checkpoint("Test")
        context_manager.restore(checkpoint_id)

        events = event_bus.query(event_type='context.checkpoint_restored', limit=10)
        assert len(events) >= 1


class TestSingleton:
    """Test singleton pattern."""

    def test_get_context_manager_singleton(self):
        manager1 = get_context_manager()
        manager2 = get_context_manager()
        assert manager1 is manager2
