#!/usr/bin/env python3
"""
Populate PROJECT-INDEX database with ClaudeCodeChampion systems.

One-time migration script to add all existing systems to the new SQLite database.

Usage:
    python3 scripts/populate_project_index.py

Author: ClaudeCodeChampion Team
Date: 2025-11-13
"""

import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from core.protocols.project_index import ProjectIndex, System


def populate_database():
    """Populate PROJECT-INDEX with ClaudeCodeChampion systems"""
    index = ProjectIndex()

    print("🚀 Populating PROJECT-INDEX database...\n")

    # =========================================================================
    # Core Modules
    # =========================================================================

    systems = [
        System(
            name="mem0_bridge.py",
            type="core_module",
            purpose="Main API for mem0 persistent memory with cache invalidation",
            location="ClaudeCodeChampion/mem0_bridge.py",
            dependencies=["requests", "mem0"],
            used_by=["project_manager.py", "cache_manager.py", "tag_manager.py", "all tools"],
            created_date="2025-10-15",
            status="active",
            metadata={"test_coverage": 85, "critical": True}
        ),
        System(
            name="cache_manager.py",
            type="core_module",
            purpose="Performance optimization with intelligent caching (264.8x faster)",
            location="ClaudeCodeChampion/cache_manager.py",
            dependencies=["mem0_bridge.py"],
            created_date="2025-10-20",
            status="active",
            metadata={"performance_gain": "264.8x", "critical": True}
        ),
        System(
            name="project_manager.py",
            type="core_module",
            purpose="Multi-project isolation and management",
            location="ClaudeCodeChampion/project_manager.py",
            dependencies=["mem0_bridge.py"],
            created_date="2025-10-22",
            status="active",
            metadata={"supports_hybrid": True, "critical": True}
        ),
        System(
            name="tag_manager.py",
            type="core_module",
            purpose="Tag system and batch operations for memory organization",
            location="ClaudeCodeChampion/tag_manager.py",
            dependencies=["mem0_bridge.py"],
            created_date="2025-10-25",
            status="active"
        ),

        # =====================================================================
        # Productivity Tools
        # =====================================================================

        System(
            name="organisator",
            type="productivity_tool",
            purpose="Code analysis and reorganization (AST parsing, architecture detection)",
            location="ClaudeCodeChampion/organisator/",
            dependencies=["ast", "click", "rich"],
            loc=3618,
            created_date="2025-09-01",
            status="active",
            metadata={"phase": "4_complete", "mcp_integration": True}
        ),
        System(
            name="memory_guard",
            type="productivity_tool",
            purpose="Project attribution verification to prevent cross-project pollution",
            location="ClaudeCodeChampion/memory_guard/",
            dependencies=["mem0_bridge.py"],
            loc=2200,
            created_date="2025-09-15",
            status="active",
            metadata={"hooks": "pre_save"}
        ),
        System(
            name="notification_system",
            type="productivity_tool",
            purpose="TTS notifications for user feedback across all tools",
            location="ClaudeCodeChampion/notification_system/",
            dependencies=["say (macOS)"],
            loc=500,
            created_date="2025-09-20",
            status="active",
            metadata={"platform": "macOS"}
        ),

        # =====================================================================
        # Integrations
        # =====================================================================

        System(
            name="notion_integration.py",
            type="integration",
            purpose="Bi-directional Notion database sync via MCP protocol",
            location="ClaudeCodeChampion/notion_integration.py",
            dependencies=["mcp__notion__*"],
            created_date="2025-11-05",
            status="active",
            metadata={"phase": "2_ready_for_token", "protocol": "MCP"}
        ),
        System(
            name="vps_api",
            type="integration",
            purpose="VPS mem0 API server (FastAPI + Qdrant + PostgreSQL)",
            location="31.220.104.244:8081",
            dependencies=["FastAPI", "Qdrant", "PostgreSQL"],
            created_date="2025-10-01",
            status="active",
            metadata={"cost": "€4-8/month", "uptime": "147+ days"}
        ),

        # =====================================================================
        # Protocol Infrastructure (NEW)
        # =====================================================================

        System(
            name="core/protocols",
            type="core_module",
            purpose="V1 → V2 protocol migration infrastructure (6 protocols)",
            location="ClaudeCodeChampion/core/protocols/",
            dependencies=["sqlite3", "yaml"],
            created_date="2025-11-13",
            status="active",
            metadata={"phase": "1_infrastructure", "protocols": ["P1", "P3", "P4", "P5", "P6"]}
        ),
        System(
            name="project_index.py",
            type="core_module",
            purpose="PROJECT-INDEX database management with SQLite and FTS5 search",
            location="ClaudeCodeChampion/core/protocols/project_index.py",
            dependencies=["sqlite3"],
            loc=720,
            created_date="2025-11-13",
            status="active",
            metadata={"protocol": "P4", "performance": "100x faster than markdown"}
        ),

        # =====================================================================
        # User Projects
        # =====================================================================

        System(
            name="RecupVersionAnterieure",
            type="user_project",
            purpose="Multi-machine session recovery system with Notion sync",
            location=".mem0/user_projects/RecupVersionAnterieure/",
            created_date="2025-11-10",
            status="active",
            metadata={"phase": "2_complete", "machines": ["laptop", "desktop"]}
        ),
    ]

    # Add all systems
    for system in systems:
        try:
            system_id = index.add_system(system)
            print(f"✅ Added: {system.name} (ID: {system_id})")
        except Exception as e:
            print(f"⚠️  Skipped: {system.name} (already exists or error: {e})")

    # =========================================================================
    # Export to markdown
    # =========================================================================

    print("\n📄 Exporting to PROJECT-INDEX.md...")
    md_path = index.export_to_markdown()
    print(f"   Generated: {md_path}")

    # =========================================================================
    # Stats
    # =========================================================================

    print("\n📊 Database Statistics:")
    stats = index.get_stats()
    print(f"   Total systems: {stats['total_systems']}")
    print(f"   By type: {stats['by_type']}")
    print(f"   By status: {stats['by_status']}")
    print(f"   Database: {stats['database_path']}")
    print(f"   Size: {stats['database_size_bytes']:,} bytes")

    print("\n✅ PROJECT-INDEX population complete!")


if __name__ == "__main__":
    populate_database()
