"""
Idea Analyzer - Protocol 6 Integration

Analyzes idea patterns and generates insights:
- Detect common patterns (abandoned ideas, recurring themes)
- Suggest workflow improvements
- Identify trending topics
- Recommend action items

Consumes events from Event Bus for observability.
"""

from typing import Dict, List, Any, Optional
from collections import Counter, defaultdict
from datetime import datetime, timedelta
from pathlib import Path
import sys

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

from manager import IdeaManager

# Try to import Event Bus
try:
    from core.event_bus import get_event_bus
    EVENT_BUS_AVAILABLE = True
except ImportError:
    EVENT_BUS_AVAILABLE = False
    get_event_bus = None


class IdeaAnalyzer:
    """P6 analyzer for idea patterns and insights."""

    def __init__(self):
        """Initialize analyzer."""
        self.manager = IdeaManager()
        self.event_bus = get_event_bus() if EVENT_BUS_AVAILABLE else None

    def analyze_patterns(self, days: int = 30) -> Dict[str, Any]:
        """
        Analyze idea patterns over the last N days.

        Args:
            days: Number of days to analyze

        Returns:
            Dictionary with pattern analysis:
            {
                'summary': {...},
                'patterns': [...],
                'insights': [...],
                'suggestions': [...]
            }
        """
        since = datetime.now() - timedelta(days=days)

        # Get all ideas
        ideas = self.manager.list_ideas(limit=1000)

        # Get events if available
        events = []
        if self.event_bus:
            events = self.event_bus.query(
                project='idea-capture',
                since=since,
                limit=1000
            )

        # Analyze
        summary = self._generate_summary(ideas)
        patterns = self._detect_patterns(ideas, events)
        insights = self._generate_insights(ideas, patterns)
        suggestions = self._generate_suggestions(insights, patterns)

        return {
            'summary': summary,
            'patterns': patterns,
            'insights': insights,
            'suggestions': suggestions
        }

    def _generate_summary(self, ideas: List) -> Dict[str, Any]:
        """Generate summary statistics."""
        if not ideas:
            return {'total': 0}

        # Count by status
        by_status = Counter(idea.status for idea in ideas)
        by_priority = Counter(idea.priority for idea in ideas)
        by_type = Counter(idea.type for idea in ideas if idea.type)

        # Count tags
        all_tags = []
        for idea in ideas:
            all_tags.extend(idea.tags)
        top_tags = Counter(all_tags).most_common(5)

        # Completion metrics
        completed = by_status.get('done', 0)
        in_progress = by_status.get('in-progress', 0) + by_status.get('todo', 0)
        abandoned = by_status.get('archived', 0)

        completion_rate = completed / (completed + in_progress) if (completed + in_progress) > 0 else 0

        return {
            'total': len(ideas),
            'by_status': dict(by_status),
            'by_priority': dict(by_priority),
            'by_type': dict(by_type),
            'top_tags': top_tags,
            'completed': completed,
            'in_progress': in_progress,
            'abandoned': abandoned,
            'completion_rate': completion_rate
        }

    def _detect_patterns(self, ideas: List, events: List) -> List[Dict[str, Any]]:
        """Detect interesting patterns."""
        patterns = []

        # Pattern 1: High abandonment rate
        abandoned = sum(1 for idea in ideas if idea.status == 'archived')
        if abandoned / len(ideas) > 0.3 if ideas else False:
            patterns.append({
                'type': 'high_abandonment',
                'severity': 'warning',
                'description': f'{abandoned}/{len(ideas)} ideas abandoned without completion',
                'impact': 'Wasted effort on ideas that never ship'
            })

        # Pattern 2: Recurring themes in titles/tags
        all_tags = []
        for idea in ideas:
            all_tags.extend(idea.tags)
        tag_counts = Counter(all_tags)

        for tag, count in tag_counts.most_common(3):
            if count >= 5:
                patterns.append({
                    'type': 'recurring_theme',
                    'severity': 'info',
                    'description': f'Tag "{tag}" appears in {count} ideas',
                    'impact': 'Potential for dedicated project/focus area'
                })

        # Pattern 3: Type imbalance
        types = Counter(idea.type for idea in ideas if idea.type)
        if types:
            most_common_type, count = types.most_common(1)[0]
            if count / len(ideas) > 0.5:
                patterns.append({
                    'type': 'type_imbalance',
                    'severity': 'info',
                    'description': f'{count}/{len(ideas)} ideas are type "{most_common_type}"',
                    'impact': 'Consider diversifying idea types'
                })

        # Pattern 4: Voted but not started
        voted_not_started = [
            idea for idea in ideas
            if idea.votes > 0 and idea.status == 'inbox'
        ]
        if len(voted_not_started) >= 3:
            patterns.append({
                'type': 'voted_but_ignored',
                'severity': 'warning',
                'description': f'{len(voted_not_started)} ideas have votes but not started',
                'impact': 'Popular ideas not being acted upon'
            })

        # Pattern 5: Duplicate detections
        if events:
            duplicate_warnings = sum(
                1 for e in events
                if e['type'] == 'idea.created' and 'duplicates' in str(e.get('data', {}))
            )
            if duplicate_warnings >= 3:
                patterns.append({
                    'type': 'frequent_duplicates',
                    'severity': 'warning',
                    'description': f'{duplicate_warnings} duplicate warnings detected',
                    'impact': 'Better search before creating new ideas'
                })

        # Pattern 6: Missed duplicates (similar titles not detected by P4)
        # This helps identify when duplicate detection threshold is too high
        missed_duplicates = []
        for i, idea1 in enumerate(ideas):
            for idea2 in ideas[i+1:]:
                # Simple word overlap check
                words1 = set(idea1.title.lower().split())
                words2 = set(idea2.title.lower().split())
                overlap = len(words1 & words2)

                # If they share 3+ words in title, they're likely similar
                if overlap >= 3:
                    missed_duplicates.append((idea1.id, idea2.id, idea1.title, idea2.title, overlap))

        if len(missed_duplicates) >= 2:
            examples = missed_duplicates[:2]  # Show top 2 examples
            desc_parts = [f'#{pair[0]} and #{pair[1]} ({pair[4]} common words)' for pair in examples]
            patterns.append({
                'type': 'missed_duplicates',
                'severity': 'critical',
                'description': f'{len(missed_duplicates)} pairs of similar ideas found: {", ".join(desc_parts)}',
                'impact': 'Duplicate detection threshold may be too high or algorithm needs improvement',
                'suggestion': 'Lower duplicate_threshold in config.yaml from 0.5 to 0.25 or improve similarity algorithm'
            })

        return patterns

    def _generate_insights(
        self,
        ideas: List,
        patterns: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """Generate actionable insights."""
        insights = []

        summary = self._generate_summary(ideas)

        # Insight 1: Completion rate
        completion_rate = summary.get('completion_rate', 0)
        if completion_rate < 0.3:
            insights.append({
                'title': 'Low Completion Rate',
                'description': f'Only {completion_rate:.0%} of active ideas get completed',
                'recommendation': 'Review priorities and archive unrealistic ideas'
            })
        elif completion_rate > 0.7:
            insights.append({
                'title': 'High Completion Rate',
                'description': f'{completion_rate:.0%} completion rate - excellent execution!',
                'recommendation': 'Keep up the good work'
            })

        # Insight 2: Tag concentration
        top_tags = summary.get('top_tags', [])
        if top_tags and top_tags[0][1] >= 5:
            tag, count = top_tags[0]
            insights.append({
                'title': 'Recurring Theme Detected',
                'description': f'Tag "{tag}" appears in {count} ideas',
                'recommendation': f'Consider creating dedicated "{tag}" project'
            })

        # Insight 3: Type distribution
        by_type = summary.get('by_type', {})
        if 'bug' in by_type and by_type['bug'] >= 5:
            insights.append({
                'title': 'Many Bug Reports',
                'description': f'{by_type["bug"]} bug-related ideas captured',
                'recommendation': 'Consider systematic bug tracking workflow'
            })

        # Insight 4: Pattern-based insights
        warning_patterns = [p for p in patterns if p['severity'] == 'warning']
        if warning_patterns:
            insights.append({
                'title': f'{len(warning_patterns)} Workflow Warning(s)',
                'description': 'Potential issues detected in idea workflow',
                'recommendation': 'Review patterns and adjust process'
            })

        return insights

    def _generate_suggestions(
        self,
        insights: List[Dict[str, Any]],
        patterns: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """Generate improvement suggestions."""
        suggestions = []

        # Suggestion based on patterns
        for pattern in patterns:
            if pattern['type'] == 'high_abandonment':
                suggestions.append({
                    'action': 'Review and clean up inbox',
                    'rationale': 'Many ideas abandoned - likely unrealistic or outdated',
                    'command': './ccc ideas list --status archived'
                })

            elif pattern['type'] == 'recurring_theme':
                tag = pattern['description'].split('"')[1]
                suggestions.append({
                    'action': f'Create dedicated project for "{tag}"',
                    'rationale': f'Recurring theme suggests focused effort needed',
                    'command': f'./ccc ideas list --tags {tag}'
                })

            elif pattern['type'] == 'voted_but_ignored':
                suggestions.append({
                    'action': 'Act on popular ideas',
                    'rationale': 'Ideas with votes show community interest',
                    'command': './ccc ideas list | sort by votes'
                })

        # Generic suggestions
        suggestions.append({
            'action': 'Regular idea review',
            'rationale': 'Weekly review prevents backlog buildup',
            'command': './ccc ideas stats'
        })

        return suggestions

    def get_trending_topics(self, days: int = 7) -> List[Dict[str, Any]]:
        """
        Get trending topics from recent ideas.

        Args:
            days: Number of days to analyze

        Returns:
            List of trending topics with counts
        """
        # Get recent ideas
        all_ideas = self.manager.list_ideas(limit=1000)

        # Filter by date
        since = datetime.now() - timedelta(days=days)
        recent_ideas = [
            idea for idea in all_ideas
            if datetime.fromisoformat(idea.created_at) >= since
        ]

        if not recent_ideas:
            return []

        # Count tags and types
        tags = []
        types = []
        for idea in recent_ideas:
            tags.extend(idea.tags)
            if idea.type:
                types.append(idea.type)

        tag_counts = Counter(tags).most_common(5)
        type_counts = Counter(types).most_common(3)

        trends = []
        for tag, count in tag_counts:
            trends.append({
                'topic': tag,
                'type': 'tag',
                'count': count,
                'percentage': count / len(recent_ideas) * 100
            })

        for idea_type, count in type_counts:
            trends.append({
                'topic': idea_type,
                'type': 'idea_type',
                'count': count,
                'percentage': count / len(recent_ideas) * 100
            })

        return sorted(trends, key=lambda x: x['count'], reverse=True)

    def adjust_threshold_adaptive(self, dry_run: bool = False) -> Dict[str, Any]:
        """
        P6 Adaptive Threshold Adjustment.

        Analyzes duplicate detection quality and adjusts threshold automatically.

        Args:
            dry_run: If True, calculate optimal threshold but don't apply it

        Returns:
            Dictionary with adjustment details:
            {
                'current_threshold': float,
                'optimal_threshold': float,
                'adjusted': bool,
                'reason': str,
                'missed_duplicates': int,
                'false_positives': int
            }
        """
        # Get all ideas
        ideas = self.manager.list_ideas(limit=1000)

        if len(ideas) < 5:
            return {
                'current_threshold': self.manager.config['duplicate_detection']['threshold'],
                'optimal_threshold': None,
                'adjusted': False,
                'reason': 'Not enough ideas (need at least 5) to adjust threshold',
                'missed_duplicates': 0,
                'false_positives': 0
            }

        # Current threshold
        current_threshold = self.manager.config['duplicate_detection']['threshold']

        # Detect missed duplicates (same logic as Pattern 6)
        missed_duplicates = []
        for i, idea1 in enumerate(ideas):
            for idea2 in ideas[i+1:]:
                words1 = set(idea1.title.lower().split())
                words2 = set(idea2.title.lower().split())
                overlap = len(words1 & words2)

                # 3+ common words = likely duplicate
                if overlap >= 3:
                    missed_duplicates.append({
                        'id1': idea1.id,
                        'id2': idea2.id,
                        'overlap': overlap,
                        'title1': idea1.title,
                        'title2': idea2.title
                    })

        missed_count = len(missed_duplicates)

        # Calculate optimal threshold
        # If we have many missed duplicates, threshold is too high
        # If we have few missed duplicates, threshold might be good
        optimal_threshold = current_threshold
        reason = "Threshold is appropriate"
        should_adjust = False

        # Decision logic
        if missed_count >= 3:
            # Many missed duplicates - lower threshold significantly
            optimal_threshold = max(0.15, current_threshold - 0.15)
            reason = f"Detected {missed_count} missed duplicates - lowering threshold to catch more"
            should_adjust = True
        elif missed_count >= 2:
            # Some missed duplicates - lower threshold moderately
            optimal_threshold = max(0.20, current_threshold - 0.10)
            reason = f"Detected {missed_count} missed duplicates - lowering threshold moderately"
            should_adjust = True
        elif current_threshold < 0.20 and missed_count == 0:
            # Threshold might be too low (too sensitive) - raise it a bit
            optimal_threshold = min(0.30, current_threshold + 0.05)
            reason = "No missed duplicates with low threshold - can raise threshold slightly"
            should_adjust = True

        # Apply adjustment if not dry run
        adjusted = False
        if should_adjust and not dry_run:
            try:
                import yaml
                config_path = Path(__file__).resolve().parent / "config.yaml"

                # Load config
                with open(config_path, 'r') as f:
                    config = yaml.safe_load(f)

                # Update threshold
                config['duplicate_detection']['threshold'] = optimal_threshold

                # Write back
                with open(config_path, 'w') as f:
                    yaml.dump(config, f, default_flow_style=False, sort_keys=False)

                # Reload manager config
                self.manager.config = self.manager._load_config()

                adjusted = True

                # Log to Event Bus
                if self.event_bus:
                    self.event_bus.emit(
                        project='idea-capture',
                        type='threshold.adjusted',
                        data={
                            'old_threshold': current_threshold,
                            'new_threshold': optimal_threshold,
                            'reason': reason,
                            'missed_duplicates': missed_count
                        }
                    )
            except Exception as e:
                reason += f" (adjustment failed: {e})"

        return {
            'current_threshold': current_threshold,
            'optimal_threshold': optimal_threshold,
            'adjusted': adjusted,
            'reason': reason,
            'missed_duplicates': missed_count,
            'false_positives': 0  # Future: detect false positives
        }


# Singleton
_analyzer = None


def get_analyzer() -> IdeaAnalyzer:
    """Get the global IdeaAnalyzer instance."""
    global _analyzer
    if _analyzer is None:
        _analyzer = IdeaAnalyzer()
    return _analyzer
