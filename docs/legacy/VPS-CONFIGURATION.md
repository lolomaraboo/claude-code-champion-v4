# VPS Configuration Guide

**Date:** 2025-11-13
**Status:** ✅ Operational
**VPS IP:** 31.220.104.244

## 🎯 Services Deployed

### Mem0 API (Port 8081)
- **URL:** http://31.220.104.244:8081
- **Docs:** http://31.220.104.244:8081/docs
- **Container:** mem0-api
- **Status:** ✅ Running

### Qdrant Vector Database (Port 6333)
- **URL:** http://31.220.104.244:6333
- **Container:** qdrant
- **Status:** ✅ Running

## 🔑 Configuration

### Environment Variables (.env)

**Location:** `/opt/mem0-api/.env`
**Permissions:** 600 (root only)

```env
# Qdrant Vector Database
QDRANT_HOST=qdrant
QDRANT_PORT=6333

# OpenAI API
OPENAI_API_KEY=sk-proj-***  # Configured on 2025-11-13

# LLM Model
LLM_MODEL=gpt-4o-mini

# Backup Storage
BACKUP_ROOT=/opt/mem0-api/backups

# Server Port
PORT=8081
```

### Docker Compose Configuration

**Key Changes Made:**
- Added `env_file: .env` to mem0-api service
- Removed explicit environment variable declarations (loaded from .env)
- Simplified configuration

**Why:** Docker Compose v2 requires explicit `env_file` directive to load .env file into container.

## 🚀 Deployment Commands

### Initial Deploy
```bash
cd vps_api
./deploy_to_vps.sh
```

### Manual Deploy
```bash
# SSH to VPS
ssh -i ~/.ssh/id_vps_n8n root@31.220.104.244

# Navigate to project
cd /opt/mem0-api

# Update code (if needed)
git pull

# Rebuild and restart
docker compose down
docker compose up -d --build
```

### Check Status
```bash
# From local machine
ssh -i ~/.ssh/id_vps_n8n root@31.220.104.244 "cd /opt/mem0-api && docker compose ps"

# Check logs
ssh -i ~/.ssh/id_vps_n8n root@31.220.104.244 "cd /opt/mem0-api && docker compose logs -f mem0-api"
```

## ✅ Verification Steps

### 1. Health Check
```bash
curl http://31.220.104.244:8081/docs
# Should return Swagger UI
```

### 2. Test Memory Add
```bash
python3 mem0_bridge.py add -c "Test memory" -t context
# Should return: ✅ Added 1 memory
```

### 3. Test Memory List
```bash
python3 mem0_bridge.py list -l 5
# Should list recent memories
```

### 4. Check Container Environment
```bash
ssh -i ~/.ssh/id_vps_n8n root@31.220.104.244 "docker exec mem0-api env | grep OPENAI_API_KEY"
# Should show: OPENAI_API_KEY=sk-proj-***
```

## 🔒 Security

### API Key Storage
- ✅ Stored in `/opt/mem0-api/.env` with 600 permissions
- ✅ Never committed to Git (.env in .gitignore)
- ✅ Local copy in `vps_api/.env` (also in .gitignore)
- ✅ Loaded via `env_file` in docker-compose.yml

### Access Control
- SSH access only via key: `~/.ssh/id_vps_n8n`
- Root user only
- Firewall: Ports 8081, 6333 open

## 🐛 Troubleshooting

### Problem: 401 Unauthorized from OpenAI
**Symptom:** `Error code: 401 - You didn't provide an API key`

**Solution:**
1. Check .env file exists: `cat /opt/mem0-api/.env`
2. Check env_file in docker-compose.yml
3. Verify key in container: `docker exec mem0-api env | grep OPENAI`
4. Restart services: `docker compose restart`

### Problem: Container not loading .env
**Symptom:** `OPENAI_API_KEY=` (empty)

**Solution:**
Add `env_file:` directive to docker-compose.yml:
```yaml
mem0-api:
  env_file:
    - .env
  environment:
    - QDRANT_HOST=qdrant
    - QDRANT_PORT=6333
```

### Problem: 500 Server Error
**Symptom:** `500 Internal Server Error` on /memory endpoint

**Solutions:**
1. Check OpenAI API key is valid
2. Check logs: `docker compose logs mem0-api --tail=50`
3. Verify Qdrant is running: `docker compose ps`
4. Check OpenAI account has credits

## 📊 Monitoring

### Check Logs
```bash
# Real-time logs
ssh -i ~/.ssh/id_vps_n8n root@31.220.104.244 "cd /opt/mem0-api && docker compose logs -f"

# Last 50 lines
ssh -i ~/.ssh/id_vps_n8n root@31.220.104.244 "cd /opt/mem0-api && docker compose logs mem0-api --tail=50"
```

### Container Status
```bash
ssh -i ~/.ssh/id_vps_n8n root@31.220.104.244 "docker compose ps"
```

### Resource Usage
```bash
ssh -i ~/.ssh/id_vps_n8n root@31.220.104.244 "docker stats --no-stream"
```

## 📝 Configuration History

### 2025-11-13 - Initial Setup
1. ✅ Created /opt/mem0-api/.env with OpenAI API key
2. ✅ Modified docker-compose.yml to add `env_file: .env`
3. ✅ Restarted services with `docker compose down && up -d`
4. ✅ Verified API key loaded in container
5. ✅ Successfully added test memories
6. ✅ All 53 tests passing (100%)

### Issues Resolved
- ❌ Initially `.env` created but not loaded by Docker Compose
- ✅ Added `env_file:` directive to docker-compose.yml
- ✅ Environment variables now properly loaded

## 🔗 Related Documentation

- **VPS-SYNC-GUIDE.md** - Complete sync documentation
- **README.md** - Project overview
- **CHANGELOG.md** - Version history
- **.mem0/project_memories.json** - Structured memories

## 🎯 Next Steps

1. Monitor VPS performance over next 24h
2. Test sync from multiple machines
3. Implement automated backups
4. Add monitoring/alerting
5. Consider upgrading to paid OpenAI plan for higher rate limits

---

**Last Updated:** 2025-11-13
**Maintained By:** LO LO
**VPS Provider:** OVH/Hetzner (check exact provider)
