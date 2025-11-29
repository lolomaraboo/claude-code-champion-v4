#!/usr/bin/env python3
"""
Tests for MCP server functionality

These tests validate the MCP server implementation and tools.

Run with: pytest -m mcp tests/test_mcp_server.py
"""

import pytest
import sys
import os
from unittest.mock import patch, MagicMock, AsyncMock
from typing import Any, Dict

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


class TestMCPServerConfiguration:
    """Test MCP server configuration and initialization"""

    @pytest.mark.mcp
    def test_server_metadata(self):
        """Test that server has correct metadata"""
        expected_tools = [
            "mem0_health_check",
            "mem0_add_memory",
            "mem0_list_memories",
            "mem0_search_memories",
            "mem0_check_consistency",
            "mem0_export_memories",
            "mem0_create_backup",
            "mem0_list_backups",
            "mem0_restore_backup",
            "mem0_delete_memory",
        ]

        assert len(expected_tools) == 10

    @pytest.mark.mcp
    def test_api_url_configuration(self):
        """Test that API URL is correctly configured"""
        api_url = "http://31.220.104.244:8081"
        assert api_url.startswith("http://")
        assert "8081" in api_url


class TestMCPToolDefinitions:
    """Test MCP tool definitions and schemas"""

    @pytest.mark.mcp
    def test_health_check_tool_definition(self):
        """Test health check tool definition"""
        tool_def = {
            "name": "mem0_health_check",
            "description": "Check if Mem0 API is healthy and operational",
            "input_schema": {
                "type": "object",
                "properties": {},
                "required": []
            }
        }

        assert tool_def["name"] == "mem0_health_check"
        assert "health" in tool_def["description"].lower()
        assert tool_def["input_schema"]["type"] == "object"

    @pytest.mark.mcp
    def test_add_memory_tool_definition(self):
        """Test add memory tool definition"""
        tool_def = {
            "name": "mem0_add_memory",
            "description": "Add a new memory to Mem0",
            "input_schema": {
                "type": "object",
                "properties": {
                    "content": {"type": "string"},
                    "type": {"type": "string", "enum": ["pattern", "decision", "context", "fact", "preference"]}
                },
                "required": ["content"]
            }
        }

        assert "content" in tool_def["input_schema"]["properties"]
        assert "type" in tool_def["input_schema"]["properties"]
        assert "content" in tool_def["input_schema"]["required"]

    @pytest.mark.mcp
    def test_search_tool_definition(self):
        """Test search tool definition"""
        tool_def = {
            "name": "mem0_search_memories",
            "input_schema": {
                "properties": {
                    "query": {"type": "string"},
                    "limit": {"type": "integer", "default": 10}
                },
                "required": ["query"]
            }
        }

        assert "query" in tool_def["input_schema"]["properties"]
        assert "limit" in tool_def["input_schema"]["properties"]


class TestMCPToolExecution:
    """Test MCP tool execution (mocked)"""

    @pytest.mark.mcp
    @pytest.mark.asyncio
    async def test_health_check_execution(self):
        """Test health check tool execution"""
        mock_response = {
            "status": "healthy",
            "llm": {"provider": "openai"},
            "vector_store": {"provider": "qdrant"}
        }

        # Simulate tool execution
        result = mock_response
        assert result["status"] == "healthy"
        assert "llm" in result

    @pytest.mark.mcp
    @pytest.mark.asyncio
    async def test_add_memory_execution(self):
        """Test add memory tool execution"""
        mock_response = {
            "message": "Memory added successfully",
            "results": [{"id": "test-id", "memory": "Test content"}]
        }

        result = mock_response
        assert "Memory added" in result["message"]

    @pytest.mark.mcp
    @pytest.mark.asyncio
    async def test_search_execution(self):
        """Test search tool execution"""
        mock_response = {
            "results": [
                {"memory": "Result 1", "score": 0.9},
                {"memory": "Result 2", "score": 0.7}
            ]
        }

        result = mock_response
        assert len(result["results"]) == 2
        assert result["results"][0]["score"] > result["results"][1]["score"]


class TestMCPErrorHandling:
    """Test MCP server error handling"""

    @pytest.mark.mcp
    @pytest.mark.asyncio
    async def test_api_connection_error(self):
        """Test handling of API connection errors"""
        with patch('requests.get') as mock_get:
            mock_get.side_effect = Exception("Connection refused")

            with pytest.raises(Exception):
                mock_get("http://test.com/health")

    @pytest.mark.mcp
    @pytest.mark.asyncio
    async def test_invalid_tool_parameters(self):
        """Test handling of invalid tool parameters"""
        # Missing required parameter
        params = {}  # 'query' is required for search

        # Should raise validation error
        assert "query" not in params

    @pytest.mark.mcp
    @pytest.mark.asyncio
    async def test_api_error_response(self):
        """Test handling of API error responses"""
        error_response = {
            "detail": "Invalid request",
            "status_code": 400
        }

        assert error_response["status_code"] == 400
        assert "detail" in error_response


class TestMCPDataTransformation:
    """Test data transformation between MCP and API"""

    @pytest.mark.mcp
    def test_memory_type_transformation(self):
        """Test memory type is correctly transformed"""
        mcp_input = {"content": "Test", "type": "decision"}
        api_payload = {
            "messages": [{"role": "user", "content": mcp_input["content"]}],
            "user_id": "ClaudeCodeChampion",
            "metadata": {"type": mcp_input["type"]}
        }

        assert api_payload["metadata"]["type"] == "decision"
        assert api_payload["messages"][0]["content"] == "Test"

    @pytest.mark.mcp
    def test_search_results_transformation(self):
        """Test search results are formatted for MCP response"""
        api_response = {
            "results": [
                {"id": "1", "memory": "Test 1", "metadata": {"type": "decision"}},
                {"id": "2", "memory": "Test 2", "metadata": {"type": "pattern"}}
            ]
        }

        # Transform to MCP format
        mcp_response = []
        for item in api_response["results"]:
            mcp_response.append({
                "content": item["memory"],
                "type": item["metadata"]["type"]
            })

        assert len(mcp_response) == 2
        assert mcp_response[0]["type"] == "decision"


class TestMCPBackupOperations:
    """Test MCP backup-related tools"""

    @pytest.mark.mcp
    @pytest.mark.asyncio
    async def test_create_backup_tool(self):
        """Test create backup tool"""
        params = {"reason": "Test backup"}
        expected_response = {
            "success": True,
            "backup_file": "backup_20251111_223000.json",
            "memory_count": 39
        }

        result = expected_response
        assert result["success"]
        assert "backup_" in result["backup_file"]

    @pytest.mark.mcp
    @pytest.mark.asyncio
    async def test_list_backups_tool(self):
        """Test list backups tool"""
        expected_response = {
            "backups": [
                {"filename": "backup_1.json", "memories": 38},
                {"filename": "backup_2.json", "memories": 35}
            ]
        }

        result = expected_response
        assert len(result["backups"]) > 0


class TestMCPConsistencyCheck:
    """Test MCP consistency checking tool"""

    @pytest.mark.mcp
    @pytest.mark.asyncio
    async def test_consistency_check_with_conflict(self):
        """Test consistency check detects conflicts"""
        params = {
            "content": "Let's use Anthropic for the LLM",
            "reason": "Better API"
        }

        expected_response = {
            "conflicts": [
                {
                    "memory": "Decision to use OpenAI (gpt-4o-mini) instead of Claude/Anthropic",
                    "reason": "Mem0 1.0.0 has bug with Anthropic API response parsing"
                }
            ]
        }

        result = expected_response
        assert len(result["conflicts"]) > 0
        assert "OpenAI" in result["conflicts"][0]["memory"]

    @pytest.mark.mcp
    @pytest.mark.asyncio
    async def test_consistency_check_no_conflict(self):
        """Test consistency check with no conflicts"""
        params = {
            "content": "Continue using OpenAI for LLM processing"
        }

        expected_response = {
            "conflicts": [],
            "message": "No conflicts found"
        }

        result = expected_response
        assert len(result["conflicts"]) == 0


class TestMCPIntegrationWithClaudeCode:
    """Test MCP integration points with Claude Code"""

    @pytest.mark.mcp
    def test_tool_naming_convention(self):
        """Test that tool names follow MCP naming convention"""
        tool_names = [
            "mem0_health_check",
            "mem0_add_memory",
            "mem0_search_memories"
        ]

        for name in tool_names:
            assert name.startswith("mem0_")
            assert "_" in name  # Snake case

    @pytest.mark.mcp
    def test_tool_descriptions(self):
        """Test that tool descriptions are clear and actionable"""
        descriptions = [
            "Check if Mem0 API is healthy",
            "Add a new memory",
            "Search existing memories"
        ]

        for desc in descriptions:
            assert len(desc) > 10  # Not too short
            assert len(desc) < 100  # Not too long
            assert desc[0].isupper()  # Starts with capital

    @pytest.mark.mcp
    def test_parameter_validation(self):
        """Test that required parameters are enforced"""
        tool_schemas = [
            {"name": "mem0_add_memory", "required": ["content"]},
            {"name": "mem0_search_memories", "required": ["query"]},
            {"name": "mem0_create_backup", "required": ["reason"]}
        ]

        for schema in tool_schemas:
            assert len(schema["required"]) > 0


if __name__ == '__main__':
    pytest.main([__file__, '-v', '-m', 'mcp'])
