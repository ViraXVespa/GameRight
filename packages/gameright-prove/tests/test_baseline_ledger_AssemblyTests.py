import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "gameright-core" / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "gameright-godot" / "src"))

from gameright.prove.baselines import assemble_ledger, ledger_base_problems
from gameright.prove.filecap import file_cap








CAP = "design/file-cap-baseline.json"


LEDGER = "design/baseline-growth.json"


PY_ROUTES = "code_roots: [src]\nfile_types:\n  python:\n    extensions: [.py]\n    limit: 100\n"


GIT_ENV = {
    **os.environ,
    "GIT_AUTHOR_NAME": "Ledger Test",
    "GIT_AUTHOR_EMAIL": "ledger@example.invalid",
    "GIT_COMMITTER_NAME": "Ledger Test",
    "GIT_COMMITTER_EMAIL": "ledger@example.invalid",
}
"""The fixture trees' commit identity, carried in the
git calls' environment (git's own form for it) instead
of two `git config` spawns per tree: the identity is a
precondition of the fixture's commits, its only
consumers, and no act in these families reads a tree's
config."""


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
        write(self.root, "design/routes.yaml", PY_ROUTES)

    def _git(self, *args, check=True):
        result = subprocess.run(
            ["git", "-C", str(self.root), *args],
            capture_output=True,
            text=True,
            env=GIT_ENV,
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


class LedgerReadFormTests(LedgerTreeTests):
    """The ledger acts read their base in one batch
    session (the batch form issue #1944 set for reads at
    a ref): one judgement and one assembly over a
    banked-and-grown tree each pay exactly two git
    spawns — the ref's verify and the single cat-file
    session — where the per-path form paid five (the
    verify and one `git show` per text), and the acts'
    results stand identical to the per-path form's."""

    def _counted(self, act, *args):
        real_run = subprocess.run
        spawns = []

        def counting_run(argv, *a, **kw):
            if (
                isinstance(argv, (list, tuple))
                and argv
                and argv[0] == "git"
            ):
                spawns.append(argv)
            return real_run(argv, *a, **kw)

        subprocess.run = counting_run
        try:
            return act(*args), spawns
        finally:
            subprocess.run = real_run

    def test_the_ledger_acts_read_their_base_in_one_batch(self):
        base = self._bank_base()
        self._grow_branch()
        problems, spawns = self._counted(
            ledger_base_problems, self.root, base
        )
        self.assertEqual(len(problems), 1)
        self.assertIn("rose from 150 bytes to 200", problems[0])
        self.assertEqual(len(spawns), 2)
        self.assertIn("cat-file", spawns[1])
        (appended, problems), spawns = self._counted(
            assemble_ledger, self.root, base
        )
        self.assertEqual(problems, [])
        self.assertEqual(len(spawns), 2)
        self.assertIn("cat-file", spawns[1])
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
        self.assertEqual(ledger_base_problems(self.root, base), [])
