"""
Rule Engine for Attribution

Loads attribution rules from YAML configuration and applies them to WorkContext.
Uses PatternMatcher to evaluate rules and determine project attribution confidence.
"""

from pathlib import Path
from typing import Dict, List, Optional, Any, Tuple
import yaml

from memory_guard.core.types import WorkContext
from memory_guard.core.rules.pattern_matcher import PatternMatcher, PatternMatch


class AttributionRule:
    """
    Single attribution rule for a project.

    Contains patterns and weights for matching:
    - File paths (glob patterns)
    - File content (regex or literal)
    - Keywords (set matching)
    - Branch names (glob patterns)
    """

    def __init__(self, project_id: str, rule_dict: Dict[str, Any]):
        """
        Initialize attribution rule from dictionary.

        Args:
            project_id: Project identifier
            rule_dict: Rule configuration dictionary
        """
        self.project_id = project_id
        self.priority = rule_dict.get("priority", 5)

        # Path patterns (glob)
        self.path_patterns = rule_dict.get("path_patterns", [])

        # Content patterns (regex or literal)
        self.content_patterns = rule_dict.get("content_patterns", [])

        # Keywords
        self.keywords = set(rule_dict.get("keywords", []))
        self.keyword_weight = rule_dict.get("keyword_weight", 0.5)

        # Branch patterns (glob)
        self.branch_patterns = rule_dict.get("branch_patterns", [])

        # Combination method: how to combine multiple matches
        self.combine_method = rule_dict.get("combine_method", "max")

    def __repr__(self):
        return f"AttributionRule({self.project_id}, priority={self.priority})"


class ProjectMatch:
    """
    Result of matching a project against WorkContext.

    Contains confidence score and details about matches.
    """

    def __init__(self, project_id: str, confidence: float):
        self.project_id = project_id
        self.confidence = confidence
        self.path_matches: List[PatternMatch] = []
        self.content_matches: List[PatternMatch] = []
        self.keyword_match: Optional[PatternMatch] = None
        self.branch_matches: List[PatternMatch] = []
        self.evidence: List[str] = []

    def add_evidence(self, message: str):
        """Add evidence for this match"""
        self.evidence.append(message)

    def __repr__(self):
        return f"ProjectMatch({self.project_id}, conf={self.confidence:.2f})"

    def __lt__(self, other):
        """Sort by confidence (descending)"""
        return self.confidence > other.confidence


class RuleEngine:
    """
    Attribution Rule Engine.

    Loads rules from YAML configuration and applies them to WorkContext
    to determine project attribution with confidence scoring.
    """

    def __init__(self, config_path: Optional[Path] = None):
        """
        Initialize Rule Engine.

        Args:
            config_path: Path to YAML configuration file.
                        If None, uses default_rules.yaml from config directory.
        """
        self.matcher = PatternMatcher()
        self.rules: Dict[str, AttributionRule] = {}

        # Determine config path
        if config_path is None:
            # Default to memory_guard/config/default_rules.yaml
            module_dir = Path(__file__).parent.parent.parent
            config_path = module_dir / "config" / "default_rules.yaml"

        self.config_path = config_path

        # Load rules if config exists
        if self.config_path.exists():
            self.load_rules(self.config_path)

    def load_rules(self, config_path: Path):
        """
        Load attribution rules from YAML file.

        Args:
            config_path: Path to YAML configuration file

        Format:
            projects:
              ProjectName:
                priority: 10
                path_patterns:
                  - pattern: "**/path/**"
                    weight: 0.8
                content_patterns:
                  - pattern: "regex_pattern"
                    weight: 0.7
                    is_regex: true
                keywords:
                  - keyword1
                  - keyword2
                keyword_weight: 0.5
                branch_patterns:
                  - pattern: "branch-*"
                    weight: 0.4
                combine_method: "max"  # or "sum", "average"
        """
        try:
            with open(config_path, "r") as f:
                config = yaml.safe_load(f)

            projects = config.get("projects", {})

            for project_id, rule_dict in projects.items():
                rule = AttributionRule(project_id, rule_dict)
                self.rules[project_id] = rule

        except Exception as e:
            # If loading fails, rules dict remains empty
            # This allows the engine to work without rules (using Phase 1 only)
            pass

    def apply_rules(self, context: WorkContext) -> List[ProjectMatch]:
        """
        Apply all rules to WorkContext and return project matches.

        Args:
            context: WorkContext from Phase 1 analysis

        Returns:
            List of ProjectMatch objects sorted by confidence (descending)
        """
        matches = []

        for project_id, rule in self.rules.items():
            match = self._apply_single_rule(rule, context)
            if match.confidence > 0.0:
                matches.append(match)

        # Sort by confidence (descending)
        matches.sort()

        return matches

    def _apply_single_rule(
        self, rule: AttributionRule, context: WorkContext
    ) -> ProjectMatch:
        """
        Apply a single rule to WorkContext.

        Args:
            rule: Attribution rule to apply
            context: WorkContext to evaluate

        Returns:
            ProjectMatch with confidence score and evidence
        """
        match = ProjectMatch(rule.project_id, 0.0)
        all_confidences = []

        # 1. Match path patterns against modified files
        if rule.path_patterns and context.modified_files:
            for file_change in context.modified_files:
                file_path = file_change.path

                for pattern_dict in rule.path_patterns:
                    pattern = pattern_dict.get("pattern", "")
                    weight = pattern_dict.get("weight", 1.0)

                    result = self.matcher.match_path_pattern(
                        Path(file_path), pattern, weight
                    )

                    if result.matched:
                        match.path_matches.append(result)
                        all_confidences.append(result.confidence)
                        match.add_evidence(
                            f"Path match: {file_path} matched {pattern} (conf={result.confidence:.2f})"
                        )

        # 2. Match content patterns (would need file content - Phase 3 feature)
        # For now, skip content matching as it requires reading file contents
        # This will be added in Phase 3 when integrating with verification

        # 3. Match keywords
        if rule.keywords and context.detected_keywords:
            context_keywords = set(context.detected_keywords)

            keyword_result = self.matcher.match_keywords(
                context_keywords, rule.keywords, rule.keyword_weight
            )

            if keyword_result.matched:
                match.keyword_match = keyword_result
                all_confidences.append(keyword_result.confidence)
                match.add_evidence(
                    f"Keyword match: {keyword_result.details} (conf={keyword_result.confidence:.2f})"
                )

        # 4. Match branch patterns
        if rule.branch_patterns and context.current_branch:
            for pattern_dict in rule.branch_patterns:
                pattern = pattern_dict.get("pattern", "")
                weight = pattern_dict.get("weight", 1.0)

                # Use path matcher for branch names (glob pattern matching)
                result = self.matcher.match_path_pattern(
                    Path(context.current_branch), pattern, weight
                )

                if result.matched:
                    match.branch_matches.append(result)
                    all_confidences.append(result.confidence)
                    match.add_evidence(
                        f"Branch match: {context.current_branch} matched {pattern} (conf={result.confidence:.2f})"
                    )

        # 5. Calculate overall confidence
        if all_confidences:
            # Combine confidences based on rule's combine method
            if rule.combine_method == "max":
                match.confidence = max(all_confidences)
            elif rule.combine_method == "sum":
                match.confidence = min(1.0, sum(all_confidences))
            elif rule.combine_method == "average":
                match.confidence = sum(all_confidences) / len(all_confidences)
            else:
                match.confidence = max(all_confidences)

            # Apply priority boost (small boost for high-priority projects)
            # Priority 1-10, boost = 0.0-0.05
            priority_boost = (rule.priority - 5) * 0.01  # -0.04 to +0.05
            match.confidence = min(1.0, match.confidence + priority_boost)

        return match

    def get_best_match(self, context: WorkContext) -> Tuple[Optional[str], float]:
        """
        Get the best project match for WorkContext.

        Args:
            context: WorkContext to evaluate

        Returns:
            Tuple of (project_id, confidence) or (None, 0.0) if no matches
        """
        matches = self.apply_rules(context)

        if matches:
            best = matches[0]
            return (best.project_id, best.confidence)

        return (None, 0.0)

    def merge_with_phase1(
        self, context: WorkContext
    ) -> Tuple[Optional[str], float, List[str]]:
        """
        Merge Phase 2 rule-based attribution with Phase 1 analysis.

        Combines:
        - Phase 1: ProjectManager active project + keyword matching
        - Phase 2: Rule-based pattern matching

        Args:
            context: WorkContext from Phase 1 with detected project

        Returns:
            Tuple of (best_project, confidence, evidence_list)
        """
        evidence = []

        # Get Phase 1 best match
        phase1_project, phase1_confidence = context.get_best_project()

        if phase1_project:
            evidence.append(
                f"Phase 1 detected: {phase1_project} (conf={phase1_confidence:.2f})"
            )

        # Get Phase 2 rule matches
        rule_matches = self.apply_rules(context)

        if rule_matches:
            best_rule_match = rule_matches[0]
            evidence.append(
                f"Phase 2 rule match: {best_rule_match.project_id} (conf={best_rule_match.confidence:.2f})"
            )
            evidence.extend(best_rule_match.evidence[:3])  # Add top 3 evidences

            # Decide which to use
            # If Phase 1 and Phase 2 agree, boost confidence
            if phase1_project == best_rule_match.project_id:
                # Agreement: average confidences with boost
                combined_confidence = (
                    phase1_confidence * 0.6 + best_rule_match.confidence * 0.4
                )
                combined_confidence = min(1.0, combined_confidence + 0.1)  # +10% boost
                evidence.append(
                    f"Phase 1 & 2 agree: boosted confidence to {combined_confidence:.2f}"
                )
                return (phase1_project, combined_confidence, evidence)

            # If they disagree, use the one with higher confidence
            elif phase1_confidence >= best_rule_match.confidence:
                evidence.append("Using Phase 1 result (higher confidence)")
                return (phase1_project, phase1_confidence, evidence)
            else:
                evidence.append("Using Phase 2 result (higher confidence)")
                return (
                    best_rule_match.project_id,
                    best_rule_match.confidence,
                    evidence,
                )

        # No rule matches, use Phase 1 only
        if phase1_project:
            evidence.append("Using Phase 1 result (no rule matches)")
            return (phase1_project, phase1_confidence, evidence)

        # No matches from either phase
        return (None, 0.0, ["No project matches found"])

    def list_projects(self) -> List[str]:
        """
        Get list of all projects with rules defined.

        Returns:
            List of project IDs
        """
        return list(self.rules.keys())
