#!/bin/bash
# Deploy VPS API to remote server
# Usage: ./deploy_to_vps.sh

set -e  # Exit on error

VPS_HOST="31.220.104.244"
VPS_USER="root"
VPS_PATH="/opt/mem0-api"
SSH_KEY="$HOME/.ssh/id_vps_n8n"

echo "🚀 Deploying Mem0 API to VPS..."
echo "   Host: $VPS_HOST"
echo "   Path: $VPS_PATH"
echo ""

# Check if SSH key exists
if [ ! -f "$SSH_KEY" ]; then
    echo "❌ SSH key not found: $SSH_KEY"
    exit 1
fi

# Create temporary deployment directory
DEPLOY_DIR=$(mktemp -d)
echo "📦 Preparing deployment package..."

# Copy files to deploy
cp main.py "$DEPLOY_DIR/"
cp requirements.txt "$DEPLOY_DIR/"
cp Dockerfile "$DEPLOY_DIR/"
cp docker-compose.yml "$DEPLOY_DIR/"
cp .env.example "$DEPLOY_DIR/"
cp README.md "$DEPLOY_DIR/"

# Copy routers, services, utils
cp -r routers "$DEPLOY_DIR/"
cp -r services "$DEPLOY_DIR/" 2>/dev/null || echo "⚠️  No services directory yet"
cp -r utils "$DEPLOY_DIR/"

echo "✅ Deployment package ready"
echo ""

# Create backup on VPS
echo "💾 Creating backup on VPS..."
ssh -i "$SSH_KEY" "$VPS_USER@$VPS_HOST" "
    if [ -d $VPS_PATH ]; then
        BACKUP_NAME=\"mem0-api-backup-\$(date +%Y%m%d_%H%M%S)\"
        cp -r $VPS_PATH /opt/\$BACKUP_NAME
        echo '   Backup created: /opt/\$BACKUP_NAME'
    fi
"

# Upload files to VPS
echo "📤 Uploading files to VPS..."
rsync -avz --delete -e "ssh -i $SSH_KEY" \
    "$DEPLOY_DIR/" \
    "$VPS_USER@$VPS_HOST:$VPS_PATH/"

echo "✅ Files uploaded"
echo ""

# Restart services on VPS
echo "🔄 Restarting services on VPS..."
ssh -i "$SSH_KEY" "$VPS_USER@$VPS_HOST" "
    cd $VPS_PATH

    # Check if .env exists
    if [ ! -f .env ]; then
        echo '⚠️  Warning: .env file not found'
        echo '   Copy .env.example to .env and configure:'
        echo '   cp .env.example .env'
        echo '   nano .env'
    fi

    # Rebuild and restart with docker compose (V2 syntax)
    docker compose down || true
    docker compose build
    docker compose up -d

    echo ''
    echo '✅ Services restarted'
"

# Health check
echo ""
echo "🏥 Health check..."
sleep 5  # Wait for service to start

HEALTH_RESPONSE=$(curl -s -w "\n%{http_code}" http://$VPS_HOST:8081/health)
HTTP_CODE=$(echo "$HEALTH_RESPONSE" | tail -n 1)

if [ "$HTTP_CODE" = "200" ]; then
    echo "✅ API is healthy!"
    echo "$HEALTH_RESPONSE" | head -n -1 | jq .
else
    echo "❌ Health check failed (HTTP $HTTP_CODE)"
    echo "$HEALTH_RESPONSE" | head -n -1
fi

# Cleanup
rm -rf "$DEPLOY_DIR"

echo ""
echo "🎉 Deployment complete!"
echo ""
echo "📋 Next steps:"
echo "   - Test endpoints: curl http://$VPS_HOST:8081/docs"
echo "   - Check logs: ssh -i $SSH_KEY $VPS_USER@$VPS_HOST 'cd $VPS_PATH && docker-compose logs -f'"
echo "   - Test backup: python3 mem0_bridge.py vps-push --reason 'Test deployment'"
