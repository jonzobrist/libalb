"""
S3 Integration for reading ALB logs

AWS ALB can automatically write logs to S3 buckets. This module provides
utilities to read and parse logs directly from S3.

Note: Requires the 's3' optional dependency (boto3)
"""

from typing import Iterator, Optional

try:
    import boto3
    from botocore.exceptions import ClientError
    HAS_BOTO3 = True
except ImportError:
    HAS_BOTO3 = False


def check_boto3() -> None:
    """Check if boto3 is available and raise helpful error if not."""
    if not HAS_BOTO3:
        raise ImportError(
            "S3 functionality requires boto3. "
            "Install it with: uv pip install 'libalb[s3]' or pip install 'libalb[s3]'"
        )


def list_log_files(
    bucket: str,
    prefix: str = "",
    aws_profile: Optional[str] = None,
    region: Optional[str] = None
) -> list[str]:
    """List all log files in an S3 bucket with the given prefix.

    Args:
        bucket: S3 bucket name
        prefix: Optional prefix to filter logs (e.g., 'AWSLogs/123456789012/elasticloadbalancing/')
        aws_profile: Optional AWS profile name
        region: Optional AWS region

    Returns:
        List of S3 keys for log files

    Raises:
        ImportError: If boto3 is not installed
        ClientError: If S3 access fails
    """
    check_boto3()

    session_kwargs = {}
    if aws_profile:
        session_kwargs['profile_name'] = aws_profile
    if region:
        session_kwargs['region_name'] = region

    session = boto3.Session(**session_kwargs)
    s3_client = session.client('s3')

    log_files = []
    paginator = s3_client.get_paginator('list_objects_v2')

    for page in paginator.paginate(Bucket=bucket, Prefix=prefix):
        if 'Contents' in page:
            for obj in page['Contents']:
                key = obj['Key']
                # ALB logs typically end with .log.gz
                if key.endswith('.log.gz') or key.endswith('.log'):
                    log_files.append(key)

    return log_files


def read_log_from_s3(
    bucket: str,
    key: str,
    aws_profile: Optional[str] = None,
    region: Optional[str] = None
) -> Iterator[str]:
    """Read a log file from S3 and yield lines.

    Automatically handles gzip-compressed files.

    Args:
        bucket: S3 bucket name
        key: S3 object key
        aws_profile: Optional AWS profile name
        region: Optional AWS region

    Yields:
        Lines from the log file

    Raises:
        ImportError: If boto3 is not installed
        ClientError: If S3 access fails
    """
    import gzip
    from io import BytesIO

    check_boto3()

    session_kwargs = {}
    if aws_profile:
        session_kwargs['profile_name'] = aws_profile
    if region:
        session_kwargs['region_name'] = region

    session = boto3.Session(**session_kwargs)
    s3_client = session.client('s3')

    response = s3_client.get_object(Bucket=bucket, Key=key)
    body = response['Body'].read()

    # Handle gzip compression
    if key.endswith('.gz'):
        body = gzip.decompress(body)

    # Decode and yield lines
    text = body.decode('utf-8')
    for line in text.splitlines():
        if line.strip():
            yield line
