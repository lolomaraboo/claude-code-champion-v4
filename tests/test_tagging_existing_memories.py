#!/usr/bin/env python3
"""
Tests for adding tags to existing memories

These tests verify:
- Adding tags to existing memories
- Merging vs replacing tags
- Updating memory with tags via update_memory()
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


class TestAddTagsToExistingMemory:
    """Test adding tags to existing memories"""

    @pytest.mark.unit
    @patch('requests.get')
    @patch('requests.put')
    def test_add_tags_to_memory_merge(self, mock_put, mock_get, bridge):
        """Test adding tags to existing memory (merge mode)"""
        # Mock get_all_memories to return existing memory
        mock_get_response = MagicMock()
        mock_get_response.status_code = 200
        mock_get_response.json.return_value = {
            'success': True,
            'memories': {
                'results': [
                    {
                        'id': 'mem-123',
                        'memory': 'Fixed authentication bug',
                        'metadata': {
                            'type': 'decision',
                            'tags': ['bug']  # Existing tag
                        }
                    }
                ]
            }
        }
        mock_get_response.raise_for_status = MagicMock()
        mock_get.return_value = mock_get_response

        # Mock TagManager methods
        # Initially has 'bug' tag
        bridge.tag_manager.get_tags = MagicMock(side_effect=[
            ['bug'],  # Before adding
            ['bug', 'security', 'urgent']  # After merging (sorted)
        ])
        bridge.tag_manager.add_tags = MagicMock()

        # Add new tags (should merge with existing)
        result = bridge.add_tags_to_memory('mem-123', ['urgent', 'security'], replace=False)

        assert result['success'] is True
        assert 'mem-123' in result['memory_id']
        assert 'urgent' in result['tags_added']
        assert 'security' in result['tags_added']
        # Final tags should include old + new
        assert 'bug' in result['final_tags']
        assert 'urgent' in result['final_tags']
        assert 'security' in result['final_tags']

    @pytest.mark.unit
    @patch('requests.get')
    @patch('requests.put')
    def test_add_tags_to_memory_replace(self, mock_put, mock_get, bridge):
        """Test replacing tags on existing memory"""
        # Mock get_all_memories
        mock_get_response = MagicMock()
        mock_get_response.status_code = 200
        mock_get_response.json.return_value = {
            'success': True,
            'memories': {
                'results': [
                    {
                        'id': 'mem-456',
                        'memory': 'Old task',
                        'metadata': {
                            'type': 'pattern',
                            'tags': ['old-tag', 'obsolete']
                        }
                    }
                ]
            }
        }
        mock_get_response.raise_for_status = MagicMock()
        mock_get.return_value = mock_get_response

        # Mock update
        mock_put_response = MagicMock()
        mock_put_response.status_code = 200
        mock_put_response.json.return_value = {'success': True}
        mock_put_response.raise_for_status = MagicMock()
        mock_put.return_value = mock_put_response

        # Replace tags
        result = bridge.add_tags_to_memory('mem-456', ['new-tag', 'updated'], replace=True)

        assert result['success'] is True
        # Old tags should be gone
        assert 'old-tag' not in result['final_tags']
        assert 'obsolete' not in result['final_tags']
        # Only new tags should remain
        assert 'new-tag' in result['final_tags']
        assert 'updated' in result['final_tags']

    @pytest.mark.unit
    @patch('requests.get')
    def test_add_tags_to_nonexistent_memory(self, mock_get, bridge):
        """Test adding tags to non-existent memory"""
        # Mock get_all_memories with no matching memory
        mock_get_response = MagicMock()
        mock_get_response.status_code = 200
        mock_get_response.json.return_value = {
            'success': True,
            'memories': {'results': []}
        }
        mock_get_response.raise_for_status = MagicMock()
        mock_get.return_value = mock_get_response

        result = bridge.add_tags_to_memory('nonexistent-id', ['tag1'])

        assert result['success'] is False
        assert 'not found' in result['error']


class TestUpdateMemoryWithTags:
    """Test updating memory with tags parameter"""

    @pytest.mark.unit
    @patch('requests.put')
    def test_update_memory_content_and_tags(self, mock_put, bridge):
        """Test updating both content and tags"""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {'success': True}
        mock_response.raise_for_status = MagicMock()
        mock_put.return_value = mock_response

        result = bridge.update_memory('mem-789', 'New content', tags=['updated', 'v2'])

        assert mock_put.called
        call_args = mock_put.call_args
        payload = call_args[1]['json']

        assert payload['content'] == 'New content'
        assert 'metadata' in payload
        assert 'tags' in payload['metadata']
        assert 'updated' in payload['metadata']['tags']
        assert 'v2' in payload['metadata']['tags']

    @pytest.mark.unit
    @patch('requests.put')
    def test_update_memory_tags_only(self, mock_put, bridge):
        """Test updating only tags without changing content"""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {'success': True}
        mock_response.raise_for_status = MagicMock()
        mock_put.return_value = mock_response

        result = bridge.update_memory('mem-999', tags=['urgent'])

        call_args = mock_put.call_args
        payload = call_args[1]['json']

        # Content should not be in payload
        assert 'content' not in payload
        # Tags should be present
        assert 'metadata' in payload
        assert payload['metadata']['tags'] == ['urgent']

    @pytest.mark.unit
    @patch('requests.put')
    def test_update_memory_backward_compatible(self, mock_put, bridge):
        """Test that update_memory still works with just content (backward compatible)"""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {'success': True}
        mock_response.raise_for_status = MagicMock()
        mock_put.return_value = mock_response

        # Old style: just content
        result = bridge.update_memory('mem-old', 'Updated content')

        call_args = mock_put.call_args
        payload = call_args[1]['json']

        assert payload['content'] == 'Updated content'
        # metadata and tags should not be in payload
        assert 'metadata' not in payload


class TestTagNormalizationInUpdate:
    """Test tag normalization in update operations"""

    @pytest.mark.unit
    @patch('requests.put')
    def test_tags_normalized_in_update(self, mock_put, bridge):
        """Test that tags are normalized in update_memory"""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {'success': True}
        mock_response.raise_for_status = MagicMock()
        mock_put.return_value = mock_response

        result = bridge.update_memory('mem-norm', tags=['  URGENT  ', 'Bug', 'API-ERROR'])

        call_args = mock_put.call_args
        payload = call_args[1]['json']

        # Tags should be normalized
        assert payload['metadata']['tags'] == ['urgent', 'bug', 'api-error']


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
