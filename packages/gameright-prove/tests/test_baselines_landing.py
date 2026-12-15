"""Prove baselines landing-mode tests (issue #735).

The landing derivation on the ordinary landing path: two
branches bank different growth on the same baseline from the
same base; the second landing's working baseline is the merge
conflict itself, and `baselines_report` derives the landed
baseline over the merged tree from the claims read out of
git. Beyond-claim growth refuses without the raise pair and
banks under it, the raise recorded.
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


def write(root: Path, rel: str, text: str) -> Path:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def sized(root: Path, rel: str, size: int) -> Path:
    return write(root, rel, "x" * size)


class LandingModeTests(unittest.TestCase):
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

    def test_conflicted_baseline_derives_over_the_merged_tree(self):
        self._two_branch_tree()
        standing = (self.root / CAP).read_text(encoding="utf-8")
        self.assertIn("<<<<<<<", standing)
        found = baselines_report(
            self.root, save=True, landing_with="MERGE_HEAD"
        )
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["file_cap"], "banked")
        self.assertEqual(found.fields["landing_with"], "MERGE_HEAD")
        self.assertTrue(
            any("re-derived at landing" in line for line in found.lines),
            found.lines,
        )
        self.assertTrue(
            any("idempotent" in line for line in found.lines), found.lines
        )
        records = self._records(CAP)
        self.assertEqual(records["src/big.py"]["bytes"], 200)
        self.assertEqual(
            records["src/big.py"]["raises"],
            [{"from": 150, "to": 200, "reason": "alpha growth",
              "issue": "#111"}],
        )
        self.assertEqual(records["src/other.py"]["bytes"], 180)
        self.assertEqual(
            records["src/other.py"]["raises"],
            [{"from": None, "to": 180, "reason": "beta entry",
              "issue": "#222"}],
        )
        self._commit_all("land B: baseline derived at landing")
        landed = (self.root / CAP).read_bytes()
        again = baselines_report(
            self.root, save=True, landing_with="HEAD"
        )
        self.assertEqual(again.status, "PASS", again.lines)
        self.assertEqual((self.root / CAP).read_bytes(), landed)

    def test_beyond_claim_growth_refuses_then_banks_under_the_pair(self):
        sized(self.root, "src/big.py", 150)
        saved = file_cap(self.root, save_baseline=CAP)
        self.assertEqual(saved.status, "PASS", saved.lines)
        self._commit_all("base: big.py banked at 150")
        self._git("checkout", "-b", "branch-c")
        sized(self.root, "src/big.py", 260)
        self._commit_all("branch C: big.py grows, unbanked")
        self._git("checkout", "main")
        self._git(
            "merge", "--no-commit", "--no-ff", "branch-c", check=False
        )
        refused = baselines_report(
            self.root, save=True, landing_with="MERGE_HEAD"
        )
        self.assertEqual(refused.status, "FAIL", refused.lines)
        self.assertEqual(refused.fields["file_cap"], "refused")
        self.assertEqual(self._records(CAP)["src/big.py"]["bytes"], 150)
        banked = baselines_report(
            self.root, save=True, landing_with="MERGE_HEAD",
            allowance=("the merge combined growth", "#735"),
        )
        self.assertEqual(banked.status, "PASS", banked.lines)
        entry = self._records(CAP)["src/big.py"]
        self.assertEqual(entry["bytes"], 260)
        self.assertEqual(
            entry["raises"],
            [{"from": 150, "to": 260,
              "reason": "the merge combined growth", "issue": "#735"}],
        )


if __name__ == "__main__":
    unittest.main()
