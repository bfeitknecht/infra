"""Free memory guard (macOS vm_stat): wait before a heavy process starts.

The Mac has 16 GB and no swap. Two big designs open next to a render once ran it out of
memory. Every heavy step here runs alone and waits until enough memory is free.
"""

from __future__ import annotations

import re
import subprocess
import sys
import time


def free_gb() -> float:
    try:
        out = subprocess.run(["vm_stat"], capture_output=True, text=True, check=True).stdout
    except (OSError, subprocess.CalledProcessError):
        return float("inf")  # not macOS: no guard
    page = int(re.search(r"page size of (\d+)", out)[1])
    pages = sum(
        int(re.search(rf"{k}:\s+(\d+)", out)[1])
        for k in ("Pages free", "Pages inactive", "Pages speculative")
    )
    return pages * page / 1e9


def wait_free(need_gb: float = 2.0, timeout_s: int = 600) -> None:
    t0 = time.time()
    while (f := free_gb()) < need_gb:
        if time.time() - t0 > timeout_s:
            sys.exit(f"only {f:.1f} GB free after {timeout_s} s (need {need_gb}): close other designs")
        print(f"  waiting for memory: {f:.1f} GB free, need {need_gb}", file=sys.stderr)
        time.sleep(15)
