# Complete uv Guide for libalb

## ✅ You're Already Using uv!

Your project is set up with **uv**, not the built-in Python `venv`. This is great because uv is:
- **10-100x faster** than pip
- **More reliable** dependency resolution
- **Modern** Python package manager

## 🎯 Two Ways to Work with uv

### Option 1: Using `uv run` (Recommended - No Activation Needed!)

**The modern way - just prefix commands with `uv run`:**

```bash
# Run tests (no activation needed!)
uv run pytest

# Run tests with coverage
uv run pytest --cov=libalb

# Run specific test file
uv run pytest tests/unit/test_access_logs.py -v

# Run example
uv run python examples/basic_usage.py

# Start Python REPL
uv run python

# Run any Python script
uv run python my_script.py

# Use Make commands (Makefile already updated to use uv!)
make test
make test-cov
make format
make lint
```

**Benefits:**
- ✅ No need to remember to activate/deactivate
- ✅ Works in any terminal/shell
- ✅ Faster startup
- ✅ Automatically uses the correct virtual environment

### Option 2: Traditional Activation (If You Prefer)

**If you want the traditional workflow:**

```bash
# Activate
source .venv/bin/activate

# Now you can use commands directly
pytest
python examples/basic_usage.py

# When done
deactivate
```

## 📦 Package Management with uv

### Installing Packages

```bash
# Install your package in development mode
uv pip install -e ".[dev,s3]"

# Add a new dependency
uv pip install requests

# Install from requirements.txt
uv pip install -r requirements.txt

# List installed packages
uv pip list

# Show package info
uv pip show libalb
```

### Updating Dependencies

```bash
# Update all packages
uv pip install --upgrade -e ".[dev,s3]"

# Update specific package
uv pip install --upgrade pytest
```

## 🧪 Testing with uv

```bash
# Run all tests
uv run pytest

# Verbose output
uv run pytest -v

# With coverage
uv run pytest --cov=libalb --cov-report=html

# Specific test file
uv run pytest tests/unit/test_access_logs.py

# Specific test class
uv run pytest tests/unit/test_access_logs.py::TestParseAccessLog

# Specific test function
uv run pytest tests/unit/test_access_logs.py::TestParseAccessLog::test_parse_valid_access_log_line

# Watch mode (re-run on file changes)
uv run pytest-watch
```

## 🛠️ Development Tools with uv

```bash
# Format code
uv run black src/ tests/ examples/

# Check formatting (without changing)
uv run black --check src/

# Lint code
uv run ruff check src/ tests/

# Auto-fix linting issues
uv run ruff check --fix src/ tests/

# Type checking
uv run mypy src/

# All checks at once (using Make)
make check-all
```

## 🔧 Make Commands (All Use uv Now!)

The Makefile has been updated to use `uv run` for everything:

```bash
make help          # Show all commands
make install       # Install dependencies
make test          # Run tests
make test-cov      # Tests with coverage
make lint          # Lint code
make format        # Format code
make format-check  # Check formatting
make type-check    # Type checking
make check-all     # Run ALL checks
make run-example   # Run example
make clean         # Clean generated files
make build         # Build distribution
```

## 🚀 Quick Start Commands

### First Time Setup
```bash
cd /Users/zob/src/libalb
uv venv                           # Create virtual environment (already done!)
uv pip install -e ".[dev,s3]"    # Install package (already done!)
```

### Daily Development
```bash
# Just use uv run - no activation needed!
uv run pytest                     # Run tests
uv run python examples/basic_usage.py  # Run example

# Or use Make
make test
make format
```

### Quick Tests
```bash
# Run tests (fast!)
uv run pytest

# Check if your changes work
uv run python -c "from libalb import parse_access_log; print('✓ Works!')"
```

## 🎓 Understanding Your Setup

### What You Have

```bash
# Check your environment
cat .venv/pyvenv.cfg
# You'll see: uv = 0.9.26  ← Proof you're using uv!

# Check what's installed
uv pip list
```

### Directory Structure
```
.venv/           # Virtual environment (created by uv)
├── bin/         # Python, pip, pytest, etc.
├── lib/         # Installed packages
└── pyvenv.cfg   # Config (shows uv version)
```

## 💡 Pro Tips

### 1. Skip Activation Entirely
Just use `uv run` for everything:
```bash
uv run pytest
uv run python script.py
uv run mypy src/
```

### 2. Add Aliases to Your Shell
Add to your `~/.zshrc` or `~/.bashrc`:
```bash
alias uvp='uv run python'
alias uvt='uv run pytest'
```

Then:
```bash
uvt                           # Run tests
uvp examples/basic_usage.py   # Run example
```

### 3. Use Make Commands
Simpler than remembering all the flags:
```bash
make test       # Instead of: uv run pytest
make test-cov   # Instead of: uv run pytest --cov=libalb --cov-report=html
make format     # Instead of: uv run black src/ tests/ examples/
```

### 4. Check uv Version
```bash
uv --version
# Should show: uv 0.9.26 (Homebrew 2026-01-15)
```

## 🆚 uv vs pip Comparison

| Task | Old Way (pip) | New Way (uv) |
|------|--------------|--------------|
| Create venv | `python -m venv .venv` | `uv venv` |
| Activate | `source .venv/bin/activate` | Optional! Use `uv run` |
| Install | `pip install -e ".[dev]"` | `uv pip install -e ".[dev]"` |
| Run tests | `pytest` (after activation) | `uv run pytest` (no activation) |
| Run Python | `python script.py` | `uv run python script.py` |
| List packages | `pip list` | `uv pip list` |

## 🎯 Recommended Workflow

**For daily development, I recommend:**

```bash
# 1. Navigate to project
cd /Users/zob/src/libalb

# 2. Run commands with Make (uses uv automatically)
make test
make format
make lint

# 3. Or use uv run directly
uv run pytest -v
uv run python examples/basic_usage.py

# No activation needed! 🎉
```

## 📚 Additional Resources

- [uv Documentation](https://github.com/astral-sh/uv)
- [uv vs pip Performance](https://github.com/astral-sh/uv#performance)
- Project docs: See `QUICKSTART.md` and `CLAUDE_CODE_GUIDE.md`

## ❓ Common Questions

**Q: Do I need to activate the virtual environment?**
A: No! Use `uv run` instead. But you can if you prefer the traditional workflow.

**Q: Why is the folder still called `.venv`?**
A: That's just the folder name. It was created by `uv venv`, not Python's `venv` module. Check `.venv/pyvenv.cfg` - it says `uv = 0.9.26`!

**Q: Can I use regular `pip`?**
A: Yes, but `uv pip` is much faster. Stick with uv for best performance.

**Q: How do I know if I'm using uv?**
A: Check `cat .venv/pyvenv.cfg` - you'll see `uv = 0.9.26`

**Q: Does uv work with all Python packages?**
A: Yes! uv is compatible with the entire Python ecosystem.
