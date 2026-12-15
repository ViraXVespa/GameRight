"""Prove growth-ledger tests (issue #760).

The ledger's derived half is derived at landing: a fixture
repo declares a ledger (design/baseline-growth.json) beside
its file-cap baseline; branches bank growth through the
owning check's own save under the raise pair, so the
authored half stands on the entry and the branch never
touches the ledger; the assembly reads the move off the
merge base and the landed tree and appends the record.
The pawl's adjudications are pinned as properties: a rose
entry without its record fails, a record without its move
fails, the history is append-only, and a repo carrying no
ledger owes nothing.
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
from gameright.prove.baselinereport import baselines_report
from gameright.prove.baselines import assemble_ledger, ledger_base_problems
from gameright.prove.filecap import file_cap

CAP = "design/file-cap-baseline.json"
LEDGER = "design/baseline-growth.json"
PY_ROUTES = "code_roots: [src]\nfile_types:\n  python:\n    extensions: [.py]\n    limit: 100\n"
SEED_RECORD = {
    "baseline": CAP,
    "path": "src/old.py",
    "from": 120,
    "to": 150,
    "reason": "the seed landing's growth",
    "issue": "#100",
}


def write(root: Path, rel: str, text: str) -> Path:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def sized(root: Path, rel: str, size: int) -> Path:
    return write(root, rel, "x" * size)


def ledger_text(records) -> str:
    return json.dumps(records, indent=2) + "\n"


class LedgerTreeTests(unittest.TestCase):
    """A git tree whose base banks big.py at 150 and
    declares a ledger carrying one historical record."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name) / "tree"
        self.root.mkdir()
        self._git("init", "-b", "main")
        self._git("config", "user.name", "Ledger Test")
        self._git("config", "user.email", "ledger@example.invalid")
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

    def _ledger(self):
        return json.loads((self.root / LEDGER).read_text(encoding="utf-8"))

    def _bank_base(self):
        sized(self.root, "src/big.py", 150)
        saved = file_cap(self.root, save_baseline=CAP)
        self.assertEqual(saved.status, "PASS", saved.lines)
        write(self.root, LEDGER, ledger_text([SEED_RECORD]))
        self._commit_all("base: big.py banked at 150, ledger declared")
        return self._git("rev-parse", "HEAD").stdout.strip()

    def _grow_branch(self, size=200, pair=("alpha growth", "#111")):
        self._git("checkout", "-b", "feature")
        sized(self.root, "src/big.py", size)
        saved = file_cap(self.root, save_baseline=CAP, allow_raise=pair)
        self.assertEqual(saved.status, "PASS", saved.lines)
        self._commit_all(f"feature: big.py grows to {size}")


class AssemblyTests(LedgerTreeTests):
    def test_assembly_from_a_verified_move(self):
        base = self._bank_base()
        self._grow_branch()
        standing_before = (self.root / LEDGER).read_text(encoding="utf-8")
        appended, problems = assemble_ledger(self.root, base)
        self.assertEqual(problems, [])
        self.assertEqual(
            appended,
            [{
                "baseline": CAP,
                "path": "src/big.py",
                "from": 150,
                "to": 200,
                "reason": "alpha growth",
                "issue": "#111",
            }],
        )
        records = self._ledger()
        self.assertEqual(len(records), 2)
        self.assertEqual(records[0], SEED_RECORD)
        self.assertEqual(records[1], appended[0])
        # The append is textual: the standing record's
        # bytes are history and stand untouched.
        after = (self.root / LEDGER).read_text(encoding="utf-8")
        self.assertTrue(after.startswith(standing_before[:-3]))
        # The assembled state judges clean against the
        # same base, and a second assembly appends nothing.
        self.assertEqual(ledger_base_problems(self.root, base), [])
        again, problems = assemble_ledger(self.root, base)
        self.assertEqual((again, problems), ([], []))
        self.assertEqual((self.root / LEDGER).read_text(encoding="utf-8"), after)

    def test_a_staged_chain_assembles_both_stages(self):
        base = self._bank_base()
        self._git("checkout", "-b", "feature")
        sized(self.root, "src/big.py", 180)
        saved = file_cap(
            self.root, save_baseline=CAP,
            allow_raise=("first stage", "#111"),
        )
        self.assertEqual(saved.status, "PASS", saved.lines)
        sized(self.root, "src/big.py", 210)
        saved = file_cap(
            self.root, save_baseline=CAP,
            allow_raise=("second stage", "#112"),
        )
        self.assertEqual(saved.status, "PASS", saved.lines)
        self._commit_all("feature: big.py grows in two stages")
        appended, problems = assemble_ledger(self.root, base)
        self.assertEqual(problems, [])
        self.assertEqual(
            [(r["from"], r["to"], r["issue"]) for r in appended],
            [(150, 180, "#111"), (180, 210, "#112")],
        )
        self.assertEqual(ledger_base_problems(self.root, base), [])

    def test_an_empty_ledger_in_any_spacing_assembles(self):
        # The base declares the ledger standing empty, in
        # the spaced form; the first assembly writes it
        # whole, canonically.
        sized(self.root, "src/big.py", 150)
        saved = file_cap(self.root, save_baseline=CAP)
        self.assertEqual(saved.status, "PASS", saved.lines)
        write(self.root, LEDGER, "[\n]\n")
        self._commit_all("base: ledger declared, standing empty")
        base = self._git("rev-parse", "HEAD").stdout.strip()
        self._grow_branch()
        appended, problems = assemble_ledger(self.root, base)
        self.assertEqual(problems, [])
        self.assertEqual(len(appended), 1)
        self.assertEqual(self._ledger(), appended)
        self.assertEqual(ledger_base_problems(self.root, base), [])

    def test_a_new_entry_assembles_with_a_null_from(self):
        base = self._bank_base()
        self._git("checkout", "-b", "feature")
        sized(self.root, "src/new.py", 180)
        saved = file_cap(
            self.root, save_baseline=CAP,
            allow_raise=("a new over-cap file", "#113"),
        )
        self.assertEqual(saved.status, "PASS", saved.lines)
        self._commit_all("feature: new.py enters the baseline")
        appended, problems = assemble_ledger(self.root, base)
        self.assertEqual(problems, [])
        self.assertEqual(len(appended), 1)
        self.assertEqual(appended[0]["path"], "src/new.py")
        self.assertIsNone(appended[0]["from"])
        self.assertEqual(appended[0]["to"], 180)
        self.assertEqual(ledger_base_problems(self.root, base), [])


class AdjudicationTests(LedgerTreeTests):
    def test_a_rose_entry_without_its_record_fails(self):
        base = self._bank_base()
        self._git("checkout", "-b", "feature")
        sized(self.root, "src/big.py", 200)
        # The baseline edited by hand: the entry rose and
        # no raise record stands on it anywhere.
        write(
            self.root, CAP,
            json.dumps([{"path": "src/big.py", "bytes": 200}]) + "\n",
        )
        self._commit_all("feature: big.py grows, baseline edited by hand")
        problems = ledger_base_problems(self.root, base)
        self.assertEqual(len(problems), 1)
        self.assertIn("rose from 150 bytes to 200 bytes", problems[0])
        self.assertIn("no record in design/baseline-growth.json", problems[0])
        # The assembly refuses on the same fact and
        # writes nothing.
        before = (self.root / LEDGER).read_bytes()
        appended, refused = assemble_ledger(self.root, base)
        self.assertEqual(appended, [])
        self.assertEqual(len(refused), 1)
        self.assertIn("no raise record standing on the entry", refused[0])
        self.assertEqual((self.root / LEDGER).read_bytes(), before)

    def test_a_record_without_its_move_fails(self):
        base = self._bank_base()
        self._git("checkout", "-b", "feature")
        records = self._ledger()
        records.append({
            "baseline": CAP,
            "path": "src/ghost.py",
            "from": 10,
            "to": 20,
            "reason": "a record ahead of its move",
            "issue": "#114",
        })
        write(self.root, LEDGER, ledger_text(records))
        self._commit_all("feature: a ledger record lands alone")
        problems = ledger_base_problems(self.root, base)
        self.assertEqual(len(problems), 1)
        self.assertIn("names no upward move", problems[0])
        appended, refused = assemble_ledger(self.root, base)
        self.assertEqual(appended, [])
        self.assertTrue(
            any("names no upward move" in line for line in refused),
            refused,
        )

    def test_the_history_is_append_only(self):
        base = self._bank_base()
        self._git("checkout", "-b", "feature")
        records = self._ledger()
        records[0] = {**records[0], "reason": "rewritten after the fact"}
        write(self.root, LEDGER, ledger_text(records))
        self._commit_all("feature: the seed record is edited")
        problems = ledger_base_problems(self.root, base)
        self.assertTrue(
            any(
                "edited or removed" in p and "append-only" in p
                for p in problems
            ),
            problems,
        )

    def test_a_malformed_added_record_cannot_stand(self):
        base = self._bank_base()
        self._grow_branch()
        records = self._ledger()
        records.append({
            "baseline": CAP,
            "path": "src/big.py",
            "from": 150,
            "to": 200,
            "reason": "",
            "issue": "#111",
        })
        write(self.root, LEDGER, ledger_text(records))
        self._commit_all("feature: a record with no reason")
        problems = ledger_base_problems(self.root, base)
        self.assertTrue(
            any("cannot stand: it states no reason" in p for p in problems),
            problems,
        )


class TwoLandingsTests(LedgerTreeTests):
    def test_two_landings_never_collide_on_the_tail(self):
        base = self._bank_base()
        # Landing A banks its growth and lands on main;
        # its record is assembled against the base.
        self._grow_branch()
        appended, problems = assemble_ledger(self.root, base)
        self.assertEqual(problems, [])
        self.assertEqual(len(appended), 1)
        self._commit_all("landing A: record assembled")
        self._git("checkout", "main")
        self._git("merge", "--no-ff", "-m", "land A", "feature")
        # Landing B, branched from the same base, banks a
        # different entry's growth; the merge-in conflicts
        # on the baseline and the landing derivation takes
        # it, then the assembly appends B's record beside
        # A's — neither landing ever carried the other's
        # tail, and the ledger holds both.
        self._git("checkout", "-b", "branch-b", base)
        sized(self.root, "src/other.py", 180)
        saved = file_cap(
            self.root, save_baseline=CAP,
            allow_raise=("beta entry", "#222"),
        )
        self.assertEqual(saved.status, "PASS", saved.lines)
        self._commit_all("branch B: other.py enters at 180")
        self._git("merge", "--no-commit", "--no-ff", "main", check=False)
        derived = baselines_report(
            self.root, save=True, landing_with="MERGE_HEAD"
        )
        self.assertEqual(derived.status, "PASS", derived.lines)
        self._commit_all("landing B: baseline derived at landing")
        landing_base = self._git("merge-base", base, "main").stdout.strip()
        self.assertEqual(landing_base, base)
        appended, problems = assemble_ledger(self.root, base)
        self.assertEqual(problems, [])
        self.assertEqual(len(appended), 1)
        self.assertEqual(appended[0]["path"], "src/other.py")
        records = self._ledger()
        self.assertEqual(
            [r["path"] for r in records],
            ["src/old.py", "src/big.py", "src/other.py"],
        )
        self.assertEqual(ledger_base_problems(self.root, base), [])
        again, problems = assemble_ledger(self.root, base)
        self.assertEqual((again, problems), ([], []))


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
