"""
Security utilities for Mem0 API
Provides validation and path sanitization to prevent security vulnerabilities
"""

import re
import logging
from pathlib import Path
from typing import Optional
from fastapi import HTTPException, status

logger = logging.getLogger(__name__)

# Regex pattern for safe identifiers (alphanumeric, underscore, hyphen)
SAFE_ID_PATTERN = re.compile(r'^[a-zA-Z0-9_-]+$')

# Maximum length for identifiers
MAX_ID_LENGTH = 100


def validate_user_id(user_id: str) -> str:
    """
    Validate user_id to prevent security vulnerabilities

    Checks:
    - Only alphanumeric, underscore, hyphen allowed
    - No path traversal attempts (../)
    - Reasonable length (<= 100 chars)

    Args:
        user_id: User/project identifier to validate

    Returns:
        str: The validated user_id

    Raises:
        HTTPException: If validation fails
    """
    if not user_id:
        logger.warning("Empty user_id provided")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="user_id cannot be empty"
        )

    # Check length
    if len(user_id) > MAX_ID_LENGTH:
        logger.warning(f"user_id too long: {len(user_id)} chars")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"user_id too long (max {MAX_ID_LENGTH} characters)"
        )

    # Check for path traversal
    if '..' in user_id or '/' in user_id or '\\' in user_id:
        logger.error(f"Path traversal attempt detected in user_id: {user_id}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid user_id: path traversal not allowed"
        )

    # Check pattern (alphanumeric, underscore, hyphen only)
    if not SAFE_ID_PATTERN.match(user_id):
        logger.warning(f"Invalid user_id format: {user_id}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid user_id format (only alphanumeric, underscore, hyphen allowed)"
        )

    logger.debug(f"user_id validated: {user_id}")
    return user_id


def validate_backup_id(backup_id: str) -> str:
    """
    Validate backup_id to prevent security vulnerabilities

    Similar to user_id validation but also allows dots for timestamp format
    (e.g., backup_20251112_120000.json)

    Args:
        backup_id: Backup identifier to validate

    Returns:
        str: The validated backup_id

    Raises:
        HTTPException: If validation fails
    """
    if not backup_id:
        logger.warning("Empty backup_id provided")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="backup_id cannot be empty"
        )

    # Check length
    if len(backup_id) > MAX_ID_LENGTH:
        logger.warning(f"backup_id too long: {len(backup_id)} chars")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"backup_id too long (max {MAX_ID_LENGTH} characters)"
        )

    # Check for path traversal
    if '..' in backup_id or '/' in backup_id or '\\' in backup_id:
        logger.error(f"Path traversal attempt detected in backup_id: {backup_id}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid backup_id: path traversal not allowed"
        )

    # More permissive pattern for backup_id (allows dots for file extension)
    backup_pattern = re.compile(r'^[a-zA-Z0-9_.-]+$')
    if not backup_pattern.match(backup_id):
        logger.warning(f"Invalid backup_id format: {backup_id}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid backup_id format"
        )

    logger.debug(f"backup_id validated: {backup_id}")
    return backup_id


def get_safe_path(
    base_path: Path,
    user_id: str,
    backup_id: Optional[str] = None
) -> Path:
    """
    Construct a safe file path with validation

    Ensures the final path is within the allowed base directory
    and doesn't contain path traversal attempts.

    Args:
        base_path: Base directory path (e.g., /opt/mem0-api/backups)
        user_id: Validated user/project identifier
        backup_id: Optional backup file identifier

    Returns:
        Path: Validated absolute path

    Raises:
        HTTPException: If path validation fails
    """
    # Validate inputs
    validate_user_id(user_id)
    if backup_id:
        validate_backup_id(backup_id)

    # Construct path
    user_path = base_path / user_id

    if backup_id:
        # Ensure backup_id has .json extension
        if not backup_id.endswith('.json'):
            backup_id = f"{backup_id}.json"

        final_path = user_path / backup_id
    else:
        final_path = user_path

    # Resolve to absolute path
    final_path = final_path.resolve()
    base_path = base_path.resolve()

    # Security check: ensure final path is within base_path
    try:
        final_path.relative_to(base_path)
    except ValueError:
        logger.error(f"Path traversal attempt: {final_path} not within {base_path}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid path: must be within backup directory"
        )

    logger.debug(f"Safe path constructed: {final_path}")
    return final_path


def sanitize_filename(filename: str) -> str:
    """
    Sanitize a filename to prevent security issues

    Args:
        filename: Original filename

    Returns:
        str: Sanitized filename safe for filesystem
    """
    # Remove path components
    filename = Path(filename).name

    # Replace unsafe characters
    filename = re.sub(r'[^a-zA-Z0-9_.-]', '_', filename)

    # Limit length
    if len(filename) > MAX_ID_LENGTH:
        name, ext = filename.rsplit('.', 1) if '.' in filename else (filename, '')
        filename = f"{name[:MAX_ID_LENGTH-len(ext)-1]}.{ext}" if ext else name[:MAX_ID_LENGTH]

    return filename
