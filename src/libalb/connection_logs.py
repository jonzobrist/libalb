"""
AWS ALB Connection Log Parser

Connection logs contain information about TLS connections between clients and the load balancer.
Format documentation: https://docs.aws.amazon.com/elasticloadbalancing/latest/application/load-balancer-connection-logs.html
"""

from dataclasses import dataclass
from datetime import datetime
from typing import Optional


@dataclass
class ConnectionLogEntry:
    """Represents a single ALB connection log entry.

    Connection logs capture TLS connection details including:
    - Client information (IP, port)
    - TLS handshake details (cipher, protocol, client cert info)
    - Connection timing
    """

    timestamp: datetime
    elb: str
    client_ip: str
    client_port: int
    listener_port: int
    tls_protocol: str
    tls_cipher: str
    tls_handshake_latency: float
    leaf_client_cert_subject: Optional[str]
    leaf_client_cert_validity: Optional[str]
    leaf_client_cert_serial_number: Optional[str]
    tls_verify_status: Optional[str]


def parse_connection_log(line: str) -> ConnectionLogEntry:
    """Parse a single ALB connection log line into a ConnectionLogEntry.

    Args:
        line: A single line from an ALB connection log file

    Returns:
        ConnectionLogEntry object with parsed fields

    Raises:
        ValueError: If the log line cannot be parsed
    """
    # TODO: Implement parsing logic
    raise NotImplementedError("Connection log parsing will be implemented")


def parse_connection_log_file(file_path: str) -> list[ConnectionLogEntry]:
    """Parse an entire ALB connection log file.

    Args:
        file_path: Path to the connection log file

    Returns:
        List of ConnectionLogEntry objects
    """
    entries = []
    with open(file_path, 'r') as f:
        for line in f:
            line = line.strip()
            if line:
                entries.append(parse_connection_log(line))
    return entries
