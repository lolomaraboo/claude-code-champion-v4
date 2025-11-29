#!/usr/bin/env python3
"""
Tests for PROJECT-INDEX Database (project_index.py)

Comprehensive test suite for Protocol 4 (Anti-Duplication) infrastructure.

Author: ClaudeCodeChampion Team
Date: 2025-11-13
"""

import pytest
import tempfile
import shutil
from pathlib import Path

# Add parent to path for imports
import sys
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from core.protocols.project_index import (
    ProjectIndex,
    System,
    Pattern,
    SearchResult,
    DuplicationReport
)


# =============================================================================
# Fixtures
# =============================================================================

@pytest.fixture
def temp_db():
    """Create temporary database for testing"""
    temp_dir = Path(tempfile.mkdtemp())
    db_path = temp_dir / "test_index.db"

    yield db_path

    # Cleanup
    shutil.rmtree(temp_dir)


@pytest.fixture
def index(temp_db):
    """Create ProjectIndex instance with temp database"""
    return ProjectIndex(db_path=temp_db)


@pytest.fixture
def sample_systems():
    """Sample systems for testing"""
    return [
        System(
            name="mem0_bridge.py",
            type="core_module",
            purpose="Main API for mem0 persistent memory",
            location="ClaudeCodeChampion/mem0_bridge.py",
            dependencies=["requests", "mem0"],
            created_date="2025-10-15",
            status="active"
        ),
        System(
            name="organisator",
            type="productivity_tool",
            purpose="Code analysis and reorganization with AST parsing",
            location="ClaudeCodeChampion/organisator/",
            dependencies=["ast", "click"],
            loc=3618,
            created_date="2025-09-01",
            status="active"
        ),
        System(
            name="cache_manager.py",
            type="core_module",
            purpose="Performance optimization with intelligent caching",
            location="ClaudeCodeChampion/cache_manager.py",
            dependencies=["mem0_bridge.py"],
            created_date="2025-10-20",
            status="active"
        ),
    ]


# =============================================================================
# Database Initialization Tests
# =============================================================================

def test_database_initialization(temp_db):
    """Test that database schema is created correctly"""
    index = ProjectIndex(db_path=temp_db)

    # Check database file exists
    assert temp_db.exists()

    # Check tables were created
    import sqlite3
    conn = sqlite3.connect(temp_db)
    cursor = conn.cursor()

    cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
    tables = [row[0] for row in cursor.fetchall()]

    assert 'systems' in tables
    assert 'patterns' in tables
    assert 'dependencies' in tables
    assert 'systems_fts' in tables

    conn.close()


# =============================================================================
# CRUD Operations Tests
# =============================================================================

def test_add_system(index, sample_systems):
    """Test adding a system to the index"""
    system = sample_systems[0]
    system_id = index.add_system(system)

    assert system_id > 0


def test_get_system(index, sample_systems):
    """Test retrieving a system by name"""
    # Add system
    original = sample_systems[0]
    index.add_system(original)

    # Retrieve it
    retrieved = index.get_system(original.name)

    assert retrieved is not None
    assert retrieved.name == original.name
    assert retrieved.type == original.type
    assert retrieved.purpose == original.purpose
    assert retrieved.dependencies == original.dependencies


def test_get_nonexistent_system(index):
    """Test retrieving a system that doesn't exist"""
    result = index.get_system("nonexistent-system")
    assert result is None


def test_update_system(index, sample_systems):
    """Test updating a system"""
    # Add system
    system = sample_systems[0]
    index.add_system(system)

    # Update it
    updated = index.update_system(
        system.name,
        status="deprecated",
        purpose="Updated purpose"
    )

    assert updated is True

    # Verify update
    retrieved = index.get_system(system.name)
    assert retrieved.status == "deprecated"
    assert retrieved.purpose == "Updated purpose"


def test_delete_system(index, sample_systems):
    """Test deleting a system"""
    # Add system
    system = sample_systems[0]
    index.add_system(system)

    # Delete it
    deleted = index.delete_system(system.name)
    assert deleted is True

    # Verify deletion
    retrieved = index.get_system(system.name)
    assert retrieved is None


def test_list_systems(index, sample_systems):
    """Test listing all systems"""
    # Add multiple systems
    for system in sample_systems:
        index.add_system(system)

    # List all
    all_systems = index.list_systems()
    assert len(all_systems) == 3

    # List by type
    core_modules = index.list_systems(type="core_module")
    assert len(core_modules) == 2

    tools = index.list_systems(type="productivity_tool")
    assert len(tools) == 1


def test_list_systems_by_status(index, sample_systems):
    """Test filtering systems by status"""
    # Add systems
    for system in sample_systems:
        index.add_system(system)

    # Deprecate one
    index.update_system(sample_systems[0].name, status="deprecated")

    # List active only
    active = index.list_systems(status="active")
    assert len(active) == 2

    # List deprecated only
    deprecated = index.list_systems(status="deprecated")
    assert len(deprecated) == 1


# =============================================================================
# Search Tests
# =============================================================================

def test_search_exact_phrase(index, sample_systems):
    """Test FTS5 search with exact phrase"""
    # Add systems
    for system in sample_systems:
        index.add_system(system)

    # Search for "code analysis"
    results = index.search("code analysis")

    assert len(results) > 0
    assert results[0].system.name == "organisator"
    assert results[0].similarity_score > 0


def test_search_performance_keyword(index, sample_systems):
    """Test search for performance-related systems"""
    # Add systems
    for system in sample_systems:
        index.add_system(system)

    # Search for "performance"
    results = index.search("performance")

    assert len(results) > 0
    # Should find cache_manager
    names = [r.system.name for r in results]
    assert "cache_manager.py" in names


def test_search_no_results(index, sample_systems):
    """Test search with no matches"""
    # Add systems
    for system in sample_systems:
        index.add_system(system)

    # Search for something that doesn't exist
    results = index.search("machine learning neural networks")

    assert len(results) == 0


def test_search_limit(index, sample_systems):
    """Test search result limiting"""
    # Add systems
    for system in sample_systems:
        index.add_system(system)

    # Search with limit
    results = index.search("code", limit=1)

    assert len(results) <= 1


# =============================================================================
# Duplicate Detection Tests
# =============================================================================

def test_detect_duplicates_high_similarity(index, sample_systems):
    """Test duplicate detection with high similarity"""
    # Add systems
    for system in sample_systems:
        index.add_system(system)

    # Search for very similar system (use simpler query for FTS5)
    report = index.detect_duplicates("code analysis", threshold=40.0)

    # Should find organisator
    assert len(report.similar_systems) > 0
    assert report.similar_systems[0].system.name == "organisator"


def test_detect_duplicates_no_match(index, sample_systems):
    """Test duplicate detection with no similar systems"""
    # Add systems
    for system in sample_systems:
        index.add_system(system)

    # Search for completely different concept
    report = index.detect_duplicates("Machine learning model training", threshold=70.0)

    # Should recommend creating new
    assert report.recommendation == "CREATE_NEW"
    assert "No similar systems found" in report.justification


def test_detect_duplicates_threshold(index, sample_systems):
    """Test duplicate detection with different thresholds"""
    # Add systems
    for system in sample_systems:
        index.add_system(system)

    # Low threshold - should find matches
    report_low = index.detect_duplicates("code", threshold=40.0)

    # High threshold - might not find matches
    report_high = index.detect_duplicates("code", threshold=95.0)

    # Low threshold should find more or equal matches
    assert len(report_low.similar_systems) >= len(report_high.similar_systems)


# =============================================================================
# Markdown Export Tests
# =============================================================================

def test_export_to_markdown(index, sample_systems, temp_db):
    """Test exporting database to markdown"""
    # Add systems
    for system in sample_systems:
        index.add_system(system)

    # Export
    md_path = temp_db.parent / "TEST-INDEX.md"
    exported = index.export_to_markdown(str(md_path))

    assert Path(exported).exists()

    # Read and verify content
    with open(md_path) as f:
        content = f.read()

    assert "PROJECT-INDEX" in content
    assert "mem0_bridge.py" in content
    assert "organisator" in content
    assert "cache_manager.py" in content
    assert "auto-generated" in content.lower()


def test_markdown_has_sections(index, sample_systems, temp_db):
    """Test that markdown export has correct sections"""
    # Add systems
    for system in sample_systems:
        index.add_system(system)

    # Export
    md_path = temp_db.parent / "TEST-INDEX.md"
    index.export_to_markdown(str(md_path))

    with open(md_path) as f:
        content = f.read()

    # Check sections exist
    assert "## 🔧 CORE MODULES" in content
    assert "## 🛠️ PRODUCTIVITY TOOLS" in content


# =============================================================================
# Statistics Tests
# =============================================================================

def test_get_stats(index, sample_systems):
    """Test getting database statistics"""
    # Add systems
    for system in sample_systems:
        index.add_system(system)

    stats = index.get_stats()

    assert stats['total_systems'] == 3
    assert stats['by_type']['core_module'] == 2
    assert stats['by_type']['productivity_tool'] == 1
    assert stats['by_status']['active'] == 3
    assert 'database_path' in stats
    assert 'database_size_bytes' in stats


def test_stats_empty_database(index):
    """Test stats on empty database"""
    stats = index.get_stats()

    assert stats['total_systems'] == 0
    assert len(stats['by_type']) == 0
    assert len(stats['by_status']) == 0


# =============================================================================
# Edge Cases Tests
# =============================================================================

def test_add_duplicate_system(index, sample_systems):
    """Test that adding duplicate system name raises error"""
    system = sample_systems[0]
    index.add_system(system)

    # Try to add again
    import sqlite3
    with pytest.raises(sqlite3.IntegrityError):
        index.add_system(system)


def test_update_nonexistent_system(index):
    """Test updating a system that doesn't exist"""
    updated = index.update_system("nonexistent", status="deprecated")
    assert updated is False


def test_delete_nonexistent_system(index):
    """Test deleting a system that doesn't exist"""
    deleted = index.delete_system("nonexistent")
    assert deleted is False


def test_system_with_empty_dependencies(index):
    """Test system with no dependencies"""
    system = System(
        name="standalone.py",
        type="core_module",
        purpose="Standalone module",
        location="ClaudeCodeChampion/standalone.py",
        dependencies=[],  # Empty list
        created_date="2025-11-13",
        status="active"
    )

    system_id = index.add_system(system)
    assert system_id > 0

    retrieved = index.get_system(system.name)
    assert retrieved.dependencies == []


# =============================================================================
# Run Tests
# =============================================================================

if __name__ == "__main__":
    # Run with pytest
    pytest.main([__file__, "-v", "--tb=short"])
