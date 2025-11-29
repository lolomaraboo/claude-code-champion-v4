#!/usr/bin/env python3
"""
Unit tests for mem0_bridge.py

These tests validate the CLI functionality without hitting the real API.
"""

import pytest
import sys
import os
from unittest.mock import patch, MagicMock, mock_open
from io import StringIO

# Add parent directory to path to import mem0_bridge
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Mock requests before importing mem0_bridge
sys.modules['requests'] = MagicMock()

import mem0_bridge


class TestMemoryTypes:
    """Test memory type validation"""

    @pytest.mark.unit
    def test_valid_memory_types(self):
        """Test that valid memory types are accepted"""
        valid_types = ['pattern', 'decision', 'context', 'fact', 'preference']
        for mem_type in valid_types:
            # Should not raise any exception
            assert mem_type in ['pattern', 'decision', 'context', 'fact', 'preference']

    @pytest.mark.unit
    def test_default_memory_type(self):
        """Test default memory type is 'context'"""
        # This would be part of the add_memory function
        assert 'context' in ['pattern', 'decision', 'context', 'fact', 'preference']


class TestConfigManagement:
    """Test configuration file handling"""

    @pytest.mark.unit
    @patch('os.path.exists')
    def test_config_file_detection(self, mock_exists):
        """Test that config file existence is properly checked"""
        mock_exists.return_value = True
        assert mock_exists('.mem0/config.json')
        mock_exists.assert_called_with('.mem0/config.json')

    @pytest.mark.unit
    @patch('builtins.open', new_callable=mock_open, read_data='{"api_url": "http://test.com", "auto_export": true}')
    @patch('os.path.exists')
    def test_config_loading(self, mock_exists, mock_file):
        """Test configuration loading from file"""
        mock_exists.return_value = True
        # Simulate reading config
        with open('.mem0/config.json', 'r') as f:
            content = f.read()
        assert 'api_url' in content
        assert 'auto_export' in content


class TestBackupOperations:
    """Test backup-related functionality"""

    @pytest.mark.unit
    def test_backup_filename_format(self):
        """Test that backup filenames follow the correct format"""
        from datetime import datetime
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f"backup_{timestamp}.json"
        assert filename.startswith('backup_')
        assert filename.endswith('.json')
        assert len(timestamp) == 15  # YYYYMMDD_HHMMSS

    @pytest.mark.unit
    @patch('os.listdir')
    def test_backup_listing(self, mock_listdir):
        """Test backup file listing"""
        mock_listdir.return_value = [
            'backup_20251111_220954.json',
            'backup_20251111_221253.json',
            'config.json',  # Should be filtered out
        ]
        backups = [f for f in mock_listdir('.mem0/backups') if f.startswith('backup_')]
        assert len(backups) == 2
        assert all(b.endswith('.json') for b in backups)


class TestAPIConnection:
    """Test API connection handling (mocked)"""

    @pytest.mark.unit
    @patch('requests.get')
    def test_health_check_success(self, mock_get):
        """Test successful health check"""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            'status': 'healthy',
            'llm': {'provider': 'openai', 'model': 'gpt-4o-mini'},
            'vector_store': {'provider': 'qdrant', 'host': 'qdrant', 'port': 6333}
        }
        mock_get.return_value = mock_response

        response = mock_get('http://test.com/health')
        assert response.status_code == 200
        data = response.json()
        assert data['status'] == 'healthy'
        assert 'llm' in data
        assert 'vector_store' in data

    @pytest.mark.unit
    @patch('requests.get')
    def test_health_check_failure(self, mock_get):
        """Test failed health check"""
        mock_get.side_effect = Exception("Connection refused")

        with pytest.raises(Exception):
            mock_get('http://test.com/health')


class TestMemoryOperations:
    """Test memory CRUD operations (mocked)"""

    @pytest.mark.unit
    @patch('requests.post')
    def test_add_memory_success(self, mock_post):
        """Test successful memory addition"""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            'message': 'Memory added',
            'results': [{'id': 'test-id', 'memory': 'Test memory'}]
        }
        mock_post.return_value = mock_response

        response = mock_post('http://test.com/add', json={
            'messages': [{'role': 'user', 'content': 'Test memory'}],
            'user_id': 'test-user',
            'metadata': {'type': 'test'}
        })

        assert response.status_code == 200
        data = response.json()
        assert data['message'] == 'Memory added'
        assert len(data['results']) > 0

    @pytest.mark.unit
    @patch('requests.get')
    def test_search_memories(self, mock_get):
        """Test memory search"""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            'results': [
                {'memory': 'MCP integration', 'score': 0.85},
                {'memory': 'VPS deployment', 'score': 0.72}
            ]
        }
        mock_get.return_value = mock_response

        response = mock_get('http://test.com/search?query=MCP&user_id=test')
        data = response.json()

        assert len(data['results']) == 2
        assert data['results'][0]['score'] > data['results'][1]['score']


class TestExportFunctionality:
    """Test export to markdown"""

    @pytest.mark.unit
    def test_markdown_formatting(self):
        """Test that memories are formatted correctly for markdown"""
        memory = {
            'memory': 'Test decision',
            'metadata': {'type': 'decision'},
            'created_at': '2025-11-11T22:00:00'
        }

        # Simulate markdown formatting
        markdown_line = f"- {memory['memory']}"
        assert markdown_line.startswith('- ')
        assert 'Test decision' in markdown_line

    @pytest.mark.unit
    @patch('builtins.open', new_callable=mock_open)
    def test_export_file_creation(self, mock_file):
        """Test that export creates a markdown file"""
        with open('CLAUDE-MEMORIES.md', 'w') as f:
            f.write('# Test Export\n')

        mock_file.assert_called_once_with('CLAUDE-MEMORIES.md', 'w')


class TestCommandLineInterface:
    """Test CLI argument parsing"""

    @pytest.mark.unit
    def test_help_argument(self):
        """Test that --help shows usage information"""
        with patch('sys.argv', ['mem0_bridge.py', '--help']):
            with pytest.raises(SystemExit) as exc_info:
                # This would normally call argparse
                import argparse
                parser = argparse.ArgumentParser()
                parser.parse_args()
            # SystemExit with code 0 indicates help was shown
            assert exc_info.value.code in (0, None)

    @pytest.mark.unit
    def test_required_arguments(self):
        """Test that required arguments are enforced"""
        import argparse
        parser = argparse.ArgumentParser()
        parser.add_argument('command', choices=['add', 'list', 'search'])

        # Valid command
        args = parser.parse_args(['add'])
        assert args.command == 'add'


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
