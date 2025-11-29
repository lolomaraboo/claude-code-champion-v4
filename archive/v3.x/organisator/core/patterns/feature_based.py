"""
Feature-Based architecture pattern detector
"""

from pathlib import Path
from typing import Dict, List, Set
from organisator.core.types import PatternMatch, ProjectStructure, FileInfo


class FeatureBasedDetector:
    """Detects Feature-Based architecture pattern"""

    def __init__(self):
        """Initialize detector"""
        self.confidence_threshold = 0.4

    def detect(
        self,
        structure: ProjectStructure,
        files: List[FileInfo]
    ) -> PatternMatch:
        """
        Detect Feature-Based architecture

        Feature-Based characteristics:
        - features/ or similar directory
        - Each feature has its own subdirectory
        - Features contain models, views, services, etc. within their directory
        - High cohesion within features, low coupling between features

        Args:
            structure: Project structure
            files: List of all files

        Returns:
            PatternMatch with confidence score
        """
        indicators = {
            'has_features_dir': 0,
            'feature_subdirs': 0,
            'feature_isolation': 0.0,
            'internal_structure': 0.0,
        }

        # Build directory tree
        directories = self._build_directory_tree(structure.root_path, files)

        # Check for features/ directory
        features_dir = self._find_features_directory(directories)
        if features_dir:
            indicators['has_features_dir'] = 1

            # Analyze feature subdirectories
            feature_subdirs = self._get_subdirectories(features_dir, directories)
            indicators['feature_subdirs'] = len(feature_subdirs)

            # Check feature isolation (each feature is self-contained)
            if feature_subdirs:
                indicators['feature_isolation'] = self._calculate_feature_isolation(
                    feature_subdirs,
                    files
                )

                # Check internal structure (each feature has models/services/etc.)
                indicators['internal_structure'] = self._check_internal_structure(
                    feature_subdirs,
                    directories
                )

        # Calculate confidence
        confidence = self._calculate_confidence(indicators)

        # Build description
        description = self._build_description(indicators, features_dir, directories)

        # Find example features
        examples = self._find_example_features(features_dir, directories) if features_dir else []

        return PatternMatch(
            pattern_name="Feature-Based",
            confidence=confidence,
            matching_structure=indicators,
            description=description,
            examples=examples
        )

    def _build_directory_tree(
        self,
        root: Path,
        files: List[FileInfo]
    ) -> Dict[Path, List[Path]]:
        """Build a tree of directories from files"""
        tree = {}

        for file_info in files:
            current = file_info.path.parent

            while current >= root:
                if current not in tree:
                    tree[current] = []

                # Add this file to directory
                if file_info.path not in tree[current]:
                    tree[current].append(file_info.path)

                # Move up
                if current == root:
                    break
                current = current.parent

        return tree

    def _find_features_directory(self, directories: Dict[Path, List[Path]]) -> Path:
        """Find the features/ directory or similar"""
        for directory in directories.keys():
            dir_name = directory.name.lower()
            if dir_name in ['features', 'feature', 'modules', 'components']:
                return directory
        return None

    def _get_subdirectories(
        self,
        parent_dir: Path,
        directories: Dict[Path, List[Path]]
    ) -> List[Path]:
        """Get immediate subdirectories of a directory"""
        subdirs = []

        for directory in directories.keys():
            if directory.parent == parent_dir and directory != parent_dir:
                subdirs.append(directory)

        return subdirs

    def _calculate_feature_isolation(
        self,
        feature_subdirs: List[Path],
        files: List[FileInfo]
    ) -> float:
        """
        Calculate how isolated features are from each other

        Returns:
            Score 0.0-1.0 (higher = more isolated)
        """
        # Map files to features
        file_to_feature = {}
        for file_info in files:
            for feature_dir in feature_subdirs:
                try:
                    file_info.path.relative_to(feature_dir)
                    file_to_feature[file_info.path] = feature_dir
                    break
                except ValueError:
                    continue

        if not file_to_feature:
            return 0.0

        # Count cross-feature imports
        total_imports = 0
        cross_feature_imports = 0

        for file_info in files:
            if file_info.path not in file_to_feature:
                continue

            source_feature = file_to_feature[file_info.path]

            for import_name in file_info.imports:
                total_imports += 1

                # Check if import is from another feature
                for target_path, target_feature in file_to_feature.items():
                    if target_feature != source_feature:
                        # Simplified check
                        if import_name in str(target_path):
                            cross_feature_imports += 1
                            break

        if total_imports == 0:
            return 0.0

        # Lower cross-feature imports = higher isolation
        isolation = 1.0 - (cross_feature_imports / total_imports)
        return max(0.0, isolation)

    def _check_internal_structure(
        self,
        feature_subdirs: List[Path],
        directories: Dict[Path, List[Path]]
    ) -> float:
        """
        Check if features have internal structure (models/, services/, etc.)

        Returns:
            Score 0.0-1.0
        """
        if not feature_subdirs:
            return 0.0

        structured_features = 0

        expected_subdirs = {'models', 'services', 'views', 'controllers', 'utils', 'tests'}

        for feature_dir in feature_subdirs:
            # Get subdirectories of this feature
            subdirs = self._get_subdirectories(feature_dir, directories)
            subdir_names = {d.name.lower() for d in subdirs}

            # Check if at least 2 expected subdirs exist
            matches = len(subdir_names & expected_subdirs)
            if matches >= 2:
                structured_features += 1

        return structured_features / len(feature_subdirs)

    def _calculate_confidence(self, indicators: Dict[str, any]) -> float:
        """Calculate overall confidence score"""
        # Weights for different indicators
        weights = {
            'has_features_dir': 0.3,
            'has_multiple_features': 0.2,
            'feature_isolation': 0.25,
            'internal_structure': 0.25,
        }

        score = 0.0

        # Has features directory
        score += weights['has_features_dir'] * indicators['has_features_dir']

        # Has multiple features (at least 2)
        if indicators['feature_subdirs'] >= 2:
            score += weights['has_multiple_features']

        # Feature isolation
        score += weights['feature_isolation'] * indicators['feature_isolation']

        # Internal structure
        score += weights['internal_structure'] * indicators['internal_structure']

        return min(1.0, score)

    def _build_description(
        self,
        indicators: Dict[str, any],
        features_dir: Path,
        directories: Dict[Path, List[Path]]
    ) -> str:
        """Build human-readable description"""
        if indicators['has_features_dir']:
            feature_count = indicators['feature_subdirs']
            isolation = indicators['feature_isolation']
            structure = indicators['internal_structure']

            desc = f"Detected Feature-Based architecture with {feature_count} features. "
            desc += f"Feature isolation: {isolation:.1%}, "
            desc += f"Internal structure: {structure:.1%}."

            if isolation < 0.5:
                desc += " Features have high inter-dependencies (consider reducing coupling)."
            elif isolation > 0.8:
                desc += " Features are well-isolated."

            return desc
        else:
            return "No Feature-Based architecture detected."

    def _find_example_features(
        self,
        features_dir: Path,
        directories: Dict[Path, List[Path]]
    ) -> List[Path]:
        """Find example feature directories"""
        subdirs = self._get_subdirectories(features_dir, directories)
        return subdirs[:3]  # Return up to 3 examples
