.PHONY: help install lint format test test-unit test-integration test-mcp test-all coverage clean

help:
	@echo "🏆 ClaudeCodeChampion - Makefile Commands"
	@echo "=========================================="
	@echo ""
	@echo "Setup:"
	@echo "  make install          Install all dependencies"
	@echo ""
	@echo "Code Quality:"
	@echo "  make lint             Run linters (flake8, black check, isort check)"
	@echo "  make format           Auto-format code (black, isort)"
	@echo ""
	@echo "Testing:"
	@echo "  make test             Run quick tests (unit only)"
	@echo "  make test-unit        Run unit tests"
	@echo "  make test-integration Run integration tests (requires VPS)"
	@echo "  make test-mcp         Run MCP tests"
	@echo "  make test-all         Run all tests"
	@echo "  make coverage         Run tests with coverage report"
	@echo ""
	@echo "Maintenance:"
	@echo "  make clean            Clean build artifacts and cache"

install:
	@echo "📦 Installing dependencies..."
	pip3 install -r requirements-dev.txt
	@echo "✅ Dependencies installed"

lint:
	@echo "🔍 Running linters..."
	@echo ""
	@echo "→ Checking with flake8..."
	flake8 mem0_bridge.py tag_manager.py auto_tag_memories.py mem0_mcp_server.py || true
	@echo ""
	@echo "→ Checking formatting with black..."
	black --check --line-length 120 mem0_bridge.py tag_manager.py auto_tag_memories.py mem0_mcp_server.py || true
	@echo ""
	@echo "→ Checking imports with isort..."
	isort --check-only --profile black mem0_bridge.py tag_manager.py auto_tag_memories.py mem0_mcp_server.py || true
	@echo ""
	@echo "✅ Linting complete"

format:
	@echo "✨ Auto-formatting code..."
	@echo ""
	@echo "→ Sorting imports with isort..."
	isort --profile black mem0_bridge.py tag_manager.py auto_tag_memories.py mem0_mcp_server.py
	@echo ""
	@echo "→ Formatting with black..."
	black --line-length 120 mem0_bridge.py tag_manager.py auto_tag_memories.py mem0_mcp_server.py
	@echo ""
	@echo "✅ Code formatted"

test:
	@echo "🧪 Running quick tests (unit only)..."
	./test_all.sh quick

test-unit:
	@echo "🧪 Running unit tests..."
	pytest tests/test_mem0_bridge.py tests/test_tag_manager.py -v

test-integration:
	@echo "🧪 Running integration tests..."
	pytest tests/test_integration_api.py -v

test-mcp:
	@echo "🧪 Running MCP tests..."
	pytest tests/test_mcp_server.py -v

test-all:
	@echo "🧪 Running all tests..."
	./test_all.sh

coverage:
	@echo "📊 Running tests with coverage..."
	./test_all.sh full
	@echo ""
	@echo "📄 Coverage report generated in htmlcov/"
	@echo "   Open htmlcov/index.html to view"

clean:
	@echo "🧹 Cleaning build artifacts..."
	find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name "*.egg-info" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name ".pytest_cache" -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete 2>/dev/null || true
	find . -type f -name "*.pyo" -delete 2>/dev/null || true
	find . -type f -name ".coverage" -delete 2>/dev/null || true
	rm -rf htmlcov/ coverage.xml .coverage 2>/dev/null || true
	@echo "✅ Cleanup complete"

# CI/CD simulation
ci: lint test coverage
	@echo ""
	@echo "✅ CI/CD pipeline simulation complete"
