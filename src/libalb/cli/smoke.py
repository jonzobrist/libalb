"""Compare a small batch of tagged HTTP requests with ALB access logs."""

import argparse
import json
import os
import shutil
import subprocess
import sys
import time
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import urlsplit
from uuid import uuid4


def request(url, tag):
    result = subprocess.run(
        [
            "curl",
            "-q",
            "--globoff",
            "--silent",
            "--show-error",
            "--max-time",
            "10",
            "--user-agent",
            tag,
            "--output",
            os.devnull,
            "--write-out",
            "%{http_code}",
            "--url",
            url,
        ],
        check=True,
        capture_output=True,
        text=True,
    )
    return int(result.stdout)


def observed(folder, resource, start, end, prefix):
    # Run the installed analyzer module to exercise its filters and JSON output.
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "libalb.cli.analyze",
            str(folder),
            "--alb",
            resource,
            "--start",
            start.isoformat(),
            "--end",
            end.isoformat(),
            "--output",
            "json",
        ],
        check=True,
        stdout=subprocess.PIPE,
        text=True,
    )
    return Counter(
        (row["user_agent"], row["elb_status_code"])
        for row in json.loads(result.stdout)
        if row["user_agent"].startswith(prefix)
    )


def run(args, folder, downloader):
    alb = downloader.find_alb(args.alb)
    if not alb or args.alb not in (alb["LoadBalancerName"], alb["LoadBalancerArn"]):
        raise ValueError("Expected an exact ALB name or ARN")
    arn = alb["LoadBalancerArn"]
    resource = arn.partition(":loadbalancer/")[2]
    if not resource.startswith("app/"):
        raise ValueError("Expected an application load balancer")
    config = downloader.get_logging_config(arn)
    if config.get("s3.enabled") != "true" or not config.get("s3.bucket"):
        raise ValueError("Cannot confirm access logging. Check settings and AWS permissions.")

    prefix = f"libalb-{uuid4().hex}-"
    print(f"ALB {arn} | run {prefix}", flush=True)
    start = datetime.now(timezone.utc) - timedelta(seconds=5)
    expected = Counter()
    for index in range(1, args.count + 1):
        if index > 1:
            time.sleep(1)
        tag = f"{prefix}{index}"
        status = request(args.url, tag)
        print(f"{tag} HTTP {status}", flush=True)
        expected[tag, status] += 1
    end = datetime.now(timezone.utc) + timedelta(seconds=5)
    print(f"UTC window {start.isoformat()} to {end.isoformat()}", flush=True)

    deadline = time.monotonic() + args.timeout
    previous = None
    while True:
        stats = downloader.download_logs(alb, start_time=start, decompress=False)
        if stats["failed"]:
            raise RuntimeError("Log download failed")
        actual = observed(folder, resource, start, end, prefix) if stats["total"] else Counter()
        if actual == expected:
            if previous is not None:
                if stats["skipped"] < previous:
                    raise RuntimeError("Repeat download did not skip all prior files")
                if any(code != args.expect for _, code in expected):
                    raise RuntimeError(f"Logs match but expected HTTP {args.expect}")
                print(f"PASS: {args.count} matching requests and {stats['skipped']} files skipped")
                return 0
            previous = stats["total"]
            continue

        if actual - expected or previous is not None or time.monotonic() >= deadline:
            print(f"Missing: {expected - actual}\nUnexpected: {actual - expected}", file=sys.stderr)
            raise RuntimeError("Log mismatch or delivery timeout")
        remaining = max(0, deadline - time.monotonic())
        print(f"Matched {actual.total()}/{args.count}. Waiting for delivery.", flush=True)
        time.sleep(min(args.poll, remaining))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("alb", help="Exact ALB name or ARN")
    parser.add_argument("url", help="Authorized HTTPS endpoint for harmless GETs")
    parser.add_argument("--profile")
    parser.add_argument("--region")
    parser.add_argument("--count", type=int, default=10, help="Requests, 1 to 20 (default 10)")
    parser.add_argument(
        "--expect", type=int, default=200, help="Expected HTTP status (default 200)"
    )
    parser.add_argument(
        "--timeout", type=int, default=900, help="Delivery wait in seconds (default 900)"
    )
    parser.add_argument("--poll", type=int, default=60, help="Seconds between checks (default 60)")
    args = parser.parse_args()
    try:
        url = urlsplit(args.url)
        if url.scheme != "https" or not url.hostname or url.username is not None or url.fragment:
            parser.error("Use HTTPS without embedded credentials or fragments")
        if not 1 <= args.count <= 20 or not 100 <= args.expect <= 599:
            parser.error("Use 1–20 requests and HTTP status 100–599")
        if args.poll < 1 or args.timeout < 0:
            parser.error("Use a positive poll interval and nonnegative timeout")
        if not shutil.which("curl"):
            parser.error("Install curl to send the test requests")
        from libalb.cli.download import LogDownloader

        try:
            from botocore.exceptions import BotoCoreError, ClientError
        except ImportError:
            parser.error("Install libalb[s3] to run this test")

        with TemporaryDirectory(prefix="libalb-") as folder:
            try:
                downloader = LogDownloader(
                    folder, region=args.region, profile=args.profile, workers=2
                )
                return run(args, Path(folder), downloader)
            except (BotoCoreError, ClientError) as exc:
                raise RuntimeError(f"AWS error: {exc}") from exc
    except subprocess.CalledProcessError as exc:
        print(f"{exc.cmd[0]} failed with exit code {exc.returncode}", file=sys.stderr)
    except (ValueError, RuntimeError, OSError) as exc:
        print(f"FAIL: {exc}", file=sys.stderr)
    except KeyboardInterrupt:
        return 130
    return 1


if __name__ == "__main__":
    sys.exit(main())
