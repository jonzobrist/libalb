# Setup Instructions

This guide walks you through setting up the libalb development environment.

## Prerequisites

- Python 3.10 or higher
- pip (comes with Python)

## Installation Steps

### 1. Install uv (Recommended Package Manager)

```bash
# On macOS/Linux
curl -LsSf https://astral.sh/uv/install.sh | sh

# On Windows
powershell -c "irm https://astral.sh/uv/install.ps1 | iex"

# Or using pip
pip install uv
```

### 2. Set Up Development Environment

```bash
# Navigate to the project directory
cd /Users/zob/src/libalb

# Create a virtual environment and install dependencies
uv venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate

# Install the package in editable mode with all dependencies
uv pip install -e ".[dev,s3]"
```

### 3. Verify Installation

```bash
# Run tests
pytest

# Check code formatting
black --check src/ tests/

# Run linter
ruff check src/ tests/

# Type check
mypy src/
```

### 4. Run Example

```bash
python examples/basic_usage.py
```

## Alternative: Using pip + venv

If you prefer not to use uv:

```bash
# Create virtual environment
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate

# Install in editable mode
pip install -e ".[dev,s3]"

# Run tests
pytest
```

## Working with Claude Code

This project is structured to work seamlessly with Claude Code. Here are some things you can ask Claude to do:

1. **Implement parsing logic**: "Implement the parse_access_log function to parse ALB access log lines"

2. **Add tests**: "Write comprehensive tests for the access log parser"

3. **Add features**: "Add a function to filter logs by status code range"

4. **Improve code**: "Add better error handling to the S3 reader"

5. **Documentation**: "Add more detailed docstrings to the AccessLogEntry class"

## Project Structure Overview

```
libalb/
├── src/libalb/           # Main source code
│   ├── __init__.py       # Package initialization and exports
│   ├── access_logs.py    # Access log parsing
│   ├── connection_logs.py # Connection log parsing
│   ├── health_logs.py    # Health check log parsing
│   ├── s3_reader.py      # S3 integration (requires boto3)
│   └── py.typed          # PEP 561 type marker
├── tests/                # Test suite
│   ├── conftest.py       # Shared test fixtures
│   ├── unit/            # Unit tests
│   └── integration/      # Integration tests
├── examples/            # Example scripts
│   └── basic_usage.py   # Usage examples
├── pyproject.toml       # Project configuration
├── README.md           # User documentation
├── LICENSE             # MIT License
└── .gitignore          # Git ignore patterns
```

## Next Steps

1. **Implement parsing logic**: The parsing functions currently raise NotImplementedError
2. **Add more tests**: Expand test coverage as you implement features
3. **Try the examples**: Run the example script to see expected usage patterns
4. **Build features**: Start with access log parsing, then add connection and health logs

## Common Commands

```bash
# Run all tests
pytest

# Run tests with coverage
pytest --cov=libalb --cov-report=html

# Format code
black src/ tests/

# Lint code
ruff check src/ tests/

# Type check
mypy src/

# Install package locally
uv pip install -e ".[dev,s3]"

# Build distribution
python -m build
```

## Troubleshooting

### ModuleNotFoundError

If you see import errors, ensure the package is installed in editable mode:
```bash
uv pip install -e ".[dev,s3]"
```

### boto3 Import Errors

The S3 functionality is optional. Install with:
```bash
uv pip install "libalb[s3]"
```

### Test Failures

Make sure you're in the project root directory and have activated the virtual environment:
```bash
source .venv/bin/activate
pytest
```
