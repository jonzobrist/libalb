#!/usr/bin/env python3
"""
ALB Logs Analyzer - Analyze downloaded ALB logs

Features:
- Parse and analyze local log files
- Generate statistics and reports
- Filter by status code, time range, client IP
- Find errors and slow requests
- Top URLs, user agents, clients

Usage:
    alb-logs-analyze <log-directory> [options]

Examples:
    # Analyze all logs
    alb-logs-analyze ./logs

    # Find 5xx errors
    alb-logs-analyze ./logs --status 5xx

    # Show slow requests (>1 second)
    alb-logs-analyze ./logs --slow 1.0

    # Top 10 URLs
    alb-logs-analyze ./logs --top-urls 10

    # Analyze specific time range
    alb-logs-analyze ./logs --start "2024-01-01 10:00" --end "2024-01-01 12:00"
"""

import argparse
import sys
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path
from typing import List, Optional

try:
    from libalb import parse_access_log
    from libalb.access_logs import AccessLogEntry
except ImportError:
    print("Error: libalb library not found. Install with: uv pip install -e .")
    sys.exit(1)


class Colors:
    """ANSI color codes."""
    CYAN = '\033[96m'
    GREEN = '\033[92m'
    YELLOW = '\033[93m'
    RED = '\033[91m'
    BOLD = '\033[1m'
    END = '\033[0m'


class LogAnalyzer:
    """Analyze ALB access logs."""

    def __init__(self, log_dir: str):
        """Initialize analyzer."""
        self.log_dir = Path(log_dir)
        if not self.log_dir.exists():
            print(f"{Colors.RED}Error: Directory not found: {log_dir}{Colors.END}")
            sys.exit(1)

    def find_log_files(self) -> List[Path]:
        """Find all log files in directory."""
        log_files = []

        # Find .log files (recursively)
        log_files.extend(self.log_dir.rglob('*.log'))

        return sorted(log_files)

    def parse_logs(
        self,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None
    ) -> List[AccessLogEntry]:
        """Parse all log files and filter by time range."""
        log_files = self.find_log_files()

        if not log_files:
            print(f"{Colors.YELLOW}No log files found in {self.log_dir}{Colors.END}")
            return []

        print(f"{Colors.CYAN}Found {len(log_files)} log file(s){Colors.END}")
        print(f"{Colors.CYAN}Parsing logs...{Colors.END}")

        entries = []
        parse_errors = 0

        for log_file in log_files:
            try:
                with open(log_file, 'r') as f:
                    for line_num, line in enumerate(f, 1):
                        line = line.strip()
                        if not line:
                            continue

                        try:
                            entry = parse_access_log(line)

                            # Filter by time range
                            if start_time and entry.timestamp < start_time:
                                continue
                            if end_time and entry.timestamp > end_time:
                                continue

                            entries.append(entry)

                        except Exception as e:
                            parse_errors += 1
                            if parse_errors <= 5:  # Show first 5 errors
                                print(f"{Colors.YELLOW}Warning: Failed to parse line {line_num} in {log_file.name}: {e}{Colors.END}")

            except Exception as e:
                print(f"{Colors.RED}Error reading {log_file}: {e}{Colors.END}")

        if parse_errors > 5:
            print(f"{Colors.YELLOW}... and {parse_errors - 5} more parse errors{Colors.END}")

        print(f"{Colors.GREEN}Parsed {len(entries)} log entries{Colors.END}\n")

        return entries

    def summary_stats(self, entries: List[AccessLogEntry]) -> None:
        """Display summary statistics."""
        if not entries:
            return

        print(f"{Colors.BOLD}{Colors.CYAN}=== Summary Statistics ==={Colors.END}\n")

        # Total requests
        print(f"Total Requests: {len(entries)}")

        # Time range
        timestamps = [e.timestamp for e in entries]
        print(f"Time Range: {min(timestamps)} to {max(timestamps)}")

        # Status code distribution
        status_codes = Counter(e.elb_status_code for e in entries)
        print(f"\n{Colors.BOLD}Status Code Distribution:{Colors.END}")

        status_2xx = sum(count for code, count in status_codes.items() if 200 <= code < 300)
        status_3xx = sum(count for code, count in status_codes.items() if 300 <= code < 400)
        status_4xx = sum(count for code, count in status_codes.items() if 400 <= code < 500)
        status_5xx = sum(count for code, count in status_codes.items() if 500 <= code < 600)

        total = len(entries)
        print(f"  2xx: {status_2xx:>6} ({status_2xx / total * 100:>5.1f}%) {Colors.GREEN}✓{Colors.END}")
        print(f"  3xx: {status_3xx:>6} ({status_3xx / total * 100:>5.1f}%)")
        print(f"  4xx: {status_4xx:>6} ({status_4xx / total * 100:>5.1f}%) {Colors.YELLOW if status_4xx > 0 else ''}{Colors.END}")
        print(f"  5xx: {status_5xx:>6} ({status_5xx / total * 100:>5.1f}%) {Colors.RED if status_5xx > 0 else ''}{Colors.END}")

        # Request methods
        methods = Counter(e.request_method for e in entries)
        print(f"\n{Colors.BOLD}Request Methods:{Colors.END}")
        for method, count in methods.most_common(5):
            print(f"  {method}: {count}")

        # Response times
        response_times = [
            e.request_processing_time + e.target_processing_time + e.response_processing_time
            for e in entries
        ]

        print(f"\n{Colors.BOLD}Response Times:{Colors.END}")
        print(f"  Average: {sum(response_times) / len(response_times):.3f}s")
        print(f"  Min: {min(response_times):.3f}s")
        print(f"  Max: {max(response_times):.3f}s")

        # Data transfer
        total_received = sum(e.received_bytes for e in entries)
        total_sent = sum(e.sent_bytes for e in entries)

        print(f"\n{Colors.BOLD}Data Transfer:{Colors.END}")
        print(f"  Received: {total_received / 1024 / 1024:.2f} MB")
        print(f"  Sent: {total_sent / 1024 / 1024:.2f} MB")

        print()

    def find_errors(self, entries: List[AccessLogEntry], limit: int = 20) -> None:
        """Find and display error requests."""
        errors = [e for e in entries if e.elb_status_code >= 400]

        if not errors:
            print(f"{Colors.GREEN}No errors found!{Colors.END}\n")
            return

        print(f"{Colors.BOLD}{Colors.RED}=== Errors ({len(errors)} total) ==={Colors.END}\n")

        # Group by status code
        by_status = defaultdict(list)
        for e in errors:
            by_status[e.elb_status_code].append(e)

        for status_code in sorted(by_status.keys()):
            error_list = by_status[status_code]
            print(f"{Colors.BOLD}{status_code} errors: {len(error_list)}{Colors.END}")

            # Show first few examples
            for e in error_list[:5]:
                print(f"  {e.timestamp} {e.client_ip} {e.request_method} {e.request_url}")

            if len(error_list) > 5:
                print(f"  ... and {len(error_list) - 5} more")
            print()

    def find_slow_requests(
        self,
        entries: List[AccessLogEntry],
        threshold: float = 1.0,
        limit: int = 20
    ) -> None:
        """Find and display slow requests."""
        slow_requests = [
            (e, e.request_processing_time + e.target_processing_time + e.response_processing_time)
            for e in entries
        ]

        slow_requests = [(e, t) for e, t in slow_requests if t >= threshold]
        slow_requests.sort(key=lambda x: x[1], reverse=True)

        if not slow_requests:
            print(f"{Colors.GREEN}No slow requests found (>{threshold}s){Colors.END}\n")
            return

        print(f"{Colors.BOLD}{Colors.YELLOW}=== Slow Requests (>{threshold}s, {len(slow_requests)} total) ==={Colors.END}\n")

        for e, total_time in slow_requests[:limit]:
            print(f"{total_time:>6.3f}s  {e.timestamp}  {e.request_method} {e.request_url}")
            print(f"         Request: {e.request_processing_time:.3f}s, "
                  f"Target: {e.target_processing_time:.3f}s, "
                  f"Response: {e.response_processing_time:.3f}s")

        if len(slow_requests) > limit:
            print(f"\n  ... and {len(slow_requests) - limit} more")

        print()

    def top_urls(self, entries: List[AccessLogEntry], limit: int = 10) -> None:
        """Display top requested URLs."""
        urls = Counter(e.request_url for e in entries)

        print(f"{Colors.BOLD}{Colors.CYAN}=== Top {limit} URLs ==={Colors.END}\n")

        for url, count in urls.most_common(limit):
            percentage = count / len(entries) * 100
            print(f"{count:>6} ({percentage:>5.1f}%)  {url}")

        print()

    def top_clients(self, entries: List[AccessLogEntry], limit: int = 10) -> None:
        """Display top client IPs."""
        clients = Counter(e.client_ip for e in entries)

        print(f"{Colors.BOLD}{Colors.CYAN}=== Top {limit} Client IPs ==={Colors.END}\n")

        for ip, count in clients.most_common(limit):
            percentage = count / len(entries) * 100
            print(f"{count:>6} ({percentage:>5.1f}%)  {ip}")

        print()

    def top_user_agents(self, entries: List[AccessLogEntry], limit: int = 10) -> None:
        """Display top user agents."""
        user_agents = Counter(e.user_agent for e in entries)

        print(f"{Colors.BOLD}{Colors.CYAN}=== Top {limit} User Agents ==={Colors.END}\n")

        for ua, count in user_agents.most_common(limit):
            percentage = count / len(entries) * 100
            # Truncate long user agents
            ua_display = ua if len(ua) < 80 else ua[:77] + "..."
            print(f"{count:>6} ({percentage:>5.1f}%)  {ua_display}")

        print()

    def filter_by_status(
        self,
        entries: List[AccessLogEntry],
        status_filter: str
    ) -> List[AccessLogEntry]:
        """Filter entries by status code."""
        if status_filter.endswith('xx'):
            # Range filter (e.g., 2xx, 4xx, 5xx)
            status_class = int(status_filter[0]) * 100
            return [e for e in entries if status_class <= e.elb_status_code < status_class + 100]
        else:
            # Exact match
            status_code = int(status_filter)
            return [e for e in entries if e.elb_status_code == status_code]


def parse_datetime(date_str: str) -> datetime:
    """Parse datetime string."""
    formats = [
        '%Y-%m-%d',
        '%Y-%m-%d %H:%M',
        '%Y-%m-%dT%H:%M',
        '%Y-%m-%d %H:%M:%S',
        '%Y-%m-%dT%H:%M:%S',
    ]

    for fmt in formats:
        try:
            return datetime.strptime(date_str, fmt)
        except ValueError:
            continue

    raise ValueError(f"Could not parse date: {date_str}")


def main():
    parser = argparse.ArgumentParser(
        description='ALB Logs Analyzer - Analyze access logs',
        formatter_class=argparse.RawDescriptionHelpFormatter
    )

    parser.add_argument('log_dir', help='Directory containing log files')

    # Time filtering
    parser.add_argument('--start', help='Start time (YYYY-MM-DD or YYYY-MM-DD HH:MM)')
    parser.add_argument('--end', help='End time (YYYY-MM-DD or YYYY-MM-DD HH:MM)')

    # Analysis options
    parser.add_argument('--status', help='Filter by status code (e.g., 200, 4xx, 5xx)')
    parser.add_argument('--slow', type=float, help='Show requests slower than N seconds')
    parser.add_argument('--top-urls', type=int, metavar='N', help='Show top N URLs')
    parser.add_argument('--top-clients', type=int, metavar='N', help='Show top N client IPs')
    parser.add_argument('--top-user-agents', type=int, metavar='N', help='Show top N user agents')
    parser.add_argument('--errors', action='store_true', help='Show all errors (4xx, 5xx)')

    args = parser.parse_args()

    # Parse time range
    start_time = None
    end_time = None

    if args.start:
        try:
            start_time = parse_datetime(args.start)
        except ValueError as e:
            print(f"{Colors.RED}Error: {e}{Colors.END}")
            return 1

    if args.end:
        try:
            end_time = parse_datetime(args.end)
        except ValueError as e:
            print(f"{Colors.RED}Error: {e}{Colors.END}")
            return 1

    # Initialize analyzer
    analyzer = LogAnalyzer(args.log_dir)

    # Parse logs
    entries = analyzer.parse_logs(start_time, end_time)

    if not entries:
        return 1

    # Filter by status if specified
    if args.status:
        try:
            entries = analyzer.filter_by_status(entries, args.status)
            print(f"{Colors.CYAN}Filtered to {len(entries)} entries with status {args.status}{Colors.END}\n")
        except ValueError as e:
            print(f"{Colors.RED}Error: {e}{Colors.END}")
            return 1

    # Run analyses based on options
    if not any([args.errors, args.slow, args.top_urls, args.top_clients, args.top_user_agents]):
        # Default: show summary stats
        analyzer.summary_stats(entries)
        analyzer.find_errors(entries)
        analyzer.top_urls(entries)

    else:
        # Show requested analyses
        if args.errors:
            analyzer.find_errors(entries)

        if args.slow is not None:
            analyzer.find_slow_requests(entries, threshold=args.slow)

        if args.top_urls:
            analyzer.top_urls(entries, limit=args.top_urls)

        if args.top_clients:
            analyzer.top_clients(entries, limit=args.top_clients)

        if args.top_user_agents:
            analyzer.top_user_agents(entries, limit=args.top_user_agents)

    return 0


if __name__ == '__main__':
    sys.exit(main())
