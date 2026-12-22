"""Prove baselines tests (issue #725): the mechanized re-save.

The fixtures are the shape audit's deciding steps, planted:
the fixed mapping (three checks, three baseline files), the
classification (standing / shrunk-or-vanished / grown-or-new,
the dupe half folded in), the save protocol (bank through the
owning check's own save; a raise refused without the pair and
banked with it, the raise recorded), and the verification
(the report's verdict after a save is a re-judgement's).

The band flow (issue #924) plants the certification's shape:
an entry recorded under its cap, grown inside the band —
read as growth on baselined debt, never as a shrink.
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
        self.assertEqual(found.status, "PASS", found.lines)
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


class BandFlowTests(TreeTests):
    """Issue #924: the certification's composite shape at the
    umbrella — src/signals.py planted in the baseline at 420
    under a 560 cap, grown inside the band. The read names
    the growth and the raise route; a plain save refuses and
    the entry stands; the paired save banks the entry at the
    file's final size with its raise recorded, and the
    re-judgement reads current."""

    BAND_ROUTES = (
        "code_roots: [src]\nfile_types:\n  python:\n"
        "    extensions: [.py]\n    limit: 560\n"
    )

    def setUp(self):
        super().setUp()
        write(self.root, "design/routes.yaml", self.BAND_ROUTES)
        sized(self.root, "src/signals.py", 420)
        write(
            self.root,
            CAP,
            json.dumps([{"path": "src/signals.py", "bytes": 420}]),
        )

    def test_band_entry_standing_reads_current(self):
        found = baselines_report(self.root)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["file_cap"], "current")

    def test_band_growth_reads_raise_and_plain_save_keeps_the_entry(self):
        sized(self.root, "src/signals.py", 549)
        found = baselines_report(self.root)
        self.assertEqual(found.fields["file_cap"], "raise")
        self.assertTrue(
            any(
                line.startswith("GREW\t") and "420" in line
                for line in found.lines
            ),
            found.lines,
        )
        refused = baselines_report(self.root, save=True)
        self.assertEqual(refused.status, "FAIL", refused.lines)
        self.assertEqual(refused.fields["file_cap"], "refused")
        self.assertEqual(
            self.records(CAP), [{"path": "src/signals.py", "bytes": 420}]
        )

    def test_band_growth_banks_with_the_pair_and_rejudges_current(self):
        sized(self.root, "src/signals.py", 549)
        banked = baselines_report(
            self.root,
            save=True,
            allowance=("the gale growth earned its size", "#663"),
        )
        self.assertEqual(banked.status, "PASS", banked.lines)
        self.assertEqual(banked.fields["file_cap"], "banked")
        entry = self.records(CAP)[0]
        self.assertEqual(entry["bytes"], 549)
        self.assertEqual(entry["raises"][0]["from"], 420)
        self.assertEqual(entry["raises"][0]["issue"], "#663")
        found = baselines_report(self.root)
        self.assertEqual(found.fields["file_cap"], "current")

    def test_band_shrink_still_bankable(self):
        sized(self.root, "src/signals.py", 300)
        found = baselines_report(self.root)
        self.assertEqual(found.fields["file_cap"], "bankable")
        self.assertTrue(
            any(
                line.startswith("STALE\t")
                and "now stands at 300 bytes" in line
                for line in found.lines
            ),
            found.lines,
        )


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
