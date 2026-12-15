"""Prove baselines tests (issue #725): the mechanized re-save.

The fixtures are the shape audit's deciding steps, planted:
the fixed mapping (three checks, three baseline files), the
classification (standing / shrunk-or-vanished / grown-or-new,
the dupe half folded in), the save protocol (bank through the
owning check's own save; a raise refused without the pair and
banked with it, the raise recorded), and the verification
(the report's verdict after a save is a re-judgement's).
"""
import io
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "gameright-core" / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "gameright-godot" / "src"))

from gameright.core import cli
from gameright.core.found import Found
from gameright.godot.prove import script_cap
from gameright.prove.baselinereport import baselines_report
from gameright.prove.baselinejudge import classify
from gameright.prove.docssize import docs_size
from gameright.prove.filecap import file_cap

CAP = "design/file-cap-baseline.json"
DOCS = "design/docs-baseline.json"
SCRIPT = "design/script-cap-baseline.json"
PY_ROUTES = "code_roots: [src]\nfile_types:\n  python:\n    extensions: [.py]\n    limit: 100\n"
RULESET = "checks:\n  docs-size:\n    limit: 100\n    tiers:\n      guide:\n        limit: 1000\n        when: [\"docs/*.md\"]\n"
TIERS = (("guide", 1000, ("docs/*.md",)),)


def write(root: Path, rel: str, text: str) -> Path:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def sized(root: Path, rel: str, size: int) -> Path:
    return write(root, rel, "x" * size)


class ClassifyTests(unittest.TestCase):
    def test_dupe_fields_fold_into_the_same_verdicts(self):
        found = Found(fields={"baselined": 2, "unbaselined": 0, "stale": 0,
                              "dupes_baselined": 1, "dupes_unbaselined": 0, "dupes_stale": 1})
        verdict, counts = classify(found)
        self.assertEqual(verdict, "bankable")
        self.assertEqual(counts, {"standing": 3, "growth": 0, "stale": 1})

    def test_growth_outranks_stale(self):
        found = Found(fields={"baselined": 1, "unbaselined": 1, "stale": 1})
        self.assertEqual(classify(found)[0], "raise")

    def test_error_is_a_defect_and_no_fields_is_unjudged(self):
        self.assertEqual(classify(Found(fields={"error": "x"}))[0], "defect")
        self.assertEqual(classify(Found(fields={"files": 3}))[0], "unjudged")


class TreeTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)

    def records(self, rel):
        return json.loads((self.root / rel).read_text(encoding="utf-8"))


class NoBaselineTests(TreeTests):
    def test_no_standing_baseline_is_info_never_a_pass(self):
        found = baselines_report(self.root)
        self.assertEqual(found.status, "INFO")
        self.assertEqual(found.fields["baselines"], 0)


class FileCapFlowTests(TreeTests):
    def setUp(self):
        super().setUp()
        write(self.root, "design/routes.yaml", PY_ROUTES)
        sized(self.root, "src/big.py", 150)
        saved = file_cap(self.root, save_baseline=CAP)
        self.assertEqual(saved.status, "PASS", saved.lines)

    def test_current_reads_pass(self):
        found = baselines_report(self.root)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["file_cap"], "current")

    def test_shrink_is_bankable_and_save_banks_and_verifies(self):
        sized(self.root, "src/big.py", 120)
        found = baselines_report(self.root)
        self.assertEqual(found.fields["file_cap"], "bankable")
        self.assertEqual(found.status, "FAIL")
        banked = baselines_report(self.root, save=True)
        self.assertEqual(banked.status, "PASS", banked.lines)
        self.assertEqual(banked.fields["file_cap"], "banked")
        self.assertEqual(self.records(CAP)[0]["bytes"], 120)

    def test_growth_refuses_without_the_pair_and_banks_with_it(self):
        sized(self.root, "src/big.py", 200)
        found = baselines_report(self.root)
        self.assertEqual(found.fields["file_cap"], "raise")
        refused = baselines_report(self.root, save=True)
        self.assertEqual(refused.status, "FAIL", refused.lines)
        self.assertEqual(refused.fields["file_cap"], "refused")
        self.assertEqual(self.records(CAP)[0]["bytes"], 150)
        banked = baselines_report(
            self.root, save=True, allowance=("deliberate fixture growth", "#725")
        )
        self.assertEqual(banked.status, "PASS", banked.lines)
        entry = self.records(CAP)[0]
        self.assertEqual(entry["bytes"], 200)
        self.assertEqual(entry["raises"][0]["issue"], "#725")

    def test_vanished_entry_is_bankable(self):
        (self.root / "src/big.py").unlink()
        sized(self.root, "src/small.py", 10)
        found = baselines_report(self.root)
        self.assertEqual(found.fields["file_cap"], "bankable")

    def test_unreadable_baseline_is_a_defect(self):
        write(self.root, CAP, "not a baseline\n")
        found = baselines_report(self.root)
        self.assertEqual(found.fields["file_cap"], "defect")
        self.assertEqual(found.status, "FAIL")


class DocsFlowTests(TreeTests):
    def setUp(self):
        super().setUp()
        write(self.root, "design/prove_rules.yaml", RULESET)
        sized(self.root, "docs/guide.md", 1500)
        saved = docs_size(self.root, limit=100, tiers=TIERS, save_baseline=DOCS)
        self.assertEqual(saved.status, "PASS", saved.lines)

    def test_current_then_shrink_banks_through_the_ruleset_save(self):
        found = baselines_report(self.root)
        self.assertEqual(found.fields["docs_size"], "current", found.lines)
        sized(self.root, "docs/guide.md", 1200)
        self.assertEqual(baselines_report(self.root).fields["docs_size"], "bankable")
        banked = baselines_report(self.root, save=True)
        self.assertEqual(banked.status, "PASS", banked.lines)
        self.assertEqual(self.records(DOCS)[0]["bytes"], 1200)

    def test_baseline_without_a_ruleset_is_unjudged(self):
        (self.root / "design/prove_rules.yaml").unlink()
        found = baselines_report(self.root)
        self.assertEqual(found.fields["docs_size"], "unjudged")
        self.assertEqual(found.status, "FAIL")


class ScriptFlowTests(TreeTests):
    def test_script_cap_member_judges_and_raises(self):
        # script-cap has no per-type declaration layer: its cap
        # is the standing 10,000, so the fixture plants real debt.
        sized(self.root, "scripts/big.gd", 10_500)
        saved = script_cap(self.root, save_baseline=SCRIPT)
        self.assertEqual(saved.status, "PASS", saved.lines)
        self.assertEqual(baselines_report(self.root).fields["script_cap"], "current")
        sized(self.root, "scripts/big.gd", 11_000)
        self.assertEqual(baselines_report(self.root).fields["script_cap"], "raise")


class BoundaryTests(TreeTests):
    def run_cli(self, argv):
        stream = io.StringIO()
        code = cli.main(argv, stream=stream, log_root=self.root)
        return code, stream.getvalue().splitlines()

    def test_pair_without_save_refuses_before_any_write(self):
        code, lines = self.run_cli(
            ["prove", "baselines", "--root", str(self.root),
             "--allow-raise", "a reason", "--raise-issue", "#725"]
        )
        self.assertEqual(code, 1)
        self.assertIn("error=allow-raise-without-save", lines[-1])

    def test_half_a_pair_refuses(self):
        code, lines = self.run_cli(
            ["prove", "baselines", "--root", str(self.root),
             "--save", "--allow-raise", "a reason"]
        )
        self.assertEqual(code, 1)
        self.assertIn("error=allow-raise-incomplete", lines[-1])

    def test_landing_with_without_save_refuses_before_any_write(self):
        code, lines = self.run_cli(
            ["prove", "baselines", "--root", str(self.root),
             "--landing-with", "origin/main"]
        )
        self.assertEqual(code, 1)
        self.assertIn("error=landing-without-save", lines[-1])


class LandingModeTests(unittest.TestCase):
    """Issue #735: the landing derivation on the ordinary
    landing path. Two branches bank different growth on the
    same baseline from the same base; the second landing's
    working baseline is the merge conflict itself, and the
    command derives the landed baseline over the merged tree
    from the claims read out of git — a sibling landing is
    an ordinary event, and deriving the landed baseline
    again changes nothing."""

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
