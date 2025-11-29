"""
Backup & Sync Router for Mem0 API

Provides endpoints for:
- Creating backups on VPS
- Listing backups
- Downloading backups
- Restoring from backups
- Deleting backups
- Bidirectional sync
"""

import os
import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Any

from fastapi import APIRouter, HTTPException, status, Depends
from pydantic import BaseModel, Field
from mem0 import Memory

from utils.security import validate_user_id, validate_backup_id, get_safe_path
from services import SyncService, SyncStrategy

logger = logging.getLogger(__name__)

# Get backup root from environment
BACKUP_ROOT = Path(os.getenv('BACKUP_ROOT', '/opt/mem0-api/backups'))

router = APIRouter()


# ============================================================================
# Pydantic Models
# ============================================================================

class BackupCreate(BaseModel):
    """Request model for creating a backup"""
    reason: Optional[str] = Field(default=None, description='Reason for creating backup')


class BackupInfo(BaseModel):
    """Backup metadata"""
    backup_id: str
    user_id: str
    timestamp: str
    reason: Optional[str]
    count: int
    size_bytes: int
    file_path: str


class BackupListResponse(BaseModel):
    """Response model for listing backups"""
    success: bool
    user_id: str
    backups: List[BackupInfo]
    total: int


class BackupCreateResponse(BaseModel):
    """Response model for creating a backup"""
    success: bool
    backup_id: str
    timestamp: str
    count: int
    size_bytes: int
    message: str


class RestoreResponse(BaseModel):
    """Response model for restore operation"""
    success: bool
    restored_count: int
    failed_count: int
    backup_id: str
    message: str


class SyncRequest(BaseModel):
    """Request model for sync operation"""
    local_memories: List[Dict[str, Any]] = Field(..., description='Local memories to sync')
    strategy: str = Field(default='merge', description='Sync strategy: merge|local_wins|vps_wins')


class SyncResponse(BaseModel):
    """Response model for sync operation"""
    success: bool
    strategy: str
    summary: Dict[str, Any]
    actions_executed: Dict[str, int]
    actions_for_client: Dict[str, List[Dict[str, Any]]] = Field(
        default_factory=dict,
        description='Actions for client to execute locally (add_to_local, update_local)'
    )
    conflicts: List[Dict[str, Any]] = Field(default_factory=list)
    message: str


# ============================================================================
# Dependency: Get Memory Instance
# ============================================================================

def get_memory():
    """Dependency to get the global memory instance"""
    # This will be injected from main.py
    from main import memory_instance
    if memory_instance is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail='Memory service not initialized'
        )
    return memory_instance


# ============================================================================
# Helper Functions
# ============================================================================

def get_backup_metadata(backup_path: Path, user_id: str) -> BackupInfo:
    """
    Extract metadata from a backup file

    Args:
        backup_path: Path to backup JSON file
        user_id: User/project ID

    Returns:
        BackupInfo: Backup metadata
    """
    with open(backup_path, 'r') as f:
        data = json.load(f)

    return BackupInfo(
        backup_id=backup_path.stem,  # filename without extension
        user_id=user_id,
        timestamp=data.get('timestamp', 'unknown'),
        reason=data.get('reason'),
        count=data.get('count', len(data.get('memories', []))),
        size_bytes=backup_path.stat().st_size,
        file_path=str(backup_path)
    )


def cleanup_old_backups(user_path: Path, keep_last: int = 30):
    """
    Remove old backups, keeping only the most recent ones

    Args:
        user_path: Path to user's backup directory
        keep_last: Number of recent backups to keep
    """
    if not user_path.exists():
        return

    # Get all backup files sorted by modification time (newest first)
    backups = sorted(
        user_path.glob('backup_*.json'),
        key=lambda p: p.stat().st_mtime,
        reverse=True
    )

    # Delete old backups
    deleted = 0
    for backup in backups[keep_last:]:
        try:
            backup.unlink()
            deleted += 1
            logger.info(f"Deleted old backup: {backup.name}")
        except Exception as e:
            logger.error(f"Failed to delete backup {backup.name}: {e}")

    if deleted > 0:
        logger.info(f"Cleaned up {deleted} old backups for {user_path.name}")


# ============================================================================
# Endpoints
# ============================================================================

@router.post('/backup/{user_id}', response_model=BackupCreateResponse)
async def create_backup(
    user_id: str,
    backup_data: BackupCreate,
    memory: Memory = Depends(get_memory)
):
    """
    Create a backup of all memories for a user/project on VPS

    The backup is stored in: /opt/mem0-api/backups/{user_id}/backup_{timestamp}.json
    Old backups are automatically cleaned up (keeps last 30 by default)
    """
    try:
        # Validate user_id
        user_id = validate_user_id(user_id)

        logger.info(f"Creating backup for user {user_id}")

        # Get all memories for this user
        memories_response = memory.get_all(user_id=user_id, limit=10000)
        memories = memories_response if isinstance(memories_response, list) else memories_response.get('results', [])

        # Generate backup ID (timestamp-based)
        timestamp = datetime.now()
        backup_id = f"backup_{timestamp.strftime('%Y%m%d_%H%M%S')}"

        # Prepare backup data
        backup_content = {
            'user_id': user_id,
            'timestamp': timestamp.isoformat(),
            'reason': backup_data.reason,
            'count': len(memories),
            'memories': memories
        }

        # Get safe path for backup file
        user_path = get_safe_path(BACKUP_ROOT, user_id)
        user_path.mkdir(parents=True, exist_ok=True)

        backup_path = get_safe_path(BACKUP_ROOT, user_id, backup_id)

        # Write backup to file
        with open(backup_path, 'w') as f:
            json.dump(backup_content, f, indent=2)

        size_bytes = backup_path.stat().st_size

        logger.info(f"Backup created: {backup_id} ({len(memories)} memories, {size_bytes} bytes)")

        # Cleanup old backups
        cleanup_old_backups(user_path)

        return BackupCreateResponse(
            success=True,
            backup_id=backup_id,
            timestamp=timestamp.isoformat(),
            count=len(memories),
            size_bytes=size_bytes,
            message=f"Backup created successfully: {backup_id}"
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error creating backup: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to create backup: {str(e)}")


@router.get('/backups/{user_id}', response_model=BackupListResponse)
async def list_backups(user_id: str):
    """
    List all backups for a user/project

    Returns metadata for each backup including:
    - backup_id
    - timestamp
    - reason
    - count (number of memories)
    - size_bytes
    """
    try:
        # Validate user_id
        user_id = validate_user_id(user_id)

        logger.info(f"Listing backups for user {user_id}")

        # Get user's backup directory
        user_path = get_safe_path(BACKUP_ROOT, user_id)

        if not user_path.exists():
            return BackupListResponse(
                success=True,
                user_id=user_id,
                backups=[],
                total=0
            )

        # Get all backup files
        backup_files = sorted(
            user_path.glob('backup_*.json'),
            key=lambda p: p.stat().st_mtime,
            reverse=True  # Newest first
        )

        # Extract metadata from each backup
        backups = []
        for backup_path in backup_files:
            try:
                backup_info = get_backup_metadata(backup_path, user_id)
                backups.append(backup_info)
            except Exception as e:
                logger.error(f"Failed to read backup {backup_path.name}: {e}")

        logger.info(f"Found {len(backups)} backups for user {user_id}")

        return BackupListResponse(
            success=True,
            user_id=user_id,
            backups=backups,
            total=len(backups)
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error listing backups: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to list backups: {str(e)}")


@router.get('/backup/{user_id}/{backup_id}')
async def download_backup(user_id: str, backup_id: str):
    """
    Download a specific backup file

    Returns the backup JSON data
    """
    try:
        # Validate inputs
        user_id = validate_user_id(user_id)
        backup_id = validate_backup_id(backup_id)

        # Remove .json extension if provided
        if backup_id.endswith('.json'):
            backup_id = backup_id[:-5]

        logger.info(f"Download backup {backup_id} for user {user_id}")

        # Get safe path
        backup_path = get_safe_path(BACKUP_ROOT, user_id, backup_id)

        if not backup_path.exists():
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Backup not found: {backup_id}"
            )

        # Read and return backup data
        with open(backup_path, 'r') as f:
            backup_data = json.load(f)

        logger.info(f"Backup {backup_id} downloaded successfully")

        return {
            'success': True,
            'backup_id': backup_id,
            'data': backup_data
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error downloading backup: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to download backup: {str(e)}")


@router.delete('/backup/{user_id}/{backup_id}')
async def delete_backup(user_id: str, backup_id: str):
    """
    Delete a specific backup file
    """
    try:
        # Validate inputs
        user_id = validate_user_id(user_id)
        backup_id = validate_backup_id(backup_id)

        # Remove .json extension if provided
        if backup_id.endswith('.json'):
            backup_id = backup_id[:-5]

        logger.info(f"Delete backup {backup_id} for user {user_id}")

        # Get safe path
        backup_path = get_safe_path(BACKUP_ROOT, user_id, backup_id)

        if not backup_path.exists():
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Backup not found: {backup_id}"
            )

        # Delete the backup file
        backup_path.unlink()

        logger.info(f"Backup {backup_id} deleted successfully")

        return {
            'success': True,
            'backup_id': backup_id,
            'message': f'Backup {backup_id} deleted successfully'
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting backup: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to delete backup: {str(e)}")


@router.post('/restore/{user_id}/{backup_id}', response_model=RestoreResponse)
async def restore_from_backup(
    user_id: str,
    backup_id: str,
    clear_existing: bool = True,
    memory: Memory = Depends(get_memory)
):
    """
    Restore memories from a backup

    Args:
        user_id: User/project ID
        backup_id: Backup identifier
        clear_existing: If True, clear all existing memories before restore

    Returns:
        RestoreResponse with counts of restored/failed memories
    """
    try:
        # Validate inputs
        user_id = validate_user_id(user_id)
        backup_id = validate_backup_id(backup_id)

        # Remove .json extension if provided
        if backup_id.endswith('.json'):
            backup_id = backup_id[:-5]

        logger.info(f"Restore backup {backup_id} for user {user_id} (clear_existing={clear_existing})")

        # Get safe path
        backup_path = get_safe_path(BACKUP_ROOT, user_id, backup_id)

        if not backup_path.exists():
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Backup not found: {backup_id}"
            )

        # Read backup data
        with open(backup_path, 'r') as f:
            backup_data = json.load(f)

        memories = backup_data.get('memories', [])

        # Clear existing memories if requested
        if clear_existing:
            logger.info(f"Clearing existing memories for user {user_id}")
            memory.delete_all(user_id=user_id)

        # Restore memories
        restored = 0
        failed = 0

        for mem_data in memories:
            try:
                # Extract content and metadata
                content = mem_data.get('memory', '')
                metadata = mem_data.get('metadata', {})

                # Add memory
                memory.add(
                    messages=content,
                    user_id=user_id,
                    metadata=metadata
                )
                restored += 1

            except Exception as e:
                logger.error(f"Failed to restore memory: {e}")
                failed += 1

        logger.info(f"Restore complete: {restored} restored, {failed} failed")

        return RestoreResponse(
            success=True,
            restored_count=restored,
            failed_count=failed,
            backup_id=backup_id,
            message=f"Restored {restored} memories from backup {backup_id}"
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error restoring from backup: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to restore from backup: {str(e)}")


@router.post('/sync/{user_id}', response_model=SyncResponse)
async def sync_memories(
    user_id: str,
    sync_data: SyncRequest,
    memory: Memory = Depends(get_memory)
):
    """
    Bidirectional sync between local and VPS

    Performs intelligent merge with conflict detection:
    1. Receives local memories from client
    2. Gets current VPS memories
    3. Compares using content hashing
    4. Applies sync strategy (merge, local_wins, vps_wins)
    5. Executes sync actions on VPS
    6. Returns detailed sync report with actions for local client

    Args:
        user_id: User/project ID
        sync_data: Contains local_memories and strategy
        memory: Mem0 memory instance (injected)

    Returns:
        SyncResponse with summary, executed actions, and conflicts
    """
    try:
        # Validate inputs
        user_id = validate_user_id(user_id)

        # Validate strategy
        strategy_str = sync_data.strategy.lower()
        if strategy_str not in ['merge', 'local_wins', 'vps_wins', 'manual']:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid strategy: {strategy_str}. Must be: merge|local_wins|vps_wins|manual"
            )

        # Convert to enum
        strategy_map = {
            'merge': SyncStrategy.MERGE,
            'local_wins': SyncStrategy.LOCAL_WINS,
            'vps_wins': SyncStrategy.VPS_WINS,
            'manual': SyncStrategy.MANUAL
        }
        strategy = strategy_map[strategy_str]

        logger.info(f"Sync started for user {user_id} with strategy: {strategy_str}")
        logger.info(f"Received {len(sync_data.local_memories)} local memories")

        # Get VPS memories
        vps_memories_response = memory.get_all(user_id=user_id, limit=10000)
        vps_memories = vps_memories_response if isinstance(vps_memories_response, list) else vps_memories_response.get('results', [])

        logger.info(f"Retrieved {len(vps_memories)} VPS memories")

        # Create sync service and compute merge plan
        sync_service = SyncService()
        merge_result = sync_service.merge_memories(
            local_memories=sync_data.local_memories,
            vps_memories=vps_memories,
            strategy=strategy
        )

        if not merge_result.get('success'):
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Merge computation failed"
            )

        actions = merge_result['actions']
        summary = merge_result['summary']

        logger.info(f"Merge plan computed: {summary}")

        # Execute sync actions on VPS
        actions_executed = {
            'added_to_vps': 0,
            'updated_on_vps': 0,
            'added_to_local': len(actions['add_to_local']),  # Not executed, returned to client
            'updated_on_local': len(actions['update_local']),  # Not executed, returned to client
            'conflicts': len(actions['conflicts']),
            'kept_unchanged': len(actions['keep_unchanged'])
        }

        # Execute: Add new memories to VPS
        for action in actions['add_to_vps']:
            try:
                memory.add(
                    messages=action['content'],
                    user_id=user_id,
                    metadata=action.get('metadata', {})
                )
                actions_executed['added_to_vps'] += 1
                logger.debug(f"Added to VPS: {action['hash'][:16]}...")
            except Exception as e:
                logger.error(f"Failed to add memory to VPS: {e}")

        # Execute: Update existing memories on VPS
        for action in actions['update_vps']:
            try:
                # Mem0 doesn't have a direct update method, so we delete and re-add
                vps_id = action.get('vps_id')
                if vps_id:
                    # Delete old version
                    memory.delete(memory_id=vps_id)
                    # Add updated version
                    memory.add(
                        messages=action['content'],
                        user_id=user_id,
                        metadata=action.get('metadata', {})
                    )
                    actions_executed['updated_on_vps'] += 1
                    logger.debug(f"Updated on VPS: {action['hash'][:16]}...")
            except Exception as e:
                logger.error(f"Failed to update memory on VPS: {e}")

        # Build response message
        message_parts = [
            f"Sync complete with strategy '{strategy_str}'",
            f"Added to VPS: {actions_executed['added_to_vps']}",
            f"Updated on VPS: {actions_executed['updated_on_vps']}"
        ]

        if actions_executed['added_to_local'] > 0:
            message_parts.append(f"To add locally: {actions_executed['added_to_local']}")

        if actions_executed['updated_on_local'] > 0:
            message_parts.append(f"To update locally: {actions_executed['updated_on_local']}")

        if actions_executed['conflicts'] > 0:
            message_parts.append(f"Conflicts detected: {actions_executed['conflicts']}")

        message = " | ".join(message_parts)

        logger.info(f"Sync executed: {actions_executed}")

        # Prepare actions for client to execute locally
        actions_for_client = {
            'add_to_local': actions['add_to_local'],
            'update_local': actions['update_local']
        }

        # Return response with actions for local client to execute
        return SyncResponse(
            success=True,
            strategy=strategy_str,
            summary=summary,
            actions_executed=actions_executed,
            actions_for_client=actions_for_client,
            conflicts=actions['conflicts'],
            message=message
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error during sync: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Sync failed: {str(e)}")
