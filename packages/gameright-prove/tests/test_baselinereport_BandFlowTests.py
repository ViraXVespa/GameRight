import io
import json
import subprocess
from gameright.core import cli
from gameright.godot.prove import script_cap
from gameright.prove.baselinereport import baselines_report
from gameright.prove.docssize import docs_size
from test_baselinereport_FileCapFlowTests import CAP, DOCS, RULESET, SCRIPT, TIERS, TreeTests, sized, write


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
        # The per-record movement lines stand behind --all
        # since the diff-form cure (issue #2721); the whole
        # form carries this record.
        whole = baselines_report(self.root, detail=True)
        self.assertTrue(
            any(
                line.startswith("GREW\t") and "420" in line
                for line in whole.lines
            ),
            whole.lines,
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
        whole = baselines_report(self.root, detail=True)
        self.assertTrue(
            any(
                line.startswith("STALE\t")
                and "now stands at 300 bytes" in line
                for line in whole.lines
            ),
            whole.lines,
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


def _git(path, *args):
    return subprocess.run(
        ["git", "-C", str(path), *args],
        capture_output=True,
        text=True,
        check=True,
    ).stdout.strip()


def _commit_all(path, message):
    _git(path, "add", "-A")
    _git(path, "commit", "-q", "-m", message)
    return _git(path, "rev-parse", "HEAD")
