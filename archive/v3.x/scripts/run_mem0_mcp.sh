#!/bin/bash
# Wrapper script to run Mem0 MCP server with uvx
# This ensures Python 3.10+ is used automatically

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# Run with uv to create isolated environment with Python 3.10+
exec uv run --python 3.10 --with mcp --with requests "$SCRIPT_DIR/mem0_mcp_server.py"
