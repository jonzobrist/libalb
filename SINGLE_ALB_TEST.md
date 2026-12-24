# Test one ALB with ten requests

## Automated check

Use an authorized, read-only HTTPS route that goes directly through the chosen ALB.
Confirm the AWS profile, region and URL first. The command cannot verify DNS routing.
Install curl and uv, then run from the checkout.

```bash
uv sync --locked --extra s3
.venv/bin/alb-logs-smoke my-test-alb https://staging.example.com/health \
  --profile staging --region us-west-2
```

Supply an exact name or ARN. The profile needs the read permissions listed below.
The utility checks logging, sends ten tagged GETs one second apart without
following redirects, and expects HTTP 200. Each request has a ten-second limit.
For a known missing route, use its URL with `--count 3 --expect 404`.

The first S3 check is immediate. Defaults are `--poll 60 --timeout 900` in
seconds after traffic completes. These control waiting, excluding time needed
to finish a scan. Each poll lists the regional prefix and can incur AWS costs.
The analyzer filters by ALB and test times with five seconds of clock tolerance.
It compares each tagged status and repeats the download to verify prior files
are skipped. Untagged traffic is ignored during comparison.

A PASS and exit 0 require exact matches and the expected status. A nonzero
exit can indicate connectivity, AWS permissions, partial parsing, delayed
delivery, missing or duplicate requests, or unexpected status codes. Save
the printed run identifier and timestamps for diagnosis. Temporary local logs
are removed on normal exit and handled failures. No ALB settings or S3 objects
are changed. Use the manual steps below to inspect raw records.

## Manual alternative

Use this Bash walkthrough to check retrieval, parsing, status codes and repeat
downloads. It sends ten sequential GETs a second apart. It measures correctness,
not throughput. No infrastructure changes or load generator are needed.

## 1. Choose the ALB

Use an authorized test endpoint that accepts harmless GETs and routes directly
through the ALB. Use its normal HTTPS hostname so TLS and host rules work.
Choose a known 200 route. Avoid caches, redirects and credentials in URLs.
Use a small S3 prefix because the tools scan the regional prefix before
filtering by modification time. Run all blocks in the same Bash session.

Install uv, AWS CLI, curl and jq. Use an AWS profile with read access to
describe the ALB and its attributes, list its log bucket and get log objects.
From the project root, replace the four example values below.

```bash
uv sync --locked --extra s3
source .venv/bin/activate
export AWS_PROFILE=staging AWS_DEFAULT_REGION=us-west-2
ALB=my-test-alb
URL=https://staging.example.com/health
aws sts get-caller-identity
ARN=$(aws elbv2 describe-load-balancers --names "$ALB" \
  --query 'LoadBalancers[0].LoadBalancerArn' --output text)
RESOURCE=${ARN#*loadbalancer/}
printf '%s\n' "$RESOURCE"
alb-logs-manager find "$ARN"
alb-logs-manager config show "$ARN"
```

Stop unless the account, region, ALB and bucket are correct, the resource
starts with `app/`, and access logging is enabled. Check that the chosen
hostname actually routes to this ALB.

## 2. Record exactly what the client saw

Each request has a unique user agent. This separates the test from normal
traffic and lets you spot duplicates even when overall totals agree.

```bash
WORK=$(mktemp -d)
RUN="libalb-$(date -u +%Y%m%dT%H%M%SZ)-$$"
START=$(date -u +%Y-%m-%dT%H:%M:%SZ)
echo "$WORK $RUN $START"
for i in {1..10}; do
  tag="$RUN-$i"
  code=$(curl -q -sS --max-time 10 -A "$tag" -o /dev/null -w '%{http_code}' "$URL") || break
  printf '%s\t%s\n' "$tag" "$code" >> "$WORK/client.tsv"
  sleep 1
done
END=$(date -u +%Y-%m-%dT%H:%M:%SZ)
cat "$WORK/client.tsv"
```

Expect ten 200s. If curl fails, correct the connection problem and start a
fresh run. For a second exercise use a known harmless 404 route and expect
404s. Do not disable targets to cause errors.

## 3. Retrieve logs and isolate the request window

Allow about ten minutes for initial delivery. [AWS documents asynchronous,
best-effort delivery](https://docs.aws.amazon.com/elasticloadbalancing/latest/application/load-balancer-access-logs.html).
Keep the download end open to catch files delivered after the test.
Use the original end time only for analysis. Keep the client clock synchronized.

```bash
alb-logs-manager list "$ARN" --start "$START"
alb-logs-download "$ARN" --start "$START" --keep-compressed \
  --workers 2 --output "$WORK/logs"
alb-logs-analyze "$WORK/logs" --alb "$RESOURCE" --start "$START" --end "$END" \
  --output json > "$WORK/records.json"
```

Check each command succeeds before continuing. An incomplete report on
stderr requires investigation even if the JSON parses.

## 4. Compare individual requests

```bash
jq -r --arg prefix "$RUN-" '.[] | select(.user_agent | startswith($prefix)) |
  [.user_agent, .elb_status_code] | @tsv' "$WORK/records.json" > "$WORK/alb.tsv"
wc -l "$WORK/client.tsv" "$WORK/alb.tsv"
diff -u <(LC_ALL=C sort "$WORK/client.tsv") <(LC_ALL=C sort "$WORK/alb.tsv")
```

**Pass** when both files contain ten rows and diff prints nothing. Re-run
steps 3 and 4 without generating new traffic. Existing unchanged downloads
should be skipped and the comparison should still pass. New objects may arrive.

If rows are missing, retry after another delivery interval. Compare the
bucket's objects with the downloaded files. For a specific missing tag,
search the raw logs directly, substituting its request number below.

```bash
find "$WORK/logs" -name '*.log.gz' -exec zgrep -Fl -- "\"$RUN-1\"" {} +
```

A raw match missing from JSON points to parsing or filtering. If there is
no raw match, check routing, object delivery, clock skew and download scope
before blaming the analyzer. Preserve the test times and counts for diagnosis.

For the 404 run, add `--errors --status 404` to the analyzer command and
repeat the diff. Inspect paired statuses with the same filters in text mode.
A target-generated 404 should show target status 404. A listener fixed
response can have no target status.

## 5. Clean up

The temporary directory can contain unrelated client data. Review the path
and remove only this run's local files when done. Leave S3 objects untouched.

```bash
printf 'Test directory: %s\n' "$WORK"
rm -ri -- "${WORK:?}"
```
