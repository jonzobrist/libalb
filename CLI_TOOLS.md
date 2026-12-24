# ALB Logs CLI Tools - Complete Guide

## Overview

The libalb package includes four command-line tools for managing and analyzing AWS Application Load Balancer logs:

1. **alb-logs-manager** - Configuration and log discovery
2. **alb-logs-download** - Smart downloading with deduplication
3. **alb-logs-analyze** - Local log analysis and insights
4. **alb-logs-smoke** - [Check a single ALB with tagged requests](SINGLE_ALB_TEST.md)

## Installation

After installing libalb, the scripts will be available in your PATH:

```bash
# Install with S3 support (required for manager and download)
uv pip install -e ".[dev,s3]"

# Verify installation
alb-logs-manager --help
alb-logs-download --help
alb-logs-analyze --help
```

## Quick Start

```bash
# 1. Find and audit your ALB
alb-logs-manager find my-alb
alb-logs-manager audit my-alb

# 2. Enable logging if needed
alb-logs-manager config enable my-alb my-logs-bucket --prefix alb-logs

# 3. Download recent logs
alb-logs-download my-alb --last 24h

# 4. Analyze them
alb-logs-analyze ./logs
```

## Tool 1: alb-logs-manager

### Purpose
Manage ALB logging configuration, audit setup, and browse available log files in S3.

### Key Features
- Find ALBs by multiple identifier types
- View/modify logging configuration
- Audit bucket policies
- List available log files
- Generate policy templates

### Commands

#### Find an ALB
```bash
# By name
alb-logs-manager find my-alb-name

# By ARN
alb-logs-manager find arn:aws:elasticloadbalancing:us-east-1:123456789012:loadbalancer/app/my-alb/1234567890abcdef

# By DNS/FQDN
alb-logs-manager find my-alb-1234567890.us-east-1.elb.amazonaws.com
```

#### View Logging Configuration
```bash
alb-logs-manager config show my-alb
```

Output:
```
ALB Found:
  Name: my-alb
  ARN: arn:aws:elasticloadbalancing:...
  DNS: my-alb-1234567890.us-east-1.elb.amazonaws.com
  Type: application
  Scheme: internet-facing
  State: active

Logging Configuration:
  Status: ENABLED ✓
  S3 Bucket: my-logs-bucket
  Prefix: alb-logs/
```

#### Enable Logging
```bash
# Basic
alb-logs-manager config enable my-alb my-logs-bucket

# With prefix
alb-logs-manager config enable my-alb my-logs-bucket --prefix alb-logs/production
```

#### Disable Logging
```bash
alb-logs-manager config disable my-alb
```

#### Audit Configuration
```bash
alb-logs-manager audit my-alb
```

This checks:
- ✓ Logging enabled
- ✓ S3 bucket exists and is accessible
- ✓ Bucket policy allows ALB log delivery
- ✓ Prefix configuration

#### List Log Files
```bash
# List all files
alb-logs-manager list my-alb

# List files in date range
alb-logs-manager list my-alb --start "2024-01-01" --end "2024-01-02"

# List files in time range (to the minute)
alb-logs-manager list my-alb --start "2024-01-01 10:00" --end "2024-01-01 12:00"
```

#### Generate Bucket Policy
```bash
alb-logs-manager bucket-policy my-logs-bucket
```

This generates a ready-to-use S3 bucket policy with the correct ELB service account for your region.

### Global Options
```bash
--region REGION    # AWS region (default: from AWS config)
--profile PROFILE  # AWS profile name
```

---

## Tool 2: alb-logs-download

### Purpose
Download ALB logs from S3 with intelligent deduplication and parallel processing.

### Key Features
- **Smart deduplication** - Automatically skips already-downloaded files
- **Time range filtering** - Download only what you need (to the minute)
- **Parallel downloads** - Fast downloads with configurable workers
- **Automatic organization** - Files organized by date
- **Resume support** - Re-run same command, only new files download
- **Decompression** - Optionally decompress .gz files

### Usage

#### Download Recent Logs
```bash
# Last 24 hours
alb-logs-download my-alb --last 24h

# Last 7 days
alb-logs-download my-alb --last 7d

# Last 30 minutes
alb-logs-download my-alb --last 30m

# Last 4 weeks
alb-logs-download my-alb --last 4w
```

#### Download Specific Time Range
```bash
# Full day
alb-logs-download my-alb --start "2024-01-01" --end "2024-01-02"

# Specific hours
alb-logs-download my-alb --start "2024-01-01 10:00" --end "2024-01-01 12:00"

# Since specific time until now
alb-logs-download my-alb --start "2024-01-01 10:00"
```

#### Custom Output Directory
```bash
alb-logs-download my-alb --last 24h --output ./my-logs
alb-logs-download my-alb --last 7d -o /data/alb-logs
```

#### Performance Tuning
```bash
# Use more workers for faster downloads
alb-logs-download my-alb --last 7d --workers 20

# Keep files compressed (faster, saves space)
alb-logs-download my-alb --last 7d --keep-compressed
```

### How Deduplication Works

The tool tracks downloaded files using metadata:
- Stores S3 ETag and file size
- Checks local file integrity
- Skips download if file is unchanged
- Metadata stored in `.metadata/` directory

This means you can safely run the same download command multiple times!

### Directory Structure

Downloaded logs are organized by date:
```
logs/
├── .metadata/           # Tracking metadata (don't delete!)
├── 2024/
│   ├── 01/
│   │   ├── 01/
│   │   │   ├── log-file-1.log
│   │   │   └── log-file-2.log
│   │   └── 02/
│   │       └── log-file-3.log
```

### Options
```bash
--output DIR, -o DIR     # Output directory (default: ./logs)
--last DURATION          # Download last N time (30m, 24h, 7d, 4w)
--start TIME             # Start time (YYYY-MM-DD or YYYY-MM-DD HH:MM)
--end TIME               # End time
--workers N              # Parallel workers (default: 5)
--keep-compressed        # Don't decompress .gz files
--region REGION          # AWS region
--profile PROFILE        # AWS profile
```

---

## Tool 3: alb-logs-analyze

### Purpose
Analyze downloaded ALB logs and generate insights.

### Key Features
- Parse logs using the libalb library
- Generate summary statistics
- Find errors (4xx, 5xx)
- Identify slow requests
- Top URLs, clients, user agents
- Time-based filtering
- Status code filtering

### Usage

#### Basic Analysis
```bash
# Default: shows summary + errors + top URLs
alb-logs-analyze ./logs
```

Output includes:
- Total requests
- Time range
- Paired ALB and target status counts
- Request methods
- Response time statistics
- Data transfer totals
- Error details
- Top requested URLs

#### Find Errors
```bash
# All errors
alb-logs-analyze ./logs --errors

# Only 5xx errors
alb-logs-analyze ./logs --status 5xx

# Only 4xx errors
alb-logs-analyze ./logs --status 4xx

# Specific status code
alb-logs-analyze ./logs --status 404
alb-logs-analyze ./logs --status 503
```

#### Find Slow Requests
```bash
# Requests slower than 1 second
alb-logs-analyze ./logs --slow 1.0

# Very slow requests (>5 seconds)
alb-logs-analyze ./logs --slow 5.0

# Slow 5xx errors
alb-logs-analyze ./logs --status 5xx --slow 1.0
```

#### Top Resources
```bash
# Top 10 URLs (default)
alb-logs-analyze ./logs --top-urls 10

# Top 20 URLs
alb-logs-analyze ./logs --top-urls 20

# Top client IPs
alb-logs-analyze ./logs --top-clients 10

# Top user agents
alb-logs-analyze ./logs --top-user-agents 10

# Combine them all
alb-logs-analyze ./logs --top-urls 20 --top-clients 10 --top-user-agents 10
```

#### Time Range Filtering
```bash
# Analyze specific day
alb-logs-analyze ./logs --start "2024-01-01" --end "2024-01-02"

# Analyze specific hours
alb-logs-analyze ./logs --start "2024-01-01 10:00" --end "2024-01-01 12:00"

# Combined with status filter
alb-logs-analyze ./logs --start "2024-01-01 10:00" --status 5xx
```

### Options
```bash
--start TIME             # Start time filter
--end TIME               # End time filter
--status CODE            # Filter by status (200, 4xx, 5xx)
--slow SECONDS           # Show requests slower than N seconds
--top-urls N             # Show top N URLs
--top-clients N          # Show top N client IPs
--top-user-agents N      # Show top N user agents
--errors                 # Show all errors (4xx, 5xx)
```

---

## Complete Workflows

### Workflow 1: Enable Logging and Download
```bash
# 1. Check current status
alb-logs-manager find my-alb

# 2. Enable logging if needed
alb-logs-manager config enable my-alb my-logs-bucket --prefix alb-logs

# 3. Verify setup
alb-logs-manager audit my-alb

# 4. Download logs
alb-logs-download my-alb --last 24h

# 5. Analyze
alb-logs-analyze ./logs
```

### Incident selection

Use a fresh directory for each investigation. Listing and download bounds
apply to S3 modification time. Extend the download end for delayed delivery
and repeat later with a wider window if necessary. No fixed buffer guarantees
completeness. Analysis uses the access record timestamp. Both boundaries
are inclusive. Times without an offset are UTC and dates mean midnight.

```bash
alb-logs-download my-alb --start "2024-01-15 10:00" --end "2024-01-15 12:00" \
  --keep-compressed --output ./incident-logs
alb-logs-analyze ./incident-logs --start "2024-01-15 10:00" --end "2024-01-15 11:00" \
  --status 5xx --errors
alb-logs-analyze ./incident-logs --slow 2 --output json > slow.json
alb-logs-analyze ./incident-logs --errors --output csv > errors.csv
alb-logs-analyze ./incident-logs --summary
```

Repeat the analysis bounds on exports to restrict them to the same hour.
For mixed directories add `--alb app/my-alb/abc123` with the actual resource
ID. Plain and gzip copies of the same file will both be counted.

Filters combine by intersection. Slow means the sum of all three measured
phases exceeds the threshold in seconds. Negative values indicate missing
measurements. A dash for target status means no status was recorded.
Default text shows up to 20 error examples. Use `--errors` for all errors.
Summary alone skips examples and exact URL rankings. Explicit rankings
consume memory per distinct value. JSON arrays and CSV rows contain full
records and may include sensitive client and URL data.

Exit 0 includes valid empty matches. Exit 1 means missing or damaged input
or malformed records. Inspect stderr before relying on partial output.
Invalid arguments exit 2.

### Workflow 3: Capacity Planning
```bash
# Download a week of logs
alb-logs-download my-alb --last 7d --output ./week-logs

# Analyze traffic patterns
alb-logs-analyze ./week-logs --top-urls 50 > top-urls.txt
alb-logs-analyze ./week-logs --top-clients 100 > top-clients.txt

# Find peak load times (analyze by day)
for day in {01..07}; do
  echo "=== 2024-01-$day ==="
  alb-logs-analyze ./week-logs \
    --start "2024-01-$day 00:00" \
    --end "2024-01-$day 23:59"
done
```

---

## AWS Permissions

### For alb-logs-manager and alb-logs-download

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": [
        "elasticloadbalancing:DescribeLoadBalancers",
        "elasticloadbalancing:DescribeLoadBalancerAttributes",
        "elasticloadbalancing:ModifyLoadBalancerAttributes",
        "s3:GetBucketPolicy",
        "s3:HeadBucket",
        "s3:ListBucket",
        "s3:GetObject"
      ],
      "Resource": "*"
    }
  ]
}
```

### For alb-logs-analyze

No AWS permissions required - works with local files.

---

## Troubleshooting

### "ALB not found"
**Cause**: ALB doesn't exist or wrong region
**Solution**:
```bash
# Check region
alb-logs-manager --region us-west-2 find my-alb

# List all ALBs in region (using AWS CLI)
aws elbv2 describe-load-balancers --region us-west-2
```

### "Logging is not enabled"
**Solution**:
```bash
# Enable logging
alb-logs-manager config enable my-alb my-bucket --prefix logs
```

### "No log files found"
**Causes**:
1. Logging just enabled (wait 5-10 minutes for first logs)
2. No traffic to ALB
3. Wrong time range

**Solution**:
```bash
# Check what's in the bucket
alb-logs-manager list my-alb

# Try wider time range
alb-logs-download my-alb --last 7d
```

### "Permission denied" / "Access denied"
**Cause**: Missing IAM permissions or bucket policy

**Solution**:
```bash
# 1. Check IAM permissions (see AWS Permissions section)

# 2. Audit configuration
alb-logs-manager audit my-alb

# 3. Update bucket policy
alb-logs-manager bucket-policy my-bucket > policy.json
aws s3api put-bucket-policy --bucket my-bucket --policy file://policy.json
```

### "Parse errors" in analyze
**Cause**: Log format changed or corrupted files

**Solution**:
- First 5 errors are shown for debugging
- Rest are suppressed to avoid spam
- Check if AWS updated log format
- Verify files aren't corrupted

### Downloads are slow
**Solution**:
```bash
# Increase parallel workers
alb-logs-download my-alb --last 7d --workers 20

# Keep files compressed
alb-logs-download my-alb --last 7d --keep-compressed
```

---

## Tips and Best Practices

### 1. Use Time Ranges Wisely
ALBs can generate thousands of log files. Always use time ranges:
```bash
# Good - specific time range
alb-logs-download my-alb --last 24h

# Bad - might download too much
alb-logs-download my-alb
```

### 2. Organize Logs by Environment
```bash
alb-logs-download prod-alb --output ./logs/production --last 7d
alb-logs-download staging-alb --output ./logs/staging --last 7d
alb-logs-download dev-alb --output ./logs/dev --last 1d
```

### 3. Incremental Downloads
The download tool remembers what's been downloaded:
```bash
# Run daily - only downloads new files
alb-logs-download my-alb --last 24h

# Metadata in .metadata/ directory tracks this
# Don't delete .metadata/ or files will re-download!
```

### 4. Analyze While Downloading
```bash
# Terminal 1: Download
alb-logs-download my-alb --last 7d

# Terminal 2: Analyze as files arrive
watch -n 30 "alb-logs-analyze ./logs"
```

### 5. Script It
Create wrapper scripts for common tasks:
```bash
#!/bin/bash
# analyze-errors.sh

ALB=$1
OUTPUT_DIR=${2:-./logs}

echo "Downloading last 24h for $ALB..."
alb-logs-download $ALB --last 24h --output $OUTPUT_DIR

echo -e "\n=== 5xx Errors ==="
alb-logs-analyze $OUTPUT_DIR --status 5xx

echo -e "\n=== 4xx Errors ==="
alb-logs-analyze $OUTPUT_DIR --status 4xx

echo -e "\n=== Slow Requests ==="
alb-logs-analyze $OUTPUT_DIR --slow 2.0
```

### 6. Automate with Cron
```cron
# Download logs daily at 1 AM
0 1 * * * cd /data/alb-logs && alb-logs-download my-alb --last 24h

# Weekly analysis report
0 2 * * 1 cd /data/alb-logs && alb-logs-analyze ./logs > weekly-report.txt
```

---

## Advanced Usage

### Combine with Other Tools

#### With jq for JSON processing
```bash
alb-logs-analyze ./logs --output json | jq '.[].request_url'
```

#### With awk for custom analysis
```bash
# Extract just URLs from logs
find ./logs -name "*.log" -exec awk -F'"' '{print $2}' {} \; | sort | uniq -c
```

#### With CloudWatch Logs Insights
```bash
# Download, analyze locally, then compare with CloudWatch
alb-logs-analyze ./logs --status 5xx
# Then check CloudWatch for same time period
```

---

## See Also

- Main README: `README.md`
- Library documentation: `CLAUDE_CODE_GUIDE.md`
- Setup guide: `QUICKSTART.md`
- uv guide: `UV_GUIDE.md`
- Example scripts: `examples/`
- Bin directory README: `bin/README.md`
