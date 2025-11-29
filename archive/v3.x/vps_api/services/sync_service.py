"""
Sync Service for Mem0 API

Provides intelligent bidirectional synchronization between local and VPS memories
with conflict detection and multiple merge strategies.
"""

import hashlib
import logging
from datetime import datetime
from typing import Dict, List, Any, Tuple, Optional
from enum import Enum

logger = logging.getLogger(__name__)


class SyncStrategy(str, Enum):
    """Sync strategies"""
    MERGE = "merge"              # Intelligent merge (deduplicate, keep latest)
    LOCAL_WINS = "local_wins"    # Local overwrites VPS
    VPS_WINS = "vps_wins"        # VPS overwrites local
    MANUAL = "manual"            # Return conflicts for manual resolution


class SyncAction(str, Enum):
    """Sync actions"""
    ADD = "add"
    UPDATE = "update"
    DELETE = "delete"
    KEEP = "keep"
    CONFLICT = "conflict"


class SyncService:
    """
    Service for synchronizing memories between local and VPS

    Features:
    - Content-based deduplication using SHA256 hashing
    - Timestamp-based conflict resolution
    - Multiple sync strategies
    - Detailed sync reports
    """

    def __init__(self):
        """Initialize sync service"""
        pass

    @staticmethod
    def compute_memory_hash(memory: Dict[str, Any]) -> str:
        """
        Compute SHA256 hash of memory content for deduplication

        Args:
            memory: Memory object with 'memory' (content) field

        Returns:
            str: SHA256 hash of the content
        """
        content = memory.get('memory', '')
        if not content:
            # If no content, use metadata as fallback
            content = str(memory.get('metadata', {}))

        # Normalize content (lowercase, strip whitespace)
        normalized = content.lower().strip()

        # Compute hash
        hash_obj = hashlib.sha256(normalized.encode('utf-8'))
        return hash_obj.hexdigest()

    @staticmethod
    def extract_timestamp(memory: Dict[str, Any]) -> datetime:
        """
        Extract timestamp from memory metadata

        Args:
            memory: Memory object

        Returns:
            datetime: Parsed timestamp or current time if not found
        """
        metadata = memory.get('metadata', {})

        # Try different timestamp fields
        timestamp_str = (
            metadata.get('timestamp') or
            metadata.get('created_at') or
            metadata.get('updated_at')
        )

        if timestamp_str:
            try:
                # Parse ISO format timestamp
                return datetime.fromisoformat(timestamp_str.replace('Z', '+00:00'))
            except Exception as e:
                logger.warning(f"Failed to parse timestamp '{timestamp_str}': {e}")

        # Fallback to current time
        return datetime.now()

    @staticmethod
    def detect_conflicts(
        local_memories: List[Dict[str, Any]],
        vps_memories: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """
        Detect conflicts between local and VPS memories

        A conflict occurs when:
        - Same content hash exists in both
        - But different metadata or timestamps

        Args:
            local_memories: List of local memories
            vps_memories: List of VPS memories

        Returns:
            List of conflict records with details
        """
        conflicts = []

        # Build hash maps
        local_by_hash = {}
        for mem in local_memories:
            hash_val = SyncService.compute_memory_hash(mem)
            local_by_hash[hash_val] = mem

        vps_by_hash = {}
        for mem in vps_memories:
            hash_val = SyncService.compute_memory_hash(mem)
            vps_by_hash[hash_val] = mem

        # Find common hashes (potential conflicts)
        common_hashes = set(local_by_hash.keys()) & set(vps_by_hash.keys())

        for hash_val in common_hashes:
            local_mem = local_by_hash[hash_val]
            vps_mem = vps_by_hash[hash_val]

            local_ts = SyncService.extract_timestamp(local_mem)
            vps_ts = SyncService.extract_timestamp(vps_mem)

            # Check if there are meaningful differences
            local_metadata = local_mem.get('metadata', {})
            vps_metadata = vps_mem.get('metadata', {})

            has_metadata_diff = local_metadata != vps_metadata
            has_timestamp_diff = abs((local_ts - vps_ts).total_seconds()) > 1

            if has_metadata_diff or has_timestamp_diff:
                conflicts.append({
                    'hash': hash_val,
                    'content': local_mem.get('memory', '')[:100],
                    'local_timestamp': local_ts.isoformat(),
                    'vps_timestamp': vps_ts.isoformat(),
                    'local_id': local_mem.get('id'),
                    'vps_id': vps_mem.get('id'),
                    'resolution': 'local' if local_ts > vps_ts else 'vps'
                })

        return conflicts

    def merge_memories(
        self,
        local_memories: List[Dict[str, Any]],
        vps_memories: List[Dict[str, Any]],
        strategy: SyncStrategy = SyncStrategy.MERGE
    ) -> Dict[str, Any]:
        """
        Merge local and VPS memories according to strategy

        Args:
            local_memories: List of local memories
            vps_memories: List of VPS memories
            strategy: Sync strategy to use

        Returns:
            Dict with sync plan and actions
        """
        logger.info(f"Merging {len(local_memories)} local and {len(vps_memories)} VPS memories with strategy '{strategy}'")

        # Build hash maps with all info
        local_by_hash = {}
        local_by_id = {}
        for mem in local_memories:
            hash_val = self.compute_memory_hash(mem)
            mem_id = mem.get('id')
            local_by_hash[hash_val] = mem
            if mem_id:
                local_by_id[mem_id] = mem

        vps_by_hash = {}
        vps_by_id = {}
        for mem in vps_memories:
            hash_val = self.compute_memory_hash(mem)
            mem_id = mem.get('id')
            vps_by_hash[hash_val] = mem
            if mem_id:
                vps_by_id[mem_id] = mem

        # Identify differences
        local_hashes = set(local_by_hash.keys())
        vps_hashes = set(vps_by_hash.keys())

        only_local = local_hashes - vps_hashes
        only_vps = vps_hashes - local_hashes
        in_both = local_hashes & vps_hashes

        # Sync actions to perform
        actions = {
            'add_to_vps': [],
            'add_to_local': [],
            'update_vps': [],
            'update_local': [],
            'conflicts': [],
            'keep_unchanged': []
        }

        # Process based on strategy
        if strategy == SyncStrategy.MERGE:
            # Add local-only memories to VPS
            for hash_val in only_local:
                mem = local_by_hash[hash_val]
                actions['add_to_vps'].append({
                    'hash': hash_val,
                    'content': mem.get('memory'),
                    'metadata': mem.get('metadata'),
                    'reason': 'Local-only memory'
                })

            # Add VPS-only memories to local
            for hash_val in only_vps:
                mem = vps_by_hash[hash_val]
                actions['add_to_local'].append({
                    'hash': hash_val,
                    'id': mem.get('id'),
                    'content': mem.get('memory'),
                    'metadata': mem.get('metadata'),
                    'reason': 'VPS-only memory'
                })

            # For memories in both, check timestamps
            for hash_val in in_both:
                local_mem = local_by_hash[hash_val]
                vps_mem = vps_by_hash[hash_val]

                local_ts = self.extract_timestamp(local_mem)
                vps_ts = self.extract_timestamp(vps_mem)

                # Check for meaningful differences
                local_metadata = local_mem.get('metadata', {})
                vps_metadata = vps_mem.get('metadata', {})

                if local_metadata != vps_metadata:
                    # There's a difference in metadata
                    if local_ts > vps_ts:
                        # Local is newer, update VPS
                        actions['update_vps'].append({
                            'hash': hash_val,
                            'vps_id': vps_mem.get('id'),
                            'content': local_mem.get('memory'),
                            'metadata': local_mem.get('metadata'),
                            'reason': f'Local newer ({local_ts} > {vps_ts})'
                        })
                    elif vps_ts > local_ts:
                        # VPS is newer, update local
                        actions['update_local'].append({
                            'hash': hash_val,
                            'local_id': local_mem.get('id'),
                            'content': vps_mem.get('memory'),
                            'metadata': vps_mem.get('metadata'),
                            'reason': f'VPS newer ({vps_ts} > {local_ts})'
                        })
                    else:
                        # Same timestamp, mark as conflict
                        actions['conflicts'].append({
                            'hash': hash_val,
                            'content': local_mem.get('memory', '')[:100],
                            'local_metadata': local_metadata,
                            'vps_metadata': vps_metadata,
                            'reason': 'Different metadata, same timestamp'
                        })
                else:
                    # No differences, keep unchanged
                    actions['keep_unchanged'].append({
                        'hash': hash_val,
                        'content': local_mem.get('memory', '')[:80]
                    })

        elif strategy == SyncStrategy.LOCAL_WINS:
            # Local overwrites everything on VPS
            for hash_val in only_local:
                mem = local_by_hash[hash_val]
                actions['add_to_vps'].append({
                    'hash': hash_val,
                    'content': mem.get('memory'),
                    'metadata': mem.get('metadata'),
                    'reason': 'Local-only (local wins strategy)'
                })

            # Update VPS with local version for common memories
            for hash_val in in_both:
                local_mem = local_by_hash[hash_val]
                vps_mem = vps_by_hash[hash_val]

                if local_mem.get('metadata') != vps_mem.get('metadata'):
                    actions['update_vps'].append({
                        'hash': hash_val,
                        'vps_id': vps_mem.get('id'),
                        'content': local_mem.get('memory'),
                        'metadata': local_mem.get('metadata'),
                        'reason': 'Local wins strategy'
                    })

        elif strategy == SyncStrategy.VPS_WINS:
            # VPS overwrites everything local
            for hash_val in only_vps:
                mem = vps_by_hash[hash_val]
                actions['add_to_local'].append({
                    'hash': hash_val,
                    'id': mem.get('id'),
                    'content': mem.get('memory'),
                    'metadata': mem.get('metadata'),
                    'reason': 'VPS-only (VPS wins strategy)'
                })

            # Update local with VPS version for common memories
            for hash_val in in_both:
                local_mem = local_by_hash[hash_val]
                vps_mem = vps_by_hash[hash_val]

                if local_mem.get('metadata') != vps_mem.get('metadata'):
                    actions['update_local'].append({
                        'hash': hash_val,
                        'local_id': local_mem.get('id'),
                        'content': vps_mem.get('memory'),
                        'metadata': vps_mem.get('metadata'),
                        'reason': 'VPS wins strategy'
                    })

        elif strategy == SyncStrategy.MANUAL:
            # Return all conflicts for manual resolution
            conflicts = self.detect_conflicts(local_memories, vps_memories)
            actions['conflicts'] = conflicts

            # But still add unique memories
            for hash_val in only_local:
                mem = local_by_hash[hash_val]
                actions['add_to_vps'].append({
                    'hash': hash_val,
                    'content': mem.get('memory'),
                    'metadata': mem.get('metadata'),
                    'reason': 'Local-only (manual review)'
                })

            for hash_val in only_vps:
                mem = vps_by_hash[hash_val]
                actions['add_to_local'].append({
                    'hash': hash_val,
                    'id': mem.get('id'),
                    'content': mem.get('memory'),
                    'metadata': mem.get('metadata'),
                    'reason': 'VPS-only (manual review)'
                })

        # Summary
        summary = {
            'strategy': strategy.value,
            'local_count': len(local_memories),
            'vps_count': len(vps_memories),
            'only_local': len(only_local),
            'only_vps': len(only_vps),
            'in_both': len(in_both),
            'actions_add_to_vps': len(actions['add_to_vps']),
            'actions_add_to_local': len(actions['add_to_local']),
            'actions_update_vps': len(actions['update_vps']),
            'actions_update_local': len(actions['update_local']),
            'conflicts': len(actions['conflicts']),
            'keep_unchanged': len(actions['keep_unchanged'])
        }

        logger.info(f"Merge complete: {summary}")

        return {
            'success': True,
            'summary': summary,
            'actions': actions
        }
