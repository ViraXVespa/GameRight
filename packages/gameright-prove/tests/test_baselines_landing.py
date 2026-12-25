from baselineslandingkit import LandingModeTestsBase  # noqa: E402,F401
"""Prove baselines landing-mode tests (issue #735).

The landing derivation on the ordinary landing path: two
branches bank different growth on the same baseline from the
same base; the second landing's working baseline is the merge
conflict itself, and `baselines_report` derives the landed
baseline over the merged tree from the claims read out of
git. Beyond-claim growth refuses without the raise pair and
banks under it, the raise recorded.

A claim standing inside its band (issue #924) derives the
same way: the merged file is judged against the greatest
size any version claimed for it, not against the cap.

The component tier's two-sided growth (issue #1286): two
branches grow different files of one component, the merged
total beyond either side's recorded total — the rise the
claims' per-file records cover composes unattended, and a
rise they do not cover still refuses.
"""
import json
import subprocess
import tempfile
import unittest
from pathlib import Path

import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "gameright-core" / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "gameright-godot" / "src"))

from gameright.prove.baselinereport import baselines_report
from gameright.prove.filecap import file_cap

CAP = "design/file-cap-baseline.json"
PY_ROUTES = "code_roots: [src]\nfile_types:\n  python:\n    extensions: [.py]\n    limit: 100\n"
BAND_ROUTES = "code_roots: [src]\nfile_types:\n  python:\n    extensions: [.py]\n    limit: 560\n"


def write(root: Path, rel: str, text: str) -> Path:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def sized(root: Path, rel: str, size: int) -> Path:
    return write(root, rel, "x" * size)





if __name__ == "__main__":
    unittest.main()
