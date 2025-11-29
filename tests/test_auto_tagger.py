#!/usr/bin/env python3
"""
Tests for AI-powered auto-tagging system
"""

import json
import os
import sys
from pathlib import Path
from unittest.mock import MagicMock, Mock, patch

import pytest

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from auto_tagger import AutoTagger


class TestAutoTagger:
    """Test suite for AutoTagger"""

    def test_init_without_api_key(self):
        """Test initialization fails without API key"""
        with patch.dict(os.environ, {}, clear=True):
            with pytest.raises(ValueError, match="OpenAI API key required"):
                AutoTagger()

    def test_init_with_api_key(self):
        """Test successful initialization with API key"""
        with patch.dict(os.environ, {"OPENAI_API_KEY": "test-key"}):
            tagger = AutoTagger()
            assert tagger.api_key == "test-key"
            assert tagger.model == "gpt-4o-mini"

    def test_init_custom_model(self):
        """Test initialization with custom model"""
        with patch.dict(os.environ, {"OPENAI_API_KEY": "test-key"}):
            tagger = AutoTagger(model="gpt-4")
            assert tagger.model == "gpt-4"

    def test_suggest_tags_empty_content(self):
        """Test suggest_tags with empty content"""
        with patch.dict(os.environ, {"OPENAI_API_KEY": "test-key"}):
            tagger = AutoTagger()
            result = tagger.suggest_tags("")
            assert result["success"] is False
            assert "Empty content" in result["error"]

    @patch("auto_tagger.OpenAI")
    def test_suggest_tags_success(self, mock_openai_class):
        """Test successful tag suggestion"""
        # Mock OpenAI response
        mock_response = Mock()
        mock_response.choices = [
            Mock(
                message=Mock(
                    content=json.dumps(
                        {
                            "tags": ["bug", "urgent", "auth"],
                            "confidence": 0.9,
                            "reasoning": "Authentication security issue requiring immediate attention",
                        }
                    )
                )
            )
        ]

        mock_client = Mock()
        mock_client.chat.completions.create.return_value = mock_response
        mock_openai_class.return_value = mock_client

        with patch.dict(os.environ, {"OPENAI_API_KEY": "test-key"}):
            tagger = AutoTagger()
            result = tagger.suggest_tags(
                content="Critical security vulnerability in authentication module",
                memory_type="decision",
                existing_tags=["bug", "feature", "urgent"],
                max_tags=3,
            )

            assert result["success"] is True
            assert result["suggested_tags"] == ["bug", "urgent", "auth"]
            assert result["confidence"] == 0.9
            assert "authentication" in result["reasoning"].lower()

    @patch("auto_tagger.OpenAI")
    def test_suggest_tags_with_markdown_response(self, mock_openai_class):
        """Test parsing JSON from markdown code blocks"""
        # Mock OpenAI response with markdown
        mock_response = Mock()
        mock_response.choices = [
            Mock(
                message=Mock(
                    content="""```json
{
    "tags": ["feature", "api", "v2"],
    "confidence": 0.85,
    "reasoning": "New API endpoint development"
}
```"""
                )
            )
        ]

        mock_client = Mock()
        mock_client.chat.completions.create.return_value = mock_response
        mock_openai_class.return_value = mock_client

        with patch.dict(os.environ, {"OPENAI_API_KEY": "test-key"}):
            tagger = AutoTagger()
            result = tagger.suggest_tags("Implemented new REST API endpoint for user management")

            assert result["success"] is True
            assert result["suggested_tags"] == ["feature", "api", "v2"]
            assert result["confidence"] == 0.85

    @patch("auto_tagger.OpenAI")
    def test_suggest_tags_api_error(self, mock_openai_class):
        """Test handling of API errors"""
        mock_client = Mock()
        mock_client.chat.completions.create.side_effect = Exception("API Error: Rate limit exceeded")
        mock_openai_class.return_value = mock_client

        with patch.dict(os.environ, {"OPENAI_API_KEY": "test-key"}):
            tagger = AutoTagger()
            result = tagger.suggest_tags("Some content")

            assert result["success"] is False
            assert "API Error" in result["error"]

    def test_parse_ai_response_valid_json(self):
        """Test parsing valid JSON response"""
        with patch.dict(os.environ, {"OPENAI_API_KEY": "test-key"}):
            tagger = AutoTagger()
            response = json.dumps(
                {"tags": ["tag1", "tag2", "tag3"], "confidence": 0.8, "reasoning": "Test reasoning"}
            )

            result = tagger._parse_ai_response(response)

            assert result["suggested_tags"] == ["tag1", "tag2", "tag3"]
            assert result["confidence"] == 0.8
            assert result["reasoning"] == "Test reasoning"

    def test_parse_ai_response_with_uppercase_tags(self):
        """Test tag normalization to lowercase"""
        with patch.dict(os.environ, {"OPENAI_API_KEY": "test-key"}):
            tagger = AutoTagger()
            response = json.dumps({"tags": ["Bug", "URGENT", "Auth"], "confidence": 0.9})

            result = tagger._parse_ai_response(response)

            assert result["suggested_tags"] == ["bug", "urgent", "auth"]

    def test_parse_ai_response_fallback(self):
        """Test fallback parsing for non-JSON responses"""
        with patch.dict(os.environ, {"OPENAI_API_KEY": "test-key"}):
            tagger = AutoTagger()
            response = "The suggested tags are: bug, urgent, security"

            result = tagger._parse_ai_response(response)

            # Should attempt to extract tags
            assert isinstance(result["suggested_tags"], list)
            assert result["confidence"] == 0.7  # Lower confidence for fallback

    def test_build_prompt_basic(self):
        """Test prompt building with basic parameters"""
        with patch.dict(os.environ, {"OPENAI_API_KEY": "test-key"}):
            tagger = AutoTagger()
            prompt = tagger._build_prompt(
                content="Test content", memory_type="decision", existing_tags=None, max_tags=4, use_vocabulary=False
            )

            assert "Test content" in prompt
            assert "decision" in prompt
            assert "4" in prompt
            assert "JSON" in prompt

    def test_build_prompt_with_vocabulary(self):
        """Test prompt building with existing vocabulary"""
        with patch.dict(os.environ, {"OPENAI_API_KEY": "test-key"}):
            tagger = AutoTagger()
            existing_tags = ["bug", "feature", "urgent", "api"]
            prompt = tagger._build_prompt(
                content="Test content", memory_type=None, existing_tags=existing_tags, max_tags=3, use_vocabulary=True
            )

            assert "Test content" in prompt
            assert "existing vocabulary" in prompt.lower()
            assert "bug" in prompt

    @patch("auto_tagger.OpenAI")
    def test_batch_suggest_tags(self, mock_openai_class):
        """Test batch processing of multiple memories"""
        # Mock OpenAI responses
        def create_response(tags):
            mock_resp = Mock()
            mock_resp.choices = [Mock(message=Mock(content=json.dumps({"tags": tags, "confidence": 0.8})))]
            return mock_resp

        mock_client = Mock()
        mock_client.chat.completions.create.side_effect = [
            create_response(["bug", "urgent"]),
            create_response(["feature", "api"]),
            create_response(["refactor", "performance"]),
        ]
        mock_openai_class.return_value = mock_client

        with patch.dict(os.environ, {"OPENAI_API_KEY": "test-key"}):
            tagger = AutoTagger()

            memories = [
                {"id": "mem-1", "content": "Fix critical bug", "type": "issue"},
                {"id": "mem-2", "content": "Add new API endpoint", "type": "feature"},
                {"id": "mem-3", "content": "Optimize database queries", "type": "pattern"},
            ]

            # Suppress print output
            with patch("builtins.print"):
                results = tagger.batch_suggest_tags(memories=memories, max_tags=3)

            assert len(results) == 3
            assert results["mem-1"]["suggested_tags"] == ["bug", "urgent"]
            assert results["mem-2"]["suggested_tags"] == ["feature", "api"]
            assert results["mem-3"]["suggested_tags"] == ["refactor", "performance"]

    def test_get_tag_recommendations(self):
        """Test getting recommendations with confidence scores"""
        with patch.dict(os.environ, {"OPENAI_API_KEY": "test-key"}):
            tagger = AutoTagger()

            # Mock suggest_tags to return known results
            mock_result = {
                "success": True,
                "suggested_tags": ["urgent", "bug", "security", "auth"],
                "confidence": 0.9,
            }

            with patch.object(tagger, "suggest_tags", return_value=mock_result):
                recommendations = tagger.get_tag_recommendations("Security vulnerability found", top_n=4)

                assert len(recommendations) == 4
                # First tag should have highest confidence
                assert recommendations[0] == ("urgent", 0.9)
                # Confidence should decay for subsequent tags
                assert recommendations[1][1] < recommendations[0][1]
                assert recommendations[2][1] < recommendations[1][1]

    def test_get_tag_recommendations_failure(self):
        """Test recommendations when suggestion fails"""
        with patch.dict(os.environ, {"OPENAI_API_KEY": "test-key"}):
            tagger = AutoTagger()

            mock_result = {"success": False, "error": "API error"}

            with patch.object(tagger, "suggest_tags", return_value=mock_result):
                recommendations = tagger.get_tag_recommendations("Some content")

                assert recommendations == []


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
