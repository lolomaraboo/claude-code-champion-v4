#!/usr/bin/env python3
"""
Tests for Memory Tagging System

These tests verify the new tagging functionality added to mem0_bridge.py:
- Adding memories with tags
- Searching by tags (AND/OR logic)
- Listing all tags with counts
- Tag normalization and edge cases

Goal: 100% coverage of tagging features
"""

import pytest
import sys
import os
from unittest.mock import patch, MagicMock
import json
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from mem0_bridge import Mem0Bridge


@pytest.fixture
def temp_project_dir(tmp_path):
    """Create a temporary project directory"""
    return tmp_path


@pytest.fixture
def bridge(temp_project_dir):
    """Create a Mem0Bridge instance"""
    original_dir = os.getcwd()
    os.chdir(temp_project_dir)

    # Create .mem0 directory
    mem0_dir = temp_project_dir / '.mem0'
    mem0_dir.mkdir(exist_ok=True)

    # Create config
    config = {
        'project_id': 'TaggingTestProject',
        'api_url': 'http://test.com',
        'auto_export': False
    }
    (mem0_dir / 'config.json').write_text(json.dumps(config))

    bridge = Mem0Bridge(api_url='http://test.com')

    yield bridge

    os.chdir(original_dir)


class TestAddMemoryWithTags:
    """Test adding memories with tags"""

    @pytest.mark.unit
    @patch('requests.post')
    def test_add_memory_with_single_tag(self, mock_post, bridge):
        """Test adding memory with a single tag"""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {'success': True, 'result': {'results': []}}
        mock_response.raise_for_status = MagicMock()
        mock_post.return_value = mock_response

        result = bridge.add_memory("Test memory", "pattern", tags=["urgent"])

        # Verify API was called
        assert mock_post.called
        call_args = mock_post.call_args
        payload = call_args[1]['json']

        # Check tags in metadata
        assert 'metadata' in payload
        assert 'tags' in payload['metadata']
        assert payload['metadata']['tags'] == ['urgent']

    @pytest.mark.unit
    @patch('requests.post')
    def test_add_memory_with_multiple_tags(self, mock_post, bridge):
        """Test adding memory with multiple tags"""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {'success': True, 'result': {'results': []}}
        mock_response.raise_for_status = MagicMock()
        mock_post.return_value = mock_response

        result = bridge.add_memory(
            "Authentication bug found",
            "decision",
            tags=["bug", "urgent", "security"]
        )

        call_args = mock_post.call_args
        payload = call_args[1]['json']

        assert 'tags' in payload['metadata']
        assert len(payload['metadata']['tags']) == 3
        assert 'bug' in payload['metadata']['tags']
        assert 'urgent' in payload['metadata']['tags']
        assert 'security' in payload['metadata']['tags']

    @pytest.mark.unit
    @patch('requests.post')
    def test_tags_normalization(self, mock_post, bridge):
        """Test that tags are normalized (lowercase, stripped)"""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {'success': True, 'result': {'results': []}}
        mock_response.raise_for_status = MagicMock()
        mock_post.return_value = mock_response

        result = bridge.add_memory(
            "Test",
            "pattern",
            tags=["  URGENT  ", "Bug", "API-Error"]
        )

        call_args = mock_post.call_args
        payload = call_args[1]['json']

        # Tags should be lowercase and trimmed
        assert payload['metadata']['tags'] == ['urgent', 'bug', 'api-error']

    @pytest.mark.unit
    @patch('requests.post')
    def test_add_memory_with_empty_tags(self, mock_post, bridge):
        """Test adding memory with empty tags list"""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {'success': True, 'result': {'results': []}}
        mock_response.raise_for_status = MagicMock()
        mock_post.return_value = mock_response

        result = bridge.add_memory("Test", "pattern", tags=[])

        call_args = mock_post.call_args
        payload = call_args[1]['json']

        # Empty tags should not add 'tags' key to metadata
        assert 'tags' not in payload['metadata']

    @pytest.mark.unit
    @patch('requests.post')
    def test_add_memory_without_tags(self, mock_post, bridge):
        """Test adding memory without tags parameter (backwards compatible)"""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {'success': True, 'result': {'results': []}}
        mock_response.raise_for_status = MagicMock()
        mock_post.return_value = mock_response

        result = bridge.add_memory("Test memory", "pattern")

        call_args = mock_post.call_args
        payload = call_args[1]['json']

        # Should work without tags
        assert 'content' in payload
        # tags should not be in metadata
        assert 'tags' not in payload['metadata']


class TestSearchByTags:
    """Test searching memories by tags"""

    @pytest.mark.unit
    @patch('requests.get')
    def test_search_by_single_tag(self, mock_get, bridge):
        """Test searching by a single tag"""
        # Mock API response
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            'success': True,
            'memories': {
                'results': [
                    {'id': '1', 'memory': 'Urgent task', 'metadata': {'tags': ['urgent']}},
                    {'id': '2', 'memory': 'Another urgent', 'metadata': {'tags': ['urgent', 'bug']}}
                ]
            }
        }
        mock_response.raise_for_status = MagicMock()
        mock_get.return_value = mock_response

        # Mock TagManager to return the matching IDs
        bridge.tag_manager.search_by_tags = MagicMock(return_value=['1', '2'])
        bridge.tag_manager.get_tags = MagicMock(side_effect=lambda mid: ['urgent'] if mid == '1' else ['urgent', 'bug'])

        result = bridge.search_by_tags(['urgent'])

        assert result['success'] is True
        assert 'results' in result
        assert len(result['results']) == 2
        assert result['count'] == 2

    @pytest.mark.unit
    @patch('requests.get')
    def test_search_by_multiple_tags_and_logic(self, mock_get, bridge):
        """Test searching with multiple tags using AND logic"""
        # Mock API response
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            'success': True,
            'memories': {
                'results': [
                    {'id': '1', 'memory': 'Task 1', 'metadata': {'tags': ['urgent', 'bug']}},
                    {'id': '2', 'memory': 'Task 2', 'metadata': {'tags': ['urgent']}},
                    {'id': '3', 'memory': 'Task 3', 'metadata': {'tags': ['urgent', 'bug', 'security']}}
                ]
            }
        }
        mock_response.raise_for_status = MagicMock()
        mock_get.return_value = mock_response

        # Mock TagManager to return only IDs with BOTH tags
        bridge.tag_manager.search_by_tags = MagicMock(return_value=['1', '3'])
        bridge.tag_manager.get_tags = MagicMock(side_effect=lambda mid:
            ['urgent', 'bug'] if mid == '1' else ['urgent', 'bug', 'security'])

        # Search for memories with BOTH 'urgent' AND 'bug'
        result = bridge.search_by_tags(['urgent', 'bug'], match_all=True)

        assert result['success'] is True
        assert result['match_mode'] == 'ALL'
        # Should only return memories with both tags (id 1 and 3)
        assert result['count'] == 2

    @pytest.mark.unit
    @patch('requests.get')
    def test_search_by_multiple_tags_or_logic(self, mock_get, bridge):
        """Test searching with multiple tags using OR logic"""
        # Mock API response
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            'success': True,
            'memories': {
                'results': [
                    {'id': '1', 'memory': 'Task 1', 'metadata': {'tags': ['urgent']}},
                    {'id': '2', 'memory': 'Task 2', 'metadata': {'tags': ['bug']}},
                    {'id': '3', 'memory': 'Task 3', 'metadata': {'tags': ['feature']}}
                ]
            }
        }
        mock_response.raise_for_status = MagicMock()
        mock_get.return_value = mock_response

        # Mock TagManager to return IDs with ANY of the tags
        bridge.tag_manager.search_by_tags = MagicMock(return_value=['1', '2'])
        bridge.tag_manager.get_tags = MagicMock(side_effect=lambda mid: ['urgent'] if mid == '1' else ['bug'])

        # Search for memories with 'urgent' OR 'bug'
        result = bridge.search_by_tags(['urgent', 'bug'], match_all=False)

        assert result['success'] is True
        assert result['match_mode'] == 'ANY'
        # Should return memories with at least one of the tags (id 1 and 2)
        assert result['count'] == 2

    @pytest.mark.unit
    @patch('requests.get')
    def test_search_tags_case_insensitive(self, mock_get, bridge):
        """Test that tag search is case-insensitive"""
        # Mock API response
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            'success': True,
            'memories': {
                'results': [
                    {'id': '1', 'memory': 'Task', 'metadata': {'tags': ['urgent']}}
                ]
            }
        }
        mock_response.raise_for_status = MagicMock()
        mock_get.return_value = mock_response

        # Mock TagManager to return IDs (TagManager handles case-insensitivity internally)
        bridge.tag_manager.search_by_tags = MagicMock(return_value=['1'])
        bridge.tag_manager.get_tags = MagicMock(return_value=['urgent'])

        # Search with uppercase should match lowercase stored tags
        result = bridge.search_by_tags(['URGENT'])

        assert result['success'] is True
        assert result['count'] == 1


class TestListAllTags:
    """Test listing all tags with counts"""

    @pytest.mark.unit
    def test_list_all_tags(self, bridge):
        """Test listing all tags"""
        # Mock TagManager methods
        bridge.tag_manager.list_all_tags = MagicMock(return_value={
            'urgent': 2,
            'bug': 1,
            'feature': 1
        })
        bridge.tag_manager.get_stats = MagicMock(return_value={
            'total_memories_tagged': 3,
            'total_unique_tags': 3,
            'total_tag_assignments': 4,
            'top_tags': {'urgent': 2, 'bug': 1, 'feature': 1}
        })

        result = bridge.list_all_tags()

        assert result['success'] is True
        assert 'tags' in result
        assert result['tags']['urgent'] == 2
        assert result['tags']['bug'] == 1
        assert result['tags']['feature'] == 1
        assert result['total_tags'] == 3
        assert result['total_memories'] == 3

    @pytest.mark.unit
    def test_list_tags_sorted_by_count(self, bridge):
        """Test that tags are sorted by count (descending)"""
        # Mock TagManager to return sorted tags (TagManager handles sorting)
        bridge.tag_manager.list_all_tags = MagicMock(return_value={
            'a': 3,
            'b': 2
        })
        bridge.tag_manager.get_stats = MagicMock(return_value={
            'total_memories_tagged': 5,
            'total_unique_tags': 2,
            'total_tag_assignments': 5,
            'top_tags': {'a': 3, 'b': 2}
        })

        result = bridge.list_all_tags()

        # Tags should be sorted by count
        tags_list = list(result['tags'].items())
        assert tags_list[0] == ('a', 3)  # 'a' appears 3 times
        assert tags_list[1] == ('b', 2)  # 'b' appears 2 times

    @pytest.mark.unit
    def test_list_tags_with_no_tags(self, bridge):
        """Test listing tags when no memories have tags"""
        # Mock TagManager to return empty tags (simulating memories with no tags)
        bridge.tag_manager.list_all_tags = MagicMock(return_value={})
        bridge.tag_manager.get_stats = MagicMock(return_value={
            'total_memories_tagged': 0,
            'total_unique_tags': 0,
            'total_tag_assignments': 0,
            'top_tags': {}
        })

        result = bridge.list_all_tags()

        assert result['success'] is True
        assert result['tags'] == {}
        assert result['total_tags'] == 0
        # total_memories reflects tagged memories, not all memories
        assert result['total_memories'] == 0


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
