"""
MVC (Model-View-Controller) architecture pattern detector
"""

from pathlib import Path
from typing import Dict, List
from organisator.core.types import PatternMatch, ProjectStructure, FileInfo


class MVCDetector:
    """Detects MVC architecture pattern"""

    def detect(self, structure: ProjectStructure, files: List[FileInfo]) -> PatternMatch:
        """Detect MVC architecture"""
        indicators = {'has_models': False, 'has_views': False, 'has_controllers': False}

        # Check for models/, views/, controllers/ directories
        dir_names = {d.name.lower() for d in structure.directories}

        indicators['has_models'] = 'models' in dir_names or 'model' in dir_names
        indicators['has_views'] = 'views' in dir_names or 'view' in dir_names or 'templates' in dir_names
        indicators['has_controllers'] = 'controllers' in dir_names or 'controller' in dir_names

        # Calculate confidence
        mvc_count = sum([indicators['has_models'], indicators['has_views'], indicators['has_controllers']])
        confidence = mvc_count / 3.0

        # Build description
        if confidence >= 0.66:
            desc = f"MVC pattern detected with {mvc_count}/3 components (Models, Views, Controllers)."
        else:
            desc = f"Partial MVC structure ({mvc_count}/3 components found)."

        examples = [d for d in structure.directories if d.name.lower() in ['models', 'views', 'controllers']][:3]

        return PatternMatch(
            pattern_name="MVC",
            confidence=confidence,
            matching_structure=indicators,
            description=desc,
            examples=examples
        )
