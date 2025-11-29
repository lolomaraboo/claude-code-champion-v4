"""
Pytest configuration for cache-manager tests.
"""

import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

import pytest


@pytest.fixture(autouse=True)
def reset_cache_singleton():
    """Reset cache manager singleton before each test."""
    import manager

    manager._cache_manager_instance = None
    yield
    manager._cache_manager_instance = None
