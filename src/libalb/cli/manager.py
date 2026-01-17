#!/usr/bin/env python3
"""
ALB Logs Manager - Manage ALB logging configuration and browse logs

This script helps you:
- Find ALBs by name, ARN, FQDN, or DNS
- View and manage logging configuration
- Audit S3 bucket policies for log storage
- List available log files
- Browse logs by time range

Usage:
    alb-logs-manager find <identifier>
    alb-logs-manager config show <alb-identifier>
    alb-logs-manager config enable <alb-identifier> <s3-bucket> [--prefix PREFIX]
    alb-logs-manager config disable <alb-identifier>
    alb-logs-manager audit <alb-identifier>
    alb-logs-manager list <alb-identifier> [--start START] [--end END]
    alb-logs-manager bucket-policy <bucket-name>
"""

import argparse
import json
import sys
from datetime import datetime, timedelta
from typing import Optional, Dict, List, Any
from pathlib import Path

try:
    import boto3
    from botocore.exceptions import ClientError, NoCredentialsError
except ImportError:
    print("Error: boto3 is required. Install with: uv pip install 'libalb[s3]'")
    sys.exit(1)


class Colors:
    """ANSI color codes for terminal output."""
    HEADER = '\033[95m'
    BLUE = '\033[94m'
    CYAN = '\033[96m'
    GREEN = '\033[92m'
    YELLOW = '\033[93m'
    RED = '\033[91m'
    BOLD = '\033[1m'
    UNDERLINE = '\033[4m'
    END = '\033[0m'


class ALBLogsManager:
    """Manages ALB logging configuration and log file discovery."""

    def __init__(self, region: Optional[str] = None, profile: Optional[str] = None):
        """Initialize AWS clients."""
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

            # Get account ID
            self.account_id = self.sts_client.get_caller_identity()['Account']
            self.region = self.session.region_name or 'us-east-1'

        except NoCredentialsError:
            print(f"{Colors.RED}Error: AWS credentials not found.{Colors.END}")
            print("Configure credentials with: aws configure")
            sys.exit(1)
        except Exception as e:
            print(f"{Colors.RED}Error initializing AWS clients: {e}{Colors.END}")
            sys.exit(1)

    def find_alb(self, identifier: str) -> Optional[Dict[str, Any]]:
        """
        Find an ALB by various identifiers.

        Supports:
        - ARN (full or partial)
        - Load balancer name
        - DNS name / FQDN
        """
        print(f"{Colors.CYAN}Searching for ALB: {identifier}{Colors.END}\n")

        try:
            # Try as ARN first
            if identifier.startswith('arn:'):
                try:
                    response = self.elbv2_client.describe_load_balancers(
                        LoadBalancerArns=[identifier]
                    )
                    if response['LoadBalancers']:
                        return response['LoadBalancers'][0]
                except ClientError:
                    pass

            # Try as name
            try:
                response = self.elbv2_client.describe_load_balancers(
                    Names=[identifier]
                )
                if response['LoadBalancers']:
                    return response['LoadBalancers'][0]
            except ClientError:
                pass

            # Search all ALBs for DNS name match
            paginator = self.elbv2_client.get_paginator('describe_load_balancers')
            for page in paginator.paginate():
                for lb in page['LoadBalancers']:
                    if identifier in lb.get('DNSName', ''):
                        return lb

            print(f"{Colors.RED}ALB not found: {identifier}{Colors.END}")
            return None

        except ClientError as e:
            print(f"{Colors.RED}Error finding ALB: {e}{Colors.END}")
            return None

    def display_alb_info(self, alb: Dict[str, Any]) -> None:
        """Display formatted ALB information."""
        print(f"{Colors.BOLD}{Colors.GREEN}ALB Found:{Colors.END}")
        print(f"  {Colors.BOLD}Name:{Colors.END} {alb['LoadBalancerName']}")
        print(f"  {Colors.BOLD}ARN:{Colors.END} {alb['LoadBalancerArn']}")
        print(f"  {Colors.BOLD}DNS:{Colors.END} {alb['DNSName']}")
        print(f"  {Colors.BOLD}Type:{Colors.END} {alb['Type']}")
        print(f"  {Colors.BOLD}Scheme:{Colors.END} {alb['Scheme']}")
        print(f"  {Colors.BOLD}State:{Colors.END} {alb['State']['Code']}")
        print(f"  {Colors.BOLD}VPC:{Colors.END} {alb['VpcId']}")
        print(f"  {Colors.BOLD}Created:{Colors.END} {alb['CreatedTime']}")
        print()

    def get_logging_config(self, alb_arn: str) -> Dict[str, Any]:
        """Get the logging configuration for an ALB."""
        try:
            response = self.elbv2_client.describe_load_balancer_attributes(
                LoadBalancerArn=alb_arn
            )

            # Extract logging attributes
            attributes = response['Attributes']
            logging_config = {}

            for attr in attributes:
                if attr['Key'].startswith('access_logs.'):
                    key = attr['Key'].replace('access_logs.', '')
                    logging_config[key] = attr['Value']

            return logging_config

        except ClientError as e:
            print(f"{Colors.RED}Error getting logging config: {e}{Colors.END}")
            return {}

    def display_logging_config(self, config: Dict[str, Any]) -> None:
        """Display formatted logging configuration."""
        enabled = config.get('s3.enabled', 'false') == 'true'

        print(f"{Colors.BOLD}{Colors.BLUE}Logging Configuration:{Colors.END}")

        if enabled:
            print(f"  {Colors.BOLD}Status:{Colors.END} {Colors.GREEN}ENABLED ✓{Colors.END}")
            print(f"  {Colors.BOLD}S3 Bucket:{Colors.END} {config.get('s3.bucket', 'N/A')}")
            print(f"  {Colors.BOLD}Prefix:{Colors.END} {config.get('s3.prefix', '(none)')}")
        else:
            print(f"  {Colors.BOLD}Status:{Colors.END} {Colors.RED}DISABLED ✗{Colors.END}")
        print()

    def enable_logging(self, alb_arn: str, bucket: str, prefix: str = "") -> bool:
        """Enable access logging for an ALB."""
        try:
            print(f"{Colors.CYAN}Enabling logging...{Colors.END}")

            attributes = [
                {'Key': 'access_logs.s3.enabled', 'Value': 'true'},
                {'Key': 'access_logs.s3.bucket', 'Value': bucket},
            ]

            if prefix:
                attributes.append({'Key': 'access_logs.s3.prefix', 'Value': prefix})

            self.elbv2_client.modify_load_balancer_attributes(
                LoadBalancerArn=alb_arn,
                Attributes=attributes
            )

            print(f"{Colors.GREEN}✓ Logging enabled successfully{Colors.END}")
            return True

        except ClientError as e:
            print(f"{Colors.RED}Error enabling logging: {e}{Colors.END}")
            return False

    def disable_logging(self, alb_arn: str) -> bool:
        """Disable access logging for an ALB."""
        try:
            print(f"{Colors.CYAN}Disabling logging...{Colors.END}")

            self.elbv2_client.modify_load_balancer_attributes(
                LoadBalancerArn=alb_arn,
                Attributes=[
                    {'Key': 'access_logs.s3.enabled', 'Value': 'false'}
                ]
            )

            print(f"{Colors.GREEN}✓ Logging disabled successfully{Colors.END}")
            return True

        except ClientError as e:
            print(f"{Colors.RED}Error disabling logging: {e}{Colors.END}")
            return False

    def audit_logging_config(self, alb: Dict[str, Any]) -> None:
        """Audit the logging configuration and provide recommendations."""
        print(f"{Colors.BOLD}{Colors.YELLOW}Logging Audit:{Colors.END}\n")

        config = self.get_logging_config(alb['LoadBalancerArn'])
        enabled = config.get('s3.enabled', 'false') == 'true'

        issues = []
        recommendations = []

        # Check if logging is enabled
        if not enabled:
            issues.append("Logging is DISABLED - no access logs are being captured")
            recommendations.append("Enable logging to track requests, debug issues, and meet compliance requirements")
        else:
            bucket = config.get('s3.bucket')
            prefix = config.get('s3.prefix', '')

            print(f"{Colors.GREEN}✓ Logging is enabled{Colors.END}")
            print(f"  Bucket: {bucket}")
            print(f"  Prefix: {prefix or '(none)'}")
            print()

            # Check bucket access
            try:
                self.s3_client.head_bucket(Bucket=bucket)
                print(f"{Colors.GREEN}✓ S3 bucket is accessible{Colors.END}")
            except ClientError as e:
                error_code = e.response['Error']['Code']
                if error_code == '404':
                    issues.append(f"S3 bucket does not exist: {bucket}")
                elif error_code == '403':
                    issues.append(f"No permission to access S3 bucket: {bucket}")
                else:
                    issues.append(f"Error accessing S3 bucket: {e}")

            # Check bucket policy
            if bucket:
                policy_ok = self.check_bucket_policy(bucket)
                if not policy_ok:
                    issues.append("S3 bucket policy may not allow ALB to write logs")
                    recommendations.append(f"Run: alb-logs-manager bucket-policy {bucket}")

            # Check prefix convention
            if not prefix:
                recommendations.append("Consider using a prefix to organize logs (e.g., 'alb-logs/')")

        # Display results
        if issues:
            print(f"{Colors.BOLD}{Colors.RED}Issues Found:{Colors.END}")
            for issue in issues:
                print(f"  ✗ {issue}")
            print()

        if recommendations:
            print(f"{Colors.BOLD}{Colors.YELLOW}Recommendations:{Colors.END}")
            for rec in recommendations:
                print(f"  → {rec}")
            print()

        if not issues and enabled:
            print(f"{Colors.BOLD}{Colors.GREEN}✓ Configuration looks good!{Colors.END}\n")

    def check_bucket_policy(self, bucket: str) -> bool:
        """Check if bucket policy allows ALB to write logs."""
        try:
            response = self.s3_client.get_bucket_policy(Bucket=bucket)
            policy = json.loads(response['Policy'])

            # Look for ELB log delivery service principal
            elb_principals = [
                'arn:aws:iam::127311923021:root',  # us-east-1
                'arn:aws:iam::033677994240:root',  # us-east-2
                'arn:aws:iam::027434742980:root',  # us-west-1
                'arn:aws:iam::797873946194:root',  # us-west-2
                # Add more regions as needed
            ]

            for statement in policy.get('Statement', []):
                if statement.get('Effect') == 'Allow':
                    principal = statement.get('Principal', {})
                    if 'AWS' in principal:
                        aws_principals = principal['AWS']
                        if isinstance(aws_principals, str):
                            aws_principals = [aws_principals]
                        for elb_principal in elb_principals:
                            if elb_principal in aws_principals:
                                return True

            return False

        except ClientError as e:
            if e.response['Error']['Code'] == 'NoSuchBucketPolicy':
                return False
            print(f"{Colors.YELLOW}Warning: Could not check bucket policy: {e}{Colors.END}")
            return False

    def list_log_files(
        self,
        alb: Dict[str, Any],
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None
    ) -> List[str]:
        """List log files for an ALB, optionally filtered by time range."""
        config = self.get_logging_config(alb['LoadBalancerArn'])

        if config.get('s3.enabled') != 'true':
            print(f"{Colors.RED}Logging is not enabled for this ALB{Colors.END}")
            return []

        bucket = config.get('s3.bucket')
        prefix = config.get('s3.prefix', '')

        # Build S3 prefix based on ALB log structure
        # Format: prefix/AWSLogs/account-id/elasticloadbalancing/region/YYYY/MM/DD/
        alb_name = alb['LoadBalancerArn'].split('/')[-3] + '/' + alb['LoadBalancerArn'].split('/')[-2] + '/' + alb['LoadBalancerArn'].split('/')[-1]

        if prefix:
            base_prefix = f"{prefix}/AWSLogs/{self.account_id}/elasticloadbalancing/{self.region}/"
        else:
            base_prefix = f"AWSLogs/{self.account_id}/elasticloadbalancing/{self.region}/"

        print(f"{Colors.CYAN}Listing log files...{Colors.END}")
        print(f"  Bucket: {bucket}")
        print(f"  Prefix: {base_prefix}")
        if start_time:
            print(f"  Start: {start_time}")
        if end_time:
            print(f"  End: {end_time}")
        print()

        log_files = []

        try:
            paginator = self.s3_client.get_paginator('list_objects_v2')

            for page in paginator.paginate(Bucket=bucket, Prefix=base_prefix):
                if 'Contents' not in page:
                    continue

                for obj in page['Contents']:
                    key = obj['Key']

                    # Filter by time range if specified
                    if start_time or end_time:
                        last_modified = obj['LastModified']
                        if start_time and last_modified < start_time.replace(tzinfo=last_modified.tzinfo):
                            continue
                        if end_time and last_modified > end_time.replace(tzinfo=last_modified.tzinfo):
                            continue

                    if key.endswith('.log.gz') or key.endswith('.log'):
                        log_files.append({
                            'key': key,
                            'size': obj['Size'],
                            'last_modified': obj['LastModified']
                        })

            # Display results
            if log_files:
                print(f"{Colors.GREEN}Found {len(log_files)} log file(s):{Colors.END}\n")

                total_size = sum(f['size'] for f in log_files)

                for log_file in sorted(log_files, key=lambda x: x['last_modified'], reverse=True)[:20]:
                    size_mb = log_file['size'] / (1024 * 1024)
                    print(f"  {log_file['last_modified'].strftime('%Y-%m-%d %H:%M:%S')}  "
                          f"{size_mb:>8.2f} MB  {log_file['key'].split('/')[-1]}")

                if len(log_files) > 20:
                    print(f"\n  ... and {len(log_files) - 20} more files")

                print(f"\n  Total: {total_size / (1024 * 1024):.2f} MB")
            else:
                print(f"{Colors.YELLOW}No log files found in the specified time range{Colors.END}")

            return [f['key'] for f in log_files]

        except ClientError as e:
            print(f"{Colors.RED}Error listing log files: {e}{Colors.END}")
            return []

    def display_bucket_policy_template(self, bucket: str) -> None:
        """Display a bucket policy template for ALB logging."""
        # Map of region to ELB account ID
        elb_accounts = {
            'us-east-1': '127311923021',
            'us-east-2': '033677994240',
            'us-west-1': '027434742980',
            'us-west-2': '797873946194',
            'ca-central-1': '985666609251',
            'eu-west-1': '156460612806',
            'eu-west-2': '652711504416',
            'eu-west-3': '009996457667',
            'eu-central-1': '054676820928',
            'ap-southeast-1': '114774131450',
            'ap-southeast-2': '783225319266',
            'ap-northeast-1': '582318560864',
            'ap-northeast-2': '600734575887',
            'ap-south-1': '718504428378',
            'sa-east-1': '507241528517',
        }

        elb_account = elb_accounts.get(self.region, 'UNKNOWN')

        policy = {
            "Version": "2012-10-17",
            "Statement": [
                {
                    "Sid": "AWSLogDeliveryWrite",
                    "Effect": "Allow",
                    "Principal": {
                        "AWS": f"arn:aws:iam::{elb_account}:root"
                    },
                    "Action": "s3:PutObject",
                    "Resource": f"arn:aws:s3:::{bucket}/*"
                },
                {
                    "Sid": "AWSLogDeliveryAclCheck",
                    "Effect": "Allow",
                    "Principal": {
                        "Service": "elasticloadbalancing.amazonaws.com"
                    },
                    "Action": "s3:GetBucketAcl",
                    "Resource": f"arn:aws:s3:::{bucket}"
                }
            ]
        }

        print(f"{Colors.BOLD}{Colors.BLUE}S3 Bucket Policy Template for {bucket}:{Colors.END}\n")
        print(json.dumps(policy, indent=2))
        print(f"\n{Colors.YELLOW}To apply this policy:{Colors.END}")
        print(f"  1. Save the above JSON to a file (e.g., policy.json)")
        print(f"  2. Run: aws s3api put-bucket-policy --bucket {bucket} --policy file://policy.json")
        print()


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
        description='ALB Logs Manager - Manage ALB logging configuration and browse logs',
        formatter_class=argparse.RawDescriptionHelpFormatter
    )

    parser.add_argument('--region', help='AWS region')
    parser.add_argument('--profile', help='AWS profile name')

    subparsers = parser.add_subparsers(dest='command', help='Commands')

    # Find command
    find_parser = subparsers.add_parser('find', help='Find an ALB by name, ARN, or DNS')
    find_parser.add_argument('identifier', help='ALB name, ARN, or DNS name')

    # Config command
    config_parser = subparsers.add_parser('config', help='Manage logging configuration')
    config_subparsers = config_parser.add_subparsers(dest='config_command')

    show_parser = config_subparsers.add_parser('show', help='Show logging configuration')
    show_parser.add_argument('identifier', help='ALB identifier')

    enable_parser = config_subparsers.add_parser('enable', help='Enable logging')
    enable_parser.add_argument('identifier', help='ALB identifier')
    enable_parser.add_argument('bucket', help='S3 bucket name')
    enable_parser.add_argument('--prefix', default='', help='S3 prefix')

    disable_parser = config_subparsers.add_parser('disable', help='Disable logging')
    disable_parser.add_argument('identifier', help='ALB identifier')

    # Audit command
    audit_parser = subparsers.add_parser('audit', help='Audit logging configuration')
    audit_parser.add_argument('identifier', help='ALB identifier')

    # List command
    list_parser = subparsers.add_parser('list', help='List log files')
    list_parser.add_argument('identifier', help='ALB identifier')
    list_parser.add_argument('--start', help='Start time (YYYY-MM-DD or YYYY-MM-DD HH:MM)')
    list_parser.add_argument('--end', help='End time (YYYY-MM-DD or YYYY-MM-DD HH:MM)')

    # Bucket policy command
    policy_parser = subparsers.add_parser('bucket-policy', help='Show bucket policy template')
    policy_parser.add_argument('bucket', help='S3 bucket name')

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        return 1

    # Initialize manager
    manager = ALBLogsManager(region=args.region, profile=args.profile)

    # Handle commands
    if args.command == 'find':
        alb = manager.find_alb(args.identifier)
        if alb:
            manager.display_alb_info(alb)
            config = manager.get_logging_config(alb['LoadBalancerArn'])
            manager.display_logging_config(config)

    elif args.command == 'config':
        if not args.config_command:
            config_parser.print_help()
            return 1

        alb = manager.find_alb(args.identifier)
        if not alb:
            return 1

        if args.config_command == 'show':
            manager.display_alb_info(alb)
            config = manager.get_logging_config(alb['LoadBalancerArn'])
            manager.display_logging_config(config)

        elif args.config_command == 'enable':
            success = manager.enable_logging(alb['LoadBalancerArn'], args.bucket, args.prefix)
            if success:
                config = manager.get_logging_config(alb['LoadBalancerArn'])
                manager.display_logging_config(config)

        elif args.config_command == 'disable':
            manager.disable_logging(alb['LoadBalancerArn'])

    elif args.command == 'audit':
        alb = manager.find_alb(args.identifier)
        if not alb:
            return 1
        manager.display_alb_info(alb)
        manager.audit_logging_config(alb)

    elif args.command == 'list':
        alb = manager.find_alb(args.identifier)
        if not alb:
            return 1

        start_time = parse_datetime(args.start) if args.start else None
        end_time = parse_datetime(args.end) if args.end else None

        manager.list_log_files(alb, start_time, end_time)

    elif args.command == 'bucket-policy':
        manager.display_bucket_policy_template(args.bucket)

    return 0


if __name__ == '__main__':
    sys.exit(main())
