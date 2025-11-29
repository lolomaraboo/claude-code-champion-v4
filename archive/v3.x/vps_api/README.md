# Mem0 API - VPS Server with Backup/Sync

Production-ready FastAPI server for Mem0 memory management with backup and sync capabilities.

## Features

- **Memory CRUD Operations**: Add, retrieve, search, update, delete memories
- **Backup Management**: Create, list, download, restore, delete backups on VPS
- **Bidirectional Sync**: Sync memories between local machines and VPS (coming soon)
- **Security**: Input validation, path traversal protection, sanitization
- **Multi-Project Support**: Isolated memory spaces per project (user_id)
- **OpenAI Integration**: Powered by OpenAI LLMs and embeddings
- **Qdrant Vector Store**: Fast semantic search

## Directory Structure

```
vps_api/
├── main.py                 # FastAPI app with core memory endpoints
├── routers/
│   ├── __init__.py
│   └── backup.py          # Backup & sync endpoints
├── services/
│   ├── __init__.py
│   └── sync_service.py    # Sync logic (coming soon)
├── utils/
│   ├── __init__.py
│   └── security.py        # Security validation utilities
├── requirements.txt
├── .env.example
├── Dockerfile
├── docker-compose.yml
└── README.md              # This file
```

## Installation

### Local Development

```bash
# Clone or navigate to the directory
cd vps_api/

# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Copy and configure environment
cp .env.example .env
# Edit .env with your OPENAI_API_KEY

# Run server
python main.py
# or
uvicorn main:app --host 0.0.0.0 --port 8081 --reload
```

### Docker Deployment

```bash
# Build and run with Docker Compose
docker-compose up -d

# View logs
docker-compose logs -f mem0-api

# Stop
docker-compose down
```

## Configuration

Edit `.env` file:

```bash
# Qdrant (vector database)
QDRANT_HOST=qdrant
QDRANT_PORT=6333

# OpenAI API Key (required)
OPENAI_API_KEY=sk-...

# LLM Model
LLM_MODEL=gpt-4o-mini

# Backup storage path
BACKUP_ROOT=/opt/mem0-api/backups

# Server port
PORT=8081
```

## API Endpoints

### System

- `GET /` - Root information
- `GET /health` - Health check with status
- `GET /docs` - Interactive API documentation (Swagger UI)

### Memory Operations

- `POST /memory` - Add a new memory
- `GET /memory/{user_id}` - Get all memories for a project
- `POST /memory/search` - Semantic search
- `PUT /memory/{memory_id}` - Update a memory
- `DELETE /memory/{user_id}` - Delete all memories for a project
- `DELETE /memory/{user_id}/{memory_id}` - Delete specific memory

### Backup & Sync

- `POST /api/backup/{user_id}` - Create backup on VPS
- `GET /api/backups/{user_id}` - List all backups for a project
- `GET /api/backup/{user_id}/{backup_id}` - Download a backup
- `DELETE /api/backup/{user_id}/{backup_id}` - Delete a backup
- `POST /api/restore/{user_id}/{backup_id}` - Restore from backup
- `POST /api/sync/{user_id}` - Bidirectional sync (coming soon)

## Security Features

### Input Validation

All user_id and backup_id inputs are validated to prevent:
- Path traversal attacks (`../`, `./`)
- Special characters injection
- Excessively long identifiers (> 100 chars)

### Path Sanitization

All file paths are:
- Resolved to absolute paths
- Validated to be within allowed directories
- Checked for path traversal attempts

### Logging

All security-relevant events are logged:
- Validation failures
- Path traversal attempts
- Backup operations
- Memory operations

## Usage Examples

### Create a Backup

```bash
curl -X POST "http://31.220.104.244:8081/api/backup/MyProject" \
  -H "Content-Type: application/json" \
  -d '{"reason": "Before major refactoring"}'

# Response:
{
  "success": true,
  "backup_id": "backup_20251112_120000",
  "timestamp": "2025-11-12T12:00:00",
  "count": 50,
  "size_bytes": 25600,
  "message": "Backup created successfully: backup_20251112_120000"
}
```

### List Backups

```bash
curl -X GET "http://31.220.104.244:8081/api/backups/MyProject"

# Response:
{
  "success": true,
  "user_id": "MyProject",
  "backups": [
    {
      "backup_id": "backup_20251112_120000",
      "user_id": "MyProject",
      "timestamp": "2025-11-12T12:00:00",
      "reason": "Before major refactoring",
      "count": 50,
      "size_bytes": 25600,
      "file_path": "/opt/mem0-api/backups/MyProject/backup_20251112_120000.json"
    }
  ],
  "total": 1
}
```

### Download a Backup

```bash
curl -X GET "http://31.220.104.244:8081/api/backup/MyProject/backup_20251112_120000"

# Response:
{
  "success": true,
  "backup_id": "backup_20251112_120000",
  "data": {
    "user_id": "MyProject",
    "timestamp": "2025-11-12T12:00:00",
    "reason": "Before major refactoring",
    "count": 50,
    "memories": [...]
  }
}
```

### Restore from Backup

```bash
curl -X POST "http://31.220.104.244:8081/api/restore/MyProject/backup_20251112_120000?clear_existing=true"

# Response:
{
  "success": true,
  "restored_count": 50,
  "failed_count": 0,
  "backup_id": "backup_20251112_120000",
  "message": "Restored 50 memories from backup backup_20251112_120000"
}
```

## Backup Storage Structure

Backups are stored on the VPS filesystem:

```
/opt/mem0-api/backups/
├── MyProject/
│   ├── backup_20251112_120000.json
│   ├── backup_20251112_150000.json
│   └── backup_20251112_180000.json
└── AnotherProject/
    └── backup_20251111_100000.json
```

**Auto-cleanup**: Only the last 30 backups are kept per project.

## Deployment to VPS

```bash
# SSH to VPS
ssh root@31.220.104.244

# Navigate to API directory
cd /opt/mem0-api

# Pull latest code
git pull  # or copy files manually

# Rebuild and restart
docker-compose down
docker-compose build
docker-compose up -d

# Verify
curl http://localhost:8081/health
```

## Testing

```bash
# Run tests locally
pytest tests/

# Test specific endpoint
pytest tests/test_backup.py -v

# Test with coverage
pytest --cov=. --cov-report=html
```

## Troubleshooting

### Backup directory not writable

```bash
# On VPS
sudo chmod -R 755 /opt/mem0-api/backups
sudo chown -R root:root /opt/mem0-api/backups
```

### Port 8081 already in use

```bash
# Check what's using the port
lsof -i :8081

# Kill the process or change PORT in .env
```

### Qdrant connection issues

```bash
# Check Qdrant container
docker ps | grep qdrant
docker logs qdrant

# Restart Qdrant
docker-compose restart qdrant
```

## Development Roadmap

- [x] Core memory CRUD operations
- [x] Backup creation on VPS
- [x] Backup listing and download
- [x] Backup restoration
- [x] Security validation
- [ ] Bidirectional sync with merge logic
- [ ] Conflict resolution strategies
- [ ] Incremental backups
- [ ] Backup compression
- [ ] Authentication/authorization

## License

See main project LICENSE

## Support

For issues and questions, see the main ClaudeCodeChampion repository.
