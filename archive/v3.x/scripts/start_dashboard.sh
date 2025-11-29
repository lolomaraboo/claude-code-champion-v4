#!/bin/bash
#
# Start ClaudeCodeChampion Web Dashboard
#
# Usage:
#   ./start_dashboard.sh              # Start on default port 8000
#   ./start_dashboard.sh 8080         # Start on custom port
#

PORT=${1:-8000}

echo "🚀 Starting ClaudeCodeChampion Dashboard..."
echo ""
echo "📊 Dashboard will be available at:"
echo "   http://localhost:$PORT"
echo ""
echo "📖 API Documentation:"
echo "   http://localhost:$PORT/docs"
echo ""
echo "Press Ctrl+C to stop the server"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""

# Start the server
python3 dashboard_server.py --port "$PORT" 2>&1 | grep -v "NotOpenSSLWarning" || \
uvicorn dashboard_server:app --host 0.0.0.0 --port "$PORT" --reload
