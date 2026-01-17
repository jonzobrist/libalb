.PHONY: help install test lint format type-check clean run-example

help:  ## Show this help message
	@echo 'Usage: make [target]'
	@echo ''
	@echo 'Available targets:'
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-20s\033[0m %s\n", $$1, $$2}'

install:  ## Install package with all dependencies
	uv pip install -e ".[dev,s3]"

test:  ## Run tests
	uv run pytest

test-cov:  ## Run tests with coverage report
	uv run pytest --cov=libalb --cov-report=term-missing --cov-report=html

lint:  ## Run linter
	uv run ruff check src/ tests/

format:  ## Format code with black
	uv run black src/ tests/ examples/

format-check:  ## Check code formatting
	uv run black --check src/ tests/ examples/

type-check:  ## Run type checker
	uv run mypy src/

check-all: format-check lint type-check test  ## Run all checks

run-example:  ## Run the basic usage example
	uv run python examples/basic_usage.py

clean:  ## Clean up generated files
	rm -rf build/
	rm -rf dist/
	rm -rf *.egg-info
	rm -rf .pytest_cache/
	rm -rf .mypy_cache/
	rm -rf .ruff_cache/
	rm -rf htmlcov/
	rm -rf .coverage
	find . -type d -name __pycache__ -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete

build:  ## Build distribution packages
	uv build

.DEFAULT_GOAL := help
