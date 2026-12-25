import subprocess
import tempfile
import unittest
from pathlib import Path
from gameright.prove.baselinereport import baselines_report
from gameright.prove.filecap import file_cap
from test_baselinereport_FileCapFlowTests import CAP, PY_ROUTES, sized, write
from test_baselinereport_BandFlowTests import _commit_all, _git


class JudgeCurrencyReportTests(unittest.TestCase):
    """The baselines read carries its judging install's
    currency (issue #1761): the fields stand on every read,
    and a judge behind the tree is named in a line as the
    instrument's finding — the member verdicts themselves
    stand exactly as measured."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.base = Path(self._tmp.name)
        # The tree under judgment: a current file-cap
        # baseline, committed; then one more commit, so a
        # source standing at the first commit is behind it.
        self.tree = self.base / "tree"
        self.tree.mkdir()
        write(self.tree, "design/routes.yaml", PY_ROUTES)
        sized(self.tree, "src/big.py", 150)
        saved = file_cap(self.tree, save_baseline=CAP)
        self.assertEqual(saved.status, "PASS", saved.lines)
        _git(self.tree, "init", "-q")
        _git(self.tree, "config", "user.email", "currency@example.invalid")
        _git(self.tree, "config", "user.name", "Currency Tests")
        self.first_head = _commit_all(self.tree, "the baselined tree")
        write(self.tree, "README.md", "one landing later\n")
        self.tree_head = _commit_all(self.tree, "a landing the judge missed")
        # The judge's recorded source: a clone standing at
        # the first head — behind the tree it judges.
        self.source = self.base / "source"
        subprocess.run(
            ["git", "clone", "-q", str(self.tree), str(self.source)],
            check=True,
        )
        _git(self.source, "checkout", "-q", self.first_head)

    def _report_with_judge(self, source):
        from unittest import mock

        from gameright.core import judge as judge_mod

        fake = judge_mod.Judge(
            dist="gameright-prove",
            version="0.0",
            via="installed",
            where=Path(__file__),
            source=source,
        )
        with mock.patch.object(judge_mod, "judge_for", return_value=fake):
            return baselines_report(self.tree)

    def test_stale_judge_is_named_and_the_measurement_stands(self):
        found = self._report_with_judge(self.source)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["file_cap"], "current")
        self.assertEqual(found.fields["judge_currency"], "stale")
        self.assertEqual(found.fields["judge_source_head"], self.first_head)
        self.assertEqual(found.fields["tree_head"], self.tree_head)
        stale_lines = [
            line for line in found.lines if line.startswith("judge currency: STALE")
        ]
        self.assertEqual(len(stale_lines), 1, found.lines)
        self.assertIn(self.first_head[:8], stale_lines[0])
        self.assertIn(self.tree_head[:8], stale_lines[0])

    def test_current_judge_carries_its_heads_and_no_stale_line(self):
        found = self._report_with_judge(self.tree)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["judge_currency"], "current")
        self.assertEqual(found.fields["judge_source_head"], self.tree_head)
        self.assertEqual(found.fields["tree_head"], self.tree_head)
        self.assertFalse(
            any("STALE" in line for line in found.lines), found.lines
        )

    def test_unprovenanced_judge_stands_unknown_never_silent(self):
        # No seam fixtured: the read derives the real judge
        # for its own handler, and whatever it can or cannot
        # establish, the field stands on the read.
        found = baselines_report(self.tree)
        self.assertIn("judge_currency", found.fields)
        self.assertEqual(found.fields["judge_currency"], "unknown")

    def test_no_baselines_read_carries_the_currency_too(self):
        # A tree standing ahead of the judge's source whose
        # baselines were discharged: the baselines=0 read is
        # specimen two's shape, and it carries the stale
        # judge's name too.
        empty = self.base / "empty"
        subprocess.run(
            ["git", "clone", "-q", str(self.tree), str(empty)],
            check=True,
        )
        _git(empty, "config", "user.email", "currency@example.invalid")
        _git(empty, "config", "user.name", "Currency Tests")
        _git(empty, "checkout", "-q", self.first_head)
        (empty / CAP).unlink()
        _commit_all(empty, "the baselines discharged")
        from unittest import mock

        from gameright.core import judge as judge_mod

        fake = judge_mod.Judge(
            dist="gameright-prove",
            version="0.0",
            via="installed",
            where=Path(__file__),
            source=self.source,
        )
        with mock.patch.object(judge_mod, "judge_for", return_value=fake):
            found = baselines_report(empty)
        self.assertEqual(found.status, "INFO")
        self.assertEqual(found.fields["baselines"], 0)
        self.assertEqual(found.fields["judge_currency"], "stale")
