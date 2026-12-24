"""Shared incident selection and latency calculations."""

import gzip
import zlib
from datetime import datetime, timezone

from libalb.access_logs import parse_access_log


def parse_datetime(value):
    parsed = datetime.fromisoformat(
        value.removesuffix("Z") + ("+00:00" if value.endswith("Z") else "")
    )
    if parsed.tzinfo is None:
        return parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def access_key(key, arn):
    # Connection and health files have a different filename prefix.
    _, _, resource = arn.partition(":loadbalancer/")
    if not resource.startswith("app/"):
        raise ValueError("Expected an application load balancer ARN")
    region, account = arn.split(":")[3:5]
    prefix = f"{account}_elasticloadbalancing_{region}_{resource.replace('/', '.')}_"
    name = key.rsplit("/", 1)[-1]
    return name.startswith(prefix) and name.endswith((".log", ".log.gz"))


def duration(entry):
    phases = (
        entry.request_processing_time,
        entry.target_processing_time,
        entry.response_processing_time,
    )
    return sum(phases) if min(phases) >= 0 else None


def records(directory, start, end, warn):
    found = False
    for path in directory.rglob("*"):
        if not path.name.endswith((".log", ".log.gz")) or path.is_dir():
            continue
        found = True
        opener = gzip.open if path.suffix == ".gz" else open
        try:
            with opener(path, "rt", encoding="utf-8") as stream:
                for number, line in enumerate(stream, 1):
                    if not line.strip():
                        continue
                    try:
                        entry = parse_access_log(line.strip())
                        if entry.timestamp.tzinfo is None:
                            raise ValueError("Missing timestamp offset")
                    except ValueError as exc:
                        warn(f"{path}:{number}: {exc}")
                        continue
                    if start and entry.timestamp < start:
                        continue
                    if end and entry.timestamp > end:
                        continue
                    yield entry
        except (OSError, EOFError, UnicodeError, zlib.error) as exc:
            warn(f"{path}: {exc}")
    if not found:
        warn(f"No access log files in {directory}")
