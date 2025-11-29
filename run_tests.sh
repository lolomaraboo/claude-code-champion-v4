#!/bin/bash
# Run all tests for ClaudeCodeChampion VPS Backup & Sync System

set -e

echo "🧪 Running ClaudeCodeChampion Tests"
echo "===================================="
echo ""

# Get script directory
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

# Check if python3 is available
if ! command -v python3 &> /dev/null; then
    echo "❌ python3 not found"
    exit 1
fi

# Run tests with different verbosity levels
if [ "$1" == "-v" ] || [ "$1" == "--verbose" ]; then
    VERBOSE="-v"
else
    VERBOSE=""
fi

echo "📦 Test Suite 1: Sync Service (Unit Tests)"
echo "-------------------------------------------"
python3 -m unittest tests.test_sync_service $VERBOSE
echo ""

echo "🔒 Test Suite 2: Security Tests"
echo "--------------------------------"
python3 -m unittest tests.test_security $VERBOSE
echo ""

echo "🔗 Test Suite 3: Integration Tests"
echo "-----------------------------------"
python3 -m unittest tests.test_integration $VERBOSE
echo ""

echo "✅ All tests passed!"
echo ""
echo "📊 Test Summary:"
echo "   - Sync Service: Content hashing, merge strategies, conflict detection"
echo "   - Security: Input validation, path traversal protection, injection prevention"
echo "   - Integration: Auto-backup, sync workflows, error handling"
