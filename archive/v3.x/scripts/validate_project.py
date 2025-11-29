#!/usr/bin/env python3
"""
Project Validation Guard - Évite les erreurs de projet actif

Ce script vérifie que le projet actif est correct et cohérent.
Peut être appelé:
- Manuellement: python3 validate_project.py
- En hook: dans .claude/hooks/
- Au startup: dans shell_functions.sh

Auteur: ClaudeCodeChampion Team
Date: 2025-11-13
"""

import json
import os
import sys
from pathlib import Path
from typing import Dict, Optional


# ============================================================================
# WORKING DIRECTORY VALIDATION (P0-1 Fix)
# ============================================================================
def _validate_working_directory():
    """
    Validate that script is running from ClaudeCodeChampion directory.

    Raises:
        RuntimeError: If not in correct directory
    """
    script_dir = Path(__file__).resolve().parent

    # Check for marker files
    required_markers = [
        script_dir / "validate_project.py",
        script_dir / ".mem0",
        script_dir / "mem0_bridge.py"
    ]

    missing = [str(m.name) for m in required_markers if not m.exists()]

    if missing:
        raise RuntimeError(
            f"❌ ERROR: validate_project.py must be run from ClaudeCodeChampion directory\n"
            f"   Current directory: {script_dir}\n"
            f"   Missing markers: {', '.join(missing)}\n"
            f"   \n"
            f"   Solution: cd to ClaudeCodeChampion/ before running this script"
        )

    # Change to script directory
    os.chdir(script_dir)

# Run validation at module import time
_validate_working_directory()
# ============================================================================


class ProjectValidator:
    """Valide la cohérence du projet actif"""

    def __init__(self, base_dir: Optional[Path] = None):
        """
        Initialize validator.

        Args:
            base_dir: Base directory (default: current working directory)
        """
        self.base_dir = base_dir or Path.cwd()
        self.mem0_dir = self.base_dir / ".mem0"
        self.active_project_file = self.mem0_dir / "active_project"
        self.projects_file = self.mem0_dir / "projects.json"

    def get_active_project(self) -> Optional[str]:
        """Get currently active project name."""
        if not self.active_project_file.exists():
            return None

        return self.active_project_file.read_text().strip()

    def get_registered_projects(self) -> Dict[str, dict]:
        """Get list of registered projects."""
        if not self.projects_file.exists():
            return {}

        with open(self.projects_file, 'r') as f:
            return json.load(f)

    def get_expected_project(self) -> str:
        """
        Determine expected project based on directory name.

        For ClaudeCodeChampion directory, should always be 'ClaudeCodeChampion'.
        """
        dir_name = self.base_dir.name

        # Special case: ClaudeCodeChampion directory
        if dir_name == "ClaudeCodeChampion":
            return "ClaudeCodeChampion"

        # Otherwise use directory name
        return dir_name

    def validate(self, fix: bool = False) -> Dict:
        """
        Validate active project.

        Args:
            fix: If True, automatically fix issues

        Returns:
            Dict with validation results
        """
        results = {
            'valid': True,
            'issues': [],
            'warnings': [],
            'fixes_applied': []
        }

        # Check if .mem0 exists
        if not self.mem0_dir.exists():
            results['valid'] = False
            results['issues'].append(".mem0 directory not found")
            return results

        # Get active project
        active = self.get_active_project()
        if not active:
            results['valid'] = False
            results['issues'].append("No active project set")

            if fix:
                expected = self.get_expected_project()
                self.set_active_project(expected)
                results['fixes_applied'].append(f"Set active project to: {expected}")
                active = expected

        # Get registered projects
        registered = self.get_registered_projects()

        # Check if active project is registered
        if active and active not in registered:
            results['valid'] = False
            results['issues'].append(f"Active project '{active}' is not registered")

        # Check if active project matches expected
        expected = self.get_expected_project()
        if active != expected:
            results['warnings'].append(
                f"Active project '{active}' differs from expected '{expected}'"
            )

            # Auto-fix if we're in ClaudeCodeChampion directory
            if expected == "ClaudeCodeChampion" and fix:
                self.set_active_project(expected)
                results['fixes_applied'].append(
                    f"Corrected active project: {active} → {expected}"
                )

        return results

    def set_active_project(self, project_name: str):
        """Set active project."""
        self.active_project_file.write_text(project_name)

    def print_report(self, results: Dict):
        """Print validation report."""
        print("=" * 70)
        print("🔍 PROJECT VALIDATION REPORT")
        print("=" * 70)

        if results['valid'] and not results['warnings']:
            print("✅ All checks passed!")
        else:
            if results['issues']:
                print(f"\n❌ Issues found ({len(results['issues'])}):")
                for issue in results['issues']:
                    print(f"   • {issue}")

            if results['warnings']:
                print(f"\n⚠️  Warnings ({len(results['warnings'])}):")
                for warning in results['warnings']:
                    print(f"   • {warning}")

            if results['fixes_applied']:
                print(f"\n🔧 Fixes applied ({len(results['fixes_applied'])}):")
                for fix in results['fixes_applied']:
                    print(f"   • {fix}")

        # Current state
        active = self.get_active_project()
        expected = self.get_expected_project()
        registered = self.get_registered_projects()

        print(f"\n📊 Current State:")
        print(f"   Active project:   {active}")
        print(f"   Expected project: {expected}")
        print(f"   Registered:       {list(registered.keys())}")
        print("=" * 70)


def main():
    """Main CLI entry point."""
    import argparse

    parser = argparse.ArgumentParser(
        description="Validate ClaudeCodeChampion project configuration"
    )
    parser.add_argument(
        '--fix',
        action='store_true',
        help="Automatically fix issues"
    )
    parser.add_argument(
        '--quiet',
        action='store_true',
        help="Only output errors"
    )
    parser.add_argument(
        '--json',
        action='store_true',
        help="Output as JSON"
    )

    args = parser.parse_args()

    validator = ProjectValidator()
    results = validator.validate(fix=args.fix)

    if args.json:
        print(json.dumps(results, indent=2))
    elif not args.quiet:
        validator.print_report(results)

    # Exit code
    sys.exit(0 if results['valid'] else 1)


if __name__ == "__main__":
    main()
