"""
Clean Architecture pattern detector
"""

from pathlib import Path
from typing import Dict, List
from organisator.core.types import PatternMatch, ProjectStructure, FileInfo


class CleanArchitectureDetector:
    """Detects Clean Architecture pattern"""

    def detect(self, structure: ProjectStructure, files: List[FileInfo]) -> PatternMatch:
        """Detect Clean Architecture"""
        indicators = {'has_domain': False, 'has_application': False, 'has_infrastructure': False, 'has_interfaces': False}

        dir_names = {d.name.lower() for d in structure.directories}

        indicators['has_domain'] = 'domain' in dir_names or 'entities' in dir_names or 'core' in dir_names
        indicators['has_application'] = 'application' in dir_names or 'use_cases' in dir_names or 'usecases' in dir_names
        indicators['has_infrastructure'] = 'infrastructure' in dir_names or 'adapters' in dir_names
        indicators['has_interfaces'] = 'interfaces' in dir_names or 'api' in dir_names

        # Calculate confidence
        clean_count = sum(indicators.values())
        confidence = clean_count / 4.0

        # Build description
        if confidence >= 0.75:
            desc = f"Clean Architecture pattern detected with {clean_count}/4 layers."
        else:
            desc = f"Partial Clean Architecture ({clean_count}/4 layers found)."

        examples = [d for d in structure.directories if d.name.lower() in ['domain', 'application', 'infrastructure', 'interfaces']][:3]

        return PatternMatch(
            pattern_name="Clean Architecture",
            confidence=confidence,
            matching_structure=indicators,
            description=desc,
            examples=examples
        )
