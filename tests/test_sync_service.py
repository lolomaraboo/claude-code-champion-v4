"""
Unit Tests for SyncService

Tests the intelligent merge logic, hashing, conflict detection,
and various sync strategies.
"""

import sys
import unittest
from pathlib import Path
from datetime import datetime, timedelta

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent / 'vps_api'))

from services.sync_service import SyncService, SyncStrategy


class TestSyncServiceHashing(unittest.TestCase):
    """Test content hashing for deduplication"""

    def setUp(self):
        self.sync_service = SyncService()

    def test_compute_hash_same_content(self):
        """Same content should produce same hash"""
        mem1 = {'memory': 'This is a test memory', 'metadata': {}}
        mem2 = {'memory': 'This is a test memory', 'metadata': {}}

        hash1 = self.sync_service.compute_memory_hash(mem1)
        hash2 = self.sync_service.compute_memory_hash(mem2)

        self.assertEqual(hash1, hash2)

    def test_compute_hash_case_insensitive(self):
        """Hashing should be case-insensitive"""
        mem1 = {'memory': 'This Is A Test', 'metadata': {}}
        mem2 = {'memory': 'this is a test', 'metadata': {}}

        hash1 = self.sync_service.compute_memory_hash(mem1)
        hash2 = self.sync_service.compute_memory_hash(mem2)

        self.assertEqual(hash1, hash2)

    def test_compute_hash_whitespace_normalized(self):
        """Whitespace should be normalized"""
        mem1 = {'memory': '  Test Memory  ', 'metadata': {}}
        mem2 = {'memory': 'Test Memory', 'metadata': {}}

        hash1 = self.sync_service.compute_memory_hash(mem1)
        hash2 = self.sync_service.compute_memory_hash(mem2)

        self.assertEqual(hash1, hash2)

    def test_compute_hash_different_content(self):
        """Different content should produce different hashes"""
        mem1 = {'memory': 'Memory 1', 'metadata': {}}
        mem2 = {'memory': 'Memory 2', 'metadata': {}}

        hash1 = self.sync_service.compute_memory_hash(mem1)
        hash2 = self.sync_service.compute_memory_hash(mem2)

        self.assertNotEqual(hash1, hash2)

    def test_compute_hash_empty_content(self):
        """Empty content should use metadata as fallback"""
        mem1 = {'memory': '', 'metadata': {'type': 'test'}}
        mem2 = {'memory': '', 'metadata': {'type': 'test'}}

        hash1 = self.sync_service.compute_memory_hash(mem1)
        hash2 = self.sync_service.compute_memory_hash(mem2)

        self.assertEqual(hash1, hash2)


class TestSyncServiceTimestamps(unittest.TestCase):
    """Test timestamp extraction and parsing"""

    def setUp(self):
        self.sync_service = SyncService()

    def test_extract_timestamp_from_metadata(self):
        """Should extract timestamp from metadata"""
        now = datetime.now().isoformat()
        mem = {'memory': 'test', 'metadata': {'timestamp': now}}

        result = self.sync_service.extract_timestamp(mem)

        self.assertIsInstance(result, datetime)

    def test_extract_timestamp_with_z_suffix(self):
        """Should handle Z suffix in ISO timestamps"""
        mem = {'memory': 'test', 'metadata': {'timestamp': '2025-01-01T12:00:00Z'}}

        result = self.sync_service.extract_timestamp(mem)

        self.assertIsInstance(result, datetime)

    def test_extract_timestamp_fallback_fields(self):
        """Should try created_at and updated_at as fallback"""
        mem = {'memory': 'test', 'metadata': {'created_at': '2025-01-01T12:00:00'}}

        result = self.sync_service.extract_timestamp(mem)

        self.assertIsInstance(result, datetime)

    def test_extract_timestamp_invalid_format(self):
        """Should fallback to current time for invalid timestamps"""
        mem = {'memory': 'test', 'metadata': {'timestamp': 'invalid'}}

        before = datetime.now()
        result = self.sync_service.extract_timestamp(mem)
        after = datetime.now()

        self.assertGreaterEqual(result, before)
        self.assertLessEqual(result, after)

    def test_extract_timestamp_missing(self):
        """Should use current time when no timestamp"""
        mem = {'memory': 'test', 'metadata': {}}

        before = datetime.now()
        result = self.sync_service.extract_timestamp(mem)
        after = datetime.now()

        self.assertGreaterEqual(result, before)
        self.assertLessEqual(result, after)


class TestSyncServiceConflicts(unittest.TestCase):
    """Test conflict detection"""

    def setUp(self):
        self.sync_service = SyncService()

    def test_detect_conflicts_no_overlap(self):
        """No conflicts when no common content"""
        local = [{'memory': 'Local only', 'metadata': {}, 'id': 'l1'}]
        vps = [{'memory': 'VPS only', 'metadata': {}, 'id': 'v1'}]

        conflicts = self.sync_service.detect_conflicts(local, vps)

        self.assertEqual(len(conflicts), 0)

    def test_detect_conflicts_same_content_same_metadata(self):
        """No conflict when content and metadata match"""
        timestamp = datetime.now().isoformat()
        local = [{'memory': 'Same content', 'metadata': {'timestamp': timestamp}, 'id': 'l1'}]
        vps = [{'memory': 'Same content', 'metadata': {'timestamp': timestamp}, 'id': 'v1'}]

        conflicts = self.sync_service.detect_conflicts(local, vps)

        self.assertEqual(len(conflicts), 0)

    def test_detect_conflicts_same_content_different_metadata(self):
        """Conflict when same content but different metadata"""
        local = [{'memory': 'Same content', 'metadata': {'type': 'local'}, 'id': 'l1'}]
        vps = [{'memory': 'Same content', 'metadata': {'type': 'vps'}, 'id': 'v1'}]

        conflicts = self.sync_service.detect_conflicts(local, vps)

        self.assertEqual(len(conflicts), 1)

    def test_detect_conflicts_same_content_different_timestamps(self):
        """Conflict when same content but different timestamps"""
        now = datetime.now()
        past = (now - timedelta(hours=1)).isoformat()
        present = now.isoformat()

        local = [{'memory': 'Same content', 'metadata': {'timestamp': present}, 'id': 'l1'}]
        vps = [{'memory': 'Same content', 'metadata': {'timestamp': past}, 'id': 'v1'}]

        conflicts = self.sync_service.detect_conflicts(local, vps)

        self.assertEqual(len(conflicts), 1)
        self.assertEqual(conflicts[0]['resolution'], 'local')  # Local is newer


class TestSyncServiceMergeStrategies(unittest.TestCase):
    """Test different merge strategies"""

    def setUp(self):
        self.sync_service = SyncService()

    def test_merge_strategy_only_local(self):
        """MERGE: Local-only memories should be added to VPS"""
        local = [{'memory': 'Local only', 'metadata': {}, 'id': 'l1'}]
        vps = []

        result = self.sync_service.merge_memories(local, vps, SyncStrategy.MERGE)

        self.assertTrue(result['success'])
        self.assertEqual(len(result['actions']['add_to_vps']), 1)
        self.assertEqual(len(result['actions']['add_to_local']), 0)

    def test_merge_strategy_only_vps(self):
        """MERGE: VPS-only memories should be added to local"""
        local = []
        vps = [{'memory': 'VPS only', 'metadata': {}, 'id': 'v1'}]

        result = self.sync_service.merge_memories(local, vps, SyncStrategy.MERGE)

        self.assertTrue(result['success'])
        self.assertEqual(len(result['actions']['add_to_vps']), 0)
        self.assertEqual(len(result['actions']['add_to_local']), 1)

    def test_merge_strategy_update_newer_local(self):
        """MERGE: Newer local version should update VPS"""
        now = datetime.now()
        past = (now - timedelta(hours=1)).isoformat()
        present = now.isoformat()

        local = [{'memory': 'Same content', 'metadata': {'timestamp': present, 'version': 2}, 'id': 'l1'}]
        vps = [{'memory': 'Same content', 'metadata': {'timestamp': past, 'version': 1}, 'id': 'v1'}]

        result = self.sync_service.merge_memories(local, vps, SyncStrategy.MERGE)

        self.assertTrue(result['success'])
        self.assertEqual(len(result['actions']['update_vps']), 1)
        self.assertEqual(len(result['actions']['update_local']), 0)

    def test_merge_strategy_update_newer_vps(self):
        """MERGE: Newer VPS version should update local"""
        now = datetime.now()
        past = (now - timedelta(hours=1)).isoformat()
        present = now.isoformat()

        local = [{'memory': 'Same content', 'metadata': {'timestamp': past, 'version': 1}, 'id': 'l1'}]
        vps = [{'memory': 'Same content', 'metadata': {'timestamp': present, 'version': 2}, 'id': 'v1'}]

        result = self.sync_service.merge_memories(local, vps, SyncStrategy.MERGE)

        self.assertTrue(result['success'])
        self.assertEqual(len(result['actions']['update_vps']), 0)
        self.assertEqual(len(result['actions']['update_local']), 1)

    def test_local_wins_strategy(self):
        """LOCAL_WINS: Local should overwrite VPS"""
        local = [{'memory': 'Content', 'metadata': {'version': 'local'}, 'id': 'l1'}]
        vps = [{'memory': 'Content', 'metadata': {'version': 'vps'}, 'id': 'v1'}]

        result = self.sync_service.merge_memories(local, vps, SyncStrategy.LOCAL_WINS)

        self.assertTrue(result['success'])
        self.assertEqual(len(result['actions']['update_vps']), 1)
        self.assertEqual(len(result['actions']['update_local']), 0)

    def test_vps_wins_strategy(self):
        """VPS_WINS: VPS should overwrite local"""
        local = [{'memory': 'Content', 'metadata': {'version': 'local'}, 'id': 'l1'}]
        vps = [{'memory': 'Content', 'metadata': {'version': 'vps'}, 'id': 'v1'}]

        result = self.sync_service.merge_memories(local, vps, SyncStrategy.VPS_WINS)

        self.assertTrue(result['success'])
        self.assertEqual(len(result['actions']['update_vps']), 0)
        self.assertEqual(len(result['actions']['update_local']), 1)

    def test_manual_strategy_returns_conflicts(self):
        """MANUAL: Should return conflicts for manual resolution"""
        local = [{'memory': 'Content', 'metadata': {'version': 'local'}, 'id': 'l1'}]
        vps = [{'memory': 'Content', 'metadata': {'version': 'vps'}, 'id': 'v1'}]

        result = self.sync_service.merge_memories(local, vps, SyncStrategy.MANUAL)

        self.assertTrue(result['success'])
        self.assertGreater(len(result['actions']['conflicts']), 0)

    def test_merge_unchanged_memories(self):
        """Unchanged memories should be kept as-is"""
        timestamp = datetime.now().isoformat()
        metadata = {'timestamp': timestamp, 'type': 'test'}

        local = [{'memory': 'Same content', 'metadata': metadata, 'id': 'l1'}]
        vps = [{'memory': 'Same content', 'metadata': metadata, 'id': 'v1'}]

        result = self.sync_service.merge_memories(local, vps, SyncStrategy.MERGE)

        self.assertTrue(result['success'])
        self.assertEqual(len(result['actions']['keep_unchanged']), 1)


class TestSyncServiceComplexScenarios(unittest.TestCase):
    """Test complex merge scenarios"""

    def setUp(self):
        self.sync_service = SyncService()

    def test_merge_multiple_memories_mixed(self):
        """Test merge with multiple memories in different states"""
        now = datetime.now()
        past = (now - timedelta(hours=1)).isoformat()
        present = now.isoformat()

        local = [
            {'memory': 'Local only', 'metadata': {}, 'id': 'l1'},
            {'memory': 'Both same', 'metadata': {'timestamp': present}, 'id': 'l2'},
            {'memory': 'Both diff', 'metadata': {'timestamp': present, 'v': 2}, 'id': 'l3'},
        ]

        vps = [
            {'memory': 'VPS only', 'metadata': {}, 'id': 'v1'},
            {'memory': 'Both same', 'metadata': {'timestamp': present}, 'id': 'v2'},
            {'memory': 'Both diff', 'metadata': {'timestamp': past, 'v': 1}, 'id': 'v3'},
        ]

        result = self.sync_service.merge_memories(local, vps, SyncStrategy.MERGE)

        self.assertTrue(result['success'])
        self.assertEqual(result['summary']['only_local'], 1)
        self.assertEqual(result['summary']['only_vps'], 1)
        self.assertEqual(result['summary']['in_both'], 2)

    def test_merge_summary_statistics(self):
        """Test that merge summary contains correct statistics"""
        local = [
            {'memory': 'Mem1', 'metadata': {}, 'id': 'l1'},
            {'memory': 'Mem2', 'metadata': {}, 'id': 'l2'},
        ]
        vps = [
            {'memory': 'Mem3', 'metadata': {}, 'id': 'v1'},
        ]

        result = self.sync_service.merge_memories(local, vps, SyncStrategy.MERGE)

        self.assertTrue(result['success'])
        summary = result['summary']
        self.assertEqual(summary['local_count'], 2)
        self.assertEqual(summary['vps_count'], 1)
        self.assertEqual(summary['strategy'], 'merge')


if __name__ == '__main__':
    unittest.main()
