import gzip
import sys
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import Mock

import pytest

from libalb.cli import download, smoke


@pytest.mark.parametrize(
    "case", ["delayed", "duplicate", "unexpected", "disabled", "timeout", "404"]
)
def test_smoke(case, monkeypatch, sample_access_log_line, capsys):
    account = "123456789012"
    resource = "app/my-loadbalancer/50dc6c495c0c9188"
    arn = f"arn:aws:elasticloadbalancing:us-east-1:{account}:loadbalancer/{resource}"
    session = Mock(region_name="us-east-1")
    monkeypatch.setattr(download.boto3, "Session", Mock(return_value=session))
    client = session.client.return_value
    client.get_caller_identity.return_value = {"Account": account}
    client.describe_load_balancers.return_value = {
        "LoadBalancers": [{"LoadBalancerArn": arn, "LoadBalancerName": "my-loadbalancer"}]
    }
    client.describe_load_balancer_attributes.return_value = {
        "Attributes": [
            {"Key": "access_logs.s3.enabled", "Value": "false" if case == "disabled" else "true"},
            {"Key": "access_logs.s3.bucket", "Value": "logs"},
        ]
    }
    tags = []
    code = 404 if case in ("unexpected", "404") else 200

    def send(url, tag):
        tags.append(tag)
        return code

    monkeypatch.setattr(smoke, "request", send)
    monkeypatch.setattr(smoke.time, "sleep", lambda _: None)
    monkeypatch.setattr(smoke.shutil, "which", lambda _: "/bin/curl")
    now = datetime.now(timezone.utc)
    key = f"{account}_elasticloadbalancing_us-east-1_{resource.replace('/', '.')}_test.log.gz"
    page = [{"Contents": [dict(Key=key, LastModified=now, Size=100, ETag="tag")]}]
    paginator = client.get_paginator.return_value
    paginator.paginate.side_effect = (
        [[], page, page] if case in ("delayed", "timeout") else [page, page]
    )
    paths = []

    def fetch(bucket, key, dest):
        paths.append(Path(dest))
        line = sample_access_log_line.replace("2018-07-02T22:23:00.186641Z", now.isoformat())
        line = line.replace("200 200", f"{code} {code}")
        rows = [line.replace("curl/7.46.0", tag) for tag in tags] + [line]
        if case == "duplicate":
            rows.append(rows[0])
        paths[0].write_bytes(gzip.compress("\n".join(rows).encode()))

    client.download_file.side_effect = fetch
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "alb-logs-smoke",
            arn,
            "https://example.com/health",
            "--count",
            "2",
            "--expect",
            "404" if case == "404" else "200",
            "--timeout",
            "0" if case == "timeout" else "60",
        ],
    )
    result = smoke.main()
    output = capsys.readouterr()
    assert len(set(tags)) == (0 if case == "disabled" else 2)
    if case in ("delayed", "404"):
        assert result == 0 and "PASS" in output.out
        client.download_file.assert_called_once()
        assert paginator.paginate.call_count == (3 if case == "delayed" else 2)
    else:
        assert result == 1 and "FAIL" in output.err
    assert not any(p.exists() for p in paths)
