"""
Pytest configuration and shared fixtures.

This file is automatically loaded by pytest and provides fixtures
that can be used across all tests.
"""

import pytest
from pathlib import Path


@pytest.fixture
def sample_access_log_line() -> str:
    """Sample ALB access log line for testing."""
    return (
        'https 2018-07-02T22:23:00.186641Z app/my-loadbalancer/50dc6c495c0c9188 '
        '192.168.131.39:2817 10.0.0.1:80 0.000 0.001 0.000 200 200 34 366 '
        '"GET https://www.example.com:443/ HTTP/2.0" "curl/7.46.0" '
        'ECDHE-RSA-AES128-GCM-SHA256 TLSv1.2 '
        'arn:aws:elasticloadbalancing:us-east-2:123456789012:targetgroup/my-targets/73e2d6bc24d8a067 '
        '"Root=1-58337262-36d228ad5d99923122bbe354" "www.example.com" '
        '"arn:aws:acm:us-east-2:123456789012:certificate/12345678-1234-1234-1234-123456789012" '
        '0 2018-07-02T22:22:48.364000Z "forward" "-" "-" "10.0.0.1:80" "200" "-" "-"'
    )


@pytest.fixture
def sample_connection_log_line() -> str:
    """Sample ALB connection log line for testing."""
    return (
        '2023-01-15T12:30:45.123456Z app/my-loadbalancer/50dc6c495c0c9188 '
        '192.168.1.100:54321 443 TLSv1.3 TLS_AES_128_GCM_SHA256 0.003 '
        '- - - -'
    )


@pytest.fixture
def sample_health_log_line() -> str:
    """Sample ALB health check log line for testing."""
    return (
        '2023-01-15T12:30:45.123456Z app/my-loadbalancer/50dc6c495c0c9188 '
        '10.0.1.10 80 '
        'arn:aws:elasticloadbalancing:us-east-2:123456789012:targetgroup/my-targets/73e2d6bc24d8a067 '
        'HTTP 80 /health 200 0.001 healthy - -'
    )


@pytest.fixture
def tmp_log_file(tmp_path: Path) -> Path:
    """Create a temporary log file for testing."""
    log_file = tmp_path / "test.log"
    return log_file
