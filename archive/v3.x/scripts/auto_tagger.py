#!/usr/bin/env python3
"""
AI-Powered Auto-Tagging System for ClaudeCodeChampion

Uses OpenAI GPT models to automatically analyze memory content and suggest relevant tags.

Features:
- Intelligent tag suggestion based on content analysis
- Batch processing for multiple memories
- Configurable tag limits and confidence thresholds
- Support for both new and existing memories
- Smart categorization using existing tag vocabulary
"""

import json
import os
import sys
from datetime import datetime
from typing import Dict, List, Optional, Tuple

try:
    import openai
    from openai import OpenAI
except ImportError:
    print("Error: openai package not installed. Install with: pip install openai")
    sys.exit(1)


class AutoTagger:
    """AI-powered automatic tagging system"""

    def __init__(self, api_key: str = None, model: str = "gpt-4o-mini"):
        """Initialize auto-tagger

        Args:
            api_key: OpenAI API key (defaults to OPENAI_API_KEY env var)
            model: OpenAI model to use (default: gpt-4o-mini)
        """
        self.api_key = api_key or os.getenv("OPENAI_API_KEY")
        if not self.api_key:
            raise ValueError(
                "OpenAI API key required. Set OPENAI_API_KEY environment variable "
                "or pass api_key parameter"
            )

        self.model = model
        self.client = OpenAI(api_key=self.api_key)

        # Tag categories for better suggestions
        self.common_categories = {
            "priority": ["urgent", "high-priority", "low-priority", "critical"],
            "status": ["todo", "in-progress", "done", "blocked", "wip"],
            "area": ["auth", "api", "ui", "database", "testing", "docs", "backend", "frontend"],
            "type": ["bug", "feature", "refactor", "performance", "security"],
            "phase": ["mvp", "v1", "v2", "beta", "production"],
        }

    def suggest_tags(
        self,
        content: str,
        memory_type: str = None,
        existing_tags: List[str] = None,
        max_tags: int = 4,
        use_vocabulary: bool = True,
    ) -> Dict:
        """Suggest tags for memory content using AI

        Args:
            content: Memory content to analyze
            memory_type: Type of memory (decision, pattern, context, etc.)
            existing_tags: List of all existing tags in the system (for vocabulary)
            max_tags: Maximum number of tags to suggest
            use_vocabulary: If True, prefer tags from existing vocabulary

        Returns:
            Dict with suggested tags, confidence scores, and reasoning
        """
        if not content or not content.strip():
            return {
                "success": False,
                "error": "Empty content",
                "suggested_tags": [],
            }

        # Build the prompt
        prompt = self._build_prompt(content, memory_type, existing_tags, max_tags, use_vocabulary)

        try:
            # Call OpenAI API
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": "You are an expert at categorizing and tagging technical content. "
                        "You provide concise, relevant tags that help organize information.",
                    },
                    {"role": "user", "content": prompt},
                ],
                temperature=0.3,  # Lower temperature for more consistent results
                max_tokens=300,
            )

            # Parse response
            result_text = response.choices[0].message.content.strip()
            result = self._parse_ai_response(result_text)

            # Add metadata
            result["success"] = True
            result["model"] = self.model
            result["timestamp"] = datetime.now().isoformat()

            return result

        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "suggested_tags": [],
            }

    def _build_prompt(
        self,
        content: str,
        memory_type: Optional[str],
        existing_tags: Optional[List[str]],
        max_tags: int,
        use_vocabulary: bool,
    ) -> str:
        """Build the prompt for AI tag suggestion"""

        prompt_parts = [
            f"Analyze this memory content and suggest {max_tags} concise, relevant tags:\n",
            f"\nContent: {content}\n",
        ]

        if memory_type:
            prompt_parts.append(f"\nMemory Type: {memory_type}\n")

        if use_vocabulary and existing_tags:
            # Show existing vocabulary
            vocab_sample = existing_tags[:50]  # Limit to top 50
            prompt_parts.append(
                f"\nPrefer tags from existing vocabulary (if relevant): {', '.join(vocab_sample)}\n"
            )

        prompt_parts.append("\nGuidelines:")
        prompt_parts.append("- Keep tags short (1-2 words)")
        prompt_parts.append("- Use lowercase")
        prompt_parts.append("- Use hyphens for multi-word tags (e.g., 'high-priority')")
        prompt_parts.append("- Focus on: priority, status, technical area, type of work")
        prompt_parts.append("- Be specific and actionable")

        prompt_parts.append(
            "\n\nRespond in JSON format:\n"
            "{\n"
            '  "tags": ["tag1", "tag2", "tag3"],\n'
            '  "confidence": 0.9,\n'
            '  "reasoning": "Brief explanation of why these tags fit"\n'
            "}"
        )

        return "".join(prompt_parts)

    def _parse_ai_response(self, response_text: str) -> Dict:
        """Parse AI response into structured format"""
        try:
            # Try to parse as JSON first
            # Extract JSON from markdown code blocks if present
            if "```json" in response_text:
                start = response_text.find("```json") + 7
                end = response_text.find("```", start)
                response_text = response_text[start:end].strip()
            elif "```" in response_text:
                start = response_text.find("```") + 3
                end = response_text.find("```", start)
                response_text = response_text[start:end].strip()

            result = json.loads(response_text)

            # Normalize tags
            suggested_tags = result.get("tags", [])
            normalized_tags = [tag.lower().strip() for tag in suggested_tags if tag.strip()]

            return {
                "suggested_tags": normalized_tags,
                "confidence": result.get("confidence", 0.8),
                "reasoning": result.get("reasoning", ""),
            }

        except json.JSONDecodeError:
            # Fallback: extract tags from text
            # Look for patterns like "tags: tag1, tag2, tag3"
            import re

            tags = []
            tag_match = re.search(r"tags?:\s*\[?([^\]]+)\]?", response_text, re.IGNORECASE)
            if tag_match:
                tags_str = tag_match.group(1)
                tags = [t.strip().strip('"').strip("'") for t in tags_str.split(",")]

            return {
                "suggested_tags": [t.lower() for t in tags if t],
                "confidence": 0.7,
                "reasoning": "Parsed from text response",
            }

    def batch_suggest_tags(
        self,
        memories: List[Dict],
        max_tags: int = 4,
        use_vocabulary: bool = True,
        existing_tags: List[str] = None,
    ) -> Dict:
        """Suggest tags for multiple memories in batch

        Args:
            memories: List of memory dicts with 'id', 'content', 'type' keys
            max_tags: Maximum tags per memory
            use_vocabulary: Use existing vocabulary
            existing_tags: List of existing tags

        Returns:
            Dict mapping memory_id -> suggestion result
        """
        results = {}
        total = len(memories)

        print(f"\n🤖 AI Auto-Tagging: Processing {total} memories...\n")

        for idx, memory in enumerate(memories, 1):
            memory_id = memory.get("id", f"unknown-{idx}")
            content = memory.get("content", "")
            memory_type = memory.get("type", None)

            print(f"[{idx}/{total}] Analyzing: {content[:60]}...")

            result = self.suggest_tags(
                content=content,
                memory_type=memory_type,
                existing_tags=existing_tags,
                max_tags=max_tags,
                use_vocabulary=use_vocabulary,
            )

            results[memory_id] = result

            if result.get("success"):
                tags = result.get("suggested_tags", [])
                print(f"           Tags: {', '.join(tags)}")
            else:
                print(f"           Error: {result.get('error', 'Unknown error')}")

        print(f"\n✅ Completed: {len([r for r in results.values() if r.get('success')])} successful")
        return results

    def get_tag_recommendations(
        self, content: str, existing_tags: List[str] = None, top_n: int = 10
    ) -> List[Tuple[str, float]]:
        """Get tag recommendations with confidence scores

        Args:
            content: Content to analyze
            existing_tags: Existing tag vocabulary
            top_n: Number of recommendations to return

        Returns:
            List of (tag, confidence) tuples
        """
        result = self.suggest_tags(content=content, existing_tags=existing_tags, max_tags=top_n)

        if not result.get("success"):
            return []

        tags = result.get("suggested_tags", [])
        confidence = result.get("confidence", 0.8)

        # Distribute confidence across tags (higher for first tags)
        recommendations = []
        for i, tag in enumerate(tags[:top_n]):
            # Decay confidence for lower-ranked tags
            tag_confidence = confidence * (1 - (i * 0.1))
            recommendations.append((tag, round(tag_confidence, 2)))

        return recommendations


def main():
    """Test the auto-tagger"""
    print("🏷️  AI Auto-Tagger Test\n" + "=" * 60)

    # Check for API key
    if not os.getenv("OPENAI_API_KEY"):
        print("\n❌ Error: OPENAI_API_KEY environment variable not set")
        print("   Set it with: export OPENAI_API_KEY='your-key-here'")
        sys.exit(1)

    # Initialize
    tagger = AutoTagger()
    print(f"✅ Initialized with model: {tagger.model}\n")

    # Test cases
    test_memories = [
        {
            "id": "mem-1",
            "content": "Critical security vulnerability found in authentication module - needs immediate fix",
            "type": "decision",
        },
        {
            "id": "mem-2",
            "content": "Implemented JWT token refresh mechanism with sliding window expiration",
            "type": "pattern",
        },
        {
            "id": "mem-3",
            "content": "User reported bug: Dashboard fails to load when database connection is slow",
            "type": "issue",
        },
        {
            "id": "mem-4",
            "content": "TODO: Refactor the payment processing module to use async/await pattern",
            "type": "general",
        },
    ]

    # Existing vocabulary
    existing_tags = [
        "urgent",
        "bug",
        "feature",
        "auth",
        "api",
        "security",
        "performance",
        "refactor",
        "todo",
        "done",
    ]

    # Batch process
    results = tagger.batch_suggest_tags(
        memories=test_memories, max_tags=4, use_vocabulary=True, existing_tags=existing_tags
    )

    # Display detailed results
    print("\n" + "=" * 60)
    print("📊 Detailed Results:\n")

    for memory_id, result in results.items():
        if result.get("success"):
            print(f"Memory: {memory_id}")
            print(f"  Tags: {result['suggested_tags']}")
            print(f"  Confidence: {result['confidence']}")
            print(f"  Reasoning: {result['reasoning']}")
            print()

    print("✅ Auto-tagger test complete!")


if __name__ == "__main__":
    main()
