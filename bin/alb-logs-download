#!/usr/bin/env python3
"""
ALB Logs Downloader - Smart download of ALB logs with deduplication

Features:
- Download logs by ALB identifier
- Time range filtering (to the minute)
- Smart deduplication (skip already downloaded files)
- Parallel downloads for speed
- Resume support
- Progress tracking

Usage:
    alb-logs-download <alb-identifier> [options]

Examples:
    # Download last 24 hours
    alb-logs-download my-alb --last 24h

    # Download specific time range
    alb-logs-download my-alb --start "2024-01-01 10:00" --end "2024-01-01 12:00"

    # Download to specific directory
    alb-logs-download my-alb --output ./logs --last 1d

    # Download with parallel workers
    alb-logs-download my-alb --last 7d --workers 10
"""

import argparse
import gzip
import hashlib
import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional, List, Dict, Any

try:
    import boto3
    from botocore.exceptions import ClientError, NoCredentialsError
except ImportError:
    print("Error: boto3 is required. Install with: uv pip install 'libalb[s3]'")
    sys.exit(1)


class Colors:
    """ANSI color codes."""
    CYAN = '\033[96m'
    GREEN = '\033[92m'
    YELLOW = '\033[93m'
    RED = '\033[91m'
    BOLD = '\033[1m'
    END = '\033[0m'


class LogDownloader:
    """Download ALB logs with smart deduplication."""

    def __init__(
        self,
        output_dir: str = "./logs",
        region: Optional[str] = None,
        profile: Optional[str] = None,
        workers: int = 5
    ):
        """Initialize the downloader."""
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

        # Create metadata directory for tracking downloads
        self.metadata_dir = self.output_dir / ".metadata"
        self.metadata_dir.mkdir(exist_ok=True)

        self.workers = workers

        # Initialize AWS clients
        session_kwargs = {}
        if profile:
            session_kwargs['profile_name'] = profile
        if region:
            session_kwargs['region_name'] = region

        try:
            self.session = boto3.Session(**session_kwargs)
            self.elbv2_client = self.session.client('elbv2')
            self.s3_client = self.session.client('s3')
            self.sts_client = self.session.client('sts')

            self.account_id = self.sts_client.get_caller_identity()['Account']
            self.region = self.session.region_name or 'us-east-1'

        except NoCredentialsError:
            print(f"{Colors.RED}Error: AWS credentials not found.{Colors.END}")
            sys.exit(1)

    def find_alb(self, identifier: str) -> Optional[Dict[str, Any]]:
        """Find ALB by identifier."""
        try:
            # Try as ARN
            if identifier.startswith('arn:'):
                response = self.elbv2_client.describe_load_balancers(
                    LoadBalancerArns=[identifier]
                )
                if response['LoadBalancers']:
                    return response['LoadBalancers'][0]

            # Try as name
            try:
                response = self.elbv2_client.describe_load_balancers(Names=[identifier])
                if response['LoadBalancers']:
                    return response['LoadBalancers'][0]
            except ClientError:
                pass

            # Search by DNS
            paginator = self.elbv2_client.get_paginator('describe_load_balancers')
            for page in paginator.paginate():
                for lb in page['LoadBalancers']:
                    if identifier in lb.get('DNSName', ''):
                        return lb

            return None

        except ClientError:
            return None

    def get_logging_config(self, alb_arn: str) -> Dict[str, str]:
        """Get logging configuration."""
        try:
            response = self.elbv2_client.describe_load_balancer_attributes(
                LoadBalancerArn=alb_arn
            )

            config = {}
            for attr in response['Attributes']:
                if attr['Key'].startswith('access_logs.'):
                    key = attr['Key'].replace('access_logs.', '')
                    config[key] = attr['Value']

            return config

        except ClientError:
            return {}

    def get_file_metadata(self, s3_key: str) -> Dict[str, Any]:
        """Get or create metadata for a file."""
        # Use hash of S3 key as filename
        key_hash = hashlib.md5(s3_key.encode()).hexdigest()
        metadata_file = self.metadata_dir / f"{key_hash}.json"

        if metadata_file.exists():
            with open(metadata_file, 'r') as f:
                return json.load(f)

        return {}

    def save_file_metadata(self, s3_key: str, metadata: Dict[str, Any]) -> None:
        """Save file metadata."""
        key_hash = hashlib.md5(s3_key.encode()).hexdigest()
        metadata_file = self.metadata_dir / f"{key_hash}.json"

        with open(metadata_file, 'w') as f:
            json.dump(metadata, f, indent=2)

    def is_downloaded(self, s3_key: str, s3_etag: str, s3_size: int) -> bool:
        """Check if file is already downloaded and up-to-date."""
        metadata = self.get_file_metadata(s3_key)

        if not metadata:
            return False

        # Check if local file exists
        local_file = self.output_dir / metadata.get('local_path', '')
        if not local_file.exists():
            return False

        # Check if ETag matches (indicates same file)
        if metadata.get('etag') != s3_etag:
            return False

        # Check if size matches
        if local_file.stat().st_size != metadata.get('local_size', -1):
            return False

        return True

    def list_log_files(
        self,
        bucket: str,
        prefix: str,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None
    ) -> List[Dict[str, Any]]:
        """List log files with optional time filtering."""
        log_files = []

        try:
            paginator = self.s3_client.get_paginator('list_objects_v2')

            for page in paginator.paginate(Bucket=bucket, Prefix=prefix):
                if 'Contents' not in page:
                    continue

                for obj in page['Contents']:
                    key = obj['Key']

                    # Only process log files
                    if not (key.endswith('.log.gz') or key.endswith('.log')):
                        continue

                    # Time filtering based on LastModified
                    last_modified = obj['LastModified']

                    if start_time and last_modified < start_time.replace(tzinfo=last_modified.tzinfo):
                        continue

                    if end_time and last_modified > end_time.replace(tzinfo=last_modified.tzinfo):
                        continue

                    log_files.append({
                        'key': key,
                        'size': obj['Size'],
                        'last_modified': obj['LastModified'],
                        'etag': obj['ETag'].strip('"')
                    })

            return log_files

        except ClientError as e:
            print(f"{Colors.RED}Error listing files: {e}{Colors.END}")
            return []

    def download_file(
        self,
        bucket: str,
        s3_key: str,
        etag: str,
        size: int,
        decompress: bool = True
    ) -> bool:
        """Download a single file."""
        # Check if already downloaded
        if self.is_downloaded(s3_key, etag, size):
            return True  # Skip, already downloaded

        # Determine local filename
        # Extract date and create organized structure
        # S3 key format: prefix/AWSLogs/account/elasticloadbalancing/region/YYYY/MM/DD/...
        parts = s3_key.split('/')
        filename = parts[-1]

        # Try to extract date from path
        try:
            year_idx = next(i for i, p in enumerate(parts) if p.isdigit() and len(p) == 4)
            year = parts[year_idx]
            month = parts[year_idx + 1]
            day = parts[year_idx + 2]

            # Create date-based directory structure
            date_dir = self.output_dir / year / month / day
            date_dir.mkdir(parents=True, exist_ok=True)

            local_path = date_dir / filename
        except (StopIteration, IndexError):
            # Fallback to flat structure
            local_path = self.output_dir / filename

        # Download file
        try:
            self.s3_client.download_file(bucket, s3_key, str(local_path))

            # Decompress if requested and file is gzipped
            if decompress and filename.endswith('.gz'):
                decompressed_path = local_path.with_suffix('')
                with gzip.open(local_path, 'rb') as f_in:
                    with open(decompressed_path, 'wb') as f_out:
                        f_out.write(f_in.read())

                # Remove compressed file and update path
                local_path.unlink()
                local_path = decompressed_path

            # Save metadata
            metadata = {
                's3_key': s3_key,
                'etag': etag,
                's3_size': size,
                'local_path': str(local_path.relative_to(self.output_dir)),
                'local_size': local_path.stat().st_size,
                'downloaded_at': datetime.now().isoformat()
            }
            self.save_file_metadata(s3_key, metadata)

            return True

        except Exception as e:
            print(f"{Colors.RED}Error downloading {s3_key}: {e}{Colors.END}")
            return False

    def download_logs(
        self,
        alb: Dict[str, Any],
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None,
        decompress: bool = True
    ) -> Dict[str, int]:
        """Download logs for an ALB."""
        print(f"{Colors.CYAN}Downloading logs for: {alb['LoadBalancerName']}{Colors.END}\n")

        # Get logging config
        config = self.get_logging_config(alb['LoadBalancerArn'])

        if config.get('s3.enabled') != 'true':
            print(f"{Colors.RED}Logging is not enabled for this ALB{Colors.END}")
            return {'total': 0, 'downloaded': 0, 'skipped': 0, 'failed': 0}

        bucket = config.get('s3.bucket')
        prefix = config.get('s3.prefix', '')

        # Build S3 prefix
        if prefix:
            base_prefix = f"{prefix}/AWSLogs/{self.account_id}/elasticloadbalancing/{self.region}/"
        else:
            base_prefix = f"AWSLogs/{self.account_id}/elasticloadbalancing/{self.region}/"

        print(f"  Bucket: {bucket}")
        print(f"  Prefix: {base_prefix}")
        print(f"  Output: {self.output_dir}")
        if start_time:
            print(f"  Start: {start_time}")
        if end_time:
            print(f"  End: {end_time}")
        print()

        # List files
        print(f"{Colors.CYAN}Scanning for log files...{Colors.END}")
        log_files = self.list_log_files(bucket, base_prefix, start_time, end_time)

        if not log_files:
            print(f"{Colors.YELLOW}No log files found{Colors.END}")
            return {'total': 0, 'downloaded': 0, 'skipped': 0, 'failed': 0}

        total_size = sum(f['size'] for f in log_files)
        print(f"{Colors.GREEN}Found {len(log_files)} files ({total_size / 1024 / 1024:.2f} MB){Colors.END}\n")

        # Check which files need downloading
        to_download = []
        skipped = 0

        for log_file in log_files:
            if self.is_downloaded(log_file['key'], log_file['etag'], log_file['size']):
                skipped += 1
            else:
                to_download.append(log_file)

        if skipped > 0:
            print(f"{Colors.GREEN}Skipping {skipped} already downloaded files{Colors.END}")

        if not to_download:
            print(f"{Colors.GREEN}All files are up to date!{Colors.END}")
            return {'total': len(log_files), 'downloaded': 0, 'skipped': skipped, 'failed': 0}

        print(f"{Colors.CYAN}Downloading {len(to_download)} files...{Colors.END}\n")

        # Download files in parallel
        downloaded = 0
        failed = 0

        with ThreadPoolExecutor(max_workers=self.workers) as executor:
            futures = {
                executor.submit(
                    self.download_file,
                    bucket,
                    log_file['key'],
                    log_file['etag'],
                    log_file['size'],
                    decompress
                ): log_file for log_file in to_download
            }

            for future in as_completed(futures):
                log_file = futures[future]
                try:
                    success = future.result()
                    if success:
                        downloaded += 1
                        filename = log_file['key'].split('/')[-1]
                        size_mb = log_file['size'] / 1024 / 1024
                        print(f"{Colors.GREEN}✓{Colors.END} {filename} ({size_mb:.2f} MB)")
                    else:
                        failed += 1
                        print(f"{Colors.RED}✗{Colors.END} {log_file['key'].split('/')[-1]}")
                except Exception as e:
                    failed += 1
                    print(f"{Colors.RED}✗ {log_file['key'].split('/')[-1]}: {e}{Colors.END}")

        # Summary
        print()
        print(f"{Colors.BOLD}Download Summary:{Colors.END}")
        print(f"  Total files: {len(log_files)}")
        print(f"  Downloaded: {downloaded}")
        print(f"  Skipped: {skipped}")
        if failed > 0:
            print(f"  Failed: {Colors.RED}{failed}{Colors.END}")

        return {
            'total': len(log_files),
            'downloaded': downloaded,
            'skipped': skipped,
            'failed': failed
        }


def parse_time_duration(duration: str) -> timedelta:
    """Parse time duration like '24h', '7d', '30m'."""
    unit = duration[-1]
    value = int(duration[:-1])

    if unit == 'm':
        return timedelta(minutes=value)
    elif unit == 'h':
        return timedelta(hours=value)
    elif unit == 'd':
        return timedelta(days=value)
    elif unit == 'w':
        return timedelta(weeks=value)
    else:
        raise ValueError(f"Invalid duration unit: {unit}. Use m, h, d, or w")


def parse_datetime(date_str: str) -> datetime:
    """Parse datetime string in various formats."""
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
        description='ALB Logs Downloader - Smart download with deduplication',
        formatter_class=argparse.RawDescriptionHelpFormatter
    )

    parser.add_argument('identifier', help='ALB name, ARN, or DNS name')
    parser.add_argument('--output', '-o', default='./logs', help='Output directory (default: ./logs)')
    parser.add_argument('--region', help='AWS region')
    parser.add_argument('--profile', help='AWS profile name')
    parser.add_argument('--workers', type=int, default=5, help='Number of parallel download workers (default: 5)')

    # Time range options
    time_group = parser.add_mutually_exclusive_group()
    time_group.add_argument('--last', help='Download logs from last duration (e.g., 24h, 7d, 30m)')
    time_group.add_argument('--start', help='Start time (YYYY-MM-DD or YYYY-MM-DD HH:MM)')

    parser.add_argument('--end', help='End time (YYYY-MM-DD or YYYY-MM-DD HH:MM)')
    parser.add_argument('--keep-compressed', action='store_true', help='Keep files compressed (do not decompress .gz files)')

    args = parser.parse_args()

    # Parse time range
    start_time = None
    end_time = None

    if args.last:
        try:
            duration = parse_time_duration(args.last)
            start_time = datetime.now() - duration
            print(f"Downloading logs from last {args.last} (since {start_time})")
        except ValueError as e:
            print(f"{Colors.RED}Error: {e}{Colors.END}")
            return 1

    if args.start:
        try:
            start_time = parse_datetime(args.start)
        except ValueError as e:
            print(f"{Colors.RED}Error parsing start time: {e}{Colors.END}")
            return 1

    if args.end:
        try:
            end_time = parse_datetime(args.end)
        except ValueError as e:
            print(f"{Colors.RED}Error parsing end time: {e}{Colors.END}")
            return 1

    # Initialize downloader
    downloader = LogDownloader(
        output_dir=args.output,
        region=args.region,
        profile=args.profile,
        workers=args.workers
    )

    # Find ALB
    alb = downloader.find_alb(args.identifier)
    if not alb:
        print(f"{Colors.RED}ALB not found: {args.identifier}{Colors.END}")
        return 1

    # Download logs
    result = downloader.download_logs(
        alb,
        start_time=start_time,
        end_time=end_time,
        decompress=not args.keep_compressed
    )

    return 0 if result['failed'] == 0 else 1


if __name__ == '__main__':
    sys.exit(main())
