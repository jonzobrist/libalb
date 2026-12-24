# libalb status and roadmap

The [project goals](README.md#project-goals) prioritize troubleshooting an
ALB incident from the command line. See the [step-by-step plan](PLAN.md).

## Alpha status

- `alb-logs-manager list` and `alb-logs-download` select the exact ALB access
  filename under its configured prefix. Time bounds use S3 modification time.
  Listing still scans the regional prefix. Use a dedicated download directory.
- `alb-logs-analyze` streams plain and gzip access logs. It filters by the
  log timestamp (not request creation time), ALB resource ID, status and
  total measured processing time. It reports paired statuses and phase
  timings. JSON and CSV contain matching records.
- A missing target response does not identify the cause of a failure.
  Unknown phase durations are excluded from totals and slow matches.
- Connection and health parsing remain unimplemented pending a concrete use case.
  The Python S3 reader still loads an entire object. Streaming applies to
  local CLI analysis and downloader decompression.

## Verification

Run `uv sync --frozen --extra dev --extra s3` and `.venv/bin/pytest -q`.
The local Python 3.13 run passed 13 tests. Coverage was 48% in the parent
process, excluding subprocess CLI execution. Tests use simulated S3 pages,
downloads and failures. Live AWS access, policy changes and service retry
behavior have not been verified.

Run `.venv/bin/python -m tests.benchmark_summary` on Linux. With unique
URLs, cumulative child peak RSS was 27,744 KiB at both 1,000 and 100,000
records in one local run. This measures the process high-water mark.
Exact rankings, including the default top URLs, need memory proportional
to distinct values. Use `--summary` alone to avoid those counters.

## Delivery plan

Follow [PLAN.md](PLAN.md) for completed steps and release checks.
