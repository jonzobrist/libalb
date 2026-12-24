import csv
import gzip
import json
import subprocess
import sys
from pathlib import Path


def analyze(directory, *args):
    return subprocess.run(
        [sys.executable, "-m", "libalb.cli.analyze", str(directory), *args],
        capture_output=True,
        text=True,
    )


def test_window(tmp_path, sample_access_log_line):
    (tmp_path / "a.log").write_text(sample_access_log_line)
    result = analyze(tmp_path, "--start", "2018-07-02")
    assert result.returncode == 0 and "Total Requests: 1" in result.stdout


def test_mixed_delivery(tmp_path, sample_access_log_line):
    from unittest.mock import Mock

    from libalb.cli.download import LogDownloader
    from libalb.cli.manager import ALBLogsManager
    from libalb.incident import parse_datetime

    resource = "app/my-loadbalancer/50dc6c495c0c9188"
    arn = "arn:aws:elasticloadbalancing:us-east-1:123456789012:loadbalancer/" + resource
    alb = {"LoadBalancerArn": arn, "LoadBalancerName": "my-loadbalancer"}
    key = (
        "123456789012_elasticloadbalancing_us-east-1_"
        + resource.replace("/", ".")
        + "_date_ip_rand.log.gz"
    )

    def obj(name):
        return dict(Key=name, LastModified=parse_datetime("2018-07-03"), Size=100, ETag="tag")

    s3 = Mock()
    s3.get_paginator.return_value.paginate.return_value = [
        {"Contents": [obj("conn_log_" + key), obj(key.replace("9188", "91880"))]},
        {"Contents": [obj(key)]},
    ]
    line = sample_access_log_line.replace("200 200", "502 -")

    def fetch(bucket, name, dest):
        Path(dest).write_bytes(
            gzip.compress(
                (
                    "\n".join(
                        [
                            line,
                            line.replace("22:23:00", "22:24:00"),
                            line.replace(resource, "app/other/id"),
                        ]
                    )
                ).encode()
            )
        )

    s3.download_file.side_effect = fetch
    for cls in (ALBLogsManager, LogDownloader):
        client = cls.__new__(cls)
        client.region = "us-east-1"
        client.account_id = "123456789012"
        client.s3_client = s3
        client.get_logging_config = Mock(return_value={"s3.enabled": "true", "s3.bucket": "logs"})
        if cls is ALBLogsManager:
            assert client.list_log_files(alb) == [key]
    client.output_dir = tmp_path
    client.metadata_dir = tmp_path / ".metadata"
    client.metadata_dir.mkdir()
    client.workers = 1
    assert client.download_logs(alb, end_time=parse_datetime("2018-07-02"))["total"] == 0
    assert client.download_logs(alb, decompress=False)["downloaded"] == 1
    assert client.download_logs(alb, decompress=False)["skipped"] == 1
    s3.download_file.assert_called_once()
    args = (
        "--start",
        "2018-07-02T15:23:00.186641-07:00",
        "--end",
        "2018-07-02T22:23:00.186641Z",
        "--alb",
        resource,
        "--status",
        "5xx",
    )
    result = analyze(tmp_path, *args, "--output", "json")
    assert result.returncode == 0, result.stderr
    (row,) = json.loads(result.stdout)
    assert row["target_status_code"] is None and row["elb"] == resource
    assert "ALB=502 target_status=-" in analyze(tmp_path, *args).stdout


def test_formats(tmp_path, sample_access_log_line):
    line = sample_access_log_line.replace("200 200", "500 500").replace("0.001", "3.001")
    path = tmp_path / "sample.log"
    path.write_text(line)
    args = ("--errors", "--slow", "2")
    result = analyze(tmp_path, *args)
    assert "target_status=500" in result.stdout and "target_time=3.001s" in result.stdout
    csv_result = analyze(tmp_path, *args, "--output", "csv")
    (row,) = csv.DictReader(csv_result.stdout.splitlines())
    assert row["target_status_code"] == "500"
    path.unlink()
    (tmp_path / "sample.log.gz").write_bytes(gzip.compress(line.encode()))
    assert analyze(tmp_path, *args).stdout == result.stdout
    assert analyze(tmp_path, *args, "--output", "csv").stdout == csv_result.stdout


def test_input_errors(tmp_path, sample_access_log_line):
    assert analyze(tmp_path).returncode == 1
    path = tmp_path / "sample.log"
    path.write_text(sample_access_log_line)
    empty = analyze(tmp_path, "--status", "404", "--output", "json")
    assert empty.returncode == 0 and json.loads(empty.stdout) == []
    assert analyze(tmp_path, "--start", "2025-01-01", "--end", "2024-01-01").returncode == 2
    path.write_text("bad\n" + sample_access_log_line)
    result = analyze(tmp_path, "--output", "json")
    assert result.returncode == 1 and len(json.loads(result.stdout)) == 1
    assert "sample.log:1" in result.stderr
    (tmp_path / "bad.log.gz").write_bytes(b"bad")
    assert "2 input errors" in analyze(tmp_path).stderr


def test_s3_retry_and_failure(tmp_path):
    from unittest.mock import patch

    from botocore.exceptions import ClientError

    from libalb.cli.download import LogDownloader

    with patch("libalb.cli.download.boto3.Session") as session:
        downloader = LogDownloader(str(tmp_path), region="us-east-1")
        calls = session.return_value.client.call_args_list
        config = next(c.kwargs["config"] for c in calls if c.args == ("s3",))
        assert config.retries == {"mode": "standard", "total_max_attempts": 4}
        downloader.s3_client.get_paginator.return_value.paginate.side_effect = ClientError(
            {"Error": {"Code": "AccessDenied", "Message": "denied"}}, "ListObjectsV2"
        )
        with patch.object(
            downloader,
            "get_logging_config",
            return_value={"s3.enabled": "true", "s3.bucket": "logs"},
        ):
            assert (
                downloader.download_logs({"LoadBalancerArn": "arn", "LoadBalancerName": "test"})[
                    "failed"
                ]
                == 1
            )


def test_summary_and_incomplete_timings(tmp_path, sample_access_log_line, monkeypatch, capsys):
    from libalb.cli.analyze import main

    (tmp_path / "test.log").write_text(sample_access_log_line.replace("0.001", "-1"))
    monkeypatch.setattr(sys, "argv", ["alb-logs-analyze", str(tmp_path), "--summary"])
    assert main() == 0
    out = capsys.readouterr().out
    assert "Incomplete timings: 1" in out and "Average:" not in out and "Top " not in out
