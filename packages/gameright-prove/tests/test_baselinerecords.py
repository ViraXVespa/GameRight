"""Baseline records tests (issue #1747).

The records form: a baseline's decisions as individual
append-only record files, its JSON as their generated fold.
The fold's chain discipline (a fork refuses in plain words,
a resolve record cures it), the records-backed reads and
saves in baselines.py, the concurrent-raises specimen (two
branches raising different entries merge with no baseline
conflict and the fold carries both), and the floor specimen
(a change judged against the base's records — a raised
baseline JSON carried in the change's own tree is never
read while records stand). The merge-cycle specimen (issue
#1537) replays a seat branch absorbing main landings
mid-cycle: each merge-up's fork cured by the seat's next
save in its own act.
"""
import json
import subprocess
import tempfile
import unittest
import unittest.mock
from pathlib import Path

import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "gameright-core" / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "gameright-godot" / "src"))

from gameright.prove import baselinerecords, baselines
from gameright.core.doclayout import tree_path
from gameright.prove.filecap import file_cap

CAP = "design/file-cap-baseline.json"
RECORDS = "state/baseline-records/file-cap-baseline"


def write(root: Path, rel: str, text: str) -> Path:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def record(root: Path, rel: str, rec: dict) -> str:
    """Write one decision record for a baseline, under its
    own filename; returns the tree-relative path."""
    filename = baselinerecords.record_filename(rec)
    write(
        root,
        f"{baselinerecords.records_dir_rel(rel, root)}/{filename}",
        json.dumps(rec, indent=2) + "\n",
    )
    return filename


def bank(root: Path, rel: str, entry: dict, key: dict) -> dict:
    rec = {
        "baseline": rel,
        "kind": "bank",
        "key": key,
        "after": [],
        "entry": entry,
    }
    record(root, rel, rec)
    return rec


class FoldTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name) / "tree"
        self.root.mkdir()

    def test_fold_stands_in_the_writers_order(self):
        bank(self.root, CAP, {"path": "src/b.py", "bytes": 300}, {"path": "src/b.py"})
        bank(self.root, CAP, {"path": "src/a.py", "bytes": 100}, {"path": "src/a.py"})
        bank(self.root, CAP, {"dupe": "x.py", "paths": ["src/x.py"]}, {"dupe": "x.py"})
        bank(self.root, CAP, {"component": "core", "bytes": 900}, {"component": "core"})
        payload, _heads, problem = baselinerecords.fold_baseline(self.root, CAP)
        self.assertEqual(problem, "")
        self.assertEqual(
            payload,
            [
                {"path": "src/a.py", "bytes": 100},
                {"path": "src/b.py", "bytes": 300},
                {"dupe": "x.py", "paths": ["src/x.py"]},
                {"component": "core", "bytes": 900},
            ],
        )

    def test_a_chained_raise_replaces_the_banked_form(self):
        first = bank(
            self.root, CAP, {"path": "src/a.py", "bytes": 100}, {"path": "src/a.py"}
        )
        raised = {
            "baseline": CAP,
            "kind": "raise",
            "key": {"path": "src/a.py"},
            "after": [baselinerecords.record_digest(first)],
            "entry": {
                "path": "src/a.py",
                "bytes": 150,
                "raises": [
                    {"from": 100, "to": 150, "reason": "growth", "issue": "#1"}
                ],
            },
        }
        record(self.root, CAP, raised)
        payload, heads, problem = baselinerecords.fold_baseline(self.root, CAP)
        self.assertEqual(problem, "")
        self.assertEqual(payload[0]["bytes"], 150)
        self.assertEqual(
            heads[("path", "src/a.py")], baselinerecords.record_digest(raised)
        )

    def test_a_fork_refuses_and_a_resolve_record_cures_it(self):
        first = bank(
            self.root, CAP, {"path": "src/a.py", "bytes": 100}, {"path": "src/a.py"}
        )
        head = baselinerecords.record_digest(first)
        for to in (150, 170):
            record(
                self.root,
                CAP,
                {
                    "baseline": CAP,
                    "kind": "raise",
                    "key": {"path": "src/a.py"},
                    "after": [head],
                    "entry": {
                        "path": "src/a.py",
                        "bytes": to,
                        "raises": [
                            {"from": 100, "to": to, "reason": "g", "issue": "#1"}
                        ],
                    },
                },
            )
        payload, _heads, problem = baselinerecords.fold_baseline(self.root, CAP)
        self.assertIsNone(payload)
        self.assertIn("fork", problem)
        self.assertIn("resolve", problem)
        # The cure: one record chaining from both heads.
        records = []
        folder = tree_path(self.root, RECORDS)
        for path in sorted(folder.glob("*.json")):
            records.append((path.name, json.loads(path.read_text())))
        _payload, _h, problem = baselinerecords.fold_records(records, source=CAP)
        self.assertIn("fork", problem)
        heads = [
            baselinerecords.record_digest(rec)
            for _name, rec in records
            if rec["kind"] == "raise"
        ]
        record(
            self.root,
            CAP,
            {
                "baseline": CAP,
                "kind": "resolve",
                "key": {"path": "src/a.py"},
                "after": sorted(heads),
                "entry": {
                    "path": "src/a.py",
                    "bytes": 170,
                    "raises": [
                        {"from": 100, "to": 150, "reason": "g", "issue": "#1"},
                        {"from": 100, "to": 170, "reason": "g", "issue": "#1"},
                    ],
                },
            },
        )
        payload, _heads, problem = baselinerecords.fold_baseline(self.root, CAP)
        self.assertEqual(problem, "")
        self.assertEqual(payload[0]["bytes"], 170)

    def test_append_records_chains_from_the_standing_head(self):
        bank(self.root, CAP, {"path": "src/a.py", "bytes": 100}, {"path": "src/a.py"})
        written, problem = baselinerecords.append_records(
            self.root,
            CAP,
            [
                {
                    "path": "src/a.py",
                    "bytes": 150,
                    "raises": [
                        {"from": 100, "to": 150, "reason": "g", "issue": "#1"}
                    ],
                }
            ],
        )
        self.assertEqual(problem, "")
        self.assertEqual(len(written), 1)
        payload, _heads, problem = baselinerecords.fold_baseline(self.root, CAP)
        self.assertEqual(problem, "")
        self.assertEqual(payload[0]["bytes"], 150)
        # An unchanged payload records nothing further.
        written, problem = baselinerecords.append_records(self.root, CAP, payload)
        self.assertEqual((written, problem), ([], ""))


def forked_raise(root: Path, rel: str, head: str, to: int, reason: str) -> dict:
    """One raise record chaining from `head` — half of a
    fork when two are written against the same head."""
    rec = {
        "baseline": rel,
        "kind": "raise",
        "key": {"path": "src/a.py"},
        "after": [head],
        "entry": {
            "path": "src/a.py",
            "bytes": to,
            "raises": [{"from": 100, "to": to, "reason": reason, "issue": "#1"}],
        },
    }
    record(root, rel, rec)
    return rec


class CureForksTests(unittest.TestCase):
    """Issue #1874: the derivation composes the resolve
    record itself — the union of the heads' claims, no
    side taken whole — and a union that cannot be stated
    refuses in words."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name) / "tree"
        self.root.mkdir()

    def _fork(self, left=150, right=170):
        first = bank(
            self.root, CAP, {"path": "src/a.py", "bytes": 100}, {"path": "src/a.py"}
        )
        head = baselinerecords.record_digest(first)
        forked_raise(self.root, CAP, head, left, "left growth")
        forked_raise(self.root, CAP, head, right, "right growth")
        return head

    def test_the_cure_composes_the_union_and_the_fold_stands(self):
        self._fork()
        written, problem = baselinerecords.cure_forks(self.root, CAP)
        self.assertEqual(problem, "")
        self.assertEqual(len(written), 1)
        payload, heads, problem = baselinerecords.fold_baseline(self.root, CAP)
        self.assertEqual(problem, "")
        self.assertEqual(payload[0]["bytes"], 170)
        reasons = [r["reason"] for r in payload[0]["raises"]]
        self.assertEqual(reasons, ["left growth", "right growth"])
        # The written record is a resolve chaining both heads.
        folder = tree_path(self.root, RECORDS)
        resolve = [
            json.loads(p.read_text())
            for p in folder.glob("*.json")
            if json.loads(p.read_text())["kind"] == "resolve"
        ]
        self.assertEqual(len(resolve), 1)
        self.assertEqual(len(resolve[0]["after"]), 2)
        self.assertEqual(
            heads[("path", "src/a.py")],
            baselinerecords.record_digest(resolve[0]),
        )

    def test_an_append_over_a_forked_tree_cures_then_chains(self):
        self._fork()
        written, problem = baselinerecords.append_records(
            self.root, CAP, [{"path": "src/a.py", "bytes": 170,
                              "raises": [
                                  {"from": 100, "to": 150, "reason": "left growth", "issue": "#1"},
                                  {"from": 100, "to": 170, "reason": "right growth", "issue": "#1"},
                              ]}]
        )
        self.assertEqual(problem, "")
        # The append's own payload equals the resolved form,
        # so the one record the call stands behind is the
        # cure's resolve.
        self.assertEqual(len(written), 1)
        written_rec = json.loads((self.root / written[0]).read_text())
        self.assertEqual(written_rec["kind"], "resolve")
        payload, _heads, problem = baselinerecords.fold_baseline(self.root, CAP)
        self.assertEqual(problem, "")
        self.assertEqual(payload[0]["bytes"], 170)

    def test_a_discharge_against_a_standing_form_refuses_in_words(self):
        first = bank(
            self.root, CAP, {"path": "src/a.py", "bytes": 100}, {"path": "src/a.py"}
        )
        head = baselinerecords.record_digest(first)
        forked_raise(self.root, CAP, head, 150, "growth")
        record(
            self.root,
            CAP,
            {
                "baseline": CAP,
                "kind": "remove",
                "key": {"path": "src/a.py"},
                "after": [head],
                "entry": None,
            },
        )
        written, problem = baselinerecords.cure_forks(self.root, CAP)
        self.assertEqual(written, [])
        self.assertIn("genuine conflict", problem)
        self.assertIn("src/a.py", problem)
        # And the append refuses with the same words, not
        # the fold's fork text.
        _w, append_problem = baselinerecords.append_records(
            self.root, CAP, [{"path": "src/a.py", "bytes": 150}]
        )
        self.assertIn("genuine conflict", append_problem)

    def test_two_discharges_resolve_as_a_remove_chaining_both(self):
        first = bank(
            self.root, CAP, {"path": "src/a.py", "bytes": 100}, {"path": "src/a.py"}
        )
        head = baselinerecords.record_digest(first)
        record(
            self.root,
            CAP,
            {
                "baseline": CAP,
                "kind": "remove",
                "key": {"path": "src/a.py"},
                "after": [head],
                "entry": None,
            },
        )
        # The second discharge reaches the discharge by a
        # different chain (a restate first), so two distinct
        # remove heads stand forked over the entry.
        restate = {
            "baseline": CAP,
            "kind": "restate",
            "key": {"path": "src/a.py"},
            "after": [head],
            "entry": {"path": "src/a.py", "bytes": 100},
        }
        record(self.root, CAP, restate)
        record(
            self.root,
            CAP,
            {
                "baseline": CAP,
                "kind": "remove",
                "key": {"path": "src/a.py"},
                "after": [baselinerecords.record_digest(restate)],
                "entry": None,
            },
        )
        _payload, _heads, problem = baselinerecords.fold_baseline(self.root, CAP)
        self.assertIn("fork", problem)
        written, problem = baselinerecords.cure_forks(self.root, CAP)
        self.assertEqual(problem, "")
        self.assertEqual(len(written), 1)
        cure = json.loads((self.root / written[0]).read_text())
        self.assertEqual(cure["kind"], "remove")
        self.assertEqual(len(cure["after"]), 2)
        self.assertIsNone(cure["entry"])
        payload, _heads, problem = baselinerecords.fold_baseline(self.root, CAP)
        self.assertEqual(problem, "")
        self.assertEqual(payload, [])

    def test_a_dupe_fork_unions_the_path_sets(self):
        first = bank(
            self.root, CAP,
            {"dupe": "x.py", "paths": ["src/x.py"]},
            {"dupe": "x.py"},
        )
        head = baselinerecords.record_digest(first)
        for paths in (["src/x.py", "lib/x.py"], ["src/x.py", "app/x.py"]):
            record(
                self.root,
                CAP,
                {
                    "baseline": CAP,
                    "kind": "raise",
                    "key": {"dupe": "x.py"},
                    "after": [head],
                    "entry": {"dupe": "x.py", "paths": paths},
                },
            )
        written, problem = baselinerecords.cure_forks(self.root, CAP)
        self.assertEqual(problem, "")
        self.assertEqual(len(written), 1)
        payload, _heads, problem = baselinerecords.fold_baseline(self.root, CAP)
        self.assertEqual(problem, "")
        self.assertEqual(
            payload[0]["paths"], ["app/x.py", "lib/x.py", "src/x.py"]
        )

    def test_a_three_head_fork_chains_every_head(self):
        # Two raises over the banked head, and a third whose
        # chain names a head this tree never carried (a
        # branch merged from a tree that had already cured
        # its own copy): three standing heads, one resolve.
        head = self._fork()
        record(
            self.root,
            CAP,
            {
                "baseline": CAP,
                "kind": "raise",
                "key": {"path": "src/a.py"},
                "after": ["0" * 64],
                "entry": {
                    "path": "src/a.py",
                    "bytes": 160,
                    "raises": [
                        {"from": 100, "to": 160, "reason": "stray growth", "issue": "#1"}
                    ],
                },
            },
        )
        written, problem = baselinerecords.cure_forks(self.root, CAP)
        self.assertEqual(problem, "")
        self.assertEqual(len(written), 1)
        cure = json.loads((self.root / written[0]).read_text())
        self.assertEqual(len(cure["after"]), 3)
        payload, _heads, problem = baselinerecords.fold_baseline(self.root, CAP)
        self.assertEqual(problem, "")
        self.assertEqual(payload[0]["bytes"], 170)
        self.assertEqual(len(payload[0]["raises"]), 3)

    def test_a_whole_tree_records_nothing(self):
        bank(self.root, CAP, {"path": "src/a.py", "bytes": 100}, {"path": "src/a.py"})
        written, problem = baselinerecords.cure_forks(self.root, CAP)
        self.assertEqual((written, problem), ([], ""))


class SavePathTests(unittest.TestCase):
    """Issue #1874 at the check's own save: a forked tree's
    save cures through the derivation (a curable fork) or
    refuses as a stated refusal on the result's lines (a
    genuine conflict) — never an exception escaping."""

    ROUTES = (
        "code_roots: [src]\n"
        "file_types:\n"
        "  python:\n"
        "    extensions: [.py]\n"
        "    limit: 100\n"
    )

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name) / "tree"
        self.root.mkdir()
        write(self.root, "design/routes.yaml", self.ROUTES)
        write(self.root, "src/big.py", "x" * 5000)
        first = bank(
            self.root, CAP, {"path": "src/big.py", "bytes": 5000},
            {"path": "src/big.py"},
        )
        self.head = baselinerecords.record_digest(first)

    def test_a_save_over_a_curable_fork_cures_and_banks(self):
        from gameright.prove.prove import file_cap

        for to in (5100, 5200):
            record(
                self.root,
                CAP,
                {
                    "baseline": CAP,
                    "kind": "raise",
                    "key": {"path": "src/big.py"},
                    "after": [self.head],
                    "entry": {
                        "path": "src/big.py",
                        "bytes": to,
                        "raises": [
                            {"from": 5000, "to": to, "reason": "g", "issue": "#1"}
                        ],
                    },
                },
            )
        found = file_cap(self.root, save_baseline=CAP)
        self.assertEqual(found.status, "PASS", found.lines)
        payload, _heads, problem = baselinerecords.fold_baseline(
            self.root, CAP
        )
        self.assertEqual(problem, "")
        self.assertEqual(
            {e["path"]: e["bytes"] for e in payload}["src/big.py"], 5000
        )

    def test_a_save_over_a_genuine_conflict_refuses_in_its_lines(self):
        from gameright.prove.prove import file_cap

        record(
            self.root,
            CAP,
            {
                "baseline": CAP,
                "kind": "raise",
                "key": {"path": "src/big.py"},
                "after": [self.head],
                "entry": {
                    "path": "src/big.py",
                    "bytes": 5100,
                    "raises": [
                        {"from": 5000, "to": 5100, "reason": "g", "issue": "#1"}
                    ],
                },
            },
        )
        record(
            self.root,
            CAP,
            {
                "baseline": CAP,
                "kind": "remove",
                "key": {"path": "src/big.py"},
                "after": [self.head],
                "entry": None,
            },
        )
        found = file_cap(self.root, save_baseline=CAP)
        self.assertEqual(found.status, "FAIL")
        self.assertTrue(
            any("genuine conflict" in line for line in found.lines),
            found.lines,
        )


class RecordsBackedReadTests(unittest.TestCase):
    """The baselines module reads and writes the fold
    wherever records stand — the JSON file need not stand
    at all."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name) / "tree"
        self.root.mkdir()

    def test_loaders_read_the_fold_with_no_file_standing(self):
        bank(self.root, CAP, {"path": "src/a.py", "bytes": 100}, {"path": "src/a.py"})
        bank(self.root, CAP, {"dupe": "x.py", "paths": ["src/x.py"]}, {"dupe": "x.py"})
        self.assertFalse((self.root / CAP).is_file())
        sizes, dupes, components, problem = baselines._load_cap_baseline(
            self.root, CAP
        )
        self.assertEqual(problem, "")
        self.assertEqual(sizes, {"src/a.py": 100})
        self.assertEqual(dupes, {"x.py": ["src/x.py"]})
        self.assertEqual(components, {})

    def test_a_store_records_the_move_and_materializes_the_fold(self):
        bank(self.root, CAP, {"path": "src/a.py", "bytes": 100}, {"path": "src/a.py"})
        baselines._store_baseline(
            self.root,
            CAP,
            [
                {
                    "path": "src/a.py",
                    "bytes": 150,
                    "raises": [
                        {"from": 100, "to": 150, "reason": "g", "issue": "#1"}
                    ],
                },
                {"path": "src/b.py", "bytes": 40},
            ],
        )
        payload, _heads, problem = baselinerecords.fold_baseline(self.root, CAP)
        self.assertEqual(problem, "")
        self.assertEqual(
            [entry["path"] for entry in payload], ["src/a.py", "src/b.py"]
        )
        on_disk = json.loads((self.root / CAP).read_text())
        self.assertEqual(on_disk, payload)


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


class MergeCycleTests(unittest.TestCase):
    """Issue #1537's specimen, replayed at the merge level:
    a seat branch absorbing main landings mid-cycle, its
    baseline claim re-written at each. Each merge-up unions
    two records chaining from the same head — the dead
    branch the claim chain once could not walk past — and
    the seat's next ordinary save cures the fork in its
    own act (GR #1874's append path), no hand cure."""

    ROUTES = (
        "code_roots: [src]\n"
        "file_types:\n"
        "  python:\n"
        "    extensions: [.py]\n"
        "    limit: 100\n"
    )

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name) / "tree"
        self.root.mkdir()
        self._git("init", "-b", "main")
        self._git("config", "user.name", "Records Test")
        self._git("config", "user.email", "records@example.invalid")
        write(self.root, "design/routes.yaml", self.ROUTES)
        write(self.root, ".gitignore", "design/file-cap-baseline.json\n")
        self._size(150)
        bank(
            self.root, CAP,
            {"path": "src/big.py", "bytes": 150},
            {"path": "src/big.py"},
        )
        self._commit("base: big.py banked at 150")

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

    def _size(self, count):
        write(self.root, "src/big.py", "x" * count)

    def _commit(self, message):
        self._git("add", "-A")
        self._git("commit", "-m", message)

    def _bank(self, pair):
        saved = file_cap(self.root, save_baseline=CAP, allow_raise=pair)
        self.assertEqual(saved.status, "PASS", saved.lines)

    def _resolve_records(self):
        folder = self.root / baselinerecords.records_dir_rel(CAP, self.root)
        found = []
        for path in sorted(folder.glob("*.json")):
            if json.loads(path.read_text(encoding="utf-8"))["kind"] == "resolve":
                found.append(path.name)
        return found

    def test_repeated_merge_ups_fork_and_the_saves_cure_them(self):
        self._git("checkout", "-b", "seat")
        cycles = [(200, 260, 320), (380, 440, 500)]
        for i, (seat_size, main_size, next_size) in enumerate(cycles, 1):
            # The seat banks its growth from the head it
            # stands on; main lands its own growth from the
            # same head, mid-cycle.
            self._size(seat_size)
            self._bank((f"seat growth {i}", "#1479"))
            self._commit(f"seat: big.py at {seat_size}")
            self._git("checkout", "main")
            self._size(main_size)
            self._bank((f"main growth {i}", "#1479"))
            self._commit(f"main landing {i}: big.py at {main_size}")
            self._git("checkout", "seat")
            self._git(
                "merge", "--no-commit", "--no-ff", "main", check=False
            )
            # The union stands forked: two heads on the one
            # entry, the fold naming it in its own words.
            _payload, _heads, problem = baselinerecords.fold_baseline(
                self.root, CAP
            )
            self.assertIn("fork", problem)
            self.assertIn("2 standing heads", problem)
            # The seat settles its source file and saves:
            # the save itself cures the fork, no hand cure.
            self._size(next_size)
            self._bank((f"seat re-claim {i}", "#1479"))
            payload, _heads, problem = baselinerecords.fold_baseline(
                self.root, CAP
            )
            self.assertEqual(problem, "")
            entry = next(
                e for e in payload if e.get("path") == "src/big.py"
            )
            self.assertEqual(entry["bytes"], next_size)
            self.assertGreaterEqual(len(self._resolve_records()), i)
            self._commit(f"seat cycle {i}: re-claimed at {next_size}")


if __name__ == "__main__":
    unittest.main()
