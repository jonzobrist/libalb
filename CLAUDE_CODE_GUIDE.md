# Working with Claude Code - Quick Reference

This guide helps you collaborate effectively with Claude Code on the libalb project.

## Project Structure Philosophy

### Why `src/` Layout?

```
libalb/
└── src/libalb/        ← Source code here, not in root
    ├── __init__.py
    └── ...
```

**Benefits:**
- Prevents accidental imports of uninstalled code
- Forces proper package installation
- Industry best practice for 2024+
- Works better with modern tools

### Why `pyproject.toml`?

Single file for:
- Project metadata (name, version, description)
- Dependencies (core and optional)
- Tool configuration (pytest, black, ruff, mypy)
- Build system specification

**Better than:** `setup.py`, `setup.cfg`, `requirements.txt`, `MANIFEST.in` scattered everywhere

## Key Commands You Can Ask Claude

### Development Setup

```bash
# After uv is installed
make install          # Install all dependencies
# or manually:
uv pip install -e ".[dev,s3]"
```

### Testing

```bash
make test            # Run all tests
make test-cov        # Run tests with coverage
pytest tests/unit/   # Run only unit tests
```

### Code Quality

```bash
make format          # Format code
make lint            # Check code quality
make type-check      # Verify types
make check-all       # Run all checks
```

### Other Helpful Commands

```bash
make help            # Show all available commands
make run-example     # Run the example script
make clean           # Remove generated files
```

## Working with Claude Code

### Example Requests

#### 1. Implement Core Functionality

"Implement the `parse_access_log()` function in `src/libalb/access_logs.py`. It should parse a single line of ALB access log format and return an `AccessLogEntry` object."

**Why this works well:**
- Clear, specific task
- References exact file
- Expected return type is documented

#### 2. Add Tests

"Write comprehensive tests for the access log parser in `tests/unit/test_access_logs.py`. Include tests for valid logs, malformed logs, and edge cases."

**Why this works well:**
- Tests match source structure
- Fixtures available in conftest.py
- Claude can see existing test patterns

#### 3. Add New Features

"Add a function to `access_logs.py` that filters a list of AccessLogEntry objects by status code range (e.g., all 4xx errors)."

**Why this works well:**
- Building on existing structure
- Clear requirements
- Type hints guide implementation

#### 4. Refactor Safely

"The parse functions in `access_logs.py`, `connection_logs.py`, and `health_logs.py` have similar structure. Extract common parsing utilities to a new `parsers.py` module."

**Why this works well:**
- DRY principle
- Claude can analyze patterns
- Tests verify nothing breaks

#### 5. Add Documentation

"Add detailed docstrings to all public functions in `src/libalb/access_logs.py` following Google style."

**Why this works well:**
- Improves maintainability
- Claude knows documentation styles
- Makes code more accessible

### Best Practices

#### ✅ DO: Be Specific

```
Good: "Implement parse_access_log() to handle the 28-field ALB access log format"
Bad:  "Add parsing"
```

#### ✅ DO: Reference Files

```
Good: "Add tests to tests/unit/test_access_logs.py"
Bad:  "Add tests somewhere"
```

#### ✅ DO: Use Type Hints

```python
def filter_by_status(
    entries: list[AccessLogEntry],
    min_status: int,
    max_status: int
) -> list[AccessLogEntry]:
```

Claude understands your intent better with types!

#### ✅ DO: Ask for Tests

```
"Implement the connection log parser and add comprehensive tests"
```

Tests help verify Claude's implementation works correctly.

#### ❌ DON'T: Make Vague Requests

```
Bad: "Make it better"
Bad: "Add more stuff"
Bad: "Fix everything"
```

## Understanding the Code Structure

### Module Boundaries

Each log type has its own module:
- `access_logs.py` - Access log parsing
- `connection_logs.py` - Connection log parsing
- `health_logs.py` - Health check log parsing
- `s3_reader.py` - S3 integration (optional dependency)

**Why?** Clear separation of concerns. Easy to work on one type without affecting others.

### Public API (`__init__.py`)

```python
from libalb.access_logs import parse_access_log
from libalb.connection_logs import parse_connection_log
# etc.
```

Only exported items are public. Users do:
```python
from libalb import parse_access_log
```

Not:
```python
from libalb.access_logs import parse_access_log  # Still works, but not preferred
```

### Optional Dependencies

S3 support requires boto3, but core functionality doesn't:

```python
try:
    import boto3
    HAS_BOTO3 = True
except ImportError:
    HAS_BOTO3 = False
```

Users can install with: `pip install "libalb[s3]"`

## Testing Strategy

### Unit Tests (`tests/unit/`)

- Test individual functions
- Mock external dependencies (S3, etc.)
- Fast execution
- Run on every change

### Integration Tests (`tests/integration/`)

- Test multiple components together
- May use real AWS services (or moto for mocking)
- Slower execution
- Run before releases

### Fixtures (`tests/conftest.py`)

Shared test data available to all tests:
- `sample_access_log_line()`
- `sample_connection_log_line()`
- `sample_health_log_line()`
- `tmp_log_file()`

## Next Steps

### Phase 1: Core Parsing (Start Here!)

1. Implement `parse_access_log()` with tests
2. Implement `parse_connection_log()` with tests
3. Implement `parse_health_log()` with tests

### Phase 2: File Handling

1. Implement `parse_access_log_file()` with tests
2. Add support for gzip-compressed files
3. Add progress reporting for large files

### Phase 3: S3 Integration

1. Test S3 reader with moto (AWS mocking)
2. Add retry logic for failed S3 calls
3. Add support for S3 Select for efficient filtering

### Phase 4: Analysis Features

1. Add filtering utilities
2. Add aggregation functions
3. Add export to various formats (JSON, CSV, Parquet)

## Tips for Claude Code Sessions

1. **Start small**: "Implement access log parsing first"
2. **Iterate**: "Now add error handling to the parser"
3. **Test continuously**: "Run the tests after each change"
4. **Ask for explanations**: "Explain how the regex pattern works"
5. **Request alternatives**: "Show me two approaches to parsing: regex vs manual"

## Common Claude Requests

```bash
# Implementation
"Implement the parse_access_log function"
"Add support for parsing gzip files"

# Testing
"Write tests for edge cases in the parser"
"Add integration tests for S3 reader"

# Refactoring
"Extract common parsing logic to a utility module"
"Add type hints to all functions"

# Features
"Add a function to calculate statistics from log entries"
"Add CLI interface using click or typer"

# Documentation
"Add detailed docstrings to all public functions"
"Update README with more examples"

# Debugging
"The parser fails on this log line: [paste log]"
"Tests are failing, help me debug"
```

## File References for Claude

When asking Claude to work on specific files, use these paths:

```
src/libalb/__init__.py
src/libalb/access_logs.py
src/libalb/connection_logs.py
src/libalb/health_logs.py
src/libalb/s3_reader.py

tests/conftest.py
tests/unit/test_access_logs.py
tests/unit/test_s3_reader.py

examples/basic_usage.py

pyproject.toml
README.md
```

Happy coding with Claude!
