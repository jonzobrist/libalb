#!/bin/bash
# Development environment helper script

set -e  # Exit on error

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$PROJECT_ROOT"

# Colors for output
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "${BLUE}  libalb Development Environment${NC}"
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo ""

# Check if virtual environment exists
if [ ! -d ".venv" ]; then
    echo -e "${RED}✗ Virtual environment not found!${NC}"
    echo "Creating virtual environment..."
    uv venv
    echo ""
fi

# Activate virtual environment
echo -e "${GREEN}✓ Activating virtual environment...${NC}"
source .venv/bin/activate

# Check if package is installed
if ! python -c "import libalb" 2>/dev/null; then
    echo -e "${YELLOW}⚠ Package not installed. Installing...${NC}"
    uv pip install -e ".[dev,s3]"
    echo ""
fi

# Show status
echo -e "${GREEN}✓ Environment ready!${NC}"
echo ""
echo -e "${BLUE}Python:${NC} $(python --version)"
echo -e "${BLUE}libalb:${NC} $(python -c 'import libalb; print(libalb.__version__)')"
echo ""

# Show available commands
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "${BLUE}  Quick Commands${NC}"
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo ""
echo "  pytest              - Run all tests"
echo "  pytest -v           - Run tests (verbose)"
echo "  pytest --cov=libalb - Run tests with coverage"
echo ""
echo "  make test           - Run tests"
echo "  make test-cov       - Tests with coverage"
echo "  make format         - Format code"
echo "  make lint           - Lint code"
echo "  make type-check     - Type checking"
echo "  make check-all      - Run all checks"
echo "  make help           - Show all make commands"
echo ""
echo "  python examples/basic_usage.py  - Run example"
echo ""
echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo ""
echo -e "${YELLOW}Note: Virtual environment is now active in this shell${NC}"
echo "Run ${GREEN}deactivate${NC} when you're done"
echo ""

# Start a new shell with the virtual environment active
exec $SHELL
