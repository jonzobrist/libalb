# Incident troubleshooting checklist

## Implemented and tested locally

1. **Reproduce the lost request.** Run the date-only regression against a UTC log.
   Normalize offsets and verify inclusive equal boundaries and reversed windows.
2. **Select one ALB.** Match the complete access key identifier. Test two
   paginated ALBs, a connection file, late delivery and a repeat download.
   Check SDK retry configuration and surface a failed listing.
3. **Read the selected files.** Stream plain and gzip records. Test empty
   matches, malformed lines and damaged archives separately.
4. **Investigate failures.** Show ALB and target status together, retain
   missing responses and show request, target and response times.
   Test a target 500, a 502 without a target status and missing timings.
5. **Export and scale.** Round-trip JSON and CSV through standard readers.
   Compare gzip and plain output and benchmark summary memory with unique URLs.
6. **Package the commands.** Keep checkout wrappers and installed entry points
   on one implementation. Build the wheel and add CI for Python 3.9 and 3.13.

## Release checks and later work

7. Confirm hosted CI results. In a designated AWS test account, compare
   manager listing and download results with known S3 objects, including
   late delivery and an interrupted transfer. Test configuration changes
   separately on a disposable ALB and restore its original settings.
8. The lockfile refresh updates Black, pytest, Pygments and urllib3. Python
   3.9 retains older Black, pytest and urllib3 releases. Decide whether to retire
   3.9 or maintain backports before release.
9. Add TLS or health parsing only when an incident requires it. Obtain
   representative sanitized fixtures and define the question a new CLI
   report must answer. Reconsider Parquet or pandas on downstream demand.
