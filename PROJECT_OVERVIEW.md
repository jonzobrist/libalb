# libalb status and roadmap

The [project goals](README.md#project-goals) prioritize one workflow. Given
an ALB and an incident window, find the relevant access logs and explain
the failures and latency visible in them. The CLI is the primary interface.
AWS configuration commands support log collection.

## Alpha status

Reviewed revision `7a221bb` with Python 3.13.15. These findings describe
the code before the documentation update. No live AWS calls were tested.

| Component | Available today | Limitations |
| --- | --- | --- |
| `alb-logs-analyze` | Recursively reads local `.log` files and reports status codes, errors, slow requests, URLs, clients and user agents. | Time filters can discard valid records. Ignores `.log.gz` and retains matching entries in memory. |
| `alb-logs-download` | Looks up logging settings, downloads in parallel, tracks previous downloads and decompresses by default. | Selects by S3 modification time and account/region prefix. Other ALBs can match and late deliveries can be missed. |
| `alb-logs-manager` | Finds ALBs, inspects and changes logging settings, audits configuration, lists objects and manages bucket policies. | Only command help was exercised. Changes to AWS resources have no automated CLI coverage. |
| Python library | Typed access records, local parsing and optional S3 reading. | S3 reads a whole object into memory. Connection and health parsers raise `NotImplementedError`. |

### Verification

Run `uv sync --frozen --extra dev --extra s3` followed by
`.venv/bin/pytest -q`. All seven tests passed with 13% statement coverage.
The suite covers no CLI statements and has no integration test cases.
All three installed commands displayed help.

For a local smoke test, change the fixture's status pair from `200 200`
to `502 -` in a temporary copy of the sample access line. Save it as
`logs/sample.log` in an otherwise empty directory.

- `alb-logs-analyze logs --status 5xx` reported the 502.
- Adding `--start 2018-07-02` dropped that same day's request. The CLI
  compares a timezone-naive boundary with a timezone-aware timestamp
  and reports the comparison failure as a parse error.
- Compressing the only file with gzip produced “No log files found”.

## Delivery plan

### 1. Make incident selection trustworthy

First add a failing CLI regression test for the dropped request. Normalize
time boundaries to UTC, document inclusivity and test both boundaries.
Keep malformed lines distinct from filter failures. Report unreadable
input and distinguish it from a valid search with zero matches.

Scope downloads to the requested ALB and access log type. Separate S3
delivery time from request time and document how to include late files.
Use stubbed AWS responses for pagination, shared prefixes and retries.

**Done when** a fixture with two ALBs, late delivery and out-of-window
requests yields exactly the expected requests for one ALB and window.

### 2. Explain failures and latency

Show ALB and target status together, including absent target responses.
Break down slow requests by processing phase and affected target.
Use the same library logic for summaries and filtered detail.

**Done when** a mixed fixture distinguishes a target 500 from a 502 with
no target status and identifies the slow phase without guessing a cause.

### 3. Handle large investigations

Stream plain and gzip files through the same parser. Bound memory for
summaries and document the cost of high-cardinality rankings. Add JSON
and CSV output with diagnostics separate from data.

**Done when** plain and compressed fixtures produce equivalent reports,
exports round-trip through standard readers, and a repeatable benchmark
records peak memory as input grows.

### 4. Expand only for demonstrated troubleshooting needs

Prioritize TLS connection or target health parsing based on incidents
that access logs cannot explain. Require representative fixtures and an
end-to-end CLI example for each new format. Revisit Parquet and pandas
if downstream workflows need them.

Before release, test the installed commands in CI, exercise AWS operations
with mocks, verify package metadata and check examples against CLI help.
