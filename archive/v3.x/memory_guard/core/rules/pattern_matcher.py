"""
Pattern Matcher for Attribution Rules

Provides pattern matching capabilities for file paths and content.
Used by RuleEngine to match WorkContext against attribution rules.
"""

from pathlib import Path
from typing import List, Dict, Set, Optional, Any
import re


class PatternMatch:
    """Result of a pattern match"""

    def __init__(
        self,
        pattern: str,
        matched: bool,
        confidence: float = 0.0,
        match_type: str = "unknown",
        details: Optional[str] = None,
    ):
        self.pattern = pattern
        self.matched = matched
        self.confidence = confidence
        self.match_type = match_type
        self.details = details

    def __repr__(self):
        return f"PatternMatch({self.pattern}, matched={self.matched}, conf={self.confidence:.2f})"


class PatternMatcher:
    """
    Pattern matching engine for attribution rules.

    Supports:
    - Glob patterns for file paths (e.g., **/memory_guard/**)
    - Regex patterns for content (e.g., class MemoryGuardian)
    - Confidence scoring based on match quality
    - Weighted pattern combinations
    """

    def __init__(self):
        """Initialize Pattern Matcher"""
        pass

    def match_path_pattern(
        self, file_path: Path, pattern: str, weight: float = 1.0
    ) -> PatternMatch:
        """
        Match a file path against a glob pattern.

        Args:
            file_path: Path to match
            pattern: Glob pattern (e.g., **/memory_guard/**)
            weight: Weight for this pattern (0.0-1.0)

        Returns:
            PatternMatch with confidence based on match and weight
        """
        # Ensure file_path is a Path object
        if not isinstance(file_path, Path):
            file_path = Path(file_path)

        # Convert to string for matching
        path_str = str(file_path)
        matched = False

        # For patterns like **/directory/** check if directory is in the path
        if pattern.startswith("**/") and pattern.endswith("/**"):
            # Extract the middle part (e.g., "memory_guard" from "**/memory_guard/**")
            directory = pattern[3:-3]  # Remove **/ from start and /** from end
            # Check if this directory name appears as a path component
            path_parts = file_path.parts
            matched = directory in path_parts
        else:
            # Use Path.match() for other patterns
            try:
                matched = file_path.match(pattern)
            except (ValueError, TypeError):
                # Invalid pattern
                matched = False

        if matched:
            # Base confidence from weight
            confidence = weight

            # Boost confidence if exact match (no wildcards)
            if "*" not in pattern and "?" not in pattern:
                confidence = min(1.0, confidence * 1.2)

            return PatternMatch(
                pattern=pattern,
                matched=True,
                confidence=confidence,
                match_type="path_glob",
                details=f"Matched path: {path_str}",
            )
        else:
            return PatternMatch(
                pattern=pattern,
                matched=False,
                confidence=0.0,
                match_type="path_glob",
            )

    def match_content_pattern(
        self, content: str, pattern: str, weight: float = 1.0, is_regex: bool = True
    ) -> PatternMatch:
        """
        Match content against a pattern.

        Args:
            content: Text content to search
            pattern: Pattern to match (regex or literal string)
            weight: Weight for this pattern (0.0-1.0)
            is_regex: If True, treat pattern as regex; otherwise literal string

        Returns:
            PatternMatch with confidence based on matches and weight
        """
        if is_regex:
            try:
                matches = re.findall(pattern, content, re.MULTILINE | re.IGNORECASE)
                match_count = len(matches)

                if match_count > 0:
                    # Calculate confidence based on match frequency
                    # More matches = higher confidence (up to weight limit)
                    # 1 match = weight * 0.5
                    # 2 matches = weight * 0.7
                    # 3+ matches = weight * 1.0
                    if match_count == 1:
                        confidence = weight * 0.5
                    elif match_count == 2:
                        confidence = weight * 0.7
                    else:
                        confidence = weight * 1.0

                    confidence = min(1.0, confidence)

                    return PatternMatch(
                        pattern=pattern,
                        matched=True,
                        confidence=confidence,
                        match_type="content_regex",
                        details=f"{match_count} matches found",
                    )
                else:
                    return PatternMatch(
                        pattern=pattern,
                        matched=False,
                        confidence=0.0,
                        match_type="content_regex",
                    )
            except re.error as e:
                # Invalid regex pattern
                return PatternMatch(
                    pattern=pattern,
                    matched=False,
                    confidence=0.0,
                    match_type="content_regex",
                    details=f"Invalid regex: {e}",
                )
        else:
            # Literal string matching
            match_count = content.lower().count(pattern.lower())

            if match_count > 0:
                # Similar confidence scaling as regex
                if match_count == 1:
                    confidence = weight * 0.5
                elif match_count == 2:
                    confidence = weight * 0.7
                else:
                    confidence = weight * 1.0

                confidence = min(1.0, confidence)

                return PatternMatch(
                    pattern=pattern,
                    matched=True,
                    confidence=confidence,
                    match_type="content_literal",
                    details=f"{match_count} occurrences found",
                )
            else:
                return PatternMatch(
                    pattern=pattern,
                    matched=False,
                    confidence=0.0,
                    match_type="content_literal",
                )

    def match_multiple_patterns(
        self,
        target: str,
        patterns: List[Dict[str, Any]],
        pattern_type: str = "content",
    ) -> List[PatternMatch]:
        """
        Match target against multiple patterns.

        Args:
            target: Path or content to match against
            patterns: List of pattern dicts with keys: pattern, weight, is_regex (optional)
            pattern_type: "path" or "content"

        Returns:
            List of PatternMatch results
        """
        results = []

        for pattern_dict in patterns:
            pattern = pattern_dict.get("pattern", "")
            weight = pattern_dict.get("weight", 1.0)
            is_regex = pattern_dict.get("is_regex", True)

            if pattern_type == "path":
                result = self.match_path_pattern(Path(target), pattern, weight)
            elif pattern_type == "content":
                result = self.match_content_pattern(target, pattern, weight, is_regex)
            else:
                continue

            results.append(result)

        return results

    def calculate_match_score(
        self, matches: List[PatternMatch], combine_method: str = "max"
    ) -> float:
        """
        Calculate overall match score from multiple pattern matches.

        Args:
            matches: List of PatternMatch results
            combine_method: How to combine scores:
                - "max": Use highest confidence (default)
                - "sum": Sum all confidences (capped at 1.0)
                - "average": Average of all matched confidences

        Returns:
            Combined confidence score (0.0-1.0)
        """
        if not matches:
            return 0.0

        matched_results = [m for m in matches if m.matched]

        if not matched_results:
            return 0.0

        if combine_method == "max":
            return max(m.confidence for m in matched_results)

        elif combine_method == "sum":
            return min(1.0, sum(m.confidence for m in matched_results))

        elif combine_method == "average":
            return sum(m.confidence for m in matched_results) / len(matched_results)

        else:
            # Default to max
            return max(m.confidence for m in matched_results)

    def match_keywords(
        self, keywords: Set[str], target_keywords: Set[str], weight: float = 1.0
    ) -> PatternMatch:
        """
        Match a set of keywords against target keywords.

        Args:
            keywords: Keywords detected in context
            target_keywords: Keywords to match against
            weight: Weight for this match

        Returns:
            PatternMatch with confidence based on keyword overlap
        """
        # Calculate intersection
        common_keywords = keywords & target_keywords
        match_count = len(common_keywords)

        if match_count > 0:
            # Calculate confidence based on overlap
            # Uses Jaccard similarity: |intersection| / |union|
            union_size = len(keywords | target_keywords)
            jaccard = match_count / union_size if union_size > 0 else 0.0

            # Apply weight
            confidence = min(1.0, jaccard * weight)

            return PatternMatch(
                pattern=f"keywords:{','.join(list(target_keywords)[:3])}...",
                matched=True,
                confidence=confidence,
                match_type="keyword_set",
                details=f"{match_count} common keywords: {', '.join(list(common_keywords)[:5])}",
            )
        else:
            return PatternMatch(
                pattern=f"keywords:{','.join(list(target_keywords)[:3])}...",
                matched=False,
                confidence=0.0,
                match_type="keyword_set",
            )
