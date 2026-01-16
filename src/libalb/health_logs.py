"""
AWS ALB Target Health Check Log Parser

Health check logs contain information about health checks performed on registered targets.
Format documentation: https://docs.aws.amazon.com/elasticloadbalancing/latest/application/load-balancer-target-health-logs.html
"""

from dataclasses import dataclass
from datetime import datetime
from typing import Optional


@dataclass
class HealthCheckLogEntry:
    """Represents a single ALB health check log entry.

    Health check logs capture information about target health including:
    - Target details (IP, port)
    - Health check results (status code, response time)
    - Reason codes for health status changes
    """

    timestamp: datetime
    elb: str
    target_ip: str
    target_port: int
    target_group_arn: str
    health_check_protocol: str
    health_check_port: int
    health_check_path: str
    health_check_status_code: int
    health_check_response_time: float
    target_health_status: str
    target_health_reason: Optional[str]
    target_health_description: Optional[str]


def parse_health_log(line: str) -> HealthCheckLogEntry:
    """Parse a single ALB health check log line into a HealthCheckLogEntry.

    Args:
        line: A single line from an ALB health check log file

    Returns:
        HealthCheckLogEntry object with parsed fields

    Raises:
        ValueError: If the log line cannot be parsed
    """
    # TODO: Implement parsing logic
    raise NotImplementedError("Health check log parsing will be implemented")


def parse_health_log_file(file_path: str) -> list[HealthCheckLogEntry]:
    """Parse an entire ALB health check log file.

    Args:
        file_path: Path to the health check log file

    Returns:
        List of HealthCheckLogEntry objects
    """
    entries = []
    with open(file_path, 'r') as f:
        for line in f:
            line = line.strip()
            if line:
                entries.append(parse_health_log(line))
    return entries
