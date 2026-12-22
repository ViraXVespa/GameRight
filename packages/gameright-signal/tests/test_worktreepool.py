"""The worktree assignment pool (GR #1731): the
derivation's rules, the journal forms that carry them,
and the pool's acts against a scratch repo.

The rule specimens judge `worktreepool.pool_change`
and `worktreepool.fold_pool` pure: a prepared tree
stands free; an assignment holds it; a second worker's
assignment does not displace the live hold; a release
by a non-holder changes nothing; preparation never
frees a held tree; a quarantine strikes the row. The
journal specimens judge the carried forms: the SQLite
append projects the row in its transaction, a prime
re-derives it from the whole log, the JSONL form folds
on the ask. The act specimens run the pool against a
scratch clone: prepare stands the trees up verified,
assign hands one out on the seat's branch, release
resets a dirtied tree and deletes the branch, an
expired lease is reaped by the cycle, and a tree that
cannot be reset is quarantined, never handed out.
"""

from __future__ import annotations

import io
import json
import os
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.signal import worktreepool  # noqa: E402
from gameright.signal.envelope import make_event  # noqa: E402
from gameright.signal.journal import SqliteJournal  # noqa: E402
from gameright.signal.journal_jsonl import JsonlJournal  # noqa: E402
from gameright.signal.worktreepool import (  # noqa: E402
    Pool, PoolConfig, PoolRefusal, RepoPool,
)

T0 = 1_000_000.0
P1 = "/trees/GameRight/pool-1"
P2 = "/trees/GameRight/pool-2"


def env(kind, at=T0, worker="", path=P1, branch="",
        expires=0.0, repo="GameRight"):
    refs = {"worktree": path}
    if branch:
        refs["branch"] = branch
    if expires:
        refs["expires_at"] = expires
    return make_event(
        kind, occurred_at=at, observed_at=at,
        provenance="reported",
        source_key=f"t:{kind}:{at}:{path}:{worker}",
        ingress="test", repo=repo, worker=worker,
        sub_contact="GameRight", refs=refs,
        summary=f"{kind} specimen",
    ).to_dict()


class PoolChangeRuleTests(unittest.TestCase):
    def test_a_prepared_tree_stands_free(self):
        change = worktreepool.pool_change(env("worktree.prepared"))
        self.assertIsNotNone(change)
        self.assertEqual(change.action, "prepared")
        rows = worktreepool.fold_pool([env("worktree.prepared")])
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["worker"], "")

    def test_an_event_naming_no_tree_effects_nothing(self):
        bare = env("worktree.prepared")
        bare["refs"] = {}
        self.assertIsNone(worktreepool.pool_change(bare))
        self.assertIsNone(worktreepool.pool_change(
            env("worker.started", worker="seat-a")))

    def test_the_fold_holds_the_first_live_hold(self):
        rows = worktreepool.fold_pool([
            env("worktree.prepared"),
            env("worktree.assigned", worker="seat-a",
                branch="seat/a", expires=T0 + 7200),
            env("worktree.assigned", at=T0 + 1, worker="seat-b",
                branch="seat/b", expires=T0 + 7200),
        ])
        self.assertEqual(rows[0]["worker"], "seat-a")
        self.assertEqual(rows[0]["branch"], "seat/a")

    def test_a_release_by_a_non_holder_changes_nothing(self):
        rows = worktreepool.fold_pool([
            env("worktree.prepared"),
            env("worktree.assigned", worker="seat-a",
                branch="seat/a"),
            env("worktree.released", at=T0 + 1, worker="seat-b"),
        ])
        self.assertEqual(rows[0]["worker"], "seat-a")
        rows = worktreepool.fold_pool([
            env("worktree.prepared"),
            env("worktree.assigned", worker="seat-a",
                branch="seat/a"),
            env("worktree.released", at=T0 + 1, worker="seat-a"),
        ])
        self.assertEqual(rows[0]["worker"], "")

    def test_preparation_never_frees_a_held_tree(self):
        rows = worktreepool.fold_pool([
            env("worktree.prepared"),
            env("worktree.assigned", worker="seat-a",
                branch="seat/a"),
            env("worktree.prepared", at=T0 + 5),
        ])
        self.assertEqual(rows[0]["worker"], "seat-a")

    def test_a_quarantine_strikes_the_row(self):
        rows = worktreepool.fold_pool([
            env("worktree.prepared"),
            env("worktree.prepared", path=P2),
            env("worktree.quarantined", at=T0 + 5),
        ])
        self.assertEqual([r["path"] for r in rows], [P2])


class SqliteJournalPoolTests(unittest.TestCase):
    def setUp(self):
        self._tmpdir = tempfile.TemporaryDirectory()
        self.path = Path(self._tmpdir.name) / "journal.db"
        self.journal = SqliteJournal(self.path)

    def tearDown(self):
        self.journal.close()
        self._tmpdir.cleanup()

    def _append(self, kind, at, worker="", path=P1, branch=""):
        self.journal.append(make_event(
            kind, occurred_at=at, observed_at=at,
            provenance="reported",
            source_key=f"j:{kind}:{at}:{path}:{worker}",
            ingress="test", repo="GameRight", worker=worker,
            sub_contact="GameRight",
            refs={"worktree": path,
                  **({"branch": branch} if branch else {})},
            summary=f"{kind} specimen",
        ))

    def test_an_append_projects_the_pool_in_its_transaction(self):
        self._append("worktree.prepared", T0)
        rows = self.journal.standing_worktrees()
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["worker"], "")
        self._append("worktree.assigned", T0 + 1,
                     worker="seat-a", branch="seat/a")
        rows = self.journal.standing_worktrees()
        self.assertEqual(rows[0]["worker"], "seat-a")
        self._append("worktree.released", T0 + 2, worker="seat-a")
        rows = self.journal.standing_worktrees()
        self.assertEqual(rows[0]["worker"], "")

    def test_the_prime_rederives_the_pool_from_the_log(self):
        self._append("worktree.prepared", T0)
        self._append("worktree.assigned", T0 + 1,
                     worker="seat-a", branch="seat/a")
        self.journal.close()
        db = sqlite3.connect(self.path)
        db.execute("DELETE FROM standing_worktrees")
        db.execute("DELETE FROM standing_prime")
        db.commit()
        db.close()
        self.journal = SqliteJournal(self.path)
        rows = self.journal.standing_worktrees()
        self.assertEqual(
            [(r["path"], r["worker"]) for r in rows],
            [(P1, "seat-a")],
        )


class JsonlJournalPoolTests(unittest.TestCase):
    def test_the_jsonl_form_folds_on_the_ask(self):
        with tempfile.TemporaryDirectory() as tmp:
            journal = JsonlJournal(Path(tmp) / "journal.jsonl")
            for kind, at, worker in (
                ("worktree.prepared", T0, ""),
                ("worktree.assigned", T0 + 1, "seat-a"),
            ):
                journal.append(make_event(
                    kind, occurred_at=at, observed_at=at,
                    provenance="reported",
                    source_key=f"j:{kind}:{at}",
                    ingress="test", repo="GameRight",
                    worker=worker, sub_contact="GameRight",
                    refs={"worktree": P1},
                    summary=f"{kind} specimen",
                ))
            rows = journal.standing_worktrees()
            self.assertEqual(len(rows), 1)
            self.assertEqual(rows[0]["worker"], "seat-a")


GIT_ENV = {
    **os.environ,
    "GIT_AUTHOR_NAME": "Pool Specimen",
    "GIT_AUTHOR_EMAIL": "pool@example.invalid",
    "GIT_COMMITTER_NAME": "Pool Specimen",
    "GIT_COMMITTER_EMAIL": "pool@example.invalid",
}


def _git(*args, cwd):
    result = subprocess.run(
        ["git", *args], cwd=cwd, env=GIT_ENV,
        capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
    return result


def _scratch_repo(root: Path):
    """A bare origin holding one seed commit, and a clone
    of it named for the repo the pool serves."""
    origin = root / "origin.git"
    clone = root / "GameRight"
    seed = root / "seed"
    _git("init", "--bare", str(origin), cwd=root)
    _git("init", "-b", "main", str(seed), cwd=root)
    (seed / "README.md").write_text("specimen\n")
    _git("add", "README.md", cwd=seed)
    _git("commit", "-m", "seed", cwd=seed)
    _git("push", str(origin), "main", cwd=seed)
    _git("clone", str(origin), str(clone), cwd=root)
    return origin, clone


class PoolActTests(unittest.TestCase):
    def setUp(self):
        self._tmpdir = tempfile.TemporaryDirectory()
        root = Path(self._tmpdir.name)
        self.origin, self.clone = _scratch_repo(root)
        pool_root = root / "worktrees" / "GameRight"
        self.journal = SqliteJournal(root / "journal.db")
        config = PoolConfig(repos={
            "GameRight": RepoPool(
                repo="GameRight", clone=str(self.clone),
                pool_root=str(pool_root), size=2,
                lease_seconds=60.0),
        })
        self.pool = Pool(config, self.journal)
        self.pool_root = pool_root

    def tearDown(self):
        self.journal.close()
        self._tmpdir.cleanup()

    def test_prepare_stands_the_pool_up_verified(self):
        acts = self.pool.prepare("GameRight", T0)
        self.assertEqual(
            [a["action"] for a in acts], ["prepared", "prepared"])
        rows = self.pool.state("GameRight")
        self.assertEqual(len(rows), 2)
        self.assertTrue(all(not r["worker"] for r in rows))
        for row in rows:
            self.assertTrue(Path(row["path"]).is_dir())

    def test_assign_hands_out_a_tree_on_the_seats_branch(self):
        self.pool.prepare("GameRight", T0)
        got = self.pool.assign(
            "GameRight", "seat-a", "seat/a", T0 + 1)
        tree = Path(got["path"])
        out = _git("branch", "--show-current", cwd=tree)
        self.assertEqual(out.stdout.strip(), "seat/a")
        rows = self.pool.state("GameRight")
        held = [r for r in rows if r["worker"] == "seat-a"]
        self.assertEqual(len(held), 1)
        self.assertEqual(held[0]["expires_at"], T0 + 61)

    def test_an_exhausted_pool_refuses_in_plain_words(self):
        self.pool.prepare("GameRight", T0)
        self.pool.assign("GameRight", "seat-a", "seat/a", T0 + 1)
        self.pool.assign("GameRight", "seat-b", "seat/b", T0 + 2)
        with self.assertRaises(PoolRefusal) as caught:
            self.pool.assign(
                "GameRight", "seat-c", "seat/c", T0 + 3)
        self.assertIn("no prepared tree stands free",
                      str(caught.exception))

    def test_release_resets_a_dirtied_tree_and_drops_its_branch(self):
        self.pool.prepare("GameRight", T0)
        got = self.pool.assign(
            "GameRight", "seat-a", "seat/a", T0 + 1)
        tree = Path(got["path"])
        (tree / "README.md").write_text("dirtied\n")
        (tree / "scratch.txt").write_text("untracked\n")
        self.pool.release("GameRight", T0 + 2, worker="seat-a")
        self.assertEqual(
            (tree / "README.md").read_text(), "specimen\n")
        self.assertFalse((tree / "scratch.txt").exists())
        out = _git("branch", "--list", "seat/a", cwd=self.clone)
        self.assertEqual(out.stdout.strip(), "")
        rows = self.pool.state("GameRight")
        held = [r for r in rows if r["worker"]]
        self.assertEqual(held, [])

    def test_the_cycle_reaps_an_expired_lease(self):
        self.pool.prepare("GameRight", T0)
        self.pool.assign("GameRight", "seat-a", "seat/a", T0 + 1)
        result = self.pool.cycle("GameRight", T0 + 3600)
        self.assertEqual(len(result["reaped"]), 1)
        rows = self.pool.state("GameRight")
        self.assertTrue(all(not r["worker"] for r in rows))

    def test_a_tree_that_cannot_be_reset_is_quarantined(self):
        self.pool.prepare("GameRight", T0)
        got = self.pool.assign(
            "GameRight", "seat-a", "seat/a", T0 + 1)
        shutil.rmtree(got["path"])
        with self.assertRaises(PoolRefusal):
            self.pool.release("GameRight", T0 + 2, worker="seat-a")
        rows = self.pool.state("GameRight")
        self.assertEqual(
            [r["path"] for r in rows].count(got["path"]), 0)


class WorktreesCommandDispatchTests(unittest.TestCase):
    """The command itself, driven through the real CLI
    surface (``signal worktrees``) over the scratch repo:
    prepare, assign, list, release — the seating surface's
    own path, not only the module under it."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        self.origin, self.clone = _scratch_repo(self.root)
        self.workspace = self.root / "workspace"
        self.workspace.mkdir()
        self.config = self.root / "pools.json"
        self.config.write_text(json.dumps({"repos": {"GameRight": {
            "clone": str(self.clone), "size": 1}}}))
        self.journal = self.root / "signal.jsonl"

    def tearDown(self):
        self._tmp.cleanup()

    def _run(self, *argv):
        from gameright.core import cli

        stream = io.StringIO()
        code = cli.main(
            ["signal", "worktrees", *argv,
             "--config", str(self.config),
             "--workspace", str(self.workspace),
             "--journal", str(self.journal)],
            stream=stream, log_root=self.root / "logs")
        return code, stream.getvalue()

    def test_the_command_drives_the_pool(self):
        code, out = self._run("prepare", "--repo", "GameRight")
        self.assertEqual(code, 0, out)
        self.assertIn("RESULT PASS", out)
        code, out = self._run(
            "assign", "--repo", "GameRight", "--worker", "seat-a",
            "--branch", "seat/a")
        self.assertEqual(code, 0, out)
        self.assertIn("RESULT PASS", out)
        code, out = self._run("list", "--repo", "GameRight")
        self.assertEqual(code, 0, out)
        self.assertIn("seat-a", out)
        code, out = self._run(
            "release", "--repo", "GameRight", "--worker", "seat-a")
        self.assertEqual(code, 0, out)
        self.assertIn("RESULT PASS", out)
        code, out = self._run("list", "--repo", "GameRight")
        self.assertEqual(code, 0, out)
        self.assertNotIn("seat-a", out)


if __name__ == "__main__":
    unittest.main()
