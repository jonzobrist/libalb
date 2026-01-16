"""Unit tests for S3 reader functionality."""

import pytest
from libalb import s3_reader


class TestBoto3Check:
    """Tests for boto3 availability checking."""

    def test_has_boto3_flag(self) -> None:
        """Test that HAS_BOTO3 flag is set correctly."""
        # This will be True or False depending on whether boto3 is installed
        assert isinstance(s3_reader.HAS_BOTO3, bool)

    def test_check_boto3_without_boto3(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Test that check_boto3 raises ImportError when boto3 is not available."""
        # Mock boto3 as unavailable
        monkeypatch.setattr(s3_reader, 'HAS_BOTO3', False)

        with pytest.raises(ImportError, match="S3 functionality requires boto3"):
            s3_reader.check_boto3()


# Integration tests for S3 functionality would go in tests/integration/test_s3_integration.py
# Those tests would use moto (AWS mocking library) or real S3 buckets
