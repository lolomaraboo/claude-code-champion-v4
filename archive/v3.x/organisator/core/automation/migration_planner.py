"""
Migration planner - creates migration plans for code reorganization
"""

from pathlib import Path
from typing import List, Dict, Optional
from datetime import datetime
import hashlib

from organisator.core.types import (
    MigrationPlan,
    MigrationStep,
    AnalysisResult,
    PatternMatch,
    FileInfo,
)


class MigrationPlanner:
    """Creates migration plans for reorganizing code"""

    def __init__(self, project_path: Path):
        """
        Initialize migration planner

        Args:
            project_path: Root directory of the project
        """
        self.project_path = Path(project_path).resolve()

    def create_plan(
        self,
        analysis: AnalysisResult,
        target_pattern: str,
        plan_name: Optional[str] = None
    ) -> MigrationPlan:
        """
        Create a migration plan to adopt a target architectural pattern

        Args:
            analysis: Current analysis result
            target_pattern: Target pattern (MVC, Feature-Based, Clean Architecture)
            plan_name: Optional name for the plan

        Returns:
            MigrationPlan with steps to reorganize the code
        """
        plan_id = self._generate_plan_id(target_pattern)

        if not plan_name:
            plan_name = f"Migrate to {target_pattern}"

        steps = []

        if target_pattern == "MVC":
            steps = self._create_mvc_migration_steps(analysis)
        elif target_pattern == "Feature-Based":
            steps = self._create_feature_based_migration_steps(analysis)
        elif target_pattern == "Clean Architecture":
            steps = self._create_clean_architecture_migration_steps(analysis)
        else:
            raise ValueError(f"Unknown target pattern: {target_pattern}")

        # Calculate affected files
        affected_files = set()
        for step in steps:
            if step.source:
                affected_files.add(step.source)
            if step.destination:
                affected_files.add(step.destination)
            affected_files.update(step.affected_imports)

        return MigrationPlan(
            plan_id=plan_id,
            name=plan_name,
            target_pattern=target_pattern,
            steps=steps,
            affected_files=list(affected_files),
            created_at=datetime.now().isoformat(),
            estimated_duration_minutes=len(steps) * 2  # Rough estimate
        )

    def _create_mvc_migration_steps(self, analysis: AnalysisResult) -> List[MigrationStep]:
        """Create steps to migrate to MVC pattern"""
        steps = []
        step_number = 1

        # Create MVC directories
        for dirname in ['models', 'views', 'controllers']:
            steps.append(MigrationStep(
                step_number=step_number,
                action="create",
                source=None,
                destination=self.project_path / dirname,
                affected_imports=[],
                description=f"Create {dirname}/ directory"
            ))
            step_number += 1

        # Categorize files
        models_files = []
        views_files = []
        controllers_files = []
        other_files = []

        for file_info in analysis.files:
            filename = file_info.path.name.lower()

            if 'model' in filename or any('model' in cls.lower() for cls in file_info.classes):
                models_files.append(file_info)
            elif 'view' in filename or 'template' in filename:
                views_files.append(file_info)
            elif 'controller' in filename or 'handler' in filename or 'route' in filename:
                controllers_files.append(file_info)
            else:
                other_files.append(file_info)

        # Move files to appropriate directories
        for file_info in models_files:
            new_path = self.project_path / 'models' / file_info.path.name
            steps.append(MigrationStep(
                step_number=step_number,
                action="move",
                source=file_info.path,
                destination=new_path,
                affected_imports=self._find_files_importing(file_info, analysis.files),
                description=f"Move {file_info.path.name} to models/"
            ))
            step_number += 1

        for file_info in views_files:
            new_path = self.project_path / 'views' / file_info.path.name
            steps.append(MigrationStep(
                step_number=step_number,
                action="move",
                source=file_info.path,
                destination=new_path,
                affected_imports=self._find_files_importing(file_info, analysis.files),
                description=f"Move {file_info.path.name} to views/"
            ))
            step_number += 1

        for file_info in controllers_files:
            new_path = self.project_path / 'controllers' / file_info.path.name
            steps.append(MigrationStep(
                step_number=step_number,
                action="move",
                source=file_info.path,
                destination=new_path,
                affected_imports=self._find_files_importing(file_info, analysis.files),
                description=f"Move {file_info.path.name} to controllers/"
            ))
            step_number += 1

        return steps

    def _create_feature_based_migration_steps(self, analysis: AnalysisResult) -> List[MigrationStep]:
        """Create steps to migrate to Feature-Based pattern"""
        steps = []
        step_number = 1

        # Create features directory
        features_dir = self.project_path / 'features'
        steps.append(MigrationStep(
            step_number=step_number,
            action="create",
            source=None,
            destination=features_dir,
            affected_imports=[],
            description="Create features/ directory"
        ))
        step_number += 1

        # Group files by feature (simple heuristic: by directory or naming)
        features = self._detect_features(analysis.files)

        for feature_name, feature_files in features.items():
            # Create feature directory
            feature_dir = features_dir / feature_name
            steps.append(MigrationStep(
                step_number=step_number,
                action="create",
                source=None,
                destination=feature_dir,
                affected_imports=[],
                description=f"Create features/{feature_name}/ directory"
            ))
            step_number += 1

            # Move files to feature
            for file_info in feature_files:
                new_path = feature_dir / file_info.path.name
                steps.append(MigrationStep(
                    step_number=step_number,
                    action="move",
                    source=file_info.path,
                    destination=new_path,
                    affected_imports=self._find_files_importing(file_info, analysis.files),
                    description=f"Move {file_info.path.name} to features/{feature_name}/"
                ))
                step_number += 1

        return steps

    def _create_clean_architecture_migration_steps(self, analysis: AnalysisResult) -> List[MigrationStep]:
        """Create steps to migrate to Clean Architecture pattern"""
        steps = []
        step_number = 1

        # Create Clean Architecture layers
        layers = ['domain', 'application', 'infrastructure', 'interfaces']

        for layer in layers:
            steps.append(MigrationStep(
                step_number=step_number,
                action="create",
                source=None,
                destination=self.project_path / layer,
                affected_imports=[],
                description=f"Create {layer}/ directory"
            ))
            step_number += 1

        # Categorize files by layer
        domain_files = []
        application_files = []
        infrastructure_files = []
        interface_files = []

        for file_info in analysis.files:
            filename = file_info.path.name.lower()

            if any(keyword in filename for keyword in ['entity', 'model', 'domain']):
                domain_files.append(file_info)
            elif any(keyword in filename for keyword in ['usecase', 'service', 'application']):
                application_files.append(file_info)
            elif any(keyword in filename for keyword in ['repository', 'database', 'api', 'external']):
                infrastructure_files.append(file_info)
            elif any(keyword in filename for keyword in ['controller', 'handler', 'route', 'view']):
                interface_files.append(file_info)
            else:
                # Default to application layer
                application_files.append(file_info)

        # Move files to layers
        file_categories = [
            ('domain', domain_files),
            ('application', application_files),
            ('infrastructure', infrastructure_files),
            ('interfaces', interface_files)
        ]

        for layer_name, layer_files in file_categories:
            for file_info in layer_files:
                new_path = self.project_path / layer_name / file_info.path.name
                steps.append(MigrationStep(
                    step_number=step_number,
                    action="move",
                    source=file_info.path,
                    destination=new_path,
                    affected_imports=self._find_files_importing(file_info, analysis.files),
                    description=f"Move {file_info.path.name} to {layer_name}/"
                ))
                step_number += 1

        return steps

    def _detect_features(self, files: List[FileInfo]) -> Dict[str, List[FileInfo]]:
        """
        Detect features based on file paths and naming

        Args:
            files: List of files to analyze

        Returns:
            Dictionary mapping feature names to lists of files
        """
        features = {}

        for file_info in files:
            # Try to extract feature from path
            parts = file_info.relative_path.parts

            if len(parts) > 1:
                # Use first directory as feature name
                feature_name = parts[0]
            else:
                # Use filename prefix (before _)
                feature_name = file_info.path.stem.split('_')[0] if '_' in file_info.path.stem else 'core'

            if feature_name not in features:
                features[feature_name] = []

            features[feature_name].append(file_info)

        return features

    def _find_files_importing(self, target_file: FileInfo, all_files: List[FileInfo]) -> List[Path]:
        """
        Find all files that import the target file

        Args:
            target_file: File to find importers for
            all_files: All files in the project

        Returns:
            List of file paths that import the target file
        """
        importers = []
        target_module = target_file.path.stem

        for file_info in all_files:
            if file_info.path == target_file.path:
                continue

            for import_name in file_info.imports:
                if target_module in import_name:
                    importers.append(file_info.path)
                    break

        return importers

    def _generate_plan_id(self, target_pattern: str) -> str:
        """Generate a unique plan ID"""
        timestamp = datetime.now().isoformat()
        content = f"{target_pattern}_{timestamp}"
        hash_obj = hashlib.md5(content.encode())
        return hash_obj.hexdigest()[:8]
