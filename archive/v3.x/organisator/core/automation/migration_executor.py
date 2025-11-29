"""
Migration executor - executes migration plans with dry-run support
"""

import shutil
from pathlib import Path
from typing import Dict, List, Optional
from datetime import datetime

from organisator.core.types import MigrationPlan, MigrationStep
from organisator.core.automation.import_updater import ImportUpdater


class MigrationExecutor:
    """Executes migration plans with dry-run simulation"""

    def __init__(self, project_path: Path):
        """
        Initialize migration executor

        Args:
            project_path: Root directory of the project
        """
        self.project_path = Path(project_path).resolve()
        self.import_updater = ImportUpdater(project_path)

    def execute_plan(
        self,
        plan: MigrationPlan,
        dry_run: bool = True,
        backup: bool = True
    ) -> Dict:
        """
        Execute a migration plan

        Args:
            plan: Migration plan to execute
            dry_run: If True, simulate without making changes
            backup: If True and not dry_run, create backup before migration

        Returns:
            Dictionary with execution results
        """
        result = {
            'plan_id': plan.plan_id,
            'plan_name': plan.name,
            'dry_run': dry_run,
            'started_at': datetime.now().isoformat(),
            'steps_executed': 0,
            'steps_failed': 0,
            'changes': [],
            'errors': [],
            'backup_path': None
        }

        # Create backup if requested and not dry_run
        if backup and not dry_run:
            backup_path = self._create_backup()
            result['backup_path'] = str(backup_path)

        # Execute each step
        for step in plan.steps:
            try:
                step_result = self._execute_step(step, dry_run)
                result['changes'].append(step_result)
                result['steps_executed'] += 1
            except Exception as e:
                result['steps_failed'] += 1
                result['errors'].append({
                    'step': step.step_number,
                    'description': step.description,
                    'error': str(e)
                })

        result['completed_at'] = datetime.now().isoformat()
        result['success'] = result['steps_failed'] == 0

        return result

    def _execute_step(self, step: MigrationStep, dry_run: bool) -> Dict:
        """
        Execute a single migration step

        Args:
            step: Migration step to execute
            dry_run: If True, simulate without making changes

        Returns:
            Dictionary with step execution details
        """
        step_result = {
            'step_number': step.step_number,
            'action': step.action,
            'description': step.description,
            'executed': not dry_run,
            'import_updates': {}
        }

        if step.action == "create":
            if dry_run:
                step_result['would_create'] = str(step.destination)
            else:
                step.destination.mkdir(parents=True, exist_ok=True)
                step_result['created'] = str(step.destination)

        elif step.action == "move":
            if dry_run:
                step_result['would_move_from'] = str(step.source)
                step_result['would_move_to'] = str(step.destination)
            else:
                # Ensure destination directory exists
                step.destination.parent.mkdir(parents=True, exist_ok=True)

                # Move file
                shutil.move(str(step.source), str(step.destination))
                step_result['moved_from'] = str(step.source)
                step_result['moved_to'] = str(step.destination)

            # Update imports
            import_updates = self.import_updater.update_imports_for_step(step, dry_run)
            if import_updates:
                step_result['import_updates'] = {
                    str(path): content[:100] + '...' if len(content) > 100 else content
                    for path, content in import_updates.items()
                }

        elif step.action == "delete":
            if dry_run:
                step_result['would_delete'] = str(step.source)
            else:
                if step.source.is_file():
                    step.source.unlink()
                elif step.source.is_dir():
                    shutil.rmtree(step.source)
                step_result['deleted'] = str(step.source)

        elif step.action == "rename":
            if dry_run:
                step_result['would_rename_from'] = str(step.source)
                step_result['would_rename_to'] = str(step.destination)
            else:
                step.source.rename(step.destination)
                step_result['renamed_from'] = str(step.source)
                step_result['renamed_to'] = str(step.destination)

        return step_result

    def _create_backup(self) -> Path:
        """
        Create a backup of the project

        Returns:
            Path to backup directory
        """
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        backup_dir = self.project_path.parent / f".organisator_backup_{timestamp}"

        shutil.copytree(
            self.project_path,
            backup_dir,
            ignore=shutil.ignore_patterns('__pycache__', '*.pyc', '.git', '.venv', 'venv', 'node_modules')
        )

        return backup_dir

    def preview_plan(self, plan: MigrationPlan) -> str:
        """
        Generate a preview of what the plan will do

        Args:
            plan: Migration plan to preview

        Returns:
            Human-readable preview text
        """
        lines = []
        lines.append(f"Migration Plan: {plan.name}")
        lines.append(f"Plan ID: {plan.plan_id}")
        lines.append(f"Target Pattern: {plan.target_pattern}")
        lines.append(f"Total Steps: {len(plan.steps)}")
        lines.append(f"Affected Files: {len(plan.affected_files)}")
        lines.append(f"Estimated Duration: {plan.estimated_duration_minutes} minutes")
        lines.append("")
        lines.append("Steps:")
        lines.append("------")

        for step in plan.steps:
            lines.append(f"{step.step_number}. {step.description}")

            if step.action == "create":
                lines.append(f"   → Create: {step.destination}")
            elif step.action == "move":
                lines.append(f"   → From: {step.source}")
                lines.append(f"   → To: {step.destination}")
                if step.affected_imports:
                    lines.append(f"   → Will update imports in {len(step.affected_imports)} files")
            elif step.action == "delete":
                lines.append(f"   → Delete: {step.source}")
            elif step.action == "rename":
                lines.append(f"   → Rename: {step.source} → {step.destination}")

            lines.append("")

        return '\n'.join(lines)
