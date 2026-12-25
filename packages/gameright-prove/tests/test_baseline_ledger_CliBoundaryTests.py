import io
import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from gameright.core import cli
from gameright.prove.baselinereport import baselines_report
from gameright.prove.baselines import assemble_ledger, ledger_base_problems
from gameright.prove.filecap import file_cap
from test_baseline_ledger_AssemblyTests import CAP, LEDGER, LedgerTreeTests, PY_ROUTES, sized, write


class NoLedgerTests(unittest.TestCase):
    """A repo carrying no ledger owes nothing: the
    judgement is empty and the assembly writes nothing,
    even over a baseline that rose by hand."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name) / "tree"
        self.root.mkdir()
        for args in (
            ("init", "-b", "main"),
            ("config", "user.name", "Ledger Test"),
            ("config", "user.email", "ledger@example.invalid"),
        ):
            subprocess.run(
                ["git", "-C", str(self.root), *args],
                check=True, capture_output=True, text=True,
            )
        write(self.root, "design/routes.yaml", PY_ROUTES)

    def _git(self, *args):
        return subprocess.run(
            ["git", "-C", str(self.root), *args],
            capture_output=True, text=True,
        )

    def test_nothing_owed_and_nothing_written(self):
        sized(self.root, "src/big.py", 150)
        saved = file_cap(self.root, save_baseline=CAP)
        self.assertEqual(saved.status, "PASS", saved.lines)
        self._git("add", "-A")
        self._git("commit", "-m", "base")
        base = self._git("rev-parse", "HEAD").stdout.strip()
        write(
            self.root, CAP,
            json.dumps([{"path": "src/big.py", "bytes": 200}]) + "\n",
        )
        self.assertEqual(ledger_base_problems(self.root, base), [])
        appended, problems = assemble_ledger(self.root, base)
        self.assertEqual((appended, problems), ([], []))
        self.assertFalse((self.root / LEDGER).exists())
        for kwargs in ({"ledger_base": base}, {"assemble_ledger": base}):
            found = baselines_report(self.root, **kwargs)
            self.assertEqual(found.status, "INFO", found.lines)
            self.assertEqual(found.fields["ledger"], 0)


class ReportModeTests(LedgerTreeTests):
    def test_the_report_modes_carry_the_verdicts(self):
        base = self._bank_base()
        self._grow_branch()
        found = baselines_report(self.root, assemble_ledger=base)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["ledger"], 1)
        self.assertEqual(found.fields["ledger_appended"], 1)
        self.assertTrue(
            any(line.startswith("growth ledger: appended") for line in found.lines),
            found.lines,
        )
        found = baselines_report(self.root, ledger_base=base)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["ledger_problems"], 0)

    def test_the_judgement_mode_fails_on_an_uncovered_move(self):
        base = self._bank_base()
        self._git("checkout", "-b", "feature")
        sized(self.root, "src/big.py", 200)
        write(
            self.root, CAP,
            json.dumps([{"path": "src/big.py", "bytes": 200}]) + "\n",
        )
        self._commit_all("feature: growth with no record anywhere")
        found = baselines_report(self.root, ledger_base=base)
        self.assertEqual(found.status, "FAIL", found.lines)
        self.assertEqual(found.fields["ledger_problems"], 1)
        found = baselines_report(self.root, assemble_ledger=base)
        self.assertEqual(found.status, "FAIL", found.lines)


class CliBoundaryTests(LedgerTreeTests):
    """The ledger modes at the command boundary: each is
    its own act and combines with nothing else, and the
    modes run end to end through the real CLI."""

    def run_cli(self, argv):
        stream = io.StringIO()
        code = cli.main(argv, stream=stream, log_root=self.root)
        return code, stream.getvalue().splitlines()

    def test_the_two_ledger_modes_do_not_combine(self):
        base = self._bank_base()
        code, lines = self.run_cli(
            ["prove", "baselines", "--root", str(self.root),
             "--assemble-ledger", base, "--ledger-base", base]
        )
        self.assertEqual(code, 1)
        self.assertIn("error=ledger-modes-combined", lines[-1])

    def test_a_ledger_mode_with_save_refuses_before_any_write(self):
        base = self._bank_base()
        before = (self.root / LEDGER).read_bytes()
        code, lines = self.run_cli(
            ["prove", "baselines", "--root", str(self.root),
             "--assemble-ledger", base, "--save"]
        )
        self.assertEqual(code, 1)
        self.assertIn("error=ledger-mode-with-save", lines[-1])
        self.assertEqual((self.root / LEDGER).read_bytes(), before)

    def test_the_assembly_runs_through_the_cli(self):
        base = self._bank_base()
        self._grow_branch()
        code, lines = self.run_cli(
            ["prove", "baselines", "--root", str(self.root),
             "--assemble-ledger", base]
        )
        self.assertEqual(code, 0, lines)
        self.assertTrue(
            any(line.startswith("growth ledger: appended") for line in lines),
            lines,
        )
        self.assertEqual(len(self._ledger()), 2)
        code, lines = self.run_cli(
            ["prove", "baselines", "--root", str(self.root),
             "--ledger-base", base]
        )
        self.assertEqual(code, 0, lines)
        self.assertIn("ledger_problems=0", lines[-1])


if __name__ == "__main__":
    unittest.main()
