#!/usr/bin/env python3
"""
Protocol 6: Adaptive Protocols Engine

Auto-learns from workflow patterns and suggests protocol improvements.

Features:
- Multi-window analysis (short/medium/long-term)
- Pattern detection (rollbacks, duplications, undocumented sessions)
- Novel protocol suggestion (security, performance, backup, etc.)
- Confidence scoring with weights
- mem0 integration for pattern storage

Author: ClaudeCodeChampion Team
Date: 2025-11-14
"""

import sys
import yaml
import json
import sqlite3
from pathlib import Path
from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass, asdict
from datetime import datetime, timedelta
from collections import Counter, defaultdict
import logging

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Import mem0 bridge
try:
    from mem0_bridge import Mem0Bridge
    MEM0_AVAILABLE = True
except ImportError:
    MEM0_AVAILABLE = False
    logger.warning("mem0_bridge not available - pattern storage disabled")


# =============================================================================
# Data Classes
# =============================================================================

@dataclass
class Pattern:
    """Detected workflow pattern"""
    type: str                    # rollback, duplication, undocumented, etc.
    confidence: float            # 0-100
    occurrences: int
    evidence: List[Dict]         # List of session/memory data
    window: str                  # short_term, medium_term, long_term
    impact: str                  # high, medium, low
    description: str
    created_at: str = None

    def __post_init__(self):
        if self.created_at is None:
            self.created_at = datetime.now().isoformat()


@dataclass
class NovelPattern:
    """Novel pattern that doesn't map to existing protocols"""
    name: str                    # e.g., "Security Review Protocol"
    category: str                # security, performance, backup, etc.
    confidence: float            # 0-100
    keywords: List[str]
    occurrences: int
    sessions_affected: List[str]
    suggested_protocol_number: int  # 7, 8, 9, etc.
    description: str
    triggers: List[str]          # When to run (pre-commit, pre-deploy, etc.)
    actions: List[str]           # What to do (OWASP scan, benchmark, etc.)
    created_at: str = None

    def __post_init__(self):
        if self.created_at is None:
            self.created_at = datetime.now().isoformat()


@dataclass
class ProtocolSuggestion:
    """Actionable protocol suggestion"""
    id: str                      # Unique ID
    type: str                    # improvement, new_protocol
    protocol_number: int         # Which protocol (1-6 for existing, 7+ for new)
    title: str
    description: str
    rationale: str               # Why this suggestion?
    evidence: List[Pattern]      # Patterns that led to this
    confidence: float            # 0-100
    priority: str                # immediate, review_recommended, monitor
    impact: str                  # What changes if applied
    cost: str                    # Time/effort required
    yaml_config: Optional[str]   # Generated YAML for new protocol
    created_at: str = None
    applied: bool = False
    applied_at: Optional[str] = None

    def __post_init__(self):
        if self.created_at is None:
            self.created_at = datetime.now().isoformat()


@dataclass
class AnalysisReport:
    """Complete analysis report"""
    analysis_date: str
    windows_analyzed: Dict[str, int]  # {short_term: 5, medium_term: 20, ...}
    patterns_detected: List[Pattern]
    novel_patterns: List[NovelPattern]
    suggestions: List[ProtocolSuggestion]
    summary: str
    next_analysis_date: str


# =============================================================================
# Adaptive Protocol Engine
# =============================================================================

class AdaptiveProtocolEngine:
    """
    Main engine for Protocol 6: Adaptive Protocols

    Analyzes workflow patterns and suggests protocol improvements.
    """

    def __init__(self, ccc_root: Path = None, config_path: Path = None):
        """
        Initialize the adaptive protocol engine.

        Args:
            ccc_root: Root of ClaudeCodeChampion installation
            config_path: Path to adaptive.yaml config file
        """
        # Determine CCC root
        if ccc_root is None:
            ccc_root = Path(__file__).parent.parent.parent
        self.ccc_root = Path(ccc_root)

        # Load configuration
        if config_path is None:
            config_path = self.ccc_root / ".protocols" / "global" / "adaptive.yaml"

        self.config_path = config_path
        self.config = self._load_config()

        # Initialize mem0
        self.mem0 = None
        if MEM0_AVAILABLE:
            try:
                self.mem0 = Mem0Bridge()
                logger.info("mem0 integration enabled")
            except Exception as e:
                logger.warning(f"mem0 initialization failed: {e}")

        # Database for persistent storage
        self.db_path = self.ccc_root / self.config['storage']['db_path']
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_database()

    def _load_config(self) -> Dict:
        """Load adaptive.yaml configuration"""
        if not self.config_path.exists():
            raise FileNotFoundError(f"Config file not found: {self.config_path}")

        with open(self.config_path) as f:
            return yaml.safe_load(f)

    def _init_database(self):
        """Initialize SQLite database for pattern storage"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        # Patterns table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS patterns (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                type TEXT NOT NULL,
                confidence REAL NOT NULL,
                occurrences INTEGER NOT NULL,
                window TEXT NOT NULL,
                impact TEXT NOT NULL,
                description TEXT NOT NULL,
                evidence TEXT,  -- JSON
                created_at TEXT NOT NULL
            )
        """)

        # Novel patterns table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS novel_patterns (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                category TEXT NOT NULL,
                confidence REAL NOT NULL,
                keywords TEXT,  -- JSON
                occurrences INTEGER NOT NULL,
                sessions_affected TEXT,  -- JSON
                suggested_protocol_number INTEGER NOT NULL,
                description TEXT NOT NULL,
                triggers TEXT,  -- JSON
                actions TEXT,  -- JSON
                created_at TEXT NOT NULL
            )
        """)

        # Suggestions table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS suggestions (
                id TEXT PRIMARY KEY,
                type TEXT NOT NULL,
                protocol_number INTEGER NOT NULL,
                title TEXT NOT NULL,
                description TEXT NOT NULL,
                rationale TEXT NOT NULL,
                confidence REAL NOT NULL,
                priority TEXT NOT NULL,
                impact TEXT NOT NULL,
                cost TEXT NOT NULL,
                yaml_config TEXT,
                created_at TEXT NOT NULL,
                applied INTEGER DEFAULT 0,
                applied_at TEXT
            )
        """)

        # Analysis history table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS analysis_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                analysis_date TEXT NOT NULL,
                windows_analyzed TEXT,  -- JSON
                patterns_count INTEGER NOT NULL,
                suggestions_count INTEGER NOT NULL,
                summary TEXT NOT NULL
            )
        """)

        conn.commit()
        conn.close()

    # =========================================================================
    # Main Analysis Methods
    # =========================================================================

    def analyze_workflow(self, multi_window: bool = True) -> AnalysisReport:
        """
        Analyze workflow patterns.

        Args:
            multi_window: Use multi-window analysis (short/medium/long-term)

        Returns:
            AnalysisReport with patterns and suggestions
        """
        logger.info("Starting workflow analysis...")

        # Determine analysis windows
        if multi_window and self.config['analysis_windows']['long_term']['enabled']:
            windows = {
                'short_term': self.config['analysis_windows']['short_term']['sessions'],
                'medium_term': self.config['analysis_windows']['medium_term']['sessions'],
                'long_term': self.config['analysis_windows']['long_term']['sessions']
            }
        else:
            windows = {
                'default': self.config['default_analysis_window']
            }

        # Fetch session memories from mem0
        all_patterns = []
        all_novel_patterns = []

        for window_name, session_count in windows.items():
            logger.info(f"Analyzing {window_name}: {session_count} sessions")

            # Get memories from last N sessions
            memories = self._fetch_session_memories(session_count)

            if not memories:
                logger.warning(f"No memories found for {window_name}")
                continue

            # Detect patterns
            patterns = self.detect_patterns(memories, window=window_name)
            all_patterns.extend(patterns)

            # Detect novel patterns
            novel_patterns = self.detect_novel_patterns(memories, window=window_name)
            all_novel_patterns.extend(novel_patterns)

        # Generate suggestions
        suggestions = self.generate_suggestions(all_patterns, all_novel_patterns)

        # Create report
        report = AnalysisReport(
            analysis_date=datetime.now().isoformat(),
            windows_analyzed=windows,
            patterns_detected=all_patterns,
            novel_patterns=all_novel_patterns,
            suggestions=suggestions,
            summary=self._generate_summary(all_patterns, all_novel_patterns, suggestions),
            next_analysis_date=(
                datetime.now() + timedelta(days=self.config['analysis_frequency'])
            ).isoformat()
        )

        # Save to database
        self._save_analysis(report)

        # Save to mem0
        if self.mem0:
            self._log_to_mem0(report)

        logger.info(f"Analysis complete: {len(all_patterns)} patterns, {len(suggestions)} suggestions")
        return report

    def detect_patterns(self, memories: List[Dict], window: str = "default") -> List[Pattern]:
        """
        Detect workflow patterns from session memories.

        Detects:
        - Frequent rollbacks
        - Code duplications
        - Undocumented sessions
        - Critical file changes without tests

        Args:
            memories: List of session memories
            window: Analysis window name

        Returns:
            List of detected patterns
        """
        patterns = []
        thresholds = self.config['pattern_detection']

        # Pattern 1: Frequent Rollbacks
        rollbacks = [m for m in memories if self._is_rollback(m)]
        if len(rollbacks) >= thresholds['rollback_threshold']:
            confidence = min(100, (len(rollbacks) / len(memories)) * 150)
            patterns.append(Pattern(
                type="frequent_rollbacks",
                confidence=confidence,
                occurrences=len(rollbacks),
                evidence=rollbacks,
                window=window,
                impact="high",
                description=f"Detected {len(rollbacks)} rollbacks in {len(memories)} sessions"
            ))

        # Pattern 2: Code Duplications
        duplications = [m for m in memories if self._is_duplication(m)]
        if len(duplications) >= thresholds['duplication_threshold']:
            confidence = min(100, (len(duplications) / len(memories)) * 180)
            patterns.append(Pattern(
                type="code_duplication",
                confidence=confidence,
                occurrences=len(duplications),
                evidence=duplications,
                window=window,
                impact="medium",
                description=f"Detected {len(duplications)} potential duplications"
            ))

        # Pattern 3: Undocumented Sessions
        documented = [m for m in memories if self._is_documented(m)]
        undocumented_count = len(memories) - len(documented)
        if undocumented_count >= thresholds['undocumented_threshold']:
            confidence = (undocumented_count / len(memories)) * 100
            patterns.append(Pattern(
                type="undocumented_sessions",
                confidence=confidence,
                occurrences=undocumented_count,
                evidence=[m for m in memories if not self._is_documented(m)],
                window=window,
                impact="medium",
                description=f"{undocumented_count}/{len(memories)} sessions undocumented"
            ))

        # Pattern 4: Critical File Changes Without Tests
        critical_changes = [m for m in memories if self._is_critical_change_without_tests(m)]
        if len(critical_changes) >= thresholds['critical_file_changes']:
            confidence = min(100, (len(critical_changes) / len(memories)) * 200)
            patterns.append(Pattern(
                type="critical_changes_no_tests",
                confidence=confidence,
                occurrences=len(critical_changes),
                evidence=critical_changes,
                window=window,
                impact="high",
                description=f"{len(critical_changes)} critical changes without proper testing"
            ))

        return patterns

    def detect_novel_patterns(self, memories: List[Dict], window: str = "default") -> List[NovelPattern]:
        """
        Detect novel patterns that don't map to existing protocols P1-P5.

        Looks for:
        - Security-related patterns
        - Performance optimization patterns
        - Backup/recovery patterns
        - Deployment patterns
        - Code quality patterns

        Args:
            memories: List of session memories
            window: Analysis window name

        Returns:
            List of novel patterns
        """
        novel_patterns = []
        categories = self.config['pattern_detection']['categories']
        threshold = self.config['pattern_detection']['novel_pattern_threshold']
        min_occurrences = self.config['pattern_detection']['min_occurrences']

        for category_config in categories:
            category = category_config['name']
            keywords = category_config['keywords']
            min_confidence = category_config['min_confidence']

            # Count occurrences
            matches = []
            for memory in memories:
                content = str(memory.get('memory', '')).lower()
                if any(kw.lower() in content for kw in keywords):
                    matches.append(memory)

            # Check if pattern is significant
            occurrence_rate = len(matches) / len(memories) if memories else 0

            if len(matches) >= min_occurrences and occurrence_rate >= threshold:
                confidence = min(100, occurrence_rate * 150)

                if confidence >= min_confidence:
                    # Determine next protocol number
                    next_protocol_num = 7 + len(novel_patterns)

                    novel_patterns.append(NovelPattern(
                        name=f"{category.title()} Protocol",
                        category=category,
                        confidence=confidence,
                        keywords=keywords,
                        occurrences=len(matches),
                        sessions_affected=[m.get('session_id', 'unknown') for m in matches],
                        suggested_protocol_number=next_protocol_num,
                        description=f"Detected consistent {category} patterns across {len(matches)} sessions",
                        triggers=self._suggest_triggers(category),
                        actions=self._suggest_actions(category)
                    ))

        return novel_patterns

    def generate_suggestions(
        self,
        patterns: List[Pattern],
        novel_patterns: List[NovelPattern]
    ) -> List[ProtocolSuggestion]:
        """
        Generate actionable protocol suggestions from detected patterns.

        Args:
            patterns: Detected workflow patterns
            novel_patterns: Detected novel patterns

        Returns:
            List of protocol suggestions
        """
        suggestions = []

        # Process existing protocol improvements
        for pattern in patterns:
            suggestion = self._pattern_to_suggestion(pattern)
            if suggestion:
                suggestions.append(suggestion)

        # Process novel protocol suggestions
        for novel_pattern in novel_patterns:
            suggestion = self._novel_pattern_to_suggestion(novel_pattern)
            if suggestion:
                suggestions.append(suggestion)

        # Sort by confidence and priority
        suggestions.sort(key=lambda s: (
            self._priority_score(s.priority),
            s.confidence
        ), reverse=True)

        return suggestions

    # =========================================================================
    # Helper Methods - Pattern Detection
    # =========================================================================

    def _fetch_session_memories(self, session_count: int) -> List[Dict]:
        """Fetch last N session memories from mem0"""
        if not self.mem0:
            logger.warning("mem0 not available, returning empty list")
            return []

        try:
            # Get all memories (mem0_bridge.py has get_all_memories, not search)
            all_memories = self.mem0.get_all_memories()

            if not all_memories:
                return []

            # Filter for session-related memories
            session_memories = [
                m for m in all_memories
                if any(tag.startswith('session:') or tag == 'type:session' for tag in m.get('tags', []))
            ]

            # Sort by created_at and take most recent
            sorted_results = sorted(
                session_memories,
                key=lambda m: m.get('created_at', ''),
                reverse=True
            )

            return sorted_results[:session_count]

        except Exception as e:
            logger.error(f"Failed to fetch memories from mem0: {e}")
            return []

    def _is_rollback(self, memory: Dict) -> bool:
        """Check if memory indicates a rollback"""
        content = str(memory.get('memory', '')).lower()
        rollback_keywords = ['rollback', 'revert', 'undo', 'git reset', 'restore previous']
        return any(kw in content for kw in rollback_keywords)

    def _is_duplication(self, memory: Dict) -> bool:
        """Check if memory indicates code duplication"""
        content = str(memory.get('memory', '')).lower()
        dup_keywords = ['duplicate', 'similar code', 'already exists', 'redundant']
        return any(kw in content for kw in dup_keywords)

    def _is_documented(self, memory: Dict) -> bool:
        """Check if session was documented"""
        tags = memory.get('tags', [])
        content = str(memory.get('memory', '')).lower()

        documented_tags = ['documented:true', 'type:documentation', 'protocol:P5']
        documented_keywords = ['changelog', 'session summary', 'documentation updated']

        return (
            any(tag in documented_tags for tag in tags) or
            any(kw in content for kw in documented_keywords)
        )

    def _is_critical_change_without_tests(self, memory: Dict) -> bool:
        """Check if critical file was changed without proper tests"""
        content = str(memory.get('memory', '')).lower()

        critical_keywords = ['mem0_bridge', 'cache_manager', 'protocol', 'critical file']
        test_keywords = ['pytest', 'test passed', 'coverage', 'all tests']

        has_critical = any(kw in content for kw in critical_keywords)
        has_tests = any(kw in content for kw in test_keywords)

        return has_critical and not has_tests

    def _suggest_triggers(self, category: str) -> List[str]:
        """Suggest when protocol should trigger based on category"""
        trigger_map = {
            'security': ['pre-commit', 'pre-deploy', 'pre-release'],
            'performance': ['post-commit', 'pre-release', 'nightly'],
            'testing': ['pre-commit', 'post-merge', 'pre-release'],
            'backup_recovery': ['pre-session-close', 'before-critical-change', 'daily'],
            'deployment': ['pre-deploy', 'post-deploy', 'rollback-detection'],
            'code_quality': ['pre-commit', 'pre-review', 'weekly']
        }
        return trigger_map.get(category, ['pre-commit'])

    def _suggest_actions(self, category: str) -> List[str]:
        """Suggest actions based on category"""
        action_map = {
            'security': ['OWASP ZAP scan', 'Secret detection', 'Dependency audit', 'CVE check'],
            'performance': ['Benchmark suite', 'Profiling', 'Memory analysis', 'Regression detection'],
            'testing': ['Run test suite', 'Coverage check', 'Integration tests', 'E2E tests'],
            'backup_recovery': ['Create snapshot', 'Validate backup', 'Test restore', 'Archive old backups'],
            'deployment': ['Pre-deploy checks', 'Health monitoring', 'Rollback plan', 'Post-deploy validation'],
            'code_quality': ['Lint check', 'Code formatting', 'Complexity analysis', 'Documentation check']
        }
        return action_map.get(category, ['Run checks'])

    # =========================================================================
    # Helper Methods - Suggestion Generation
    # =========================================================================

    def _pattern_to_suggestion(self, pattern: Pattern) -> Optional[ProtocolSuggestion]:
        """Convert detected pattern to protocol suggestion"""
        templates = self.config['suggestion_templates']

        suggestion_map = {
            'frequent_rollbacks': 'stricter_verification',
            'undocumented_sessions': 'automated_documentation',
            'code_duplication': 'enhanced_duplication_check'
        }

        template_key = suggestion_map.get(pattern.type)
        if not template_key:
            return None

        template = templates.get(template_key)
        if not template:
            return None

        # Generate unique ID
        suggestion_id = f"P{template['protocol']}-{pattern.type}-{datetime.now().strftime('%Y%m%d')}"

        # Determine priority based on confidence
        priority = self._confidence_to_priority(pattern.confidence)

        return ProtocolSuggestion(
            id=suggestion_id,
            type="improvement",
            protocol_number=template['protocol'],
            title=f"Protocol {template['protocol']}: {template['description']}",
            description=template['description'],
            rationale=pattern.description,
            evidence=[pattern],
            confidence=pattern.confidence,
            priority=priority,
            impact=template['impact'],
            cost=template['cost'],
            yaml_config=None  # Existing protocols don't need new YAML
        )

    def _novel_pattern_to_suggestion(self, novel_pattern: NovelPattern) -> ProtocolSuggestion:
        """Convert novel pattern to new protocol suggestion"""
        suggestion_id = f"P{novel_pattern.suggested_protocol_number}-{novel_pattern.category}-{datetime.now().strftime('%Y%m%d')}"

        # Generate YAML config for new protocol
        yaml_config = self._generate_protocol_yaml(novel_pattern)

        priority = self._confidence_to_priority(novel_pattern.confidence)

        return ProtocolSuggestion(
            id=suggestion_id,
            type="new_protocol",
            protocol_number=novel_pattern.suggested_protocol_number,
            title=f"New Protocol {novel_pattern.suggested_protocol_number}: {novel_pattern.name}",
            description=novel_pattern.description,
            rationale=f"Detected {novel_pattern.occurrences} occurrences across sessions",
            evidence=[],  # Novel patterns use different evidence structure
            confidence=novel_pattern.confidence,
            priority=priority,
            impact=f"Automates {novel_pattern.category} workflow",
            cost="Initial setup: 30-60 min, ongoing: +1-2 min per trigger",
            yaml_config=yaml_config
        )

    def _generate_protocol_yaml(self, novel_pattern: NovelPattern) -> str:
        """Generate YAML configuration for new protocol"""
        config = {
            f'protocol_{novel_pattern.suggested_protocol_number}': {
                'name': novel_pattern.name,
                'category': novel_pattern.category,
                'enabled': True,
                'triggers': novel_pattern.triggers,
                'actions': [
                    {'name': action, 'required': True}
                    for action in novel_pattern.actions
                ],
                'keywords': novel_pattern.keywords,
                'confidence_threshold': 70,
                'notification': {
                    'on_trigger': True,
                    'on_failure': True,
                    'method': 'terminal'
                }
            }
        }

        return yaml.dump(config, default_flow_style=False, sort_keys=False)

    def _confidence_to_priority(self, confidence: float) -> str:
        """Convert confidence score to priority level"""
        levels = self.config['confidence_levels']

        if confidence >= levels['high']['threshold']:
            return levels['high']['priority']
        elif confidence >= levels['medium']['threshold']:
            return levels['medium']['priority']
        elif confidence >= levels['low']['threshold']:
            return levels['low']['priority']
        else:
            return "ignore"

    def _priority_score(self, priority: str) -> int:
        """Convert priority string to numeric score for sorting"""
        priority_map = {
            'immediate': 100,
            'review_recommended': 70,
            'monitor': 40,
            'ignore': 0
        }
        return priority_map.get(priority, 0)

    def _generate_summary(
        self,
        patterns: List[Pattern],
        novel_patterns: List[NovelPattern],
        suggestions: List[ProtocolSuggestion]
    ) -> str:
        """Generate human-readable summary"""
        lines = []

        lines.append(f"Analyzed workflow patterns")
        lines.append(f"Found {len(patterns)} existing protocol patterns")
        lines.append(f"Found {len(novel_patterns)} novel patterns")
        lines.append(f"Generated {len(suggestions)} suggestions")

        if suggestions:
            high_priority = [s for s in suggestions if s.priority == 'immediate']
            if high_priority:
                lines.append(f"\n⚠️  {len(high_priority)} HIGH PRIORITY suggestions require attention")

        return "\n".join(lines)

    # =========================================================================
    # Persistence Methods
    # =========================================================================

    def _save_analysis(self, report: AnalysisReport):
        """Save analysis report to database"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        # Save patterns
        for pattern in report.patterns_detected:
            cursor.execute("""
                INSERT INTO patterns (type, confidence, occurrences, window, impact, description, evidence, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                pattern.type,
                pattern.confidence,
                pattern.occurrences,
                pattern.window,
                pattern.impact,
                pattern.description,
                json.dumps([e for e in pattern.evidence[:5]]),  # Limit evidence size
                pattern.created_at
            ))

        # Save novel patterns
        for novel in report.novel_patterns:
            cursor.execute("""
                INSERT INTO novel_patterns (
                    name, category, confidence, keywords, occurrences,
                    sessions_affected, suggested_protocol_number, description,
                    triggers, actions, created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                novel.name,
                novel.category,
                novel.confidence,
                json.dumps(novel.keywords),
                novel.occurrences,
                json.dumps(novel.sessions_affected),
                novel.suggested_protocol_number,
                novel.description,
                json.dumps(novel.triggers),
                json.dumps(novel.actions),
                novel.created_at
            ))

        # Save suggestions
        for suggestion in report.suggestions:
            cursor.execute("""
                INSERT OR REPLACE INTO suggestions (
                    id, type, protocol_number, title, description, rationale,
                    confidence, priority, impact, cost, yaml_config,
                    created_at, applied
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                suggestion.id,
                suggestion.type,
                suggestion.protocol_number,
                suggestion.title,
                suggestion.description,
                suggestion.rationale,
                suggestion.confidence,
                suggestion.priority,
                suggestion.impact,
                suggestion.cost,
                suggestion.yaml_config,
                suggestion.created_at,
                1 if suggestion.applied else 0
            ))

        # Save analysis history
        cursor.execute("""
            INSERT INTO analysis_history (
                analysis_date, windows_analyzed, patterns_count,
                suggestions_count, summary
            )
            VALUES (?, ?, ?, ?, ?)
        """, (
            report.analysis_date,
            json.dumps(report.windows_analyzed),
            len(report.patterns_detected),
            len(report.suggestions),
            report.summary
        ))

        conn.commit()
        conn.close()

    def _log_to_mem0(self, report: AnalysisReport):
        """Log analysis report to mem0"""
        if not self.mem0:
            return

        try:
            # Log summary
            self.mem0.add_memory(
                f"Protocol 6 Analysis: {report.summary}",
                tags=[
                    self.config['storage']['analysis_tag'],
                    f"date:{report.analysis_date[:10]}",
                    f"patterns:{len(report.patterns_detected)}",
                    f"suggestions:{len(report.suggestions)}"
                ]
            )

            # Log high-priority suggestions
            for suggestion in report.suggestions:
                if suggestion.priority == 'immediate':
                    self.mem0.add_memory(
                        f"URGENT: {suggestion.title} - {suggestion.description}",
                        tags=[
                            self.config['storage']['suggestions_tag'],
                            f"protocol:{suggestion.protocol_number}",
                            f"confidence:{int(suggestion.confidence)}",
                            "priority:immediate"
                        ]
                    )

        except Exception as e:
            logger.error(f"Failed to log to mem0: {e}")

    # =========================================================================
    # Public Query Methods
    # =========================================================================

    def get_suggestions(self, applied: Optional[bool] = None) -> List[ProtocolSuggestion]:
        """
        Get protocol suggestions from database.

        Args:
            applied: Filter by applied status (None = all, True = applied, False = pending)

        Returns:
            List of suggestions
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        if applied is None:
            cursor.execute("SELECT * FROM suggestions ORDER BY confidence DESC, created_at DESC")
        else:
            cursor.execute(
                "SELECT * FROM suggestions WHERE applied = ? ORDER BY confidence DESC, created_at DESC",
                (1 if applied else 0,)
            )

        rows = cursor.fetchall()
        conn.close()

        suggestions = []
        for row in rows:
            suggestions.append(ProtocolSuggestion(
                id=row[0],
                type=row[1],
                protocol_number=row[2],
                title=row[3],
                description=row[4],
                rationale=row[5],
                evidence=[],  # Not loaded from DB
                confidence=row[6],
                priority=row[7],
                impact=row[8],
                cost=row[9],
                yaml_config=row[10],
                created_at=row[11],
                applied=bool(row[12]),
                applied_at=row[13]
            ))

        return suggestions

    def mark_suggestion_applied(self, suggestion_id: str):
        """Mark a suggestion as applied"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute("""
            UPDATE suggestions
            SET applied = 1, applied_at = ?
            WHERE id = ?
        """, (datetime.now().isoformat(), suggestion_id))

        conn.commit()
        conn.close()

        logger.info(f"Marked suggestion {suggestion_id} as applied")


# =============================================================================
# Main (for testing)
# =============================================================================

if __name__ == "__main__":
    # Test the engine
    engine = AdaptiveProtocolEngine()
    report = engine.analyze_workflow()

    print("\n" + "=" * 80)
    print("ADAPTIVE PROTOCOL ANALYSIS REPORT")
    print("=" * 80)
    print(f"\nDate: {report.analysis_date}")
    print(f"Windows: {report.windows_analyzed}")
    print(f"\n{report.summary}")

    if report.patterns_detected:
        print(f"\n📊 PATTERNS DETECTED ({len(report.patterns_detected)}):")
        for pattern in report.patterns_detected:
            print(f"\n  • {pattern.type.upper()}")
            print(f"    Confidence: {pattern.confidence:.1f}%")
            print(f"    Impact: {pattern.impact}")
            print(f"    Description: {pattern.description}")

    if report.novel_patterns:
        print(f"\n🆕 NOVEL PATTERNS ({len(report.novel_patterns)}):")
        for novel in report.novel_patterns:
            print(f"\n  • {novel.name}")
            print(f"    Category: {novel.category}")
            print(f"    Confidence: {novel.confidence:.1f}%")
            print(f"    Protocol #{novel.suggested_protocol_number}")

    if report.suggestions:
        print(f"\n💡 SUGGESTIONS ({len(report.suggestions)}):")
        for suggestion in report.suggestions:
            print(f"\n  {suggestion.priority.upper()}: {suggestion.title}")
            print(f"  Confidence: {suggestion.confidence:.1f}%")
            print(f"  Impact: {suggestion.impact}")
            print(f"  Cost: {suggestion.cost}")

    print("\n" + "=" * 80)
