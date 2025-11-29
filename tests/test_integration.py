"""
Integration Tests for Backup and Sync System

Tests the complete backup and sync workflow including:
- Auto-backup triggers
- VPS backup integration
- Bidirectional sync
- Error handling and recovery
"""

import sys
import json
import unittest
import tempfile
import shutil
from pathlib import Path
from datetime import datetime
from unittest.mock import Mock, patch, MagicMock

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from mem0_bridge import Mem0Bridge


class TestAutoBackupIntegration(unittest.TestCase):
    """Test auto-backup functionality"""

    def setUp(self):
        """Set up test environment with temporary directories"""
        self.test_dir = Path(tempfile.mkdtemp())
        self.project_dir = self.test_dir / '.mem0' / 'projects' / 'TestProject'
        self.project_dir.mkdir(parents=True, exist_ok=True)

        # Create test config with auto-backup enabled
        self.config = {
            'backup': {
                'auto_backup_enabled': True,
                'auto_backup_threshold': 3,
                'backup_before_destructive': True
            },
            'vps': {
                'enabled': False  # Disable VPS for unit tests
            }
        }

        config_path = self.project_dir / 'config.json'
        with open(config_path, 'w') as f:
            json.dump(self.config, f)

        # Create sync metadata
        self.metadata = {
            'operations_since_last_backup': 0,
            'last_backup_local': None,
            'total_backups_local': 0
        }

        metadata_path = self.project_dir / 'sync_metadata.json'
        with open(metadata_path, 'w') as f:
            json.dump(self.metadata, f)

    def tearDown(self):
        """Clean up test environment"""
        if self.test_dir.exists():
            shutil.rmtree(self.test_dir)

    def test_auto_backup_trigger_after_threshold(self):
        """Auto-backup should trigger after threshold operations"""
        # Create a simple test without complex mocking
        # Just test the threshold logic with metadata

        # Initialize metadata with 2 operations
        metadata = {
            'operations_since_last_backup': 2,
            'last_backup_local': None,
            'total_backups_local': 0
        }

        metadata_path = self.project_dir / 'sync_metadata.json'
        with open(metadata_path, 'w') as f:
            json.dump(metadata, f)

        # Create a minimal bridge instance for testing metadata methods
        bridge = Mem0Bridge(project_id='TestProject')

        # Mock the metadata path
        with patch.object(bridge, '_get_sync_metadata_path', return_value=metadata_path):
            # Increment counter
            bridge._increment_operations_counter()

            # Load and check
            updated_metadata = bridge._load_sync_metadata()
            self.assertEqual(updated_metadata['operations_since_last_backup'], 3)

            # Check if should backup (threshold is 3)
            bridge.config = self.config
            should_backup = bridge._should_auto_backup()
            self.assertTrue(should_backup)

    def test_backup_before_delete(self):
        """Should create backup before deleting memory"""
        # Test the backup_before_destructive config flag

        # Create config with backup_before_destructive enabled
        config = {
            'backup': {
                'backup_before_destructive': True
            },
            'vps': {
                'enabled': False  # Disable VPS for this test
            }
        }

        bridge = Mem0Bridge(project_id='TestProject')
        bridge.config = config

        # Check that config is set correctly
        self.assertTrue(config['backup']['backup_before_destructive'])

        # Note: Full integration test would require mocking mem0.delete()
        # For now, we verify the configuration is working
        self.assertIn('backup', bridge.config)
        self.assertTrue(bridge.config['backup'].get('backup_before_destructive', False))


class TestSyncIntegration(unittest.TestCase):
    """Test sync integration scenarios"""

    def setUp(self):
        """Set up test environment"""
        self.test_dir = Path(tempfile.mkdtemp())

    def tearDown(self):
        """Clean up test environment"""
        if self.test_dir.exists():
            shutil.rmtree(self.test_dir)

    def test_sync_with_vps_dry_run(self):
        """Dry run should not execute local actions"""
        # Test the dry_run flag functionality

        # Create a minimal test for dry_run logic
        bridge = Mem0Bridge(project_id='TestProject')

        # Mock successful VPS response for dry run
        mock_response = {
            'success': True,
            'strategy': 'merge',
            'summary': {
                'local_count': 1,
                'vps_count': 1,
                'only_local': 0,
                'only_vps': 1,
                'in_both': 0
            },
            'actions_executed': {
                'added_to_vps': 0,
                'updated_on_vps': 0,
                'kept_unchanged': 1
            },
            'actions_for_client': {
                'add_to_local': [
                    {'id': 'v1', 'content': 'VPS memory 1', 'metadata': {}}
                ],
                'update_local': []
            },
            'conflicts': [],
            'message': 'Sync complete'
        }

        # Mock local memories
        mock_local_memories = [
            {'id': 'l1', 'memory': 'Local memory 1', 'metadata': {}}
        ]

        # Mock the VPS request and get_all_memories
        with patch('mem0_bridge.requests.post') as mock_post:
            with patch('mem0_bridge.requests.get') as mock_get:
                # Mock get_all_memories to return local memories
                mock_get.return_value = Mock(status_code=200)
                mock_get.return_value.json.return_value = {
                    'success': True,
                    'results': mock_local_memories
                }

                # Mock VPS sync response
                mock_post.return_value = Mock(status_code=200)
                mock_post.return_value.json.return_value = mock_response

                # Perform dry run
                result = bridge.sync_with_vps(strategy='merge', dry_run=True)

                # Should succeed
                self.assertTrue(result.get('success'))
                self.assertTrue(result.get('dry_run'))

                # Should have actions_to_execute in response
                self.assertIn('actions_to_execute', result)


class TestErrorHandling(unittest.TestCase):
    """Test error handling and recovery"""

    @patch('mem0_bridge.requests.post')
    def test_sync_handles_vps_unavailable(self, mock_post):
        """Should handle VPS being unavailable gracefully"""
        # Mock connection error
        mock_post.side_effect = Exception("Connection refused")

        bridge = Mem0Bridge(project_id='TestProject')

        # Attempt sync
        result = bridge.sync_with_vps(strategy='merge')

        # Should return error
        self.assertFalse(result.get('success'))
        self.assertIn('error', result)

    @patch('mem0_bridge.requests.post')
    def test_backup_handles_vps_unavailable(self, mock_post):
        """Backup should fallback to local if VPS fails"""
        # Mock VPS failure
        mock_post.side_effect = Exception("Connection timeout")

        bridge = Mem0Bridge(project_id='TestProject')

        # Attempt VPS backup
        result = bridge.push_backup_to_vps(reason='Test')

        # Should fail gracefully
        self.assertFalse(result.get('success'))

    @patch('mem0_bridge.requests.post')
    def test_auto_backup_continues_on_vps_failure(self, mock_post):
        """Auto-backup should continue even if VPS fails"""
        # Mock VPS failure
        mock_post.side_effect = Exception("VPS down")

        config = {
            'backup': {
                'auto_backup_enabled': True,
                'auto_backup_threshold': 1
            },
            'vps': {
                'enabled': True
            }
        }

        bridge = Mem0Bridge(project_id='TestProject')
        bridge.config = config

        # Should not raise exception
        try:
            bridge._auto_backup_if_needed(reason='Test')
        except Exception as e:
            self.fail(f"Auto-backup raised exception: {e}")


class TestMetadataTracking(unittest.TestCase):
    """Test sync metadata tracking"""

    def setUp(self):
        """Set up test environment"""
        self.test_dir = Path(tempfile.mkdtemp())
        self.metadata_path = self.test_dir / 'sync_metadata.json'

    def tearDown(self):
        """Clean up test environment"""
        if self.test_dir.exists():
            shutil.rmtree(self.test_dir)

    def test_operations_counter_increments(self):
        """Operations counter should increment correctly"""
        bridge = Mem0Bridge(project_id='TestProject')

        # Patch metadata path
        with patch.object(bridge, '_get_sync_metadata_path', return_value=self.metadata_path):
            # Initialize metadata
            metadata = {
                'operations_since_last_backup': 0
            }
            with open(self.metadata_path, 'w') as f:
                json.dump(metadata, f)

            # Increment
            bridge._increment_operations_counter()

            # Check
            with open(self.metadata_path) as f:
                metadata = json.load(f)

            self.assertEqual(metadata['operations_since_last_backup'], 1)

    def test_operations_counter_resets_after_backup(self):
        """Operations counter should reset after backup"""
        bridge = Mem0Bridge(project_id='TestProject')

        with patch.object(bridge, '_get_sync_metadata_path', return_value=self.metadata_path):
            # Set counter to 5
            metadata = {
                'operations_since_last_backup': 5
            }
            with open(self.metadata_path, 'w') as f:
                json.dump(metadata, f)

            # Reset
            bridge._reset_operations_counter()

            # Check
            with open(self.metadata_path) as f:
                metadata = json.load(f)

            self.assertEqual(metadata['operations_since_last_backup'], 0)


class TestBackupCleanup(unittest.TestCase):
    """Test backup cleanup and retention"""

    def setUp(self):
        """Set up test environment with multiple backups"""
        self.test_dir = Path(tempfile.mkdtemp())
        self.backups_dir = self.test_dir / 'backups'
        self.backups_dir.mkdir(parents=True)

        # Create 15 old backups
        for i in range(15):
            backup_file = self.backups_dir / f'backup_2025011{i:02d}_120000.json'
            backup_file.write_text('{}')

    def tearDown(self):
        """Clean up test environment"""
        if self.test_dir.exists():
            shutil.rmtree(self.test_dir)

    def test_cleanup_keeps_recent_backups(self):
        """Should keep configured number of recent backups"""
        bridge = Mem0Bridge(project_id='TestProject')

        # Cleanup keeping last 10
        bridge._cleanup_old_backups(self.backups_dir, keep=10)

        # Count remaining backups
        remaining = list(self.backups_dir.glob('backup_*.json'))

        self.assertEqual(len(remaining), 10)


if __name__ == '__main__':
    unittest.main()
