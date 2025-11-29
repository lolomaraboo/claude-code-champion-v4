#!/bin/bash
################################################################################
# ClaudeCodeChampion - Test Suite Runner
#
# This script runs all tests for the ClaudeCodeChampion project.
#
# Usage:
#   ./test_all.sh           # Run all tests
#   ./test_all.sh unit      # Run only unit tests
#   ./test_all.sh integration  # Run only integration tests
#   ./test_all.sh mcp       # Run only MCP tests
#   ./test_all.sh quick     # Run quick tests (unit only)
#   ./test_all.sh full      # Run all tests with coverage
################################################################################

set -e  # Exit on error

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Project directory
PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$PROJECT_DIR"

# Print banner
echo -e "${BLUE}╔════════════════════════════════════════════════════════════════╗${NC}"
echo -e "${BLUE}║         ClaudeCodeChampion - Test Suite Runner                ║${NC}"
echo -e "${BLUE}╚════════════════════════════════════════════════════════════════╝${NC}"
echo ""

# Check if pytest is installed
if ! command -v pytest &> /dev/null; then
    echo -e "${RED}✗ pytest not found. Installing...${NC}"
    pip3 install -r requirements-dev.txt
fi

# Function to print test section header
print_section() {
    echo ""
    echo -e "${BLUE}▶ $1${NC}"
    echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
}

# Function to run tests with marker
run_tests() {
    local marker=$1
    local description=$2

    print_section "$description"

    if [ -z "$marker" ]; then
        pytest tests/ -v
    else
        pytest tests/ -m "$marker" -v
    fi

    if [ $? -eq 0 ]; then
        echo -e "${GREEN}✓ $description passed${NC}"
        return 0
    else
        echo -e "${RED}✗ $description failed${NC}"
        return 1
    fi
}

# Main test execution logic
TEST_MODE=${1:-all}
EXIT_CODE=0

case "$TEST_MODE" in
    unit)
        print_section "Running Unit Tests Only"
        run_tests "unit" "Unit Tests"
        EXIT_CODE=$?
        ;;

    integration)
        print_section "Running Integration Tests Only"
        echo -e "${YELLOW}⚠ Integration tests require VPS access (31.220.104.244:8081)${NC}"
        sleep 1
        run_tests "integration" "Integration Tests"
        EXIT_CODE=$?
        ;;

    mcp)
        print_section "Running MCP Tests Only"
        run_tests "mcp" "MCP Tests"
        EXIT_CODE=$?
        ;;

    quick)
        print_section "Running Quick Tests (Unit Only)"
        run_tests "unit and not slow" "Quick Unit Tests"
        EXIT_CODE=$?
        ;;

    full)
        print_section "Running Full Test Suite with Coverage"
        pytest tests/ -v --cov=. --cov-report=html --cov-report=term-missing
        EXIT_CODE=$?

        if [ $EXIT_CODE -eq 0 ]; then
            echo ""
            echo -e "${GREEN}✓ Full test suite passed${NC}"
            echo -e "${BLUE}📊 Coverage report: htmlcov/index.html${NC}"
        fi
        ;;

    all)
        print_section "Running All Tests"

        # 1. Unit tests (fast, no dependencies)
        echo -e "${BLUE}1/3: Unit Tests${NC}"
        run_tests "unit" "Unit Tests"
        UNIT_EXIT=$?

        # 2. Integration tests (require VPS)
        echo -e "${BLUE}2/3: Integration Tests${NC}"
        echo -e "${YELLOW}⚠ Checking VPS connectivity...${NC}"
        if curl -s --connect-timeout 5 http://31.220.104.244:8081/health > /dev/null 2>&1; then
            echo -e "${GREEN}✓ VPS accessible${NC}"
            run_tests "integration" "Integration Tests"
            INTEGRATION_EXIT=$?
        else
            echo -e "${YELLOW}⚠ VPS not accessible, skipping integration tests${NC}"
            INTEGRATION_EXIT=0
        fi

        # 3. MCP tests
        echo -e "${BLUE}3/3: MCP Tests${NC}"
        run_tests "mcp" "MCP Tests"
        MCP_EXIT=$?

        # Calculate overall exit code
        if [ $UNIT_EXIT -ne 0 ] || [ $INTEGRATION_EXIT -ne 0 ] || [ $MCP_EXIT -ne 0 ]; then
            EXIT_CODE=1
        fi
        ;;

    *)
        echo -e "${RED}✗ Invalid test mode: $TEST_MODE${NC}"
        echo ""
        echo "Usage: $0 [mode]"
        echo ""
        echo "Available modes:"
        echo "  all          - Run all tests (default)"
        echo "  unit         - Run only unit tests"
        echo "  integration  - Run only integration tests"
        echo "  mcp          - Run only MCP tests"
        echo "  quick        - Run quick tests (unit, no slow)"
        echo "  full         - Run all tests with coverage report"
        exit 1
        ;;
esac

# Print summary
echo ""
echo -e "${BLUE}╔════════════════════════════════════════════════════════════════╗${NC}"
if [ $EXIT_CODE -eq 0 ]; then
    echo -e "${GREEN}║  ✓ All tests passed successfully!                            ║${NC}"
else
    echo -e "${RED}║  ✗ Some tests failed. Please review the output above.        ║${NC}"
fi
echo -e "${BLUE}╚════════════════════════════════════════════════════════════════╝${NC}"
echo ""

# Additional commands
if [ $EXIT_CODE -eq 0 ]; then
    echo -e "${BLUE}Next steps:${NC}"
    echo "  • Run specific test file: pytest tests/test_mem0_bridge.py -v"
    echo "  • Run with coverage: ./test_all.sh full"
    echo "  • View test markers: pytest --markers"
    echo ""
fi

exit $EXIT_CODE
