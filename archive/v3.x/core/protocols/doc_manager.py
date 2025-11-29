#!/usr/bin/env python3
"""
Protocol 5: Documentation Systématique

Intelligent batch documentation at the end of sessions.

Features:
- Session analysis (files, commits, todos)
- CHANGELOG.md generation (keep-a-changelog format)
- Session summaries
- PROJECT-INDEX updates
- Commit message suggestions
- Notion sync integration

Author: ClaudeCodeChampion Team
Date: 2025-11-13
"""

import os
import sys
import subprocess
import re
from pathlib import Path
from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass, field
from datetime import datetime, timedelta
import logging

# Add parent to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from core.protocols.config_loader import load_protocol_config

# Try to import mem0 (optional dependency)
try:
    from mem0_bridge import Mem0Bridge
    MEM0_AVAILABLE = True
except ImportError:
    MEM0_AVAILABLE = False
    logger.warning("mem0_bridge not available - session memory disabled")

logger = logging.getLogger(__name__)


# =============================================================================
# Data Models
# =============================================================================

@dataclass
class FileChange:
    """Represents a file change"""
    path: str
    lines_added: int
    lines_removed: int
    status: str  # 'added', 'modified', 'deleted'
    category: Optional[str] = None  # 'Added', 'Changed', 'Fixed', etc.


@dataclass
class TodoItem:
    """Represents a completed todo"""
    description: str
    completed_at: Optional[str] = None
    priority: Optional[str] = None
    tags: List[str] = field(default_factory=list)


@dataclass
class CommitInfo:
    """Represents a git commit"""
    hash: str
    message: str
    author: str
    date: str
    files_changed: int


@dataclass
class SessionSummary:
    """Summary of a coding session"""
    date: str
    duration: timedelta
    files_changed: List[FileChange]
    todos_completed: List[TodoItem]
    commits: List[CommitInfo]
    has_unstaged_changes: bool
    strategic_changes: List[str] = field(default_factory=list)

    def get_total_lines_changed(self) -> int:
        """Get total lines added + removed"""
        return sum(f.lines_added + f.lines_removed for f in self.files_changed)

    def get_files_by_category(self) -> Dict[str, List[FileChange]]:
        """Group files by category"""
        by_category = {}
        for file in self.files_changed:
            category = file.category or "Uncategorized"
            by_category.setdefault(category, []).append(file)
        return by_category


@dataclass
class ChangelogEntry:
    """A CHANGELOG.md entry"""
    date: str
    sections: Dict[str, List[str]]  # 'Added': ['item1', 'item2']
    session_duration: str
    commits_count: int


# =============================================================================
# DocumentationManager - Main Class
# =============================================================================

class DocumentationManager:
    """
    Manages documentation generation for Protocol 5.

    Workflow:
    1. Analyze session (git, todos, mem0)
    2. Categorize changes
    3. Generate CHANGELOG entry
    4. Create session summary
    5. Suggest commit message
    6. Optionally sync to Notion
    """

    def __init__(self, ccc_root: Path = None):
        """
        Initialize documentation manager.

        Args:
            ccc_root: Path to ClaudeCodeChampion root (auto-detected if None)
        """
        if ccc_root is None:
            ccc_root = Path(__file__).parent.parent.parent

        self.ccc_root = ccc_root.resolve()
        self.config = load_protocol_config("documentation", project_name=None)

        # Initialize mem0 if available
        self.mem0 = None
        if MEM0_AVAILABLE:
            try:
                self.mem0 = Mem0Bridge()
            except Exception as e:
                logger.warning(f"mem0 initialization failed: {e}")

        # Check if in git repository
        self.is_git_repo = (self.ccc_root / ".git").exists()

    # =========================================================================
    # Session Analysis
    # =========================================================================

    def analyze_session(
        self,
        since: Optional[datetime] = None,
        until: Optional[datetime] = None
    ) -> SessionSummary:
        """
        Analyze current session.

        Args:
            since: Start time (default: 8 hours ago)
            until: End time (default: now)

        Returns:
            SessionSummary with all analysis
        """
        if since is None:
            since = datetime.now() - timedelta(hours=8)
        if until is None:
            until = datetime.now()

        duration = until - since

        # Analyze git changes
        files_changed = self._analyze_git_changes(since, until)
        commits = self._analyze_commits(since, until)
        has_unstaged = self._has_unstaged_changes()

        # Categorize file changes
        for file in files_changed:
            file.category = self._categorize_change(file)

        # Analyze todos (placeholder - would integrate with mem0)
        todos_completed = self._analyze_todos(since, until)

        # Detect strategic changes
        strategic_changes = self._detect_strategic_changes(files_changed, commits)

        return SessionSummary(
            date=until.strftime('%Y-%m-%d'),
            duration=duration,
            files_changed=files_changed,
            todos_completed=todos_completed,
            commits=commits,
            has_unstaged_changes=has_unstaged,
            strategic_changes=strategic_changes
        )

    def _analyze_git_changes(
        self,
        since: datetime,
        until: datetime
    ) -> List[FileChange]:
        """Analyze git file changes"""
        if not self.is_git_repo:
            return []

        changes = []

        try:
            # Get list of changed files with stats
            result = subprocess.run(
                [
                    'git', 'log',
                    f'--since={since.isoformat()}',
                    f'--until={until.isoformat()}',
                    '--numstat',
                    '--format='
                ],
                cwd=self.ccc_root,
                capture_output=True,
                text=True,
                check=True
            )

            # Parse numstat output
            for line in result.stdout.strip().split('\n'):
                if not line:
                    continue

                parts = line.split('\t')
                if len(parts) < 3:
                    continue

                added, removed, path = parts[0], parts[1], parts[2]

                # Skip binary files
                if added == '-' or removed == '-':
                    continue

                # Determine status
                status = 'modified'
                if added != '0' and removed == '0':
                    status = 'added'
                elif added == '0' and removed != '0':
                    status = 'deleted'

                changes.append(FileChange(
                    path=path,
                    lines_added=int(added),
                    lines_removed=int(removed),
                    status=status
                ))

            # Also check unstaged changes
            if self.config.get('analysis', {}).get('git', {}).get('include_unstaged', True):
                unstaged = self._get_unstaged_changes()
                changes.extend(unstaged)

        except subprocess.CalledProcessError as e:
            logger.warning(f"Git analysis failed: {e}")

        return changes

    def _get_unstaged_changes(self) -> List[FileChange]:
        """Get unstaged file changes"""
        changes = []

        try:
            result = subprocess.run(
                ['git', 'diff', '--numstat'],
                cwd=self.ccc_root,
                capture_output=True,
                text=True,
                check=True
            )

            for line in result.stdout.strip().split('\n'):
                if not line:
                    continue

                parts = line.split('\t')
                if len(parts) < 3:
                    continue

                added, removed, path = parts[0], parts[1], parts[2]

                if added == '-' or removed == '-':
                    continue

                changes.append(FileChange(
                    path=path,
                    lines_added=int(added),
                    lines_removed=int(removed),
                    status='modified'
                ))

        except subprocess.CalledProcessError as e:
            logger.debug(f"No unstaged changes: {e}")

        return changes

    def _analyze_commits(
        self,
        since: datetime,
        until: datetime
    ) -> List[CommitInfo]:
        """Analyze git commits"""
        if not self.is_git_repo:
            return []

        commits = []

        try:
            result = subprocess.run(
                [
                    'git', 'log',
                    f'--since={since.isoformat()}',
                    f'--until={until.isoformat()}',
                    '--format=%H|%s|%an|%ai|%n',
                    '--shortstat'
                ],
                cwd=self.ccc_root,
                capture_output=True,
                text=True,
                check=True
            )

            lines = result.stdout.strip().split('\n')
            i = 0
            while i < len(lines):
                if not lines[i]:
                    i += 1
                    continue

                # Parse commit line
                parts = lines[i].split('|')
                if len(parts) < 4:
                    i += 1
                    continue

                commit_hash, message, author, date = parts[0], parts[1], parts[2], parts[3]

                # Parse shortstat (next line)
                files_changed = 0
                if i + 1 < len(lines) and 'file' in lines[i + 1]:
                    match = re.search(r'(\d+) file', lines[i + 1])
                    if match:
                        files_changed = int(match.group(1))

                commits.append(CommitInfo(
                    hash=commit_hash[:7],
                    message=message,
                    author=author,
                    date=date,
                    files_changed=files_changed
                ))

                i += 2  # Skip to next commit

        except subprocess.CalledProcessError as e:
            logger.warning(f"Commit analysis failed: {e}")

        return commits

    def _has_unstaged_changes(self) -> bool:
        """Check if there are unstaged changes"""
        if not self.is_git_repo:
            return False

        try:
            result = subprocess.run(
                ['git', 'status', '--porcelain'],
                cwd=self.ccc_root,
                capture_output=True,
                text=True,
                check=True
            )
            return bool(result.stdout.strip())
        except subprocess.CalledProcessError:
            return False

    def _analyze_todos(
        self,
        since: datetime,
        until: datetime
    ) -> List[TodoItem]:
        """Analyze completed todos from mem0"""
        if not self.mem0:
            return []

        todos = []

        try:
            # Search for completed todos in timeframe
            # Tags: type:todo, status:completed
            query = f"completed todo session {since.strftime('%Y-%m-%d')}"
            results = self.mem0.search(
                query,
                filters={
                    "type": "todo",
                    "status": "completed"
                }
            )

            for memory in results:
                # Extract todo info
                todos.append(TodoItem(
                    description=memory.get('memory', ''),
                    completed_at=memory.get('created_at', None),
                    tags=memory.get('tags', [])
                ))

        except Exception as e:
            logger.debug(f"Failed to fetch todos from mem0: {e}")

        return todos

    def _detect_strategic_changes(
        self,
        files: List[FileChange],
        commits: List[CommitInfo]
    ) -> List[str]:
        """Detect strategic changes (new protocols, major refactors)"""
        strategic = []
        patterns = self.config.get('strategic_change_patterns', [])

        # Check files
        for file in files:
            for pattern in patterns:
                if pattern.lower() in file.path.lower():
                    strategic.append(f"File: {file.path}")
                    break

        # Check commit messages
        for commit in commits:
            for pattern in patterns:
                if pattern.lower() in commit.message.lower():
                    strategic.append(f"Commit: {commit.message}")
                    break

        return list(set(strategic))  # Remove duplicates

    def _categorize_change(self, file: FileChange) -> str:
        """Categorize a file change based on path and content"""
        sections = self.config.get('sections', [])

        # Default categorization based on file status
        if file.status == 'added':
            return 'Added'
        elif file.status == 'deleted':
            return 'Removed'

        # Try to infer from path
        path_lower = file.path.lower()

        # Check for test files
        if 'test_' in path_lower or '/tests/' in path_lower:
            if file.lines_added > file.lines_removed:
                return 'Added'  # New tests
            else:
                return 'Fixed'  # Test fixes

        # Check for bug fixes
        if 'fix' in path_lower or 'bug' in path_lower:
            return 'Fixed'

        # Check for security
        if 'security' in path_lower or 'auth' in path_lower or 'cve' in path_lower:
            return 'Security'

        # Default to Changed for modifications
        if file.lines_added > file.lines_removed * 2:
            return 'Added'  # Mostly additions
        else:
            return 'Changed'

    # =========================================================================
    # CHANGELOG Generation
    # =========================================================================

    def generate_changelog_entry(self, summary: SessionSummary) -> ChangelogEntry:
        """
        Generate CHANGELOG.md entry from session summary.

        Args:
            summary: SessionSummary to generate from

        Returns:
            ChangelogEntry ready to be written
        """
        sections_dict = {}

        # Group files by category
        by_category = summary.get_files_by_category()

        # Build section lists
        for category, files in by_category.items():
            if category == "Uncategorized":
                continue

            items = []
            for file in files:
                # Create human-readable description
                if file.status == 'added':
                    desc = f"Created {file.path} ({file.lines_added} lines)"
                elif file.status == 'deleted':
                    desc = f"Removed {file.path}"
                else:
                    desc = f"Modified {file.path} (+{file.lines_added}/-{file.lines_removed})"

                items.append(desc)

            if items:
                sections_dict[category] = items

        # Add commit-based entries
        for commit in summary.commits:
            category = self._categorize_commit_message(commit.message)
            if category:
                if category not in sections_dict:
                    sections_dict[category] = []
                sections_dict[category].append(f"{commit.message} ({commit.hash})")

        duration_str = self._format_duration(summary.duration)

        return ChangelogEntry(
            date=summary.date,
            sections=sections_dict,
            session_duration=duration_str,
            commits_count=len(summary.commits)
        )

    def _categorize_commit_message(self, message: str) -> Optional[str]:
        """Categorize a commit message"""
        message_lower = message.lower()
        sections = self.config.get('sections', [])

        for section in sections:
            keywords = section.get('trigger_keywords', [])
            for keyword in keywords:
                if keyword in message_lower:
                    return section['name']

        return None

    def write_changelog_entry(self, entry: ChangelogEntry) -> Path:
        """
        Write CHANGELOG entry to file.

        Args:
            entry: ChangelogEntry to write

        Returns:
            Path to updated CHANGELOG.md
        """
        changelog_file = self.ccc_root / self.config.get('changelog_file', 'CHANGELOG.md')

        # Read existing changelog
        if changelog_file.exists():
            existing_content = changelog_file.read_text()
        else:
            existing_content = "# Changelog\n\nAll notable changes to this project will be documented in this file.\n\nThe format is based on [Keep a Changelog](https://keepachangelog.com/).\n\n"

        # Format new entry
        new_entry = self._format_changelog_entry(entry)

        # Insert after header
        lines = existing_content.split('\n')
        insert_pos = 0
        for i, line in enumerate(lines):
            if line.startswith('## ['):
                insert_pos = i
                break
            elif i > 5:  # Safety: Don't search forever
                insert_pos = min(i, len(lines))
                break

        # Insert new entry
        lines.insert(insert_pos, new_entry)
        lines.insert(insert_pos + 1, '')  # Blank line

        # Write back
        changelog_file.write_text('\n'.join(lines))

        logger.info(f"Updated {changelog_file}")

        # Log to mem0
        summary_for_log = SessionSummary(
            date=entry.date,
            duration=timedelta(0),
            files_changed=[],
            todos_completed=[],
            commits=[],
            has_unstaged_changes=False
        )
        self.log_documentation_event("changelog_updated", summary_for_log, {
            "sections": len(entry.sections),
            "commits": entry.commits_count
        })

        return changelog_file

    def _format_changelog_entry(self, entry: ChangelogEntry) -> str:
        """Format a changelog entry"""
        lines = [f"## [{entry.date}]", ""]

        # Add sections
        for section_name, items in entry.sections.items():
            if not items:
                continue

            # Get emoji for section
            emoji = self._get_section_emoji(section_name)
            lines.append(f"### {emoji} {section_name}")
            lines.append("")

            for item in items:
                lines.append(f"- {item}")

            lines.append("")

        # Add metadata
        if entry.session_duration or entry.commits_count:
            lines.append("**Metadata:**")
            if entry.session_duration:
                lines.append(f"- Session Duration: {entry.session_duration}")
            if entry.commits_count:
                lines.append(f"- Commits: {entry.commits_count}")
            lines.append("")

        return '\n'.join(lines)

    def _get_section_emoji(self, section_name: str) -> str:
        """Get emoji for section"""
        sections = self.config.get('sections', [])
        for section in sections:
            if section['name'] == section_name:
                return section.get('emoji', '')
        return ''

    # =========================================================================
    # Session Summary
    # =========================================================================

    def create_session_summary(self, summary: SessionSummary, topic: str = "general") -> Path:
        """
        Create session summary markdown file.

        Args:
            summary: SessionSummary to document
            topic: Brief topic description

        Returns:
            Path to created summary file
        """
        summaries_dir = self.ccc_root / self.config.get('session_summaries', {}).get('directory', 'session-summaries')
        summaries_dir.mkdir(exist_ok=True)

        # Generate filename
        filename = f"{summary.date}-session-{topic}.md"
        summary_file = summaries_dir / filename

        # Format summary content
        content = self._format_session_summary(summary, topic)

        # Write file
        summary_file.write_text(content)

        logger.info(f"Created session summary: {summary_file}")

        # Log to mem0
        self.log_documentation_event("summary_created", summary, {
            "topic": topic,
            "filename": filename
        })

        return summary_file

    def _format_session_summary(self, summary: SessionSummary, topic: str) -> str:
        """Format session summary content"""
        lines = [
            f"# Session Summary: {summary.date} - {topic}",
            "",
            f"**Duration:** {self._format_duration(summary.duration)}",
            f"**Completed Todos:** {len(summary.todos_completed)}",
            f"**Files Modified:** {len(summary.files_changed)}",
            f"**Commits:** {len(summary.commits)}",
            f"**Total Lines Changed:** {summary.get_total_lines_changed()}",
            ""
        ]

        # Strategic changes
        if summary.strategic_changes:
            lines.extend([
                "## 🎯 Strategic Changes",
                ""
            ])
            for change in summary.strategic_changes:
                lines.append(f"- {change}")
            lines.append("")

        # Todos
        if summary.todos_completed:
            lines.extend([
                "## 📋 Completed Todos",
                ""
            ])
            for todo in summary.todos_completed:
                lines.append(f"- {todo.description}")
            lines.append("")

        # File changes by category
        lines.extend([
            "## 📝 Changes",
            ""
        ])

        by_category = summary.get_files_by_category()
        for category, files in sorted(by_category.items()):
            emoji = self._get_section_emoji(category)
            lines.append(f"### {emoji} {category}")
            lines.append("")

            for file in files:
                lines.append(f"- `{file.path}` (+{file.lines_added}/-{file.lines_removed})")

            lines.append("")

        # Commits
        if summary.commits:
            lines.extend([
                "## 🔧 Commits",
                ""
            ])
            for commit in summary.commits:
                lines.append(f"- `{commit.hash}` {commit.message}")
            lines.append("")

        # Warnings
        if summary.has_unstaged_changes:
            lines.extend([
                "## ⚠️ Warnings",
                "",
                "- Unstaged changes detected. Consider committing before ending session.",
                ""
            ])

        lines.append("---")
        lines.append(f"*Generated by Protocol 5 (Documentation) on {datetime.now().strftime('%Y-%m-%d %H:%M')}*")

        return '\n'.join(lines)

    # =========================================================================
    # Commit Message Suggestion
    # =========================================================================

    def suggest_commit_message(self, summary: SessionSummary) -> str:
        """
        Suggest a commit message based on session.

        Args:
            summary: SessionSummary to generate from

        Returns:
            Suggested commit message (conventional commits format)
        """
        # Determine type
        commit_type = self._determine_commit_type(summary)

        # Generate subject
        subject = self._generate_commit_subject(summary, commit_type)

        # Generate body
        body_lines = []

        # Group changes by category
        by_category = summary.get_files_by_category()
        for category, files in sorted(by_category.items()):
            if category == "Uncategorized":
                continue

            body_lines.append(f"**{category}:**")
            for file in files[:3]:  # Show first 3
                body_lines.append(f"- {file.path}")
            if len(files) > 3:
                body_lines.append(f"- ... and {len(files) - 3} more")
            body_lines.append("")

        body = '\n'.join(body_lines)

        # Add attribution
        attribution = "\n🤖 Generated with [Claude Code](https://claude.com/claude-code)\n\nCo-Authored-By: Claude <noreply@anthropic.com>"

        return f"{commit_type}: {subject}\n\n{body}{attribution}"

    def _determine_commit_type(self, summary: SessionSummary) -> str:
        """Determine commit type (feat, fix, refactor, etc.)"""
        by_category = summary.get_files_by_category()

        # Priority: Fix > Feat > Refactor > Chore
        if 'Fixed' in by_category:
            return 'fix'
        elif 'Added' in by_category:
            return 'feat'
        elif 'Changed' in by_category and summary.get_total_lines_changed() > 200:
            return 'refactor'
        elif 'Removed' in by_category:
            return 'refactor'
        else:
            return 'chore'

    def _generate_commit_subject(self, summary: SessionSummary, commit_type: str) -> str:
        """Generate commit subject line"""
        by_category = summary.get_files_by_category()

        # Try to infer from most changed files
        if by_category:
            main_category = max(by_category.items(), key=lambda x: len(x[1]))[0]
            files = by_category[main_category]

            if files:
                # Use most changed file as basis
                main_file = max(files, key=lambda f: f.lines_added + f.lines_removed)
                base_name = Path(main_file.path).stem

                if commit_type == 'feat':
                    return f"Add {base_name} functionality"
                elif commit_type == 'fix':
                    return f"Fix issues in {base_name}"
                elif commit_type == 'refactor':
                    return f"Refactor {base_name}"

        # Fallback
        return f"Update {len(summary.files_changed)} files"

    # =========================================================================
    # Utilities
    # =========================================================================

    def _format_duration(self, duration: timedelta) -> str:
        """Format duration as human-readable string"""
        total_seconds = int(duration.total_seconds())
        hours = total_seconds // 3600
        minutes = (total_seconds % 3600) // 60

        if hours > 0:
            return f"{hours}h {minutes}m"
        else:
            return f"{minutes}m"

    def should_create_session_summary(self, summary: SessionSummary) -> bool:
        """
        Determine if session summary should be created.

        Args:
            summary: SessionSummary to check

        Returns:
            True if summary should be created
        """
        triggers = self.config.get('session_summary_triggers', {})

        # Check changes count
        if len(summary.files_changed) >= triggers.get('changes_count_min', 5):
            return True

        # Check strategic changes
        if triggers.get('strategic_changes', True) and summary.strategic_changes:
            return True

        # Check commits count
        if len(summary.commits) >= triggers.get('commits_count_min', 3):
            return True

        # Check duration
        min_hours = triggers.get('duration_min_hours', 2.0)
        if summary.duration.total_seconds() >= min_hours * 3600:
            return True

        # Check todos
        if len(summary.todos_completed) >= triggers.get('todos_completed_min', 3):
            return True

        return False

    # =========================================================================
    # mem0 Integration
    # =========================================================================

    def log_documentation_event(
        self,
        event_type: str,
        summary: SessionSummary,
        details: Dict[str, any] = None
    ) -> bool:
        """
        Log documentation event to mem0.

        Args:
            event_type: Type of event (changelog_updated, summary_created, etc.)
            summary: SessionSummary with context
            details: Additional details

        Returns:
            True if logged successfully
        """
        if not self.mem0:
            return False

        try:
            # Build memory text
            memory_text = f"Protocol 5 - {event_type}: "
            memory_text += f"Session on {summary.date}, "
            memory_text += f"{len(summary.files_changed)} files changed, "
            memory_text += f"{len(summary.commits)} commits"

            if summary.strategic_changes:
                memory_text += f", {len(summary.strategic_changes)} strategic changes"

            # Build tags
            tags = [
                "type:documentation",
                "protocol:P5",
                f"event:{event_type}",
                f"date:{summary.date}",
                f"files:{len(summary.files_changed)}",
                f"commits:{len(summary.commits)}"
            ]

            if summary.strategic_changes:
                tags.append("strategic:true")

            # Add details
            if details:
                for key, value in details.items():
                    tags.append(f"{key}:{value}")

            # Add to mem0
            self.mem0.add_memory(memory_text, tags=tags)

            logger.info(f"Logged documentation event: {event_type}")
            return True

        except Exception as e:
            logger.warning(f"Failed to log to mem0: {e}")
            return False


# =============================================================================
# CLI Helper (for testing)
# =============================================================================

if __name__ == "__main__":
    import sys

    if len(sys.argv) < 2:
        print("Usage: python doc_manager.py <command>")
        print("\nCommands:")
        print("  analyze    - Analyze current session")
        print("  changelog  - Generate CHANGELOG entry")
        print("  summary    - Create session summary")
        print("  commit     - Suggest commit message")
        sys.exit(1)

    command = sys.argv[1]
    manager = DocumentationManager()

    try:
        if command == "analyze":
            summary = manager.analyze_session()
            print(f"\n📊 Session Analysis:")
            print(f"  Files changed: {len(summary.files_changed)}")
            print(f"  Commits: {len(summary.commits)}")
            print(f"  Total lines: {summary.get_total_lines_changed()}")
            print(f"  Duration: {manager._format_duration(summary.duration)}")
            print(f"  Strategic: {len(summary.strategic_changes)}")

        elif command == "changelog":
            summary = manager.analyze_session()
            entry = manager.generate_changelog_entry(summary)
            print(f"\n📝 CHANGELOG Entry:")
            print(manager._format_changelog_entry(entry))

        elif command == "summary":
            summary = manager.analyze_session()
            if manager.should_create_session_summary(summary):
                path = manager.create_session_summary(summary, topic="testing")
                print(f"\n✅ Session summary created: {path}")
            else:
                print(f"\n⏭️  Session summary not needed (triggers not met)")

        elif command == "commit":
            summary = manager.analyze_session()
            message = manager.suggest_commit_message(summary)
            print(f"\n💬 Suggested Commit Message:")
            print(message)

        else:
            print(f"Unknown command: {command}")
            sys.exit(1)

    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
