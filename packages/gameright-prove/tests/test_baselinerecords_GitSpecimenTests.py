import json
import subprocess
import tempfile
import unittest
import unittest.mock
from pathlib import Path
from gameright.prove import baselinerecords, baselines
from test_baselinerecords_FoldTests import CAP, bank, record, write


class GitSpecimenTests(unittest.TestCase):
    """The acceptance specimens, on scratch git trees."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name) / "tree"
        self.root.mkdir()
        self._git("init", "-b", "main")
        self._git("config", "user.name", "Records Test")
        self._git("config", "user.email", "records@example.invalid")
        bank(self.root, CAP, {"path": "src/a.py", "bytes": 100}, {"path": "src/a.py"})
        bank(self.root, CAP, {"path": "src/b.py", "bytes": 200}, {"path": "src/b.py"})
        self._git("add", "-A")
        self._git("commit", "-m", "bank the records")

    def _git(self, *args, check=True):
        result = subprocess.run(
            ["git", "-C", str(self.root), *args],
            capture_output=True,
            text=True,
        )
        if check and result.returncode != 0:
            raise AssertionError(
                f"git {' '.join(args)} failed: {result.stdout} {result.stderr}"
            )
        return result

    def _raise(self, path: str, to: int) -> None:
        payload, heads, problem = baselinerecords.fold_baseline(self.root, CAP)
        assert not problem, problem
        entry = next(e for e in payload if e.get("path") == path)
        entry = dict(entry)
        entry["bytes"] = to
        entry["raises"] = [
            {"from": 100 if path == "src/a.py" else 200, "to": to,
             "reason": "growth", "issue": "#1"}
        ]
        record(
            self.root,
            CAP,
            {
                "baseline": CAP,
                "kind": "raise",
                "key": {"path": path},
                "after": [heads[("path", path)]],
                "entry": entry,
            },
        )

    def test_concurrent_raises_on_two_branches_merge_clean(self):
        self._git("checkout", "-b", "side-a")
        self._raise("src/a.py", 150)
        self._git("add", "-A")
        self._git("commit", "-m", "raise a")
        self._git("checkout", "main")
        self._git("checkout", "-b", "side-b")
        self._raise("src/b.py", 260)
        self._git("add", "-A")
        self._git("commit", "-m", "raise b")
        self._git("checkout", "side-a")
        merged = self._git("merge", "--no-edit", "side-b", check=False)
        self.assertEqual(merged.returncode, 0, merged.stdout + merged.stderr)
        self.assertFalse((self.root / CAP).is_file())
        payload, _heads, problem = baselinerecords.fold_baseline(self.root, CAP)
        self.assertEqual(problem, "")
        by_path = {e["path"]: e["bytes"] for e in payload}
        self.assertEqual(by_path, {"src/a.py": 150, "src/b.py": 260})

    def test_the_fold_at_a_ref_reads_one_batch_never_a_show_per_record(self):
        # Issue #1944: the at-ref fold reads the ref's
        # records through one cat-file --batch session.
        # The per-record git-show form priced a derivation
        # in tens of minutes of process spawns; this test
        # counts the spawns so the form cannot creep back.
        payload, problem = baselinerecords.fold_baseline_at_ref(
            self.root, CAP, "main"
        )
        self.assertEqual(problem, "")
        tree_payload, _heads, tree_problem = baselinerecords.fold_baseline(
            self.root, CAP
        )
        self.assertEqual(tree_problem, "")
        self.assertEqual(payload, tree_payload)
        calls: list[list[str]] = []
        real_run = subprocess.run

        def counting_run(args, **kwargs):
            calls.append(list(args))
            return real_run(args, **kwargs)

        with unittest.mock.patch.object(
            baselinerecords.subprocess, "run", counting_run
        ):
            again, again_problem = baselinerecords.fold_baseline_at_ref(
                self.root, CAP, "main"
            )
        self.assertEqual(again_problem, "")
        self.assertEqual(again, payload)
        self.assertFalse(
            any("show" in call for call in calls),
            f"a per-record git show was spawned: {calls}",
        )
        batches = [call for call in calls if "cat-file" in call]
        self.assertEqual(len(batches), 1, f"git calls stood: {calls}")
        self.assertTrue(baselinerecords.records_stand_at_ref(self.root, CAP, "main"))

    def test_the_floor_reads_the_bases_records_not_the_trees_file(self):
        # The change grows nothing and records nothing; it
        # only hand-writes a raised baseline JSON into its
        # own tree. Records stand (inherited from the base),
        # so the JSON is never read: the change is judged
        # against the base's recorded 100.
        write(
            self.root,
            CAP,
            json.dumps(
                [
                    {
                        "path": "src/a.py",
                        "bytes": 999,
                        "raises": [
                            {"from": 100, "to": 999, "reason": "g",
                             "issue": "#1"}
                        ],
                    },
                    {"path": "src/b.py", "bytes": 200},
                ]
            ),
        )
        state, sizes, _dupes, _components, problems, problem = (
            baselines.change_baseline(self.root, CAP, "main", dupes=True)
        )
        self.assertEqual(problem, "")
        self.assertEqual(state, "anchored")
        self.assertEqual(problems, [])
        self.assertEqual(sizes["src/a.py"], 100)

    def test_base_problems_judge_fold_against_fold(self):
        # A raise recorded as a decision record but carrying
        # no raise record on the entry itself is judged by
        # the standing base discipline, fold against fold.
        self._git("checkout", "-b", "side")
        payload, heads, problem = baselinerecords.fold_baseline(self.root, CAP)
        assert not problem
        entry = next(e for e in payload if e.get("path") == "src/a.py")
        entry = dict(entry)
        entry["bytes"] = 150
        record(
            self.root,
            CAP,
            {
                "baseline": CAP,
                "kind": "raise",
                "key": {"path": "src/a.py"},
                "after": [heads[("path", "src/a.py")]],
                "entry": entry,
            },
        )
        self._git("add", "-A")
        self._git("commit", "-m", "raise without the raise record")
        problems = baselines.baseline_base_problems(self.root, CAP, "main")
        self.assertTrue(
            any("src/a.py" in line for line in problems),
            problems,
        )
