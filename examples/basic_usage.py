#!/usr/bin/env python3
"""
Basic usage examples for the libalb library.

This script demonstrates how to use libalb to parse ALB logs.
"""

from pathlib import Path
from libalb import parse_access_log


def example_parse_single_line() -> None:
    """Example: Parse a single access log line."""
    print("=" * 60)
    print("Example 1: Parsing a single access log line")
    print("=" * 60)

    # Sample ALB access log line
    log_line = (
        'https 2018-07-02T22:23:00.186641Z app/my-loadbalancer/50dc6c495c0c9188 '
        '192.168.131.39:2817 10.0.0.1:80 0.000 0.001 0.000 200 200 34 366 '
        '"GET https://www.example.com:443/ HTTP/2.0" "curl/7.46.0" '
        'ECDHE-RSA-AES128-GCM-SHA256 TLSv1.2 '
        'arn:aws:elasticloadbalancing:us-east-2:123456789012:targetgroup/my-targets/73e2d6bc24d8a067 '
        '"Root=1-58337262-36d228ad5d99923122bbe354" "www.example.com" '
        '"arn:aws:acm:us-east-2:123456789012:certificate/12345678-1234-1234-1234-123456789012" '
        '0 2018-07-02T22:22:48.364000Z "forward" "-" "-" "10.0.0.1:80" "200" "-" "-"'
    )

    try:
        entry = parse_access_log(log_line)

        print(f"\nClient: {entry.client_ip}:{entry.client_port}")
        print(f"Target: {entry.target_ip}:{entry.target_port}")
        print(f"Status: {entry.elb_status_code} (ELB) -> {entry.target_status_code} (Target)")
        print(f"Request: {entry.request_method} {entry.request_url}")
        print(f"Protocol: {entry.request_protocol}")
        print(f"TLS: {entry.ssl_protocol} / {entry.ssl_cipher}")
        print(f"Timing: request={entry.request_processing_time}s, "
              f"target={entry.target_processing_time}s, "
              f"response={entry.response_processing_time}s")
    except NotImplementedError:
        print("\n⚠️  Parsing not yet implemented!")
        print("This is where the parsed data would be displayed.")
        print("\nNext steps:")
        print("1. Implement the parse_access_log() function in src/libalb/access_logs.py")
        print("2. Add tests in tests/unit/test_access_logs.py")
        print("3. Run tests: pytest tests/unit/test_access_logs.py")


def example_analyze_errors() -> None:
    """Example: Find and analyze error responses in log file."""
    print("\n" + "=" * 60)
    print("Example 2: Analyzing errors in a log file")
    print("=" * 60)

    print("\nThis example would:")
    print("1. Read an entire log file")
    print("2. Parse each line")
    print("3. Filter for 4xx and 5xx status codes")
    print("4. Group by error type and count occurrences")
    print("\nSample code:")
    print("""
from collections import Counter
from libalb import parse_access_log_file

# Parse the file
entries = parse_access_log_file('access.log')

# Find errors
errors = [e for e in entries if e.elb_status_code >= 400]

# Count by status code
status_counts = Counter(e.elb_status_code for e in errors)
print(f"Found {len(errors)} errors:")
for status, count in status_counts.most_common():
    print(f"  {status}: {count} occurrences")
""")


def example_s3_integration() -> None:
    """Example: Read logs from S3."""
    print("\n" + "=" * 60)
    print("Example 3: Reading logs from S3")
    print("=" * 60)

    print("\nTo read logs from S3, first install boto3:")
    print("  uv pip install 'libalb[s3]'")
    print("\nSample code:")
    print("""
from libalb.s3_reader import list_log_files, read_log_from_s3
from libalb import parse_access_log

bucket = 'my-alb-logs'
prefix = 'AWSLogs/123456789012/elasticloadbalancing/us-east-1/'

# List available log files
log_files = list_log_files(bucket, prefix)
print(f"Found {len(log_files)} log files")

# Process the most recent log file
if log_files:
    latest = log_files[-1]
    print(f"Processing: {latest}")

    for line in read_log_from_s3(bucket, latest):
        entry = parse_access_log(line)
        # Process each entry...
""")


def example_time_series_analysis() -> None:
    """Example: Time series analysis of request patterns."""
    print("\n" + "=" * 60)
    print("Example 4: Time series analysis")
    print("=" * 60)

    print("\nThis example demonstrates analyzing request patterns over time:")
    print("""
from datetime import datetime, timedelta
from collections import defaultdict
from libalb import parse_access_log_file

# Parse logs
entries = parse_access_log_file('access.log')

# Group by hour
hourly_requests = defaultdict(int)
hourly_errors = defaultdict(int)

for entry in entries:
    # Round to hour
    hour = entry.timestamp.replace(minute=0, second=0, microsecond=0)
    hourly_requests[hour] += 1

    if entry.elb_status_code >= 400:
        hourly_errors[hour] += 1

# Find peak hours
print("Request volume by hour:")
for hour in sorted(hourly_requests.keys()):
    requests = hourly_requests[hour]
    errors = hourly_errors[hour]
    error_rate = (errors / requests * 100) if requests > 0 else 0
    print(f"{hour}: {requests} requests, {errors} errors ({error_rate:.1f}%)")
""")


def main() -> None:
    """Run all examples."""
    print("\n")
    print("╔" + "=" * 58 + "╗")
    print("║" + " " * 15 + "libalb Usage Examples" + " " * 22 + "║")
    print("╚" + "=" * 58 + "╝")

    example_parse_single_line()
    example_analyze_errors()
    example_s3_integration()
    example_time_series_analysis()

    print("\n" + "=" * 60)
    print("For more information, see:")
    print("  - README.md")
    print("  - API documentation in source files")
    print("  - Test files in tests/ for more usage patterns")
    print("=" * 60 + "\n")


if __name__ == "__main__":
    main()
