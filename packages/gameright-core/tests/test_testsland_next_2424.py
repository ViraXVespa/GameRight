"""testsland tests (issue #2424, GR #2207 stage 7).

The numbered split test files' allocation moved to the merge:
these tests pin the act that runs there — discovery of the
standing families (their numbers, holes, and padding read from
their own names), the plan (next = standing maximum + 1, in
landing order, with the re-key set computed), the merge act
itself (renames and re-keys as one mechanical commit on a
clean tree), and its refusals (a dirty tree, a baseline-claimed
working file, a reference the act cannot classify). This file
rides the working name it specifies: on the board it collects
and runs as it stands, and the merge act's first assignment is
this file's own number.
"""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.core.testsland import TestsLandError, land_merged, plan_assignments, tests
from gameright.core.testsland.discover import discover

BODY = "import unittest\n\n\nclass T(unittest.TestCase):\n    def test_ok(self):\n        self.assertTrue(True)\n"


def _write(root: Path, rel: str, text: str) -> Path:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def _git(root: Path, *argv: str) -> None:
    subprocess.run(
        ["git", "-c", "user.email=specimen@example", "-c", "user.name=specimen",
         *argv],
        cwd=root, check=True, capture_output=True, text=True,
    )


def _commit(root: Path, message: str) -> None:
    _git(root, "add", "-A")
    _git(root, "commit", "-m", message)


def _head(root: Path) -> str:
    return subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=root, check=True,
        capture_output=True, text=True,
    ).stdout.strip()


class TreeCase(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        _git(self.root, "init", "-q")
        _git(self.root, "config", "user.email", "specimen@example")
        _git(self.root, "config", "user.name", "specimen")

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def family_tree(self) -> None:
        """alpha (plain, max 2, a donor importing the working
        part) and beta (padded, max 02), one working file each;
        the working stems named by the cases file and the
        weights seed as a real landing leaves them."""
        _write(self.root, "tests/test_alpha_1.py", BODY)
        _write(self.root, "tests/test_alpha_2.py",
               "from test_alpha_next_2424 import T as _T\n" + BODY)
        _write(self.root, "tests/test_alpha_next_2424.py", BODY)
        _write(self.root, "tests/test_beta_01.py", BODY)
        _write(self.root, "tests/test_beta_02.py", BODY)
        _write(self.root, "tests/test_beta_next_2424.py", BODY)
        _write(self.root, "design/platform_cases.yaml",
               "cases:\n  tests:\n    - tests/test_alpha_next_2424.py\n")
        _write(self.root, "shard-weights.json",
               json.dumps({"weights": {"test_alpha_next_2424": 12.0}}))
        _commit(self.root, "standing families and working parts")


class DiscoveryTests(TreeCase):
    def test_families_numbers_holes_and_working(self):
        self.family_tree()
        families = {f.stem: f for f in discover(self.root)}
        alpha = families["test_alpha"]
        self.assertEqual(sorted(alpha.numbers), [1, 2])
        self.assertEqual(alpha.next_number, 3)
        self.assertEqual([w.slug for w in alpha.working], ["2424"])
        beta = families["test_beta"]
        self.assertEqual(beta.written(3), "03")
        self.assertEqual(alpha.written(3), "3")

    def test_mixed_padding_states_no_convention(self):
        _write(self.root, "tests/test_mix_1.py", BODY)
        _write(self.root, "tests/test_mix_02.py", BODY)
        _write(self.root, "tests/test_mix_next_2424.py", BODY)
        plan = plan_assignments(self.root)
        self.assertTrue(any("mixes padded" in p for p in plan.problems))


class PlanTests(TreeCase):
    def test_assignments_and_rekeys(self):
        self.family_tree()
        plan = plan_assignments(self.root)
        self.assertEqual(plan.problems, [])
        by_family = {s.family: s for s in plan.steps}
        alpha = by_family["test_alpha"]
        self.assertEqual(alpha.new_path.name, "test_alpha_3.py")
        rekeyed = {p.name for p in alpha.rekeys}
        self.assertEqual(
            rekeyed,
            {"test_alpha_2.py", "platform_cases.yaml", "shard-weights.json"},
        )
        self.assertEqual(by_family["test_beta"].new_path.name, "test_beta_03.py")

    def test_landing_order_beats_name_order(self):
        _write(self.root, "tests/test_seq_1.py", BODY)
        _write(self.root, "tests/test_seq_next_zzz.py", BODY)
        _commit(self.root, "first landing")
        _write(self.root, "tests/test_seq_next_aaa.py", BODY)
        _commit(self.root, "second landing")
        plan = plan_assignments(self.root)
        by_old = {s.old_path.name: s.number for s in plan.steps}
        self.assertEqual(by_old["test_seq_next_zzz.py"], 2)
        self.assertEqual(by_old["test_seq_next_aaa.py"], 3)


class MergeActTests(TreeCase):
    def test_one_commit_renames_and_rekeys(self):
        self.family_tree()
        before = _head(self.root)
        outcome = land_merged(self.root)
        self.assertTrue(outcome.committed)
        self.assertNotEqual(_head(self.root), before)
        tests_dir = self.root / "tests"
        self.assertTrue((tests_dir / "test_alpha_3.py").is_file())
        self.assertTrue((tests_dir / "test_beta_03.py").is_file())
        donor = (tests_dir / "test_alpha_2.py").read_text(encoding="utf-8")
        self.assertIn("from test_alpha_3 import", donor)
        cases = (self.root / "design/platform_cases.yaml").read_text(encoding="utf-8")
        self.assertIn("tests/test_alpha_3.py", cases)
        weights = json.loads((self.root / "shard-weights.json").read_text(encoding="utf-8"))
        self.assertIn("test_alpha_3", weights["weights"])
        code, out, _ = _status(self.root)
        self.assertEqual((code, out.strip()), (0, ""))

    def test_dry_run_writes_nothing(self):
        self.family_tree()
        before = _head(self.root)
        outcome = land_merged(self.root, dry_run=True)
        self.assertFalse(outcome.committed)
        self.assertEqual(_head(self.root), before)
        self.assertTrue((self.root / "tests/test_alpha_next_2424.py").is_file())

    def test_no_working_files_no_commit(self):
        _write(self.root, "tests/test_alpha_1.py", BODY)
        _commit(self.root, "standing only")
        before = _head(self.root)
        outcome = land_merged(self.root)
        self.assertFalse(outcome.committed)
        self.assertEqual(_head(self.root), before)


def _status(root: Path):
    done = subprocess.run(
        ["git", "status", "--porcelain"], cwd=root,
        capture_output=True, text=True,
    )
    return done.returncode, done.stdout, done.stderr


class RefusalTests(TreeCase):
    def test_dirty_tree_refused(self):
        self.family_tree()
        _write(self.root, "tests/test_alpha_1.py", BODY + "# moved\n")
        with self.assertRaises(TestsLandError):
            land_merged(self.root)

    def test_baseline_claimed_working_file_refused(self):
        self.family_tree()
        _write(self.root, "state/baseline-records/file-cap-baseline/x.json",
               '{"key": {"path": "tests/test_alpha_next_2424.py"}}')
        _commit(self.root, "a claim on the working path")
        plan = plan_assignments(self.root)
        self.assertTrue(any("baseline claim" in p for p in plan.problems))

    def test_unclassified_reference_refused_history_classified(self):
        self.family_tree()
        _write(self.root, "docs/notes.md", "see test_alpha_next_2424 for the part\n")
        _commit(self.root, "a doc naming the working stem")
        plan = plan_assignments(self.root)
        self.assertTrue(any("docs/notes.md" in p for p in plan.problems))
        (self.root / "docs/notes.md").unlink()
        _write(self.root, "design/prove_rules.yaml",
               '- "docs/x.md|tests/test_alpha_next_2424.py"\n')
        _commit(self.root, "the stem as a confessed historical naming")
        plan = plan_assignments(self.root)
        self.assertEqual(plan.problems, [])


class _Out:
    def __init__(self) -> None:
        self.lines: list[str] = []

    def line(self, text: str) -> None:
        self.lines.append(text)


class HandlerTests(TreeCase):
    def _ctx(self, **args):
        base = {"action": "next", "root": str(self.root),
                "merged": False, "dry_run": False}
        base.update(args)
        return SimpleNamespace(args=SimpleNamespace(**base), out=_Out())

    def test_land_without_merged_refuses(self):
        self.family_tree()
        status, _fields = tests(self._ctx(action="land"))
        self.assertEqual(status, "FAIL")

    def test_next_advises_and_land_merged_assigns(self):
        self.family_tree()
        status, fields = tests(self._ctx(action="next"))
        self.assertEqual((status, fields["working"]), ("INFO", 2))
        status, fields = tests(self._ctx(action="land", merged=True))
        self.assertEqual((status, fields["assigned"]), ("PASS", 2))
        self.assertTrue((self.root / "tests/test_alpha_3.py").is_file())


if __name__ == "__main__":
    unittest.main()
