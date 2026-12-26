from __future__ import annotations
import sys
from pathlib import Path


# The recorder's parts and the usage mapper live beside and above
# this file (record.py's split under #309; the usage mapper at
# benchmarks/): make them importable both when this file runs as a
# script and when the benchmark suites load it by path.
_RUNNER_DIR = Path(__file__).resolve().parent.parent


_BENCH_DIR = _RUNNER_DIR.parent


_REPO_ROOT = _BENCH_DIR.parent.parent


for _p in (str(_RUNNER_DIR), str(_BENCH_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)
