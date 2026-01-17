# Quick Start Guide

## Initial Setup (One Time)

You've already done this! But here's what was done:

```bash
# 1. Create virtual environment
uv venv

# 2. Install the package with all dependencies
source .venv/bin/activate
uv pip install -e ".[dev,s3]"
```

## Daily Workflow

### Every time you open a new terminal:

```bash
# Navigate to project directory
cd /Users/zob/src/libalb

# Activate virtual environment
source .venv/bin/activate

# You should see (.venv) in your prompt now
```

### Running Tests

```bash
# Run all tests
pytest

# Run with verbose output
pytest -v

# Run specific test file
pytest tests/unit/test_access_logs.py

# Run with coverage report
pytest --cov=libalb

# Run and see coverage in browser
pytest --cov=libalb --cov-report=html
open htmlcov/index.html
```

### Using Make Commands (Easier!)

```bash
# Run tests
make test

# Run tests with coverage
make test-cov

# Format code
make format

# Run linter
make lint

# Run type checker
make type-check

# Run ALL checks (format, lint, type, test)
make check-all

# See all available commands
make help
```

### Checking Your Setup

```bash
# Verify virtual environment is active
which python
# Should show: /Users/zob/src/libalb/.venv/bin/python

# Verify package is installed
python -c "import libalb; print(libalb.__version__)"
# Should show: 0.1.0

# List installed packages
uv pip list
```

### Running the Example

```bash
# Run the example script
python examples/basic_usage.py

# Or with make
make run-example
```

### Working with the Library

```bash
# Start Python REPL with your library available
python

# Then in Python:
>>> from libalb import parse_access_log
>>> line = 'https 2018-07-02T22:23:00.186641Z app/my-lb/50dc6c495c0c9188 192.168.131.39:2817 10.0.0.1:80 0.000 0.001 0.000 200 200 34 366 "GET https://www.example.com:443/ HTTP/2.0" "curl/7.46.0" ECDHE-RSA-AES128-GCM-SHA256 TLSv1.2 arn:aws:elasticloadbalancing:us-east-2:123456789012:targetgroup/my-targets/73e2d6bc24d8a067 "Root=1-58337262-36d228ad5d99923122bbe354" "www.example.com" "arn:aws:acm:us-east-2:123456789012:certificate/12345678-1234-1234-1234-123456789012" 0 2018-07-02T22:22:48.364000Z "forward" "-" "-" "10.0.0.1:80" "200" "-" "-"'
>>> entry = parse_access_log(line)
>>> entry.client_ip
'192.168.131.39'
>>> entry.elb_status_code
200
>>> exit()
```

## IDE Setup

### VS Code

If using VS Code, it should automatically detect the virtual environment.

1. Open Command Palette (Cmd+Shift+P)
2. Type "Python: Select Interpreter"
3. Choose the one at `.venv/bin/python`

### PyCharm

1. Go to Settings/Preferences → Project → Python Interpreter
2. Click gear icon → Add
3. Select "Existing Environment"
4. Point to `/Users/zob/src/libalb/.venv/bin/python`

## Deactivating Virtual Environment

When you're done working:

```bash
deactivate
```

Your prompt will return to normal.

## Common Issues

### "Module not found" errors

Make sure:
1. Virtual environment is activated: `source .venv/bin/activate`
2. Package is installed: `uv pip install -e ".[dev,s3]"`

### Tests not found

Make sure you're in the project root directory:
```bash
cd /Users/zob/src/libalb
pytest
```

### Import errors in tests

The `-e` flag installs in "editable" mode, so changes to source files are immediately available. If you still have issues:
```bash
uv pip install -e ".[dev,s3]" --force-reinstall
```

## Next Steps

1. **Implement remaining parsers**: Connection and health check logs
2. **Add more tests**: Expand coverage
3. **Try the library**: Parse some real ALB logs
4. **Extend functionality**: Add filtering, aggregation, export features

See `CLAUDE_CODE_GUIDE.md` for tips on working with Claude Code!
