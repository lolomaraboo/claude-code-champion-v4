"""
Mem0 API - Production-Ready Memory API for Claude Code
FastAPI service exposing mem0ai functionality via REST endpoints
Using OpenAI as LLM (works better with mem0 1.0.0)

ENHANCED VERSION with backup/sync capabilities
"""

import os
import logging
from typing import Dict, List, Optional, Any
from datetime import datetime
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Depends, status
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from mem0 import Memory

# Import new routers
from routers import backup

# Logging configuration
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Configuration from environment
QDRANT_HOST = os.getenv('QDRANT_HOST', 'qdrant')
QDRANT_PORT = int(os.getenv('QDRANT_PORT', '6333'))
OPENAI_API_KEY = os.getenv('OPENAI_API_KEY', '')
LLM_MODEL = os.getenv('LLM_MODEL', 'gpt-4o-mini')

# Backup storage path
BACKUP_ROOT = os.getenv('BACKUP_ROOT', '/opt/mem0-api/backups')

# Global memory instance
memory_instance = None

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifecycle management for FastAPI app"""
    global memory_instance

    logger.info('Starting Mem0 API with OpenAI and Backup capabilities...')
    logger.info(f'Qdrant: {QDRANT_HOST}:{QDRANT_PORT}')
    logger.info(f'LLM Model: {LLM_MODEL}')
    logger.info(f'Backup Root: {BACKUP_ROOT}')

    # Initialize Memory with Qdrant and OpenAI
    config = {
        'llm': {
            'provider': 'openai',
            'config': {
                'model': LLM_MODEL,
                'temperature': 0.1,
                'max_tokens': 2000,
            }
        },
        'vector_store': {
            'provider': 'qdrant',
            'config': {
                'host': QDRANT_HOST,
                'port': QDRANT_PORT,
            }
        },
        'embedder': {
            'provider': 'openai',
            'config': {
                'model': 'text-embedding-3-small'
            }
        }
    }

    memory_instance = Memory.from_config(config)
    logger.info('Memory instance initialized successfully with OpenAI')

    # Create backup directory if it doesn't exist
    os.makedirs(BACKUP_ROOT, exist_ok=True)
    logger.info(f'Backup directory ready at {BACKUP_ROOT}')

    yield

    logger.info('Shutting down Mem0 API...')

# FastAPI app
app = FastAPI(
    title='Mem0 API (OpenAI Edition + Backup/Sync)',
    description='Production-Ready Memory API for Claude Code - Powered by OpenAI & Qdrant with Backup/Sync',
    version='2.0.0',
    lifespan=lifespan
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=['*'],
    allow_credentials=True,
    allow_methods=['*'],
    allow_headers=['*'],
)

# Include routers
app.include_router(backup.router, prefix='/api', tags=['Backup & Sync'])

# Pydantic models
class MemoryCreate(BaseModel):
    content: str = Field(..., description='Content to remember')
    user_id: str = Field(..., description='User/Project ID')
    metadata: Optional[Dict[str, Any]] = Field(default=None, description='Additional metadata')

class MemorySearch(BaseModel):
    query: str = Field(..., description='Search query')
    user_id: str = Field(..., description='User/Project ID')
    limit: int = Field(default=10, ge=1, le=100, description='Number of results')

class MemoryResponse(BaseModel):
    id: str
    memory: str
    metadata: Optional[Dict[str, Any]] = None

class HealthResponse(BaseModel):
    status: str
    version: str
    llm_provider: str
    llm_model: str
    vector_store: str
    backup_enabled: bool
    backup_root: str
    timestamp: str

# Dependency to get memory instance
def get_memory():
    if memory_instance is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail='Memory service not initialized'
        )
    return memory_instance

# Endpoints
@app.get('/health', response_model=HealthResponse, tags=['System'])
async def health_check():
    """Health check endpoint"""
    return HealthResponse(
        status='healthy',
        version='2.0.0',
        llm_provider='openai',
        llm_model=LLM_MODEL,
        vector_store=f'qdrant ({QDRANT_HOST}:{QDRANT_PORT})',
        backup_enabled=True,
        backup_root=BACKUP_ROOT,
        timestamp=datetime.now().isoformat()
    )

@app.post('/memory', tags=['Memory'])
async def add_memory(
    memory_data: MemoryCreate,
    memory: Memory = Depends(get_memory)
):
    """Add a new memory"""
    try:
        result = memory.add(
            messages=memory_data.content,
            user_id=memory_data.user_id,
            metadata=memory_data.metadata or {}
        )
        logger.info(f'Memory added for user {memory_data.user_id}')
        return {'success': True, 'result': result}
    except Exception as e:
        logger.error(f'Error adding memory: {e}')
        raise HTTPException(status_code=500, detail=str(e))

@app.get('/memory/{user_id}', tags=['Memory'])
async def get_all_memories(
    user_id: str,
    limit: int = 50,
    memory: Memory = Depends(get_memory)
):
    """Get all memories for a user/project"""
    try:
        memories = memory.get_all(user_id=user_id, limit=limit)
        logger.info(f'Retrieved {len(memories)} memories for user {user_id}')
        return {'success': True, 'memories': memories, 'count': len(memories)}
    except Exception as e:
        logger.error(f'Error retrieving memories: {e}')
        raise HTTPException(status_code=500, detail=str(e))

@app.post('/memory/search', tags=['Memory'])
async def search_memories(
    search_data: MemorySearch,
    memory: Memory = Depends(get_memory)
):
    """Search memories semantically"""
    try:
        results = memory.search(
            query=search_data.query,
            user_id=search_data.user_id,
            limit=search_data.limit
        )
        logger.info(f'Search returned {len(results)} results for user {search_data.user_id}')
        return {'success': True, 'results': results, 'count': len(results)}
    except Exception as e:
        logger.error(f'Error searching memories: {e}')
        raise HTTPException(status_code=500, detail=str(e))

@app.delete('/memory/{user_id}', tags=['Memory'])
async def delete_all_memories(
    user_id: str,
    memory: Memory = Depends(get_memory)
):
    """Delete all memories for a user/project"""
    try:
        logger.warning(f'Delete all memories requested for user {user_id}')

        # Get all memories first to count
        all_mems = memory.get_all(user_id=user_id, limit=1000)
        count_before = len(all_mems.get('results', []))

        # Delete all memories for this user
        result = memory.delete_all(user_id=user_id)

        logger.info(f'Deleted {count_before} memories for user {user_id}')
        return {
            'success': True,
            'deleted_count': count_before,
            'message': f'Deleted {count_before} memories'
        }
    except Exception as e:
        logger.error(f'Error deleting memories: {e}')
        raise HTTPException(status_code=500, detail=str(e))


@app.delete('/memory/{user_id}/{memory_id}', tags=['Memory'])
async def delete_memory_by_id(
    user_id: str,
    memory_id: str,
    memory: Memory = Depends(get_memory)
):
    """Delete a specific memory by ID"""
    try:
        logger.info(f'Delete memory {memory_id} requested for user {user_id}')

        # Delete the specific memory
        result = memory.delete(memory_id=memory_id)

        logger.info(f'Deleted memory {memory_id} for user {user_id}')
        return {
            'success': True,
            'memory_id': memory_id,
            'message': f'Deleted memory {memory_id}'
        }
    except Exception as e:
        logger.error(f'Error deleting memory {memory_id}: {e}')
        raise HTTPException(status_code=500, detail=str(e))

class MemoryUpdate(BaseModel):
    content: str = Field(..., description='New content for the memory')
    metadata: Optional[Dict[str, Any]] = Field(default=None, description='Updated metadata')

@app.put('/memory/{memory_id}', tags=['Memory'])
async def update_memory_by_id(
    memory_id: str,
    update_data: MemoryUpdate,
    memory: Memory = Depends(get_memory)
):
    """Update a specific memory by ID"""
    try:
        logger.info(f'Update memory {memory_id} requested')

        # Update the memory
        result = memory.update(
            memory_id=memory_id,
            data=update_data.content
        )

        logger.info(f'Updated memory {memory_id}')
        return {
            'success': True,
            'memory_id': memory_id,
            'result': result,
            'message': f'Updated memory {memory_id}'
        }
    except Exception as e:
        logger.error(f'Error updating memory {memory_id}: {e}')
        raise HTTPException(status_code=500, detail=str(e))

@app.get('/', tags=['System'])
async def root():
    """Root endpoint"""
    return {
        'service': 'Mem0 API (OpenAI Edition + Backup/Sync)',
        'version': '2.0.0',
        'llm': 'OpenAI',
        'features': ['memory', 'search', 'backup', 'sync'],
        'docs': '/docs',
        'health': '/health'
    }

if __name__ == '__main__':
    import uvicorn
    uvicorn.run(app, host='0.0.0.0', port=8080)
