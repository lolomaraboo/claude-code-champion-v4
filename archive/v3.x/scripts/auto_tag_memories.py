#!/usr/bin/env python3
"""
Script pour auto-tagger les mémoires existantes de manière intelligente

Analyse le contenu et le type de chaque mémoire et suggère des tags appropriés.
"""

import json
import sys

from mem0_bridge import Mem0Bridge


def analyze_memory_for_tags(memory: dict) -> list:
    """Analyse une mémoire et suggère des tags appropriés

    Args:
        memory: Dict contenant id, memory (content), metadata

    Returns:
        Liste de tags suggérés
    """
    content = memory.get("memory", "").lower()
    metadata = memory.get("metadata") or {}
    mem_type = metadata.get("type", "general")
    tags = []

    # Tag basé sur le type
    if mem_type in ["decision", "pattern", "context", "fact", "preference"]:
        tags.append(mem_type)

    # Keywords → Tags
    keyword_map = {
        # Infrastructure
        "vps": "infrastructure",
        "docker": "infrastructure",
        "deployment": "infrastructure",
        # Testing
        "test": "testing",
        "pytest": "testing",
        "coverage": "testing",
        "integration": "testing",
        # Development
        "implement": "feature",
        "completed": "done",
        "phase": "milestone",
        "roadmap": "planning",
        # Commands & CLI
        "command": "cli",
        "shell": "cli",
        "alias": "cli",
        "ccc": "cli",
        # MCP
        "mcp": "mcp",
        "claude code": "mcp",
        # Backup
        "backup": "backup",
        "restore": "backup",
        # Issues & Bugs
        "bug": "bug",
        "fix": "fix",
        "issue": "issue",
        "error": "bug",
        # API
        "api": "api",
        "endpoint": "api",
        "fastapi": "api",
        # Memory operations
        "memory": "memory-ops",
        "delete": "memory-ops",
        "update": "memory-ops",
        "clear": "memory-ops",
        # Configuration
        "config": "config",
        "setup": "config",
        # Documentation
        "document": "docs",
        "readme": "docs",
        "guide": "docs",
    }

    for keyword, tag in keyword_map.items():
        if keyword in content:
            if tag not in tags:
                tags.append(tag)

    # Tags spéciaux basés sur patterns
    if "phase" in content and any(x in content for x in ["complete", "finish"]):
        tags.append("milestone")

    if any(x in content for x in ["implement", "add", "creat"]):
        if "feature" not in tags:
            tags.append("feature")

    if "prevent" in content or "avoid" in content:
        tags.append("best-practice")

    # Priorité
    if any(x in content for x in ["critical", "urgent", "important"]):
        tags.append("high-priority")

    # Limiter à 5 tags max
    return tags[:5]


def main():
    """Auto-tag toutes les mémoires existantes"""
    bridge = Mem0Bridge()

    print("🏷️  Auto-Tagging des Mémoires Existantes")
    print("=" * 60)

    # Récupérer toutes les mémoires
    print("\n📥 Récupération des mémoires...")
    result = bridge.get_all_memories(limit=1000)

    if not result.get("success"):
        print(f"❌ Erreur: {result.get('error')}")
        return 1

    memories = result.get("memories", {}).get("results", [])
    print(f"✅ {len(memories)} mémoires trouvées\n")

    # Analyser et tagger chaque mémoire
    tagged_count = 0
    skipped_count = 0
    error_count = 0

    for i, memory in enumerate(memories, 1):
        # Skip None memories
        if memory is None:
            skipped_count += 1
            continue

        mem_id = memory.get("id")
        content = memory.get("memory", "")[:60]
        metadata = memory.get("metadata") or {}
        existing_tags = metadata.get("tags", [])

        # Skip si déjà tagué
        if existing_tags:
            print(f"⏭️  {i}/{len(memories)} - Déjà tagué: {content}...")
            skipped_count += 1
            continue

        # Analyser et suggérer des tags
        suggested_tags = analyze_memory_for_tags(memory)

        if not suggested_tags:
            print(f"⏭️  {i}/{len(memories)} - Aucun tag suggéré: {content}...")
            skipped_count += 1
            continue

        print(f"🏷️  {i}/{len(memories)} - {content}...")
        print(f"   Tags: {', '.join(suggested_tags)}")

        # Ajouter les tags
        tag_result = bridge.add_tags_to_memory(mem_id, suggested_tags)

        if tag_result.get("success"):
            print(f"   ✅ Tagué avec succès")
            tagged_count += 1
        else:
            print(f"   ❌ Erreur: {tag_result.get('error')}")
            error_count += 1

        print()

    # Résumé
    print("\n" + "=" * 60)
    print("📊 Résumé")
    print("=" * 60)
    print(f"✅ Taggés: {tagged_count}")
    print(f"⏭️  Ignorés (déjà taggués): {skipped_count}")
    print(f"❌ Erreurs: {error_count}")
    print(f"📝 Total: {len(memories)}")

    # Statistiques finales
    print("\n🏷️  Statistiques des tags:")
    tag_stats = bridge.list_all_tags()
    if tag_stats.get("success"):
        tags = tag_stats.get("tags", {})
        print(f"   Total: {len(tags)} tags différents")
        print(f"   Top 5:")
        for tag, count in list(tags.items())[:5]:
            print(f"      • {tag}: {count}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
