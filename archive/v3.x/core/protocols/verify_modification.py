#!/usr/bin/env python3
"""
Protocol 3: Pre-Modification Verification

Verifies critical files before modification to prevent breaking changes.

Features:
- Critical file detection
- Verification checklists
- Dependency analysis
- Test suggestions
- Auto-backup
- Risk assessment

Author: ClaudeCodeChampion Team
Date: 2025-11-13
"""

import os
import sys
import re
import shutil
import subprocess
from pathlib import Path
from typing import List, Dict, Optional, Tuple, Union
from dataclasses import dataclass, field
from datetime import datetime
import logging
import fnmatch

# Add parent to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from core.protocols.config_loader import load_protocol_config

logger = logging.getLogger(__name__)


# =============================================================================
# Data Models
# =============================================================================

@dataclass
class CriticalFileInfo:
    """Information about a critical file"""
    pattern: str
    reason: str
    risk_level: str  # CRITICAL, HIGH, MEDIUM, LOW
    checklist: List[str]
    matched_path: Optional[str] = None


@dataclass
class VerificationResult:
    """Result of verification check"""
    file_path: Path
    is_critical: bool
    risk_level: Optional[str] = None
    reason: Optional[str] = None
    checklist: List[str] = field(default_factory=list)
    dependencies: List[str] = field(default_factory=list)
    suggested_tests: List[str] = field(default_factory=list)
    backup_path: Optional[Path] = None
    requires_approval: bool = False
    blocking: bool = False
    warnings: List[str] = field(default_factory=list)


# =============================================================================
# ModificationVerifier - Main Class
# =============================================================================

class ModificationVerifier:
    """
    Verifies files before modification according to Protocol 3.

    Workflow:
    1. Check if file is critical
    2. Show verification checklist
    3. Find dependencies
    4. Suggest tests
    5. Create backup
    6. Get user approval (if required)
    """

    def __init__(self, config_path: str = None, ccc_root: Path = None):
        """
        Initialize verifier.

        Args:
            config_path: Path to verification.yaml (auto-detected if None)
            ccc_root: CCC root directory (auto-detected if None)
        """
        if ccc_root is None:
            ccc_root = Path(__file__).parent.parent.parent

        self.ccc_root = ccc_root.resolve()

        # Load configuration
        self.config = load_protocol_config("verification", project_name=None)


    def verify_file(self, file_path: Union[str, Path], create_backup: bool = True) -> VerificationResult:
        """
        Verify a file before modification.

        Args:
            file_path: Path to file to verify
            create_backup: Whether to create backup

        Returns:
            VerificationResult with all verification info
        """
        file_path = Path(file_path).resolve()

        # Check if file is critical
        critical_info = self._check_if_critical(file_path)

        if not critical_info:
            # Not a critical file - minimal verification
            return VerificationResult(
                file_path=file_path,
                is_critical=False
            )

        # File is critical - perform full verification
        result = VerificationResult(
            file_path=file_path,
            is_critical=True,
            risk_level=critical_info.risk_level,
            reason=critical_info.reason,
            checklist=critical_info.checklist.copy()
        )

        # Find dependencies
        result.dependencies = self._find_dependencies(file_path)

        # Suggest tests
        result.suggested_tests = self._suggest_tests(file_path)

        # Create backup if enabled
        if create_backup and self.config.get('auto_backup', {}).get('enabled', True):
            try:
                result.backup_path = self._create_backup(file_path)
            except Exception as e:
                result.warnings.append(f"Backup failed: {e}")
                logger.warning(f"Backup failed for {file_path}: {e}")

        # Determine if approval is required
        strictness = self.config.get('strictness_levels', {}).get(critical_info.risk_level, {})
        result.requires_approval = strictness.get('require_all_checks', False)
        result.blocking = strictness.get('block_modification', False)

        return result


    def _check_if_critical(self, file_path: Path) -> Optional[CriticalFileInfo]:
        """
        Check if file matches a critical file pattern.

        Args:
            file_path: Path to file

        Returns:
            CriticalFileInfo if file is critical, None otherwise
        """
        # Get relative path from CCC root
        try:
            rel_path = file_path.relative_to(self.ccc_root)
            rel_path_str = str(rel_path)
        except ValueError:
            # File is outside CCC root
            rel_path_str = str(file_path)

        # Check against critical file patterns
        critical_files = self.config.get('critical_files', [])

        for file_config in critical_files:
            pattern = file_config['pattern']

            # Use fnmatch for glob-style matching
            if fnmatch.fnmatch(rel_path_str, pattern) or fnmatch.fnmatch(file_path.name, pattern):
                return CriticalFileInfo(
                    pattern=pattern,
                    reason=file_config.get('reason', 'Critical file'),
                    risk_level=file_config.get('risk_level', 'MEDIUM'),
                    checklist=file_config.get('checklist', []),
                    matched_path=str(rel_path_str)
                )

        return None


    def _find_dependencies(self, file_path: Path) -> List[str]:
        """
        Find files that depend on this file.

        Args:
            file_path: Path to file

        Returns:
            List of file paths that import/use this file
        """
        dependencies = []

        if not self.config.get('dependency_check', {}).get('enabled', True):
            return dependencies

        # Prepare search patterns
        filename = file_path.stem  # Without extension
        module_name = filename

        # Search for imports (Python)
        patterns = [
            f"import {module_name}",
            f"from {module_name} import",
            f"from .{module_name} import",
            f"from core.protocols.{module_name} import",
        ]

        # Use grep to search
        search_paths = self.config.get('dependency_check', {}).get('search_paths', ['.'])

        for search_path in search_paths:
            full_path = self.ccc_root / search_path if not Path(search_path).is_absolute() else Path(search_path)

            if not full_path.exists():
                continue

            for pattern in patterns:
                try:
                    result = subprocess.run(
                        ['grep', '-r', '-l', pattern, str(full_path)],
                        capture_output=True,
                        text=True,
                        timeout=5
                    )

                    if result.returncode == 0:
                        # Found matches
                        for line in result.stdout.strip().split('\n'):
                            if line and line not in dependencies:
                                # Make path relative
                                try:
                                    rel = Path(line).relative_to(self.ccc_root)
                                    dependencies.append(str(rel))
                                except ValueError:
                                    dependencies.append(line)

                except subprocess.TimeoutExpired:
                    logger.warning(f"Dependency search timed out for pattern: {pattern}")
                except Exception as e:
                    logger.debug(f"Dependency search failed: {e}")

        return list(set(dependencies))  # Remove duplicates


    def _suggest_tests(self, file_path: Path) -> List[str]:
        """
        Suggest which tests to run for this file.

        Args:
            file_path: Path to file

        Returns:
            List of test file paths or commands
        """
        if not self.config.get('test_suggestions', {}).get('enabled', True):
            return []

        suggestions = []

        # Get test mappings from config
        test_mappings = self.config.get('test_suggestions', {}).get('test_mappings', {})

        # Get relative path
        try:
            rel_path = file_path.relative_to(self.ccc_root)
            rel_path_str = str(rel_path)
        except ValueError:
            rel_path_str = file_path.name

        # Check exact matches first
        for pattern, tests in test_mappings.items():
            if pattern == '*':
                continue  # Skip wildcard, use as fallback

            if fnmatch.fnmatch(rel_path_str, pattern) or fnmatch.fnmatch(file_path.name, pattern):
                suggestions.extend(tests)

        # If no specific mapping, try wildcard default
        if not suggestions and '*' in test_mappings:
            filename_without_ext = file_path.stem
            for template in test_mappings['*']:
                test_path = template.replace('{filename_without_ext}', filename_without_ext)
                if (self.ccc_root / test_path).exists():
                    suggestions.append(test_path)

        # Verify test files exist
        verified_suggestions = []
        for test_path in suggestions:
            full_path = self.ccc_root / test_path
            if full_path.exists():
                verified_suggestions.append(test_path)
            elif (self.ccc_root / test_path).is_dir():
                # It's a directory - suggest running all tests in it
                verified_suggestions.append(f"pytest {test_path}/")

        return verified_suggestions


    def _create_backup(self, file_path: Path) -> Optional[Path]:
        """
        Create backup of file before modification.

        Args:
            file_path: Path to file to backup

        Returns:
            Path to backup file
        """
        if not file_path.exists():
            return None

        # Get backup configuration
        backup_config = self.config.get('auto_backup', {})
        backup_dir = backup_config.get('backup_dir', '.backups/pre-modify/')

        # Check if file should be backed up
        critical_patterns = backup_config.get('critical_patterns', [])
        exclude_patterns = backup_config.get('exclude_patterns', [])

        # Check exclusions
        for pattern in exclude_patterns:
            if fnmatch.fnmatch(file_path.name, pattern):
                return None

        # Check if file matches critical patterns
        should_backup = False
        for pattern in critical_patterns:
            if fnmatch.fnmatch(file_path.name, pattern):
                should_backup = True
                break

        if not should_backup:
            return None

        # Create backup directory
        backup_base = self.ccc_root / backup_dir
        backup_base.mkdir(parents=True, exist_ok=True)

        # Create timestamped backup filename
        timestamp = datetime.now().strftime('%Y-%m-%d-%H-%M-%S')
        backup_filename = f"{file_path.name}.{timestamp}.backup"
        backup_path = backup_base / backup_filename

        # Copy file
        shutil.copy2(file_path, backup_path)

        logger.info(f"Created backup: {backup_path}")

        return backup_path


    def show_verification_report(self, result: VerificationResult, interactive: bool = True) -> bool:
        """
        Display verification report to user.

        Args:
            result: VerificationResult to display
            interactive: Whether to ask for user confirmation

        Returns:
            True if user approves modification, False otherwise
        """
        if not result.is_critical:
            print(f"\n✅ File is not critical: {result.file_path.name}")
            return True

        # Show critical file warning
        print("\n" + "="*60)
        print("⚠️  PROTOCOL GUARDIAN: Critical File Detected")
        print("="*60)

        print(f"\nFile: {result.file_path}")
        print(f"Risk: {result.risk_level}")
        print(f"Reason: {result.reason}")

        # Show checklist
        if result.checklist:
            print(f"\n📋 Verification Checklist:")
            for i, item in enumerate(result.checklist, 1):
                print(f"  {i}. [ ] {item}")

        # Show dependencies
        if result.dependencies:
            print(f"\n🔗 Dependencies ({len(result.dependencies)} file(s) will be affected):")
            for dep in result.dependencies[:5]:  # Show first 5
                print(f"  • {dep}")
            if len(result.dependencies) > 5:
                print(f"  ... and {len(result.dependencies) - 5} more")

        # Show test suggestions
        if result.suggested_tests:
            print(f"\n🧪 Suggested Tests:")
            for test in result.suggested_tests:
                print(f"  • {test}")

        # Show backup info
        if result.backup_path:
            print(f"\n💾 Auto-backup created:")
            print(f"  {result.backup_path}")

        # Show warnings
        if result.warnings:
            print(f"\n⚠️  Warnings:")
            for warning in result.warnings:
                print(f"  • {warning}")

        print("\n" + "="*60)

        # Get user approval if required
        if interactive:
            if result.blocking:
                print("❌ BLOCKED: This modification is blocked due to risk level.")
                print("   Complete all checklist items before proceeding.")
                return False

            if result.requires_approval:
                response = input("\nProceed with modification? (y/N): ").strip().lower()
                return response == 'y'

        return True


    def cleanup_old_backups(self, days: int = None) -> int:
        """
        Clean up old backup files.

        Args:
            days: Delete backups older than N days (default from config)

        Returns:
            Number of files deleted
        """
        if days is None:
            days = self.config.get('auto_backup', {}).get('retention_days', 30)

        backup_dir = self.ccc_root / self.config.get('auto_backup', {}).get('backup_dir', '.backups/pre-modify/')

        if not backup_dir.exists():
            return 0

        deleted = 0
        cutoff = datetime.now().timestamp() - (days * 24 * 60 * 60)

        for backup_file in backup_dir.glob('*.backup'):
            if backup_file.stat().st_mtime < cutoff:
                backup_file.unlink()
                deleted += 1
                logger.info(f"Deleted old backup: {backup_file}")

        return deleted


# =============================================================================
# CLI Helper (for testing)
# =============================================================================

if __name__ == "__main__":
    import sys

    if len(sys.argv) < 2:
        print("Usage: python verify_modification.py <file-path>")
        print("\nExample:")
        print("  python verify_modification.py mem0_bridge.py")
        sys.exit(1)

    file_path = sys.argv[1]

    verifier = ModificationVerifier()

    try:
        result = verifier.verify_file(file_path)

        approved = verifier.show_verification_report(result, interactive=True)

        if approved:
            print("\n✅ Modification approved")
            sys.exit(0)
        else:
            print("\n❌ Modification cancelled")
            sys.exit(1)

    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
