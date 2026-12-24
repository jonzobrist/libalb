"""
AWS ALB Access Log Parser

Access logs contain detailed information about requests sent to the load balancer.
Format documentation: https://docs.aws.amazon.com/elasticloadbalancing/latest/application/load-balancer-access-logs.html
"""

import math
import re
from dataclasses import dataclass
from datetime import datetime
from typing import Optional


@dataclass
class AccessLogEntry:
    """Represents a single ALB access log entry.

    Access logs capture detailed request/response information including:
    - Request details (method, URL, protocol)
    - Client information (IP, port)
    - Target information (IP, port, status)
    - Timing information (request processing, target processing, response time)
    - TLS information (cipher, protocol)
    """

    type: str
    timestamp: datetime
    elb: str
    client_ip: str
    client_port: int
    target_ip: Optional[str]
    target_port: Optional[int]
    request_processing_time: float
    target_processing_time: float
    response_processing_time: float
    elb_status_code: int
    target_status_code: Optional[int]
    received_bytes: int
    sent_bytes: int
    request_method: str
    request_url: str
    request_protocol: str
    user_agent: str
    ssl_cipher: Optional[str]
    ssl_protocol: Optional[str]
    target_group_arn: Optional[str]
    trace_id: str
    domain_name: Optional[str]
    chosen_cert_arn: Optional[str]
    matched_rule_priority: Optional[str]
    request_creation_time: datetime
    actions_executed: Optional[str]
    redirect_url: Optional[str]
    error_reason: Optional[str]
    target_port_list: Optional[str]
    target_status_code_list: Optional[str]
    classification: Optional[str]
    classification_reason: Optional[str]


def _parse_optional_str(value: str) -> Optional[str]:
    """Convert '-' to None, otherwise return the string."""
    return None if value == "-" else value


def _parse_optional_int(value: str) -> Optional[int]:
    """Convert '-' to None, otherwise parse as int."""
    return None if value == "-" else int(value)


def _parse_optional_float(value: str) -> Optional[float]:
    """Convert '-' to None, otherwise parse as float."""
    return None if value == "-" else float(value)


def _parse_quoted_string(value: str) -> str:
    """Remove surrounding quotes from a string."""
    if value.startswith('"') and value.endswith('"'):
        return value[1:-1]
    return value


def _split_log_line(line: str) -> list[str]:
    """Split ALB log line respecting quoted strings.

    ALB logs are space-delimited, but some fields are quoted strings
    that may contain spaces (e.g., user agent, request line).
    """
    # Regex pattern to match either:
    # - Quoted strings (including spaces inside quotes)
    # - Non-space sequences (regular fields)
    pattern = r'"[^"]*"|\S+'
    return re.findall(pattern, line)


def parse_access_log(line: str) -> AccessLogEntry:
    """Parse a single ALB access log line into an AccessLogEntry.

    Args:
        line: A single line from an ALB access log file

    Returns:
        AccessLogEntry object with parsed fields

    Raises:
        ValueError: If the log line cannot be parsed

    Example:
        >>> line = 'https 2018-07-02T22:23:00.186641Z app/my-lb/50dc6c495c0c9188 ...'
        >>> entry = parse_access_log(line)
        >>> entry.client_ip
        '192.168.131.39'
    """
    fields = _split_log_line(line.strip())

    # ALB access logs have a minimum of 28 fields (as of the latest format)
    if len(fields) < 17:
        raise ValueError(f"Invalid ALB access log line: expected at least 17 fields, got {len(fields)}")

    try:
        # Field positions based on AWS ALB access log format:
        # 0: type (http/https/h2/ws/wss)
        # 1: timestamp
        # 2: elb
        # 3: client:port
        # 4: target:port
        # 5: request_processing_time
        # 6: target_processing_time
        # 7: response_processing_time
        # 8: elb_status_code
        # 9: target_status_code
        # 10: received_bytes
        # 11: sent_bytes
        # 12: request (quoted string)
        # 13: user_agent (quoted string)
        # 14: ssl_cipher
        # 15: ssl_protocol
        # 16: target_group_arn
        # 17: trace_id (quoted string)
        # 18: domain_name (quoted string)
        # 19: chosen_cert_arn (quoted string)
        # 20: matched_rule_priority
        # 21: request_creation_time
        # 22: actions_executed (quoted string)
        # 23: redirect_url (quoted string)
        # 24: error_reason (quoted string)
        # 25: target_port_list (quoted string)
        # 26: target_status_code_list (quoted string)
        # 27: classification (quoted string)
        # 28: classification_reason (quoted string)

        # Parse client:port (field 3)
        client_parts = fields[3].rsplit(':', 1)
        client_ip = client_parts[0]
        client_port = int(client_parts[1])

        # Parse target:port (field 4) - may be "-" if no target
        target_ip = None
        target_port = None
        if fields[4] != "-":
            target_parts = fields[4].rsplit(':', 1)
            target_ip = target_parts[0]
            target_port = int(target_parts[1]) if len(target_parts) > 1 else None

        # Parse request line (field 12) - format: "METHOD URL PROTOCOL"
        request_line = _parse_quoted_string(fields[12])
        request_parts = request_line.split(' ', 2)
        request_method = request_parts[0] if len(request_parts) > 0 else "-"
        request_url = request_parts[1] if len(request_parts) > 1 else "-"
        request_protocol = request_parts[2] if len(request_parts) > 2 else "-"

        # Parse timestamps
        timestamp = datetime.fromisoformat(fields[1].replace('Z', '+00:00'))
        request_creation_time = datetime.fromisoformat(fields[21].replace('Z', '+00:00')) if len(fields) > 21 else timestamp

        # Build the AccessLogEntry
        entry = AccessLogEntry(
            type=fields[0],
            timestamp=timestamp,
            elb=fields[2],
            client_ip=client_ip,
            client_port=client_port,
            target_ip=target_ip,
            target_port=target_port,
            request_processing_time=float(fields[5]),
            target_processing_time=float(fields[6]),
            response_processing_time=float(fields[7]),
            elb_status_code=int(fields[8]),
            target_status_code=_parse_optional_int(fields[9]),
            received_bytes=int(fields[10]),
            sent_bytes=int(fields[11]),
            request_method=request_method,
            request_url=request_url,
            request_protocol=request_protocol,
            user_agent=_parse_quoted_string(fields[13]),
            ssl_cipher=_parse_optional_str(fields[14]),
            ssl_protocol=_parse_optional_str(fields[15]),
            target_group_arn=_parse_optional_str(fields[16]),
            trace_id=_parse_quoted_string(fields[17]),
            domain_name=_parse_optional_str(_parse_quoted_string(fields[18])) if len(fields) > 18 else None,
            chosen_cert_arn=_parse_optional_str(_parse_quoted_string(fields[19])) if len(fields) > 19 else None,
            matched_rule_priority=_parse_optional_str(fields[20]) if len(fields) > 20 else None,
            request_creation_time=request_creation_time,
            actions_executed=_parse_optional_str(_parse_quoted_string(fields[22])) if len(fields) > 22 else None,
            redirect_url=_parse_optional_str(_parse_quoted_string(fields[23])) if len(fields) > 23 else None,
            error_reason=_parse_optional_str(_parse_quoted_string(fields[24])) if len(fields) > 24 else None,
            target_port_list=_parse_optional_str(_parse_quoted_string(fields[25])) if len(fields) > 25 else None,
            target_status_code_list=_parse_optional_str(_parse_quoted_string(fields[26])) if len(fields) > 26 else None,
            classification=_parse_optional_str(_parse_quoted_string(fields[27])) if len(fields) > 27 else None,
            classification_reason=_parse_optional_str(_parse_quoted_string(fields[28])) if len(fields) > 28 else None,
        )

        if not all(math.isfinite(value) for value in (
            entry.request_processing_time, entry.target_processing_time, entry.response_processing_time
        )):
            raise ValueError("Non-finite phase duration")
        if not 100 <= entry.elb_status_code <= 599 or (
            entry.target_status_code is not None and not 100 <= entry.target_status_code <= 599
        ):
            raise ValueError("Invalid HTTP status")
        return entry

    except (IndexError, ValueError) as e:
        raise ValueError(f"Failed to parse ALB access log line: {e}") from e


def parse_access_log_file(file_path: str) -> list[AccessLogEntry]:
    """Parse an entire ALB access log file.

    Args:
        file_path: Path to the access log file

    Returns:
        List of AccessLogEntry objects
    """
    entries = []
    with open(file_path, 'r') as f:
        for line in f:
            line = line.strip()
            if line:
                entries.append(parse_access_log(line))
    return entries
