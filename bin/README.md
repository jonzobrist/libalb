# ALB Logs CLI Tools

Command-line tools for managing and analyzing AWS Application Load Balancer logs.

## Tools

### 1. `alb-logs-manager` - Configuration and Log Management

Manage ALB logging configuration, audit settings, and browse available logs.

**Features:**
- Find ALBs by name, ARN, FQDN, or DNS
- View and manage logging configuration
- Enable/disable logging with S3 bucket configuration
- Audit bucket policies and logging setup
- List available log files by time range
- Generate bucket policy templates

**Usage:**

```bash
# Find an ALB
alb-logs-manager find my-alb-name
alb-logs-manager find arn:aws:elasticloadbalancing:...
alb-logs-manager find my-alb-1234567890.us-east-1.elb.amazonaws.com

# Show logging configuration
alb-logs-manager config show my-alb

# Enable logging
alb-logs-manager config enable my-alb my-logs-bucket --prefix alb-logs

# Disable logging
alb-logs-manager config disable my-alb

# Audit logging setup
alb-logs-manager audit my-alb

# List available log files
alb-logs-manager list my-alb
alb-logs-manager list my-alb --start "2024-01-01" --end "2024-01-02"
alb-logs-manager list my-alb --start "2024-01-01 10:00" --end "2024-01-01 12:00"

# Show bucket policy template
alb-logs-manager bucket-policy my-logs-bucket
```

**Options:**
- `--region REGION` - AWS region
- `--profile PROFILE` - AWS profile name

---

### 2. `alb-logs-download` - Smart Log Downloader

Download ALB logs with intelligent deduplication and parallel downloads.

**Features:**
- Smart deduplication (skip already downloaded files)
- Time range filtering to the minute
- Parallel downloads for speed
- Automatic file organization by date
- Optional decompression of .gz files
- Resume support
- Progress tracking

**Usage:**

```bash
# Download last 24 hours
alb-logs-download my-alb --last 24h

# Download last 7 days
alb-logs-download my-alb --last 7d

# Download specific time range
alb-logs-download my-alb --start "2024-01-01" --end "2024-01-02"
alb-logs-download my-alb --start "2024-01-01 10:00" --end "2024-01-01 12:00"

# Download to specific directory
alb-logs-download my-alb --output ./my-logs --last 1d

# Keep files compressed
alb-logs-download my-alb --last 1d --keep-compressed

# Use more parallel workers
alb-logs-download my-alb --last 7d --workers 10
```

**Time Duration Formats:**
- `30m` - 30 minutes
- `24h` - 24 hours
- `7d` - 7 days
- `4w` - 4 weeks

**Options:**
- `--output DIR, -o DIR` - Output directory (default: ./logs)
- `--last DURATION` - Download last N time (e.g., 24h, 7d)
- `--start TIME` - Start time
- `--end TIME` - End time
- `--workers N` - Number of parallel workers (default: 5)
- `--keep-compressed` - Don't decompress .gz files
- `--region REGION` - AWS region
- `--profile PROFILE` - AWS profile name

---

### 3. `alb-logs-analyze` - Log Analyzer

Analyze downloaded ALB logs and generate insights.

**Features:**
- Parse and analyze local log files
- Summary statistics (status codes, methods, response times)
- Find errors (4xx, 5xx)
- Identify slow requests
- Top URLs, clients, and user agents
- Time range filtering
- Status code filtering

**Usage:**

```bash
# Analyze all logs (shows summary + errors + top URLs)
alb-logs-analyze ./logs

# Find 5xx errors
alb-logs-analyze ./logs --status 5xx

# Find 4xx errors
alb-logs-analyze ./logs --status 4xx

# Find specific status code
alb-logs-analyze ./logs --status 404

# Show slow requests (>1 second)
alb-logs-analyze ./logs --slow 1.0

# Show very slow requests (>5 seconds)
alb-logs-analyze ./logs --slow 5.0

# Top 20 URLs
alb-logs-analyze ./logs --top-urls 20

# Top 10 client IPs
alb-logs-analyze ./logs --top-clients 10

# Top 10 user agents
alb-logs-analyze ./logs --top-user-agents 10

# Show only errors
alb-logs-analyze ./logs --errors

# Analyze specific time range
alb-logs-analyze ./logs --start "2024-01-01 10:00" --end "2024-01-01 12:00"

# Combine filters
alb-logs-analyze ./logs --status 5xx --slow 1.0 --start "2024-01-01"
```

**Options:**
- `--start TIME` - Start time filter
- `--end TIME` - End time filter
- `--status CODE` - Filter by status (e.g., 200, 4xx, 5xx)
- `--slow SECONDS` - Show requests slower than N seconds
- `--top-urls N` - Show top N URLs
- `--top-clients N` - Show top N client IPs
- `--top-user-agents N` - Show top N user agents
- `--errors` - Show all errors (4xx, 5xx)

---

## Complete Workflow Example

```bash
# 1. Find your ALB and check logging status
alb-logs-manager find my-alb

# 2. Enable logging if not already enabled
alb-logs-manager config enable my-alb my-logs-bucket --prefix alb-logs

# 3. Audit the configuration
alb-logs-manager audit my-alb

# 4. Download recent logs
alb-logs-download my-alb --last 24h --output ./logs

# 5. Analyze the logs
alb-logs-analyze ./logs

# 6. Find specific issues
alb-logs-analyze ./logs --status 5xx
alb-logs-analyze ./logs --slow 2.0
alb-logs-analyze ./logs --top-urls 20
```

## Installation

These scripts are included with the libalb package. After installing libalb:

```bash
# Install libalb with S3 support
uv pip install -e ".[dev,s3]"

# The scripts are in the bin/ directory
ls bin/

# Make them executable
chmod +x bin/*

# Add to your PATH (optional)
export PATH="$PATH:$(pwd)/bin"
```

## AWS Credentials

All tools require AWS credentials. Configure them using:

```bash
# Configure default credentials
aws configure

# Or use environment variables
export AWS_ACCESS_KEY_ID=...
export AWS_SECRET_ACCESS_KEY=...
export AWS_DEFAULT_REGION=us-east-1

# Or use profiles
alb-logs-manager --profile my-profile find my-alb
```

## Requirements

- Python 3.10+
- boto3 (AWS SDK)
- libalb library
- AWS credentials with appropriate permissions

**Required AWS Permissions:**

For `alb-logs-manager`:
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
        "s3:ListBucket"
      ],
      "Resource": "*"
    }
  ]
}
```

For `alb-logs-download`:
```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": [
        "elasticloadbalancing:DescribeLoadBalancers",
        "elasticloadbalancing:DescribeLoadBalancerAttributes",
        "s3:ListBucket",
        "s3:GetObject"
      ],
      "Resource": "*"
    }
  ]
}
```

For `alb-logs-analyze`:
- No AWS permissions required (works with local files)

## Tips

1. **Use time ranges wisely** - ALB generates many logs. Use `--start` and `--end` to limit downloads.

2. **Parallel downloads** - Increase `--workers` for faster downloads:
   ```bash
   alb-logs-download my-alb --last 7d --workers 20
   ```

3. **Organize by ALB** - Use different output directories for each ALB:
   ```bash
   alb-logs-download my-frontend-alb --output ./logs/frontend
   alb-logs-download my-backend-alb --output ./logs/backend
   ```

4. **Incremental downloads** - Run the same download command multiple times. Already downloaded files are automatically skipped.

5. **Analyze while downloading** - You can analyze logs while downloads are in progress:
   ```bash
   # Terminal 1
   alb-logs-download my-alb --last 7d

   # Terminal 2
   alb-logs-analyze ./logs
   ```

6. **Find patterns** - Combine analysis options:
   ```bash
   # Find slow 5xx errors
   alb-logs-analyze ./logs --status 5xx --slow 1.0
   ```

## Troubleshooting

**"ALB not found"**
- Check ALB name/ARN
- Verify AWS region (use `--region`)
- Ensure AWS credentials are configured

**"Logging is not enabled"**
- Enable logging: `alb-logs-manager config enable my-alb bucket-name`

**"No log files found"**
- Check if logging is enabled
- Verify logs exist in S3 bucket
- Check time range filters

**"Permission denied"**
- Verify IAM permissions
- Check S3 bucket policy
- Use `alb-logs-manager audit` to diagnose

**"Parse errors"**
- Some log lines may have unexpected formats
- First 5 errors are shown, rest are suppressed
- Check AWS documentation for log format changes

## Examples

See the `examples/` directory for more detailed usage examples and scripts.
