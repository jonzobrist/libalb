"""Unit tests for access log parsing."""

import pytest
from datetime import datetime
from libalb.access_logs import AccessLogEntry, parse_access_log


class TestAccessLogEntry:
    """Tests for AccessLogEntry dataclass."""

    def test_access_log_entry_creation(self) -> None:
        """Test that we can create an AccessLogEntry with all required fields."""
        entry = AccessLogEntry(
            type="https",
            timestamp=datetime.now(),
            elb="app/my-loadbalancer/50dc6c495c0c9188",
            client_ip="192.168.131.39",
            client_port=2817,
            target_ip="10.0.0.1",
            target_port=80,
            request_processing_time=0.000,
            target_processing_time=0.001,
            response_processing_time=0.000,
            elb_status_code=200,
            target_status_code=200,
            received_bytes=34,
            sent_bytes=366,
            request_method="GET",
            request_url="https://www.example.com:443/",
            request_protocol="HTTP/2.0",
            user_agent="curl/7.46.0",
            ssl_cipher="ECDHE-RSA-AES128-GCM-SHA256",
            ssl_protocol="TLSv1.2",
            target_group_arn="arn:aws:elasticloadbalancing:us-east-2:123456789012:targetgroup/my-targets/73e2d6bc24d8a067",
            trace_id="Root=1-58337262-36d228ad5d99923122bbe354",
            domain_name="www.example.com",
            chosen_cert_arn="arn:aws:acm:us-east-2:123456789012:certificate/12345678-1234-1234-1234-123456789012",
            matched_rule_priority="0",
            request_creation_time=datetime.now(),
            actions_executed="forward",
            redirect_url="-",
            error_reason="-",
            target_port_list="10.0.0.1:80",
            target_status_code_list="200",
            classification="-",
            classification_reason="-",
        )
        assert entry.client_ip == "192.168.131.39"
        assert entry.elb_status_code == 200


class TestParseAccessLog:
    """Tests for parse_access_log function."""

    def test_parse_valid_access_log_line(self, sample_access_log_line: str) -> None:
        """Test parsing a valid access log line."""
        entry = parse_access_log(sample_access_log_line)

        # Verify basic fields
        assert entry.type == "https"
        assert entry.elb == "app/my-loadbalancer/50dc6c495c0c9188"

        # Verify client info
        assert entry.client_ip == "192.168.131.39"
        assert entry.client_port == 2817

        # Verify target info
        assert entry.target_ip == "10.0.0.1"
        assert entry.target_port == 80

        # Verify timing
        assert entry.request_processing_time == 0.000
        assert entry.target_processing_time == 0.001
        assert entry.response_processing_time == 0.000

        # Verify status codes
        assert entry.elb_status_code == 200
        assert entry.target_status_code == 200

        # Verify request details
        assert entry.request_method == "GET"
        assert entry.request_url == "https://www.example.com:443/"
        assert entry.request_protocol == "HTTP/2.0"

        # Verify TLS info
        assert entry.ssl_cipher == "ECDHE-RSA-AES128-GCM-SHA256"
        assert entry.ssl_protocol == "TLSv1.2"

        # Verify user agent
        assert entry.user_agent == "curl/7.46.0"

        # Verify trace ID
        assert entry.trace_id == "Root=1-58337262-36d228ad5d99923122bbe354"

    def test_parse_access_log_with_no_target(self) -> None:
        """Test parsing a log line where target is not available."""
        log_line = (
            'http 2018-07-02T22:23:00.186641Z app/my-lb/50dc6c495c0c9188 '
            '192.168.1.1:1234 - 0.000 -1 -1 503 - 0 0 '
            '"GET http://example.com/ HTTP/1.1" "curl/7.0" '
            '- - - '
            '"Root=1-58337262-36d228ad5d99923122bbe354" "example.com" '
            '"-" 0 2018-07-02T22:22:48.364000Z "forward" "-" "-" "-" "-" "-" "-"'
        )
        entry = parse_access_log(log_line)

        assert entry.target_ip is None
        assert entry.target_port is None
        assert entry.target_status_code is None

    def test_parse_access_log_invalid_line(self) -> None:
        """Test that invalid log lines raise ValueError."""
        with pytest.raises(ValueError, match="Invalid ALB access log line"):
            parse_access_log("not enough fields")

    def test_parse_access_log_malformed_data(self) -> None:
        """Test that malformed data raises ValueError."""
        log_line = (
            'https 2018-07-02T22:23:00.186641Z app/my-lb/50dc6c495c0c9188 '
            'INVALID_CLIENT_PORT 10.0.0.1:80 0.000 0.001 0.000 200 200 34 366 '
            '"GET http://example.com/ HTTP/1.1" "curl/7.0" '
            '- - - '
            '"Root=1-123" "example.com" "-" 0 2018-07-02T22:22:48.364000Z'
        )
        with pytest.raises(ValueError, match="Failed to parse"):
            parse_access_log(log_line)
