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


class LandingModeTestsBase(unittest.TestCase):
    """The #691 geometry at command level, and the
    beyond-claim discipline on the landing path."""
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name) / "tree"
        self.root.mkdir()
        self._git("init", "-b", "main")
        self._git("config", "user.name", "Landing Test")
        self._git("config", "user.email", "landing@example.invalid")
        write(self.root, "design/routes.yaml", PY_ROUTES)
    def _git(self, *args, check=True):
        result = subprocess.run(
            ["git", "-C", str(self.root), *args],
            capture_output=True,
            text=True,
        )
        if check:
            self.assertEqual(result.returncode, 0, result.stderr)
        return result
    def _commit_all(self, message):
        self._git("add", "-A")
        self._git("commit", "-m", message)
    def _records(self, rel):
        data = json.loads((self.root / rel).read_text(encoding="utf-8"))
        return {record["path"]: record for record in data}
    def _two_branch_tree(self):
        sized(self.root, "src/big.py", 150)
        saved = file_cap(self.root, save_baseline=CAP)
        self.assertEqual(saved.status, "PASS", saved.lines)
        self._commit_all("base: big.py banked at 150")
        self._git("checkout", "-b", "branch-a")
        sized(self.root, "src/big.py", 200)
        saved = file_cap(
            self.root, save_baseline=CAP,
            allow_raise=("alpha growth", "#111"),
        )
        self.assertEqual(saved.status, "PASS", saved.lines)
        self._commit_all("branch A: big.py grows to 200")
        self._git("checkout", "main")
        self._git("checkout", "-b", "branch-b")
        sized(self.root, "src/other.py", 180)
        saved = file_cap(
            self.root, save_baseline=CAP,
            allow_raise=("beta entry", "#222"),
        )
        self.assertEqual(saved.status, "PASS", saved.lines)
        self._commit_all("branch B: other.py enters at 180")
        self._git("checkout", "main")
        self._git("merge", "--no-ff", "-m", "land A", "branch-a")
        self._git("checkout", "branch-b")
        self._git(
            "merge", "--no-commit", "--no-ff", "main", check=False
        )
