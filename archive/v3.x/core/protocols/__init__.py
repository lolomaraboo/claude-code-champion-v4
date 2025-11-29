"""
Protocol Implementation Package

Provides core logic for V1 to V2 protocol migration.

Modules:
- project_index.py: PROJECT-INDEX database management (SQLite)
- classify_project.py: Project classification (P1)
- verify_modification.py: Pre-modification verification (P3)
- doc_manager.py: Documentation automation (P5)
- adaptive_protocols.py: Workflow analysis (P6)
- config_loader.py: YAML config loading and merging
- project_detector.py: External project detection (.ccc-project)

Author: ClaudeCodeChampion Team
Date: 2025-11-13
"""

__version__ = "0.1.0"

__all__ = [
    "ProjectIndex",
    "ProjectClassifier",
    "ModificationVerifier",
    "DocumentationManager",
    "AdaptiveProtocolEngine",
    "load_protocol_config",
    "detect_project_config",
]

# Import main classes (to be implemented)
try:
    from .project_index import ProjectIndex
except ImportError:
    pass  # Module not yet created

try:
    from .classify_project import ProjectClassifier
except ImportError:
    pass

try:
    from .verify_modification import ModificationVerifier
except ImportError:
    pass

try:
    from .doc_manager import DocumentationManager
except ImportError:
    pass

try:
    from .adaptive_protocols import AdaptiveProtocolEngine
except ImportError:
    pass

try:
    from .config_loader import load_protocol_config
except ImportError:
    pass

try:
    from .project_detector import detect_project_config
except ImportError:
    pass
