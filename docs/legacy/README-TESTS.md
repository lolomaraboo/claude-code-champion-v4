# Testing Documentation - ClaudeCodeChampion

## 📋 Overview

This document describes the testing strategy and procedures for ClaudeCodeChampion (CCC).

## 🎯 Test Coverage

The test suite covers three main areas:

1. **Unit Tests** (`test_mem0_bridge.py`)
   - CLI argument parsing
   - Configuration management
   - Data validation
   - Backup filename formats
   - Memory type validation
   - Export functionality

2. **Integration Tests** (`test_integration_api.py`)
   - API health checks
   - Memory CRUD operations
   - Search functionality
   - Consistency checking
   - Performance benchmarks
   - Error handling

3. **MCP Tests** (`test_mcp_server.py`)
   - Tool definitions
   - MCP protocol compliance
   - Data transformation
   - Error handling
   - Tool execution

## 🚀 Quick Start

### Install Dependencies

```bash
pip3 install -r requirements-dev.txt
```

### Run All Tests

```bash
./test_all.sh
```

### Run Specific Test Categories

```bash
# Unit tests only (fast, no external dependencies)
./test_all.sh unit

# Integration tests (requires VPS access)
./test_all.sh integration

# MCP tests
./test_all.sh mcp

# Quick tests (unit tests without slow tests)
./test_all.sh quick

# Full suite with coverage report
./test_all.sh full
```

## 📊 Test Markers

Tests are organized using pytest markers:

- `@pytest.mark.unit` - Fast unit tests, no external dependencies
- `@pytest.mark.integration` - Tests requiring API access
- `@pytest.mark.mcp` - MCP server and protocol tests
- `@pytest.mark.slow` - Tests that take > 1 second

### Running Tests by Marker

```bash
# Run only unit tests
pytest -m unit

# Run integration tests
pytest -m integration

# Run everything except slow tests
pytest -m "not slow"

# Combine markers
pytest -m "unit and not slow"
```

## 🧪 Test Structure

```
tests/
├── __init__.py                    # Test package initialization
├── test_mem0_bridge.py           # Unit tests for CLI bridge
├── test_integration_api.py       # Integration tests for VPS API
└── test_mcp_server.py            # MCP server tests
```

## 📝 Writing Tests

### Unit Test Example

```python
import pytest

@pytest.mark.unit
def test_backup_filename_format():
    """Test that backup filenames follow the correct format"""
    from datetime import datetime
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    filename = f"backup_{timestamp}.json"
    assert filename.startswith('backup_')
    assert filename.endswith('.json')
```

### Integration Test Example

```python
import pytest
import requests

@pytest.mark.integration
def test_api_health(api_health):
    """Test API health endpoint"""
    response = requests.get("http://31.220.104.244:8081/health")
    assert response.status_code == 200
    data = response.json()
    assert 'llm' in data
```

### MCP Test Example

```python
import pytest

@pytest.mark.mcp
@pytest.mark.asyncio
async def test_mcp_tool_execution():
    """Test MCP tool execution"""
    result = await execute_tool("mem0_health_check", {})
    assert result["status"] == "healthy"
```

## 🔧 Configuration

### pytest.ini

The `pytest.ini` file configures:
- Test discovery patterns
- Output formatting
- Test markers
- Coverage options

### requirements-dev.txt

Development dependencies include:
- `pytest` - Testing framework
- `pytest-cov` - Coverage reporting
- `pytest-mock` - Mocking utilities
- `pytest-asyncio` - Async test support

## 📈 Coverage Reports

Generate coverage reports:

```bash
# HTML report (opens in browser)
./test_all.sh full

# View coverage report
open htmlcov/index.html
```

## 🐛 Debugging Tests

### Run Single Test

```bash
pytest tests/test_mem0_bridge.py::TestConfigManagement::test_config_loading -v
```

### Run with Debug Output

```bash
pytest tests/ -v -s  # -s shows print statements
```

### Run with PDB Debugger

```bash
pytest tests/ --pdb  # Drop into debugger on failure
```

## ⚠️ Prerequisites for Integration Tests

Integration tests require:

1. **VPS Access**
   - URL: http://31.220.104.244:8081
   - Mem0 API must be running
   - Network connectivity required

2. **Test Data**
   - Some tests expect existing memories
   - Tests create and clean up test data

3. **API Credentials**
   - No authentication required for test VPS
   - Production may require credentials

### Checking VPS Availability

```bash
curl http://31.220.104.244:8081/health
```

If VPS is not accessible, integration tests will be skipped automatically.

## 📋 Test Checklist

Before committing code, ensure:

- [ ] All unit tests pass: `./test_all.sh unit`
- [ ] Integration tests pass: `./test_all.sh integration`
- [ ] MCP tests pass: `./test_all.sh mcp`
- [ ] No new warnings
- [ ] Coverage remains > 70%
- [ ] New features have tests

## 🔄 Continuous Integration

### Local CI Check

Run the same checks as CI would run:

```bash
# Full test suite with coverage
./test_all.sh full

# Code quality checks (if configured)
flake8 .
black --check .
mypy .
```

## 📊 Test Metrics

Current test metrics:

- **Total Tests**: ~50+
- **Unit Tests**: ~20
- **Integration Tests**: ~25
- **MCP Tests**: ~15
- **Average Runtime**:
  - Unit: < 1 second
  - Integration: ~10 seconds
  - Full suite: ~15 seconds

## 🛠️ Troubleshooting

### Tests Fail with "ModuleNotFoundError"

```bash
# Install dependencies
pip3 install -r requirements-dev.txt
```

### Integration Tests Always Skip

```bash
# Check VPS connectivity
curl http://31.220.104.244:8081/health

# Run with verbose output
pytest tests/test_integration_api.py -v -s
```

### pytest Not Found

```bash
# Install pytest globally
pip3 install pytest

# Or use virtual environment
python3 -m venv venv
source venv/bin/activate
pip install -r requirements-dev.txt
```

## 📚 Additional Resources

- [pytest Documentation](https://docs.pytest.org/)
- [pytest Markers](https://docs.pytest.org/en/stable/example/markers.html)
- [pytest Fixtures](https://docs.pytest.org/en/stable/fixture.html)
- [Coverage.py](https://coverage.readthedocs.io/)

## 🎯 Next Steps

After validating the test suite:

1. Run full test suite: `./test_all.sh full`
2. Review coverage report
3. Add tests for any uncovered code
4. Set up pre-commit hooks
5. Configure CI/CD pipeline

---

**Last Updated**: 2025-11-11
**Test Framework**: pytest 8.0+
**Python Version**: 3.9+ (3.10+ for MCP tests)
