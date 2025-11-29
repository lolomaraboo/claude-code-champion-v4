"""
Context Manager - Prevents information loss during context compaction.

This module captures important conversations as checkpoints before context is compacted,
allowing retrieval of critical information like architecture decisions, bug investigations,
and strategic planning discussions.

Architecture:
- Detects conversation importance and category automatically
- Creates structured JSON checkpoints in .mem0/context_checkpoints/
- Integrates with Event Bus for observability
- Supports search and restoration of past conversations
- Automatic cleanup based on retention policies
"""

import json
import re
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Any
import hashlib

from core.event_bus import get_event_bus


class ContextManager:
    """Manages conversation checkpoints to prevent information loss."""

    # Category detection patterns
    CATEGORY_PATTERNS = {
        'architecture': [
            r'\b(architecture|design|component|module|refactor|orchestrat)',
            r'\b(CCC v3|phase \d+|implementation plan)',
            r'\b(system design|data flow|integration)',
        ],
        'bug': [
            r'\b(bug|error|fix|issue|problem|broken)',
            r'\b(investigation|debug|troubleshoot)',
            r'\b(symptom|root cause|reproduce)',
        ],
        'planning': [
            r'\b(roadmap|TODO|plan|strategy|priority)',
            r'\b(timeline|milestone|sprint|phase)',
            r'\b(next steps|action items)',
        ],
        'review': [
            r'\b(brutal-critic|review|feedback|score)',
            r'\b(recommendation|improvement|suggestion)',
            r'\b(quality|performance|assessment)',
        ],
        'feature': [
            r'\b(feature|implementation|develop|build)',
            r'\b(functionality|capability|add|create)',
            r'\b(user story|requirement|spec)',
        ],
    }

    # Importance detection patterns
    IMPORTANCE_PATTERNS = {
        'critical': [
            r'\b(CRITICAL|critical|urgent|blocker)',
            r'\b(architecture decision|major bug|data loss)',
            r'\b(breaking change|migration|refactor)',
        ],
        'high': [
            r'\b(HIGH|high|important|significant)',
            r'\b(feature|review|improvement)',
            r'\b(performance|security|scalability)',
        ],
        'medium': [
            r'\b(MEDIUM|medium|normal)',
            r'\b(discussion|analysis|exploration)',
        ],
    }

    # Retention policies (days)
    RETENTION_POLICIES = {
        'critical': None,  # Never delete
        'high': 90,
        'medium': 30,
        'low': 7,
    }

    def __init__(self, checkpoints_dir: Optional[str] = None):
        """
        Initialize Context Manager.

        Args:
            checkpoints_dir: Path to checkpoints directory. If None, uses default.
        """
        if checkpoints_dir is None:
            script_dir = Path(__file__).resolve().parent.parent
            checkpoints_dir = script_dir / ".mem0" / "context_checkpoints"

        self.checkpoints_dir = Path(checkpoints_dir)
        self.checkpoints_dir.mkdir(parents=True, exist_ok=True)
        self.event_bus = get_event_bus()

    def detect_important(self, conversation: str) -> Dict[str, Any]:
        """
        Analyze conversation to detect category and importance.

        Args:
            conversation: Full conversation text

        Returns:
            Dictionary with category, importance, summary, tags, and metadata
        """
        # Detect category
        category_scores = {}
        for category, patterns in self.CATEGORY_PATTERNS.items():
            score = sum(
                len(re.findall(pattern, conversation, re.IGNORECASE))
                for pattern in patterns
            )
            category_scores[category] = score

        category = max(category_scores, key=category_scores.get)
        if category_scores[category] == 0:
            category = 'general'

        # Detect importance
        importance_scores = {}
        for importance, patterns in self.IMPORTANCE_PATTERNS.items():
            score = sum(
                len(re.findall(pattern, conversation, re.IGNORECASE))
                for pattern in patterns
            )
            importance_scores[importance] = score

        importance = max(importance_scores, key=importance_scores.get) if importance_scores else 'low'
        if importance_scores.get(importance, 0) == 0:
            importance = 'medium' if len(conversation) > 5000 else 'low'

        # Extract summary (first meaningful paragraph or sentences)
        lines = conversation.split('\n')
        summary_lines = []
        for line in lines:
            line = line.strip()
            if line and not line.startswith('#') and len(line) > 20:
                summary_lines.append(line)
                if len(' '.join(summary_lines)) > 200:
                    break

        summary = ' '.join(summary_lines)[:300]
        if len(summary) == 300:
            summary += '...'

        # Extract tags (common technical terms)
        tags = self._extract_tags(conversation)

        # Extract key decisions
        key_decisions = self._extract_decisions(conversation)

        # Count words
        word_count = len(conversation.split())

        return {
            'category': category,
            'importance': importance,
            'summary': summary or 'No summary available',
            'tags': tags,
            'metadata': {
                'word_count': word_count,
                'key_decisions': key_decisions,
                'category_scores': category_scores,
                'importance_scores': importance_scores,
            }
        }

    def _extract_tags(self, text: str) -> List[str]:
        """Extract relevant tags from conversation."""
        # Common technical terms to track
        tag_patterns = [
            r'\b(CCC v\d+|idea-capture|brutal-critic)',
            r'\b(orchestrat\w+|protocol\w*|event bus)',
            r'\b(architecture|refactor|migration)',
            r'\b(performance|optimization|scalability)',
            r'\b(bug|fix|issue)',
            r'\b(P\d+)',  # Protocol numbers
        ]

        tags = set()
        for pattern in tag_patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            tags.update(m.lower().strip() for m in matches)

        return sorted(list(tags))[:10]  # Limit to 10 tags

    def _extract_decisions(self, text: str) -> List[str]:
        """Extract key decisions from conversation."""
        decision_patterns = [
            r'decided to (.+?)[\.\n]',
            r'decision: (.+?)[\.\n]',
            r'we will (.+?)[\.\n]',
            r'approach: (.+?)[\.\n]',
        ]

        decisions = []
        for pattern in decision_patterns:
            matches = re.findall(pattern, text, re.IGNORECASE | re.DOTALL)
            for match in matches:
                decision = match.strip()[:100]
                if len(decision) > 20:  # Filter out noise
                    decisions.append(decision)

        return decisions[:5]  # Limit to 5 key decisions

    def create_checkpoint(
        self,
        conversation: str,
        category: Optional[str] = None,
        importance: Optional[str] = None,
        summary: Optional[str] = None,
        tags: Optional[List[str]] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> str:
        """
        Create a conversation checkpoint.

        Args:
            conversation: Full conversation text
            category: Override auto-detected category
            importance: Override auto-detected importance
            summary: Override auto-generated summary
            tags: Override auto-extracted tags
            metadata: Additional metadata to include

        Returns:
            Checkpoint ID

        Example:
            manager = get_context_manager()
            checkpoint_id = manager.create_checkpoint(
                conversation="Discussion about CCC v3...",
                category="architecture"
            )
        """
        # Always auto-detect to get summary, tags, and metadata
        detected = self.detect_important(conversation)

        # Override with provided values
        category = category or detected['category']
        importance = importance or detected['importance']
        summary = summary or detected['summary']
        tags = tags or detected['tags']

        if metadata is None:
            metadata = detected['metadata']
        else:
            # Merge with detected metadata
            metadata = {**detected['metadata'], **metadata}

        # Generate unique ID
        timestamp = datetime.now()
        hash_input = f"{conversation[:100]}{timestamp.isoformat()}"
        short_id = hashlib.md5(hash_input.encode()).hexdigest()[:8]

        checkpoint_id = f"{timestamp.strftime('%Y-%m-%d')}-{category}-{short_id}"

        # Create checkpoint data
        checkpoint = {
            'id': checkpoint_id,
            'timestamp': timestamp.isoformat(),
            'category': category,
            'importance': importance,
            'summary': summary,
            'tags': tags or [],
            'conversation': conversation,
            'metadata': metadata or {},
        }

        # Save to file
        filename = f"{checkpoint_id}.json"
        filepath = self.checkpoints_dir / filename

        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(checkpoint, f, indent=2, ensure_ascii=False)

        # Emit event
        self.event_bus.emit('context.checkpoint_created', {
            'checkpoint_id': checkpoint_id,
            'category': category,
            'importance': importance,
            'word_count': len(conversation.split()),
            'tags': tags or [],
        }, project='core')

        return checkpoint_id

    def list_checkpoints(
        self,
        category: Optional[str] = None,
        importance: Optional[str] = None,
        since: Optional[datetime] = None,
        limit: int = 50
    ) -> List[Dict[str, Any]]:
        """
        List checkpoints with optional filters.

        Args:
            category: Filter by category
            importance: Filter by importance
            since: Only checkpoints after this datetime
            limit: Maximum number of results

        Returns:
            List of checkpoint summaries
        """
        checkpoints = []

        # Read all checkpoint files
        for filepath in sorted(self.checkpoints_dir.glob('*.json'), reverse=True):
            if filepath.name == 'README.md':
                continue

            try:
                with open(filepath, 'r', encoding='utf-8') as f:
                    checkpoint = json.load(f)

                # Apply filters
                if category and checkpoint.get('category') != category:
                    continue

                if importance and checkpoint.get('importance') != importance:
                    continue

                if since:
                    checkpoint_time = datetime.fromisoformat(checkpoint['timestamp'])
                    if checkpoint_time < since:
                        continue

                # Return summary (without full conversation)
                checkpoints.append({
                    'id': checkpoint['id'],
                    'timestamp': checkpoint['timestamp'],
                    'category': checkpoint['category'],
                    'importance': checkpoint['importance'],
                    'summary': checkpoint['summary'],
                    'tags': checkpoint['tags'],
                    'word_count': checkpoint.get('metadata', {}).get('word_count', 0),
                })

                if len(checkpoints) >= limit:
                    break

            except (json.JSONDecodeError, KeyError) as e:
                # Skip corrupted files
                continue

        return checkpoints

    def search_checkpoints(self, query: str, limit: int = 20) -> List[Dict[str, Any]]:
        """
        Search checkpoints by query string.

        Args:
            query: Search query
            limit: Maximum number of results

        Returns:
            List of matching checkpoint summaries
        """
        query_lower = query.lower()
        results = []

        for filepath in sorted(self.checkpoints_dir.glob('*.json'), reverse=True):
            if filepath.name == 'README.md':
                continue

            try:
                with open(filepath, 'r', encoding='utf-8') as f:
                    checkpoint = json.load(f)

                # Search in summary, tags, and conversation
                summary = checkpoint.get('summary') or ''
                tags = checkpoint.get('tags') or []
                conversation = checkpoint.get('conversation') or ''

                searchable = ' '.join([
                    summary,
                    ' '.join(tags),
                    conversation[:500],  # First 500 chars
                ]).lower()

                if query_lower in searchable:
                    results.append({
                        'id': checkpoint['id'],
                        'timestamp': checkpoint['timestamp'],
                        'category': checkpoint['category'],
                        'importance': checkpoint['importance'],
                        'summary': checkpoint['summary'],
                        'tags': checkpoint['tags'],
                        'word_count': checkpoint.get('metadata', {}).get('word_count', 0),
                    })

                if len(results) >= limit:
                    break

            except (json.JSONDecodeError, KeyError):
                continue

        return results

    def restore(self, checkpoint_id: str) -> Optional[Dict[str, Any]]:
        """
        Restore a checkpoint by ID.

        Args:
            checkpoint_id: Checkpoint identifier

        Returns:
            Full checkpoint data or None if not found
        """
        filepath = self.checkpoints_dir / f"{checkpoint_id}.json"

        if not filepath.exists():
            return None

        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                checkpoint = json.load(f)

            # Emit event
            self.event_bus.emit('context.checkpoint_restored', {
                'checkpoint_id': checkpoint_id,
                'category': checkpoint.get('category'),
            }, project='core')

            return checkpoint

        except (json.JSONDecodeError, KeyError):
            return None

    def cleanup_old(self, dry_run: bool = False) -> Dict[str, Any]:
        """
        Cleanup old checkpoints based on retention policies.

        Args:
            dry_run: If True, only report what would be deleted

        Returns:
            Dictionary with cleanup statistics
        """
        now = datetime.now()
        stats = {
            'total_checked': 0,
            'would_delete': 0,
            'deleted': 0,
            'kept_critical': 0,
            'errors': 0,
        }

        for filepath in self.checkpoints_dir.glob('*.json'):
            if filepath.name == 'README.md':
                continue

            stats['total_checked'] += 1

            try:
                with open(filepath, 'r', encoding='utf-8') as f:
                    checkpoint = json.load(f)

                importance = checkpoint.get('importance', 'low')
                retention_days = self.RETENTION_POLICIES.get(importance)

                # Never delete critical
                if retention_days is None:
                    stats['kept_critical'] += 1
                    continue

                # Check age
                checkpoint_time = datetime.fromisoformat(checkpoint['timestamp'])
                age_days = (now - checkpoint_time).days

                if age_days > retention_days:
                    if dry_run:
                        stats['would_delete'] += 1
                    else:
                        filepath.unlink()
                        stats['deleted'] += 1

            except Exception as e:
                stats['errors'] += 1
                continue

        # Emit event
        if not dry_run and stats['deleted'] > 0:
            self.event_bus.emit('context.checkpoints_cleaned', {
                'deleted_count': stats['deleted'],
                'kept_critical': stats['kept_critical'],
            }, project='core')

        return stats


# Global singleton
_context_manager = None


def get_context_manager() -> ContextManager:
    """Get the global ContextManager instance."""
    global _context_manager
    if _context_manager is None:
        _context_manager = ContextManager()
    return _context_manager
