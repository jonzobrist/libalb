"""Stream ALB access records into a report or machine-readable export."""

import argparse
import csv
import json
import re
import sys
from collections import Counter
from dataclasses import asdict, fields
from pathlib import Path

from libalb.access_logs import AccessLogEntry
from libalb.incident import duration, parse_datetime, records


def detail(entry):
    target = f"{entry.target_ip or '-'}:{entry.target_port or '-'}"
    return (
        f"{entry.timestamp.isoformat()} ALB={entry.elb_status_code} "
        f"target_status={entry.target_status_code or '-'} target={target} "
        f"{entry.client_ip} {entry.request_method} {entry.request_url} "
        f"request={entry.request_processing_time}s target_time={entry.target_processing_time}s "
        f"response={entry.response_processing_time}s"
    )


def report(entries, args):
    default = not args.summary and not any(
        (args.errors, args.slow is not None, args.top_urls, args.top_clients, args.top_user_agents)
    )
    ranks = {}
    for field, limit in (
        ("request_url", args.top_urls or (10 if default else None)),
        ("client_ip", args.top_clients),
        ("user_agent", args.top_user_agents),
    ):
        if limit:
            ranks[field] = (limit, Counter())
    statuses, methods = Counter(), Counter()
    total = timed = received = sent = errors = 0
    elapsed = maximum = 0.0
    minimum = float("inf")
    first = last = None
    for entry in entries:
        total += 1
        first = min(first, entry.timestamp) if first else entry.timestamp
        last = max(last, entry.timestamp) if last else entry.timestamp
        statuses[entry.elb_status_code, entry.target_status_code] += 1
        method = entry.request_method
        if method not in methods and len(methods) >= 64:
            method = "(other)"
        methods[method] += 1
        received += entry.received_bytes
        sent += entry.sent_bytes
        seconds = duration(entry)
        if seconds is not None:
            timed += 1
            elapsed += seconds
            minimum = min(minimum, seconds)
            maximum = max(maximum, seconds)
        for field, (_, counts) in ranks.items():
            counts[getattr(entry, field)] += 1
        if entry.elb_status_code >= 400:
            errors += 1
        if not args.summary and (
            args.errors
            or args.slow is not None
            or (default and entry.elb_status_code >= 400 and errors <= 20)
        ):
            print(detail(entry))

    print(f"Total Requests: {total}")
    if not total:
        return
    print(f"Time Range: {first} to {last}")
    print(f"Errors: {errors}")
    for (code, target), count in statuses.most_common():
        print(f"ALB={code} target_status={target or '-'}: {count} ({count/total:.1%})")
    print("Methods:", methods.most_common(5))
    print(f"Received: {received} bytes  Sent: {sent} bytes")
    if timed:
        print(f"Average: {elapsed/timed:.3f}s Min: {minimum:.3f}s Max: {maximum:.3f}s")
    print(f"Incomplete timings: {total-timed}")
    for field, (limit, counts) in ranks.items():
        print(f"Top {limit} {field}")
        for value, count in counts.most_common(limit):
            print(f"{count} ({count/total:.1%}) {value}")


def export(entries, fmt):
    if fmt == "csv":
        writer = csv.DictWriter(sys.stdout, fieldnames=[f.name for f in fields(AccessLogEntry)])
        writer.writeheader()
    else:
        print("[", end="")
    for index, entry in enumerate(entries):
        row = asdict(entry)
        for key in ("timestamp", "request_creation_time"):
            row[key] = row[key].isoformat()
        if fmt == "csv":
            writer.writerow(row)
        else:
            if index:
                print(",")
            json.dump(row, sys.stdout, allow_nan=False)
    if fmt == "json":
        print("]")


def main():
    parser = argparse.ArgumentParser(description="Analyze ALB access logs")
    parser.add_argument("log_dir", type=Path)
    for bound in ("start", "end"):
        parser.add_argument(
            "--" + bound, type=parse_datetime, help="Inclusive ISO time (default UTC)"
        )
    parser.add_argument("--alb", help="Exact log resource ID, e.g. app/my-alb/abc123")
    parser.add_argument("--status", type=str.lower, help="ALB code or class, e.g. 502 or 5xx")
    parser.add_argument("--errors", action="store_true")
    parser.add_argument("--slow", type=float, help="Total processing time above N seconds")
    parser.add_argument("--output", choices=["text", "json", "csv"], default="text")
    parser.add_argument(
        "--summary", action="store_true", help="Skip default URL ranking and examples"
    )
    for name in ("urls", "clients", "user-agents"):
        parser.add_argument("--top-" + name, type=int)
    args = parser.parse_args()
    if args.start and args.end and args.start > args.end:
        parser.error("--end precedes --start")
    if args.status and not re.fullmatch("[1-5]([0-9]{2}|xx)", args.status):
        parser.error("Expected a status such as 502 or 5xx")
    if any(
        n is not None and n <= 0 for n in (args.top_urls, args.top_clients, args.top_user_agents)
    ):
        parser.error("Ranking limits must be positive")
    if args.slow is not None and not 0 <= args.slow < float("inf"):
        parser.error("Expected a finite nonnegative threshold")
    if args.output != "text" and any(
        (args.summary, args.top_urls, args.top_clients, args.top_user_agents)
    ):
        parser.error("Rankings and summaries require text output")
    failures = 0

    def warn(message):
        nonlocal failures
        failures += 1
        if failures <= 5:
            print(message, file=sys.stderr)

    def selected():
        for entry in records(args.log_dir, args.start, args.end, warn):
            if args.alb and entry.elb != args.alb:
                continue
            if args.status and not str(entry.elb_status_code).startswith(args.status.rstrip("x")):
                continue
            if args.errors and entry.elb_status_code < 400:
                continue
            if args.slow is not None:
                seconds = duration(entry)
                if seconds is None or seconds <= args.slow:
                    continue
            yield entry

    if args.output == "text":
        report(selected(), args)
    else:
        export(selected(), args.output)
    if failures:
        print(f"Incomplete report: {failures} input errors", file=sys.stderr)
    return int(bool(failures))


if __name__ == "__main__":
    sys.exit(main())
