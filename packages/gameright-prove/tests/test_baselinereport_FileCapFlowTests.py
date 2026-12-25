import json
import sys
import tempfile
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "gameright-core" / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "gameright-godot" / "src"))

from gameright.core.found import Found
from gameright.prove.baselinereport import baselines_report
from gameright.prove.baselinejudge import classify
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


class GateOffReadTests(TreeTests):
    """Issue #1751: the baselines read under a stood-down
    gate — a bankable or raise member keeps its verdict
    and its tallies, names the configuration, and does
    not fail the read; a defect member still fails it,
    and the save form stands as the act it is."""

    RULESET = "checks:\n  file-cap:\n    gate: off\n"

    def setUp(self):
        super().setUp()
        write(self.root, "design/routes.yaml", PY_ROUTES)
        write(self.root, "design/prove_rules.yaml", self.RULESET)
        sized(self.root, "src/big.py", 150)
        saved = file_cap(self.root, save_baseline=CAP)
        self.assertEqual(saved.status, "PASS", saved.lines)

    def test_raise_member_does_not_fail_the_read(self):
        sized(self.root, "src/big.py", 200)
        found = baselines_report(self.root)
        # A read is not a PASS while a baseline reads RAISE (#1942).
        self.assertEqual(found.status, "INFO", found.lines)
        self.assertEqual(found.fields["file_cap"], "raise")
        self.assertEqual(found.fields["raise"], 1)
        self.assertEqual(found.fields["gate_off"], "file-cap")
        self.assertTrue(
            any("gate off by configuration" in line for line in found.lines),
            found.lines,
        )

    def test_bankable_member_does_not_fail_the_read(self):
        sized(self.root, "src/big.py", 120)
        found = baselines_report(self.root)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["file_cap"], "bankable")
        self.assertEqual(found.fields["gate_off"], "file-cap")

    def test_defect_member_still_fails_the_read(self):
        write(self.root, CAP, "not a baseline\n")
        found = baselines_report(self.root)
        self.assertEqual(found.fields["file_cap"], "defect")
        self.assertEqual(found.status, "FAIL")
        self.assertNotIn("gate_off", found.fields)

    def test_save_form_is_an_act_not_a_gate(self):
        sized(self.root, "src/big.py", 200)
        refused = baselines_report(self.root, save=True)
        self.assertEqual(refused.status, "FAIL", refused.lines)
        self.assertEqual(refused.fields["file_cap"], "refused")
        self.assertEqual(self.records(CAP)[0]["bytes"], 150)
