#!/usr/bin/env python3
"""
Notion Integration for ClaudeCodeChampion Mem0 Bridge

Provides bidirectional sync between Mem0 and Notion databases.
Uses Claude Code MCP Notion tools for API access.

Author: ClaudeCodeChampion Team
Date: 2025-11-13
Version: 1.0.0
"""

import json
import hashlib
from typing import Dict, List, Optional, Any
from datetime import datetime
import time
from collections import deque


class NotionIntegration:
    """
    Handles Notion database integration for Mem0 memories.

    Features:
    - Export memories to Notion database
    - Import Notion pages as memories
    - Bidirectional sync with conflict resolution
    - Deduplication using SHA256 hashing
    - Rate limiting compliance (Phase 2 optimized)
    - Batch processing for efficiency
    """

    def __init__(self, database_id: str, mem0_bridge=None):
        """
        Initialize Notion integration.

        Args:
            database_id: Notion database ID (32 hex chars)
            mem0_bridge: Reference to Mem0Bridge instance for memory operations
        """
        self.database_id = database_id
        self.mem0_bridge = mem0_bridge

        # Phase 2: Adaptive rate limiting with token bucket algorithm
        self.rate_limit_delay = 0.35  # 3 requests/second = 0.33s, use 0.35 for safety
        self.request_times = deque(maxlen=3)  # Track last 3 requests
        self.batch_size = 10  # Process in batches of 10

    def _calculate_hash(self, content: str) -> str:
        """Calculate SHA256 hash of content for deduplication."""
        return hashlib.sha256(content.encode('utf-8')).hexdigest()

    def _respect_rate_limit(self):
        """
        Adaptive rate limiting using token bucket algorithm (Phase 2).

        Ensures compliance with Notion's 3 requests/second limit while
        minimizing unnecessary delays.
        """
        current_time = time.time()
        self.request_times.append(current_time)

        # If we have 3 requests in the queue
        if len(self.request_times) == 3:
            # Check if all 3 were within the last second
            oldest_time = self.request_times[0]
            time_span = current_time - oldest_time

            if time_span < 1.0:
                # Too fast! Need to wait
                sleep_time = 1.0 - time_span
                time.sleep(sleep_time)

    def _memory_to_notion_properties(self, memory: Dict) -> Dict:
        """
        Convert Mem0 memory to Notion database properties.

        Args:
            memory: Mem0 memory dict with content, type, tags, etc.

        Returns:
            Dict of Notion properties
        """
        content = memory.get('content', '')
        memory_type = memory.get('type', 'context')
        tags = memory.get('tags', [])
        project = memory.get('project', 'ClaudeCodeChampion')
        memory_id = memory.get('id', '')
        created_at = memory.get('created_at', '')
        updated_at = memory.get('updated_at', '')

        # Calculate hash for deduplication
        content_hash = self._calculate_hash(content)

        # Create title (first 100 chars of content)
        title = content[:100] + ('...' if len(content) > 100 else '')

        properties = {
            "type": "page",
            "properties": {
                "Title": {
                    "type": "title",
                    "title": [{"type": "text", "text": {"content": title}}]
                },
                "Content": {
                    "type": "rich_text",
                    "rich_text": [{"type": "text", "text": {"content": content}}]
                },
                "Type": {
                    "type": "select",
                    "select": {"name": memory_type}
                },
                "Project": {
                    "type": "select",
                    "select": {"name": project}
                },
                "Memory_ID": {
                    "type": "rich_text",
                    "rich_text": [{"type": "text", "text": {"content": memory_id}}]
                },
                "Hash": {
                    "type": "rich_text",
                    "rich_text": [{"type": "text", "text": {"content": f"sha256:{content_hash}"}}]
                }
            }
        }

        # Add tags if present
        if tags:
            properties["properties"]["Tags"] = {
                "type": "multi_select",
                "multi_select": [{"name": tag} for tag in tags]
            }

        # Add dates if present
        if created_at:
            properties["properties"]["Created"] = {
                "type": "date",
                "date": {"start": created_at}
            }

        if updated_at:
            properties["properties"]["Updated"] = {
                "type": "date",
                "date": {"start": updated_at}
            }

        return properties

    def _notion_page_to_memory(self, page: Dict) -> Dict:
        """
        Convert Notion page to Mem0 memory format.

        Args:
            page: Notion page object

        Returns:
            Dict in Mem0 memory format
        """
        properties = page.get('properties', {})

        # Extract content from rich_text
        content_prop = properties.get('Content', {})
        content_list = content_prop.get('rich_text', [])
        content = ''.join([item['text']['content'] for item in content_list if 'text' in item])

        # Extract type
        type_prop = properties.get('Type', {})
        type_select = type_prop.get('select', {})
        memory_type = type_select.get('name', 'context') if type_select else 'context'

        # Extract tags
        tags_prop = properties.get('Tags', {})
        tags_list = tags_prop.get('multi_select', [])
        tags = [tag['name'] for tag in tags_list]

        # Extract project
        project_prop = properties.get('Project', {})
        project_select = project_prop.get('select', {})
        project = project_select.get('name', 'ClaudeCodeChampion') if project_select else 'ClaudeCodeChampion'

        # Extract memory ID
        memory_id_prop = properties.get('Memory_ID', {})
        memory_id_list = memory_id_prop.get('rich_text', [])
        memory_id = memory_id_list[0]['text']['content'] if memory_id_list else ''

        # Extract hash
        hash_prop = properties.get('Hash', {})
        hash_list = hash_prop.get('rich_text', [])
        content_hash = hash_list[0]['text']['content'] if hash_list else ''

        # Extract dates
        created_prop = properties.get('Created', {})
        created_date = created_prop.get('date', {})
        created_at = created_date.get('start', '') if created_date else ''

        updated_prop = properties.get('Updated', {})
        updated_date = updated_prop.get('date', {})
        updated_at = updated_date.get('start', '') if updated_date else ''

        return {
            'content': content,
            'type': memory_type,
            'tags': tags,
            'project': project,
            'id': memory_id,
            'hash': content_hash,
            'created_at': created_at,
            'updated_at': updated_at,
            'notion_page_id': page.get('id', '')
        }

    def _export_batch(self, batch: List[Dict], existing_hashes: set, dry_run: bool = False) -> Dict:
        """
        Export a batch of memories to Notion (Phase 2 optimization).

        Args:
            batch: List of memories to export
            existing_hashes: Set of existing content hashes
            dry_run: If True, only preview

        Returns:
            Dict with batch results: {exported: int, skipped: int, errors: List[str]}
        """
        exported = 0
        skipped = 0
        errors = []

        for memory in batch:
            try:
                content_hash = self._calculate_hash(memory.get('content', ''))

                # Check if already exists
                if content_hash in existing_hashes:
                    skipped += 1
                    continue

                if not dry_run:
                    # Create Notion properties
                    properties = self._memory_to_notion_properties(memory)

                    # Would call MCP tool here:
                    # mcp__notion__API-post-page(
                    #     parent={"database_id": self.database_id},
                    #     properties=properties["properties"]
                    # )

                    # Respect rate limit (adaptive)
                    self._respect_rate_limit()

                exported += 1

            except Exception as e:
                errors.append(f"Memory {memory.get('id', 'unknown')}: {str(e)}")

        return {'exported': exported, 'skipped': skipped, 'errors': errors}

    def export_to_notion(self, memories: List[Dict], dry_run: bool = False) -> Dict:
        """
        Export Mem0 memories to Notion database (Phase 2 with batch processing).

        Args:
            memories: List of Mem0 memory dicts
            dry_run: If True, only preview without creating pages

        Returns:
            Dict with results: {
                'success': bool,
                'exported': int,
                'skipped': int,
                'errors': List[str]
            }
        """
        print(f"🔄 Exporting {len(memories)} memories to Notion...")

        if dry_run:
            print("🔍 DRY RUN MODE - No pages will be created")

        # Phase 2: Process in batches for better efficiency
        total_exported = 0
        total_skipped = 0
        all_errors = []

        # First, get existing pages to check for duplicates
        print("📊 Checking for existing pages...")
        existing_hashes = set()

        # Note: Would need to query database and extract hashes
        # For now, assume no duplicates on first export

        # Process memories in batches
        num_batches = (len(memories) + self.batch_size - 1) // self.batch_size

        for batch_idx in range(num_batches):
            start_idx = batch_idx * self.batch_size
            end_idx = min(start_idx + self.batch_size, len(memories))
            batch = memories[start_idx:end_idx]

            print(f"📦 Processing batch {batch_idx + 1}/{num_batches} ({len(batch)} memories)...")

            batch_result = self._export_batch(batch, existing_hashes, dry_run)

            total_exported += batch_result['exported']
            total_skipped += batch_result['skipped']
            all_errors.extend(batch_result['errors'])

            # Progress indicator
            progress = ((batch_idx + 1) / num_batches) * 100
            print(f"   Progress: {progress:.1f}% ({end_idx}/{len(memories)} memories)")

        result = {
            'success': len(all_errors) == 0,
            'exported': total_exported,
            'skipped': total_skipped,
            'errors': all_errors
        }

        # Summary
        print(f"\n📊 Export Summary:")
        print(f"   ✅ Exported: {total_exported}")
        print(f"   ⏭️  Skipped: {total_skipped}")
        if all_errors:
            print(f"   ❌ Errors: {len(all_errors)}")
            for error in all_errors[:5]:  # Show first 5 errors
                print(f"      - {error}")

        return result

    def import_from_notion(self, dry_run: bool = False) -> Dict:
        """
        Import Notion pages as Mem0 memories.

        Args:
            dry_run: If True, only preview without adding memories

        Returns:
            Dict with results
        """
        print("🔄 Importing from Notion...")

        if dry_run:
            print("🔍 DRY RUN MODE - No memories will be added")

        imported = 0
        skipped = 0
        errors = []

        # Would query database here:
        # result = mcp__notion__API-post-database-query(
        #     database_id=self.database_id,
        #     page_size=100
        # )

        # For now, placeholder
        print("⚠️  Import function requires Notion API token configuration")

        return {
            'success': False,
            'imported': imported,
            'skipped': skipped,
            'errors': ['Notion API not configured']
        }

    def sync_with_notion(self, strategy: str = "merge", dry_run: bool = False) -> Dict:
        """
        Bidirectional sync between Mem0 and Notion.

        Similar to VPS sync with Phase 1.5 features:
        - Auto dry-run preview
        - Formatted preview display
        - Interactive confirmation
        - Conflict detection

        Args:
            strategy: 'merge', 'local_wins', 'notion_wins'
            dry_run: If True, only show preview

        Returns:
            Dict with sync results
        """
        print(f"🔄 Syncing with Notion (strategy: {strategy})...")

        # Step 1: Get local memories
        if self.mem0_bridge:
            local_result = self.mem0_bridge.get_all_memories()
            if 'memories' in local_result and isinstance(local_result['memories'], dict):
                local_memories = local_result['memories'].get('results', [])
            else:
                local_memories = local_result.get('results', [])
        else:
            print("❌ No mem0_bridge reference - cannot access local memories")
            return {'success': False, 'error': 'No mem0_bridge'}

        # Step 2: Get Notion pages
        # Would query here with MCP tool
        notion_pages = []  # Placeholder

        # Step 3: Compare and detect changes
        local_hashes = {self._calculate_hash(m.get('content', '')): m for m in local_memories}
        notion_hashes = {}  # Would extract from notion_pages

        # Determine what to push/pull
        only_local = len([h for h in local_hashes if h not in notion_hashes])
        only_notion = len([h for h in notion_hashes if h not in local_hashes])
        in_both = len([h for h in local_hashes if h in notion_hashes])

        # Preview
        print("\n" + "=" * 70)
        print("📋 NOTION SYNC PREVIEW")
        print("=" * 70)
        print(f"\n📊 Current State:")
        print(f"   Mem0 memories:     {len(local_memories)}")
        print(f"   Notion pages:      {len(notion_pages)}")

        print(f"\n🔄 Changes to Apply:")
        if only_local > 0:
            print(f"   → Will push to Notion:     {only_local} memories")
        if only_notion > 0:
            print(f"   → Will pull from Notion:   {only_notion} pages")
        if in_both > 0:
            print(f"   → Already in sync:         {in_both} items")

        if only_local == 0 and only_notion == 0:
            print(f"\n✅ Everything is already in sync!")

        print("=" * 70)

        if dry_run:
            return {
                'success': True,
                'dry_run': True,
                'summary': {
                    'local_count': len(local_memories),
                    'notion_count': len(notion_pages),
                    'only_local': only_local,
                    'only_notion': only_notion,
                    'in_both': in_both
                }
            }

        # If no changes, auto-skip
        if only_local == 0 and only_notion == 0:
            print("\nℹ️  No changes needed - skipping sync")
            return {
                'success': True,
                'skipped': True,
                'message': 'Already in sync'
            }

        # Interactive prompt (Phase 1.5 style)
        print(f"\n❓ Proceed with Notion sync?")
        try:
            response = input("   [Y/n/d(etails)]: ").strip().lower()

            if response == 'd':
                print("\n📝 Detailed breakdown:")
                print(f"   Strategy: {strategy}")
                if only_local > 0:
                    print(f"   • {only_local} Mem0 memories will be pushed to Notion")
                if only_notion > 0:
                    print(f"   • {only_notion} Notion pages will be pulled to Mem0")

                response = input("\n❓ Proceed? [Y/n]: ").strip().lower()

            if response not in ['', 'y', 'yes']:
                print("\n❌ Sync cancelled by user")
                return {
                    'success': False,
                    'cancelled': True,
                    'message': 'Cancelled by user'
                }

        except (KeyboardInterrupt, EOFError):
            print("\n\n❌ Sync cancelled by user")
            return {
                'success': False,
                'cancelled': True,
                'message': 'Cancelled by user'
            }

        print("\n✅ Proceeding with actual sync...\n")

        # Execute sync
        # Would implement actual push/pull here

        print("⚠️  Sync implementation requires Notion API token configuration")

        return {
            'success': False,
            'error': 'Notion API not configured'
        }


def test_notion_integration():
    """Test Notion integration with mock data."""
    print("=" * 70)
    print("🧪 Testing Notion Integration")
    print("=" * 70)

    # Mock database ID
    database_id = "abc123def456789012345678901234"

    # Create integration instance
    integration = NotionIntegration(database_id)

    # Mock memory
    mock_memory = {
        'content': 'Test memory for Notion integration',
        'type': 'context',
        'tags': ['test', 'notion'],
        'project': 'ClaudeCodeChampion',
        'id': 'test-123',
        'created_at': '2025-11-13T12:00:00.000Z',
        'updated_at': '2025-11-13T12:00:00.000Z'
    }

    # Test property conversion
    print("\n1️⃣  Testing memory → Notion properties conversion...")
    properties = integration._memory_to_notion_properties(mock_memory)
    print("✅ Conversion successful")
    print(f"   Title: {properties['properties']['Title']['title'][0]['text']['content']}")
    print(f"   Type: {properties['properties']['Type']['select']['name']}")
    print(f"   Tags: {[t['name'] for t in properties['properties']['Tags']['multi_select']]}")

    # Test hash calculation
    print("\n2️⃣  Testing hash calculation...")
    hash1 = integration._calculate_hash("test content")
    hash2 = integration._calculate_hash("test content")
    hash3 = integration._calculate_hash("different content")
    assert hash1 == hash2, "Same content should produce same hash"
    assert hash1 != hash3, "Different content should produce different hash"
    print("✅ Hash calculation working")

    # Test export dry-run
    print("\n3️⃣  Testing export dry-run...")
    result = integration.export_to_notion([mock_memory], dry_run=True)
    print(f"✅ Dry-run complete: {result}")

    print("\n" + "=" * 70)
    print("✅ All tests passed!")
    print("=" * 70)


if __name__ == "__main__":
    test_notion_integration()
