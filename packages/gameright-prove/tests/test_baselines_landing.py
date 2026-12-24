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

    def test_two_sided_component_growth_derives_unattended(self):
        # Issue #1286's specimen, reduced: two branches grow
        # different files of one component from a shared
        # ancestor, each growth banked under its pair; the
        # merged tree's component total is the ancestor plus
        # both growths, beyond either side's recorded total.
        # Every byte of the rise stands in the claims'
        # per-file records, so the derivation composes it
        # with no pair of its own: the component record
        # carries the union of the two sides' recorded
        # raises and no synthesized one, and the composed
        # baseline stands as a fixed point.
        write(
            self.root,
            "design/routes.yaml",
            "code_roots: [src]\n"
            "file_types:\n"
            "  python:\n"
            "    extensions: [.py]\n"
            "    limit: 100\n"
            "file_components:\n"
            "  core:\n"
            "    paths: [src/*]\n",
        )
        sized(self.root, "src/a.py", 150)
        sized(self.root, "src/b.py", 100)
        saved = file_cap(self.root, save_baseline=CAP)
        self.assertEqual(saved.status, "PASS", saved.lines)
        self._commit_all("base: core banked at 250")
        self._git("checkout", "-b", "branch-a")
        sized(self.root, "src/a.py", 200)
        saved = file_cap(
            self.root, save_baseline=CAP,
            allow_raise=("alpha growth", "#111"),
        )
        self.assertEqual(saved.status, "PASS", saved.lines)
        self._commit_all("branch A: a.py grows, core at 300")
        self._git("checkout", "main")
        self._git("checkout", "-b", "branch-b")
        sized(self.root, "src/b.py", 160)
        saved = file_cap(
            self.root, save_baseline=CAP,
            allow_raise=("beta growth", "#222"),
        )
        self.assertEqual(saved.status, "PASS", saved.lines)
        self._commit_all("branch B: b.py grows, core at 310")
        self._git("checkout", "main")
        self._git("merge", "--no-ff", "-m", "land A", "branch-a")
        self._git("checkout", "branch-b")
        self._git(
            "merge", "--no-commit", "--no-ff", "main", check=False
        )
        found = baselines_report(
            self.root, save=True, landing_with="MERGE_HEAD"
        )
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["file_cap"], "banked")
        data = json.loads((self.root / CAP).read_text(encoding="utf-8"))
        core = next(r for r in data if r.get("component") == "core")
        self.assertEqual(core["bytes"], 360)
        raises = sorted(
            (r["from"], r["to"], r["issue"]) for r in core["raises"]
        )
        self.assertEqual(
            raises,
            [(250, 300, "#111"), (250, 310, "#222")],
        )
        self._commit_all("land B: baseline derived at landing")
        landed = (self.root / CAP).read_bytes()
        again = baselines_report(
            self.root, save=True, landing_with="HEAD"
        )
        self.assertEqual(again.status, "PASS", again.lines)
        self.assertEqual((self.root / CAP).read_bytes(), landed)

    def test_uncovered_component_rise_still_refuses(self):
        # The other side of #1286's line: a component rise
        # the claims do not cover — here an unrecorded
        # member grown on the merged tree alone, beyond the
        # share it held in the fullest claim's total —
        # refuses for a pair exactly as before.
        write(
            self.root,
            "design/routes.yaml",
            "code_roots: [src]\n"
            "file_types:\n"
            "  python:\n"
            "    extensions: [.py]\n"
            "    limit: 100\n"
            "file_components:\n"
            "  core:\n"
            "    paths: [src/*]\n",
        )
        sized(self.root, "src/a.py", 150)
        sized(self.root, "src/b.py", 100)
        saved = file_cap(self.root, save_baseline=CAP)
        self.assertEqual(saved.status, "PASS", saved.lines)
        self._commit_all("base: core banked at 250")
        self._git("checkout", "-b", "branch-a")
        sized(self.root, "src/a.py", 200)
        saved = file_cap(
            self.root, save_baseline=CAP,
            allow_raise=("alpha growth", "#111"),
        )
        self.assertEqual(saved.status, "PASS", saved.lines)
        self._commit_all("branch A: a.py grows, core at 300")
        self._git("checkout", "main")
        self._git("checkout", "-b", "branch-b")
        sized(self.root, "src/b.py", 160)
        saved = file_cap(
            self.root, save_baseline=CAP,
            allow_raise=("beta growth", "#222"),
        )
        self.assertEqual(saved.status, "PASS", saved.lines)
        self._commit_all("branch B: b.py grows, core at 310")
        self._git("checkout", "main")
        self._git("merge", "--no-ff", "-m", "land A", "branch-a")
        self._git("checkout", "branch-b")
        self._git(
            "merge", "--no-commit", "--no-ff", "main", check=False
        )
        sized(self.root, "src/c.py", 50)
        refused = baselines_report(
            self.root, save=True, landing_with="MERGE_HEAD"
        )
        self.assertEqual(refused.status, "FAIL", refused.lines)
        self.assertEqual(refused.fields["file_cap"], "refused")
        self.assertTrue(
            any("component core would rise" in line
                for line in refused.lines),
            refused.lines,
        )
        standing = (self.root / CAP).read_text(encoding="utf-8")
        self.assertIn("<<<<<<<", standing)

    def test_band_claim_derives_at_landing_under_the_pair(self):
        # Issue #924: the claim stands inside the band — 420
        # recorded under a 560 cap — and the branch grows the
        # file inside the band, unbanked. The derivation keeps
        # the claim: growth beyond every claim refuses without
        # the pair, and banks under it at the measured size
        # with the raise recorded.
        write(self.root, "design/routes.yaml", BAND_ROUTES)
        sized(self.root, "src/signals.py", 420)
        write(
            self.root, CAP,
            json.dumps([{"path": "src/signals.py", "bytes": 420}]),
        )
        self._commit_all("base: signals.py claimed at 420 in the band")
        self._git("checkout", "-b", "branch-gale")
        sized(self.root, "src/signals.py", 549)
        self._commit_all("branch gale: signals.py grows in the band")
        self._git("checkout", "main")
        self._git(
            "merge", "--no-commit", "--no-ff", "branch-gale", check=False
        )
        refused = baselines_report(
            self.root, save=True, landing_with="MERGE_HEAD"
        )
        self.assertEqual(refused.status, "FAIL", refused.lines)
        self.assertEqual(refused.fields["file_cap"], "refused")
        self.assertEqual(self._records(CAP)["src/signals.py"]["bytes"], 420)
        banked = baselines_report(
            self.root, save=True, landing_with="MERGE_HEAD",
            allowance=("the gale growth earned its size", "#663"),
        )
        self.assertEqual(banked.status, "PASS", banked.lines)
        entry = self._records(CAP)["src/signals.py"]
        self.assertEqual(entry["bytes"], 549)
        self.assertEqual(
            entry["raises"],
            [{"from": 420, "to": 549,
              "reason": "the gale growth earned its size",
              "issue": "#663"}],
        )


class RenderFormTests(LandingModeTests):
    """Issue #1943: the derivation as a render invokes it —
    under a stood-down gate, beyond-claim growth is reported
    as a measurement and nothing is written; the save act
    on the same tree refuses as it always has, and a defect
    fails the render too."""

    RULESET = "checks:\n  file-cap:\n    gate: off\n"

    def _gate_off_merge(self):
        write(self.root, "design/prove_rules.yaml", self.RULESET)
        sized(self.root, "src/big.py", 150)
        saved = file_cap(self.root, save_baseline=CAP)
        self.assertEqual(saved.status, "PASS", saved.lines)
        self._commit_all("base: big.py banked at 150, gate off")
        self._git("checkout", "-b", "branch-c")
        sized(self.root, "src/big.py", 260)
        self._commit_all("branch C: big.py grows, unbanked")
        self._git("checkout", "main")
        self._git(
            "merge", "--no-commit", "--no-ff", "branch-c", check=False
        )

    def test_render_measures_growth_under_a_stood_down_gate(self):
        self._gate_off_merge()
        found = baselines_report(
            self.root, save=True, landing_with="MERGE_HEAD", render=True
        )
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["file_cap"], "measured")
        self.assertEqual(found.fields["measured"], "file-cap")
        self.assertEqual(found.fields["refused"], 0)
        self.assertTrue(
            any("measured, not blocking" in line for line in found.lines),
            found.lines,
        )
        # Nothing was written: the banked record stands at 150.
        self.assertEqual(self._records(CAP)["src/big.py"]["bytes"], 150)

    def test_the_save_act_on_the_same_tree_still_refuses(self):
        self._gate_off_merge()
        refused = baselines_report(
            self.root, save=True, landing_with="MERGE_HEAD"
        )
        self.assertEqual(refused.status, "FAIL", refused.lines)
        self.assertEqual(refused.fields["file_cap"], "refused")

    def test_render_with_the_gate_on_still_refuses(self):
        write(self.root, "design/prove_rules.yaml", "checks:\n  file-cap:\n    gate: on\n")
        sized(self.root, "src/big.py", 150)
        saved = file_cap(self.root, save_baseline=CAP)
        self.assertEqual(saved.status, "PASS", saved.lines)
        self._commit_all("base: big.py banked at 150, gate on")
        self._git("checkout", "-b", "branch-c")
        sized(self.root, "src/big.py", 260)
        self._commit_all("branch C: big.py grows, unbanked")
        self._git("checkout", "main")
        self._git(
            "merge", "--no-commit", "--no-ff", "branch-c", check=False
        )
        refused = baselines_report(
            self.root, save=True, landing_with="MERGE_HEAD", render=True
        )
        self.assertEqual(refused.status, "FAIL", refused.lines)
        self.assertEqual(refused.fields["file_cap"], "refused")


if __name__ == "__main__":
    unittest.main()
