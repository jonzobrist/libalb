"""Run from the checkout with python -m tests.benchmark_summary on Linux."""

import resource
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from tests.conftest import sample_access_log_line

if __name__ == "__main__":
    with TemporaryDirectory() as folder:
        line = sample_access_log_line.__wrapped__()
        for size in (1000, 100000):
            with (Path(folder) / "sample.log").open("w") as stream:
                for index in range(size):
                    print(line.replace("443/", f"443/{index}"), file=stream)
            result = subprocess.run(
                [sys.executable, "-m", "libalb.cli.analyze", folder, "--summary"],
                check=True,
                text=True,
                capture_output=True,
            )
            assert f"Total Requests: {size}\n" in result.stdout
            print(
                size, resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss, "KiB cumulative peak"
            )
