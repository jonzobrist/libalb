# Using uv Without Activating Virtual Environment

## Traditional Way (What you're doing now):
```bash
source .venv/bin/activate
pytest
python examples/basic_usage.py
```

## Pure uv Way (No activation needed):
```bash
uv run pytest                        # Run tests
uv run python examples/basic_usage.py  # Run example
uv run python -c "import libalb; print(libalb.__version__)"
```

## Benefits of uv run:
- No need to activate/deactivate
- Automatically uses the project's virtual environment
- Faster startup
- Works in any shell

## Installing packages:
```bash
# Instead of: pip install something
uv pip install something

# Instead of: pip install -e ".[dev]"
uv pip install -e ".[dev,s3]"
```

## Your choice - both work perfectly:

### Option 1: Activate first (traditional)
```bash
source .venv/bin/activate
pytest
python examples/basic_usage.py
deactivate
```

### Option 2: Use uv run (modern)
```bash
uv run pytest
uv run python examples/basic_usage.py
# No need to deactivate!
```
