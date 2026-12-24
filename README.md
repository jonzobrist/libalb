# libalb

libalb helps engineers troubleshoot AWS Application Load Balancer (ALB)
incidents from the command line. Start with a load balancer and a time
window, retrieve the relevant logs, then identify which requests failed
or slowed down and which clients, URLs, and targets were affected.

## Project goals

- Make local analysis of plain and compressed logs reliable, even for large collections.
- Help engineers locate logging settings and retrieve just the S3 data they need.
- Distinguish errors reported by the load balancer from errors returned by targets.
- Make results reproducible with explicit filters, visible parse failures, and exportable data.
- Keep parsing and analysis reusable in a typed Python library shared by the CLI.

The CLI is the primary deliverable. Continuous monitoring, dashboards, and
machine learning are outside the current scope.

See the [project status and roadmap](PROJECT_OVERVIEW.md) and [CLI guide](CLI_TOOLS.md).

For an automated live test with `alb-logs-smoke`, see [Test one ALB with ten requests](SINGLE_ALB_TEST.md).

## Quick start from a checkout

Requires Python 3.10 or newer.

```bash
uv sync --frozen --extra dev --extra s3
source .venv/bin/activate

# Point these commands at a directory of plain or gzip ALB access logs.
alb-logs-analyze ./logs
alb-logs-analyze ./logs --status 5xx --top-urls 10
alb-logs-analyze ./logs --slow 2
```

Use `--summary` for large collections and `--output json` or `--output csv`
for matching records. See the [incident workflow](CLI_TOOLS.md#incident-selection)
for UTC boundaries, delayed delivery and handling incomplete reports.

### Python access log example

```python
from libalb.access_logs import parse_access_log_file

for entry in parse_access_log_file("access.log"):
    if entry.elb_status_code >= 500:
        print(entry.timestamp, entry.request_url, entry.target_status_code)
```

Connection and health check formats are listed below for reference.
Their parsers are unfinished.

### Reading Logs from S3

```python
from libalb.s3_reader import list_log_files, read_log_from_s3
from libalb import parse_access_log

# List all log files in a bucket
bucket = 'my-alb-logs'
prefix = 'AWSLogs/123456789012/elasticloadbalancing/us-east-1/'
log_files = list_log_files(bucket, prefix)

# Read and parse logs from S3
for key in log_files:
    for line in read_log_from_s3(bucket, key):
        entry = parse_access_log(line)
        # Process entry...
```

## Log Format Reference

### Access Logs

Access logs contain detailed information about requests:
- Client and target IP/port
- Request timing (processing, target, response)
- HTTP status codes
- Request details (method, URL, protocol, user agent)
- TLS information (cipher, protocol)
- Target group ARN and trace ID

[AWS Documentation](https://docs.aws.amazon.com/elasticloadbalancing/latest/application/load-balancer-access-logs.html)

### Connection Logs

Connection logs capture TLS connection information:
- Client IP and port
- TLS protocol and cipher
- Handshake latency
- Client certificate details (if mTLS)

[AWS Documentation](https://docs.aws.amazon.com/elasticloadbalancing/latest/application/load-balancer-connection-logs.html)

### Health Check Logs

Health check logs track target health:
- Target IP and port
- Health check protocol, port, and path
- Response status and time
- Health status and reason

[AWS Documentation](https://docs.aws.amazon.com/elasticloadbalancing/latest/application/load-balancer-target-health-logs.html)

## Development

### Setting up development environment

```bash
# Clone and install with dev dependencies
git clone https://github.com/jonzobrist/libalb.git
cd libalb
uv pip install -e ".[dev,s3]"
```

### Running tests

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=libalb --cov-report=html

# Run only unit tests
pytest tests/unit/

# Run a specific test file
pytest tests/unit/test_access_logs.py
```

### Code quality

```bash
# Format code with black
black src/ tests/

# Lint with ruff
ruff check src/ tests/

# Type check with mypy
mypy src/
```

### Project Structure

```
libalb/
├── src/libalb/          # Source code
│   ├── __init__.py      # Public API exports
│   ├── access_logs.py   # Access log parsing
│   ├── connection_logs.py  # Connection log parsing
│   ├── health_logs.py   # Health check log parsing
│   └── s3_reader.py     # S3 integration
├── tests/               # Test suite
│   ├── unit/           # Unit tests
│   ├── integration/    # Integration tests
│   └── conftest.py     # Shared fixtures
├── examples/           # Example scripts
├── pyproject.toml      # Project metadata and config
└── README.md          # This file
```

## Working with Claude Code

This project is structured for effective collaboration with Claude Code:

1. **Clear module boundaries**: Each log type has its own module
2. **Type hints throughout**: Helps Claude understand your intent
3. **Comprehensive docstrings**: Claude can reference documentation
4. **Test-driven structure**: Easy to add tests for new features
5. **Configuration in pyproject.toml**: Single source of truth

### Tips for working with Claude Code:

- Ask Claude to implement parsing logic for specific log types
- Request new features like filtering, aggregation, or export formats
- Have Claude add tests for new functionality
- Ask for help analyzing log data patterns

## License

MIT License - see LICENSE file for details

## Contributing

Contributions are welcome! Please:

1. Fork the repository
2. Create a feature branch
3. Add tests for new functionality
4. Ensure all tests pass and code is formatted
5. Submit a pull request
