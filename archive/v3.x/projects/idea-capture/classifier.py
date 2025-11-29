"""
Idea Classifier - Protocol 1 Integration

Auto-classifies ideas based on content:
- Type detection (feature, bug, improvement, research, question)
- Tag suggestion from content
- Complexity estimation (trivial, small, medium, large, epic)
- Project linking to PROJECT-INDEX

Uses simple keyword-based heuristics with optional future AI enhancement.
"""

import re
from typing import Dict, List, Optional, Tuple
from pathlib import Path
import sys

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

from models import VALID_TYPES, VALID_COMPLEXITIES

# Try to import PROJECT-INDEX - graceful degradation
try:
    from core.protocols.project_index import ProjectIndex
    PROJECT_INDEX_AVAILABLE = True
except ImportError:
    PROJECT_INDEX_AVAILABLE = False


class IdeaClassifier:
    """Auto-classifier for ideas using keyword heuristics."""

    # Keyword patterns for type detection
    TYPE_PATTERNS = {
        'bug': [
            r'\b(bug|error|crash|fail|broken|issue|problem|wrong)\b',
            r'\b(doesn\'t work|not working|can\'t|cannot)\b',
            r'\b(fix|repair|resolve|debug)\b'
        ],
        'feature': [
            r'\b(add|create|build|implement|develop|new)\b',
            r'\b(feature|functionality|capability)\b',
            r'\b(support|enable|allow|should)\b'
        ],
        'improvement': [
            r'\b(improve|enhance|optimize|better|upgrade)\b',
            r'\b(faster|slower|performance|speed)\b',
            r'\b(refactor|redesign|simplify)\b'
        ],
        'research': [
            r'\b(research|investigate|explore|study|analyze)\b',
            r'\b(how|why|what|which|should we)\b',
            r'\b(options|alternatives|possibilities)\b'
        ],
        'question': [
            r'\?$',  # Ends with question mark
            r'\b(question|help|how to|why)\b',
            r'\b(what is|what are|how do)\b'
        ]
    }

    # Complexity indicators
    COMPLEXITY_INDICATORS = {
        'trivial': [
            r'\b(typo|text|label|color|style|css)\b',
            r'\b(simple|quick|easy|trivial)\b',
            r'\b(rename|change text|update label)\b'
        ],
        'small': [
            r'\b(small|minor|simple)\b',
            r'\b(button|link|field|input)\b',
            r'\b(add|remove|update) \w+ (field|button)\b'
        ],
        'medium': [
            r'\b(medium|moderate)\b',
            r'\b(form|page|component|module)\b',
            r'\b(implement|create|build)\b'
        ],
        'large': [
            r'\b(large|major|significant)\b',
            r'\b(system|service|api|integration)\b',
            r'\b(redesign|refactor|migrate)\b'
        ],
        'epic': [
            r'\b(epic|project|platform|architecture)\b',
            r'\b(complete|entire|whole|full)\b',
            r'\b(rewrite|rebuild|overhaul)\b'
        ]
    }

    # Common tags from keywords
    TAG_KEYWORDS = {
        'ui': [r'\b(ui|interface|design|layout|theme|css|style)\b'],
        'api': [r'\b(api|endpoint|rest|graphql|http)\b'],
        'backend': [r'\b(backend|server|database|db|sql)\b'],
        'frontend': [r'\b(frontend|react|vue|angular|ui|ux)\b'],
        'auth': [r'\b(auth|login|signup|password|authentication)\b'],
        'security': [r'\b(security|vulnerability|xss|sql injection|csrf)\b'],
        'performance': [r'\b(performance|speed|fast|slow|optimize)\b'],
        'testing': [r'\b(test|testing|unit test|integration test|qa)\b'],
        'documentation': [r'\b(docs|documentation|readme|guide)\b'],
        'devops': [r'\b(deploy|ci|cd|docker|kubernetes|devops)\b'],
        'mobile': [r'\b(mobile|ios|android|app|responsive)\b'],
        'accessibility': [r'\b(a11y|accessibility|screen reader|wcag)\b'],
        'enhancement': [r'\b(enhance|improve|better|upgrade)\b'],
        'refactor': [r'\b(refactor|clean|simplify|redesign)\b']
    }

    def __init__(self):
        """Initialize classifier."""
        # Initialize PROJECT-INDEX if available
        self.index = ProjectIndex() if PROJECT_INDEX_AVAILABLE else None

    def classify(
        self,
        title: str,
        description: str = "",
        context: str = ""
    ) -> Dict[str, any]:
        """
        Auto-classify an idea.

        Args:
            title: Idea title
            description: Idea description
            context: Additional context

        Returns:
            Dictionary with classification results:
            {
                'type': str,  # feature, bug, improvement, etc.
                'complexity': str,  # trivial, small, medium, large, epic
                'tags': List[str],  # Suggested tags
                'confidence': float,  # 0.0-1.0 confidence score
                'project': str or None  # Linked PROJECT-INDEX system
            }
        """
        # Combine all text for analysis
        full_text = f"{title} {description} {context}".lower()

        # Detect type
        idea_type, type_confidence = self._detect_type(full_text)

        # Estimate complexity
        complexity, complexity_confidence = self._estimate_complexity(full_text)

        # Suggest tags
        tags = self._suggest_tags(full_text)

        # Find related project
        project = self._find_related_project(full_text) if self.index else None

        # Overall confidence
        confidence = (type_confidence + complexity_confidence) / 2

        return {
            'type': idea_type,
            'complexity': complexity,
            'tags': tags,
            'confidence': confidence,
            'project': project
        }

    def _detect_type(self, text: str) -> Tuple[str, float]:
        """
        Detect idea type from text.

        Returns:
            (type, confidence) tuple
        """
        scores = {}

        for idea_type, patterns in self.TYPE_PATTERNS.items():
            score = 0
            for pattern in patterns:
                matches = len(re.findall(pattern, text, re.IGNORECASE))
                score += matches

            scores[idea_type] = score

        # Find highest score
        if not scores or max(scores.values()) == 0:
            return 'feature', 0.3  # Default to feature with low confidence

        best_type = max(scores, key=scores.get)
        total_score = sum(scores.values())
        confidence = scores[best_type] / total_score if total_score > 0 else 0.5

        return best_type, min(confidence, 1.0)

    def _estimate_complexity(self, text: str) -> Tuple[str, float]:
        """
        Estimate complexity from text.

        Returns:
            (complexity, confidence) tuple
        """
        scores = {}

        for complexity, patterns in self.COMPLEXITY_INDICATORS.items():
            score = 0
            for pattern in patterns:
                matches = len(re.findall(pattern, text, re.IGNORECASE))
                score += matches

            scores[complexity] = score

        # If no matches, default to medium
        if not scores or max(scores.values()) == 0:
            return 'medium', 0.3

        best_complexity = max(scores, key=scores.get)
        total_score = sum(scores.values())
        confidence = scores[best_complexity] / total_score if total_score > 0 else 0.5

        return best_complexity, min(confidence, 1.0)

    def _suggest_tags(self, text: str, max_tags: int = 5) -> List[str]:
        """
        Suggest tags based on text content.

        Returns:
            List of suggested tags
        """
        suggested = []

        for tag, patterns in self.TAG_KEYWORDS.items():
            for pattern in patterns:
                if re.search(pattern, text, re.IGNORECASE):
                    suggested.append(tag)
                    break  # Only add each tag once

        # Limit to max_tags
        return suggested[:max_tags]

    def _find_related_project(self, text: str) -> Optional[str]:
        """
        Find related project in PROJECT-INDEX.

        Returns:
            Project name or None
        """
        if not self.index:
            return None

        # Search PROJECT-INDEX for related systems
        # This is a simple keyword-based search
        # In production, would use semantic similarity

        try:
            # Get all systems
            systems = self.index.list_systems(status='active')

            # Simple keyword matching
            for system in systems:
                system_text = f"{system.name} {system.purpose}".lower()

                # Check for overlapping keywords
                text_words = set(re.findall(r'\b\w{4,}\b', text))
                system_words = set(re.findall(r'\b\w{4,}\b', system_text))

                # If significant overlap, suggest this project
                overlap = len(text_words & system_words)
                if overlap >= 2:  # At least 2 common words
                    return system.name

        except Exception:
            # Fail silently
            pass

        return None

    def classify_batch(self, ideas: List[Dict[str, str]]) -> List[Dict[str, any]]:
        """
        Classify multiple ideas at once.

        Args:
            ideas: List of dicts with 'title', 'description', 'context'

        Returns:
            List of classification results
        """
        return [
            self.classify(
                idea.get('title', ''),
                idea.get('description', ''),
                idea.get('context', '')
            )
            for idea in ideas
        ]


# Singleton for easy access
_classifier = None


def get_classifier() -> IdeaClassifier:
    """Get the global IdeaClassifier instance."""
    global _classifier
    if _classifier is None:
        _classifier = IdeaClassifier()
    return _classifier
