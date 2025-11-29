#!/usr/bin/env python3
"""
Content Analyzer - Analyze NotebookLM transcriptions to extract insights and generate ideas
"""

import json
import re
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, asdict
from datetime import datetime
import subprocess


@dataclass
class AnalysisResult:
    """Result of content analysis"""
    tool_suggestions: List[Dict]
    idea_suggestions: List[Dict]
    key_insights: List[str]
    topics: List[str]
    confidence_score: float
    metadata: Dict


class ContentAnalyzer:
    """Analyze NotebookLM content to extract actionable insights"""

    def __init__(self, ccc_root: Path):
        self.ccc_root = Path(ccc_root)
        self.ideas_cli = self.ccc_root / "ccc"

    def analyze_content(self, content: str, title: str = "", context: str = "") -> AnalysisResult:
        """
        Analyze content using Claude via CCC's idea system

        Args:
            content: The text content to analyze
            title: Optional title for context
            context: Additional context about the content

        Returns:
            AnalysisResult with suggestions and insights
        """
        # Prepare the analysis prompt
        analysis_prompt = self._build_analysis_prompt(content, title, context)

        # Use a simple approach: analyze content with pattern matching
        # For now, we'll use rule-based analysis. Can enhance with LLM later.
        tool_suggestions = self._extract_tool_suggestions(content)
        idea_suggestions = self._extract_idea_suggestions(content, title)
        key_insights = self._extract_key_insights(content)
        topics = self._extract_topics(content)

        # Calculate confidence based on signal strength
        confidence = self._calculate_confidence(tool_suggestions, idea_suggestions, key_insights)

        return AnalysisResult(
            tool_suggestions=tool_suggestions,
            idea_suggestions=idea_suggestions,
            key_insights=key_insights,
            topics=topics,
            confidence_score=confidence,
            metadata={
                'analyzed_at': datetime.now().isoformat(),
                'content_length': len(content),
                'title': title
            }
        )

    def _build_analysis_prompt(self, content: str, title: str, context: str) -> str:
        """Build a prompt for LLM-based analysis"""
        return f"""Analyze this NotebookLM transcript and identify:

1. **Tool Integration Opportunities**: What tools, libraries, or integrations could be added to CCC based on this content?
2. **New Ideas**: What new features or improvements for CCC are suggested by this content?
3. **Key Insights**: What are the most important takeaways?
4. **Topics**: What are the main topics discussed?

Title: {title}
Context: {context}

Content:
{content[:2000]}...  # Limit to first 2000 chars for prompt

Provide analysis in JSON format:
{{
  "tool_suggestions": [
    {{"tool": "tool_name", "reason": "why it's relevant", "priority": "high/medium/low"}}
  ],
  "idea_suggestions": [
    {{"title": "idea title", "description": "brief description", "category": "feature/bug/enhancement"}}
  ],
  "key_insights": ["insight 1", "insight 2"],
  "topics": ["topic 1", "topic 2"]
}}
"""

    def _extract_tool_suggestions(self, content: str) -> List[Dict]:
        """Extract tool suggestions using pattern matching"""
        suggestions = []
        content_lower = content.lower()

        # Define patterns for tool detection
        tool_patterns = {
            # Development tools
            r'\b(pytest|unittest|testing framework)': {
                'tool': 'pytest',
                'reason': 'Testing framework mentioned',
                'priority': 'high'
            },
            r'\b(docker|container|kubernetes)': {
                'tool': 'docker',
                'reason': 'Containerization mentioned',
                'priority': 'medium'
            },
            r'\b(github actions|ci/cd|continuous integration)': {
                'tool': 'github-actions',
                'reason': 'CI/CD workflow mentioned',
                'priority': 'high'
            },
            r'\b(notion|roam|obsidian|note.?taking)': {
                'tool': 'notion-api',
                'reason': 'Note-taking system mentioned',
                'priority': 'high'
            },
            r'\b(llm|claude|gpt|openai|anthropic)': {
                'tool': 'llm-integration',
                'reason': 'AI/LLM capabilities mentioned',
                'priority': 'high'
            },
            r'\b(mcp|model context protocol)': {
                'tool': 'mcp-server',
                'reason': 'MCP integration mentioned',
                'priority': 'high'
            },
            r'\b(slack|discord|teams|webhook)': {
                'tool': 'notification-integration',
                'reason': 'Communication tool mentioned',
                'priority': 'medium'
            },
            r'\b(prometheus|grafana|monitoring|metrics)': {
                'tool': 'monitoring-system',
                'reason': 'Monitoring/metrics mentioned',
                'priority': 'medium'
            },
            r'\b(redis|memcached|cache|caching)': {
                'tool': 'caching-system',
                'reason': 'Caching strategy mentioned',
                'priority': 'medium'
            },
            r'\b(git|version control|repository)': {
                'tool': 'git-integration',
                'reason': 'Version control mentioned',
                'priority': 'low'
            }
        }

        for pattern, tool_info in tool_patterns.items():
            if re.search(pattern, content_lower):
                suggestions.append(tool_info)

        return suggestions

    def _extract_idea_suggestions(self, content: str, title: str) -> List[Dict]:
        """Extract potential ideas using pattern matching"""
        ideas = []
        content_lower = content.lower()

        # Feature patterns
        feature_patterns = {
            r'need.{0,50}(dashboard|visualization|ui)': {
                'category': 'feature',
                'title': 'Dashboard/Visualization Feature',
                'description': 'Add dashboard or visualization capabilities'
            },
            r'(automate|automation|automatic)': {
                'category': 'feature',
                'title': 'Automation Feature',
                'description': 'Add automation capabilities mentioned in transcript'
            },
            r'(integrate|integration).{0,50}with': {
                'category': 'feature',
                'title': 'Third-party Integration',
                'description': 'Add integration with external service'
            },
            r'(export|import).{0,50}(data|content)': {
                'category': 'feature',
                'title': 'Data Import/Export',
                'description': 'Add data import/export functionality'
            },
            r'(search|query|find)': {
                'category': 'feature',
                'title': 'Enhanced Search',
                'description': 'Improve search capabilities'
            },
            r'(performance|slow|optimize|faster)': {
                'category': 'enhancement',
                'title': 'Performance Optimization',
                'description': 'Optimize performance based on mentioned issues'
            },
            r'(bug|error|issue|problem|fix)': {
                'category': 'bug',
                'title': 'Bug Fix',
                'description': 'Fix issue mentioned in transcript'
            }
        }

        for pattern, idea_info in feature_patterns.items():
            matches = re.finditer(pattern, content_lower)
            for match in matches:
                # Extract context around the match
                start = max(0, match.start() - 100)
                end = min(len(content), match.end() + 100)
                context = content[start:end].strip()

                idea = idea_info.copy()
                idea['context'] = context
                ideas.append(idea)
                break  # Only add one idea per pattern

        return ideas

    def _extract_key_insights(self, content: str) -> List[str]:
        """Extract key insights using NLP patterns"""
        insights = []

        # Split into sentences
        sentences = re.split(r'[.!?]+', content)

        # Patterns that indicate important insights
        insight_patterns = [
            r'\b(key|important|crucial|critical|essential|main)\b',
            r'\b(should|must|need to|have to)\b',
            r'\b(conclusion|summary|takeaway)\b',
            r'\b(best practice|recommendation|suggest)\b'
        ]

        for sentence in sentences:
            sentence = sentence.strip()
            if len(sentence) < 20 or len(sentence) > 200:
                continue

            # Check if sentence matches insight patterns
            for pattern in insight_patterns:
                if re.search(pattern, sentence.lower()):
                    insights.append(sentence)
                    break

            if len(insights) >= 10:  # Limit to top 10
                break

        return insights

    def _extract_topics(self, content: str) -> List[str]:
        """Extract main topics using keyword frequency"""
        # Remove common words
        stop_words = {'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for',
                      'of', 'with', 'by', 'from', 'as', 'is', 'was', 'are', 'were', 'been',
                      'be', 'have', 'has', 'had', 'do', 'does', 'did', 'will', 'would', 'could',
                      'should', 'may', 'might', 'can', 'this', 'that', 'these', 'those'}

        # Extract words
        words = re.findall(r'\b[a-z]{3,}\b', content.lower())

        # Count frequency
        word_freq = {}
        for word in words:
            if word not in stop_words:
                word_freq[word] = word_freq.get(word, 0) + 1

        # Get top topics
        sorted_topics = sorted(word_freq.items(), key=lambda x: x[1], reverse=True)
        topics = [topic for topic, _ in sorted_topics[:15]]

        return topics

    def _calculate_confidence(self, tools: List, ideas: List, insights: List) -> float:
        """Calculate confidence score based on signal strength"""
        # Simple scoring: more signals = higher confidence
        tool_score = min(len(tools) * 0.2, 0.4)
        idea_score = min(len(ideas) * 0.15, 0.3)
        insight_score = min(len(insights) * 0.03, 0.3)

        total = tool_score + idea_score + insight_score
        return min(total, 1.0)

    def create_ideas_from_analysis(self, analysis: AnalysisResult) -> List[str]:
        """
        Create ideas in CCC's idea system from analysis results

        Returns:
            List of created idea IDs
        """
        created_ids = []

        # Create ideas for tool suggestions
        for tool in analysis.tool_suggestions:
            idea_text = f"Integrate {tool['tool']}: {tool['reason']}"
            category = "enhancement"
            tags = ["notebooklm", "tool-integration", tool['priority']]

            idea_id = self._create_idea(idea_text, category, tags)
            if idea_id:
                created_ids.append(idea_id)

        # Create ideas for idea suggestions
        for idea in analysis.idea_suggestions:
            # Simplified title (no context in the main text)
            idea_text = f"{idea['title']}: {idea['description']}"

            category = idea['category']
            tags = ["notebooklm", "auto-generated"]

            # Pass context separately if available
            context = idea.get('context', '')[:150] if 'context' in idea else None

            idea_id = self._create_idea(idea_text, category, tags, context=context)
            if idea_id:
                created_ids.append(idea_id)

        return created_ids

    def _create_idea(self, text: str, category: str, tags: List[str], context: Optional[str] = None) -> Optional[str]:
        """Create an idea using CCC CLI"""
        try:
            # Map category to valid idea types
            type_mapping = {
                'enhancement': 'improvement',
                'feature': 'feature',
                'bug': 'bug'
            }
            idea_type = type_mapping.get(category, 'improvement')

            # Build command
            cmd = [str(self.ideas_cli), "ideas", "add", text, "-t", idea_type]

            # Add tags (join them as comma-separated)
            if tags:
                cmd.extend(["--tags", ",".join(tags)])

            # Add context if provided
            if context:
                # Clean context: remove newlines and extra spaces
                clean_context = ' '.join(context.split())
                cmd.extend(["--context", clean_context])

            # Execute
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                cwd=str(self.ccc_root)
            )

            # Log errors silently (ideas might fail due to duplicates, etc.)
            # This is expected behavior and shouldn't stop the analysis

            if result.returncode == 0:
                # Extract ID from output (assuming format: "Idea #123 created")
                match = re.search(r'#(\d+)', result.stdout)
                if match:
                    return match.group(1)

            return None

        except Exception as e:
            print(f"Error creating idea: {e}")
            return None

    def export_analysis(self, analysis: AnalysisResult, output_path: Path) -> None:
        """Export analysis results to JSON"""
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(asdict(analysis), f, indent=2, ensure_ascii=False)
