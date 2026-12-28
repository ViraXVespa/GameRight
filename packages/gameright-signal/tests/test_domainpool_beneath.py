"""The merge-beneath flag on the domain layer
(GR #2361, slice 5 of the worktree queue's full
form): a taken row may carry the flag its dispatch
declared, and while it stands the queue's cycle
pulls origin/main into the job's tree when a main
merge lands beneath the job — a clean pull stands
as a merge in the tree with the pulled head
recorded on the row and the write's NOTIFY fired;
a conflicting pull is aborted whole, the tree as
it stood, with the conflict's account recorded on
the row until the worker's own resolving merge
clears it; a pull git refuses for another cause
defers, untouched. An unflagged row is never
pulled. The scratch world is the pool suites'
shared world, imported whole below.
"""

from __future__ import annotations

import subprocess
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.signal import (  # noqa: E402
    domaindispatch, domainschema,
)
from gameright.signal.domainwrite import DomainWriter  # noqa: E402
from test_domainpool import (  # noqa: E402
    DomainPoolWorld, GIT_ENV, REPO, _git,
)

COURSE = "beneath-course"


class BeneathWorld(DomainPoolWorld):
    """The pool world with a course taken by the
    dispatch act under the flag, its worker's Job
    standing open and linked, and a second clone of
    the origin standing by to move main beneath the
    job."""

    def setUp(self):
        super().setUp()
        # The pull's merge stands under the tree's
        # repo configuration identity: the specimen
        # clone carries the specimen's.
        _git("config", "user.name", "Pool Specimen",
             cwd=self.clone)
        _git("config", "user.email", "pool@example.invalid",
             cwd=self.clone)

    def _beneath(self, name=COURSE):
        return self.db.execute(
            "SELECT merge_beneath, beneath_head,"
            " beneath_conflict, state"
            " FROM worktree_queue WHERE name = %s"
            " ORDER BY id DESC LIMIT 1",
            (name,),
        ).fetchone()

    def _taken_course(self, merge_beneath=True,
                      prepare_first=True):
        seat, _repo, issue = self._seat_world()
        job = self.db.execute(
            "INSERT INTO work_records (worker_id, issue_id)"
            " VALUES (%s, %s) RETURNING id",
            (seat, issue),
        ).fetchone()[0]
        self.db.commit()
        if prepare_first:
            self.pool.prepare(REPO, self.now)
        got = domaindispatch.create_course_tree(
            self.db, repo=REPO, course=COURSE,
            worker="seat-a", at=self.now, config=self.config,
            merge_beneath=merge_beneath)
        return got, job

    def _mover(self):
        """A second clone of the origin, standing on
        main: the hand that moves main beneath a
        standing job."""
        root = Path(self._tmpdir.name)
        mover = root / "mover"
        if not mover.exists():
            _git("clone", str(self.origin), str(mover),
                 cwd=root)
            # The bare origin's own HEAD names its
            # unborn default, not main: the mover
            # stands on main explicitly.
            _git("checkout", "main", cwd=mover)
        return mover

    def _advance_main(self, files):
        """Commit the named files on main in the mover
        and push: a main merge lands beneath the job.
        Returns the new main head."""
        mover = self._mover()
        for name, text in files.items():
            (mover / name).write_text(text)
            _git("add", name, cwd=mover)
        _git("commit", "-m", "main moves", cwd=mover)
        _git("push", "origin", "main", cwd=mover)
        return _git("rev-parse", "HEAD",
                    cwd=mover).stdout.strip()

    def _commit_in_tree(self, tree, files):
        """The worker's own commit in its taken tree."""
        for name, text in files.items():
            (Path(tree) / name).write_text(text)
            _git("add", name, cwd=tree)
        _git("commit", "-m", "the job's work", cwd=tree)


class BeneathFlagStartTests(BeneathWorld):
    """The take writes the flag, on both take paths;
    stock and an undeclared take carry none."""

    def test_prepped_stock_stands_unflagged(self):
        self.pool.prepare(REPO, self.now)
        for row in self.pool.state(REPO):
            self.assertEqual(
                (row["merge_beneath"], row["beneath_head"],
                 row["beneath_conflict"]),
                (0, "", ""))

    def test_the_dispatch_take_stands_the_flag(self):
        got, _job = self._taken_course()
        self.assertTrue(got["took"])
        self.assertTrue(got["merge_beneath"])
        self.assertEqual(self._beneath(), (1, "", "", "taken"))

    def test_the_fallback_take_stands_the_flag(self):
        got, _job = self._taken_course(prepare_first=False)
        self.assertFalse(got["took"])
        self.assertTrue(got["merge_beneath"])
        self.assertEqual(self._beneath(), (1, "", "", "taken"))

    def test_a_take_without_the_flag_stands_unflagged(self):
        got, _job = self._taken_course(merge_beneath=False)
        self.assertFalse(got["merge_beneath"])
        self.assertEqual(self._beneath(), (0, "", "", "taken"))


class BeneathPullTests(BeneathWorld):
    """The cycle's pull turn, walked whole."""

    def test_the_first_cycle_records_the_standing_ground(self):
        got, _job = self._taken_course()
        result = self.pool.cycle(REPO, self.now)
        self.assertEqual(len(result["main_pulled"]), 1)
        self.assertFalse(result["main_pulled"][0]["pulled"])
        head = _git("rev-parse", "origin/main",
                    cwd=got["path"]).stdout.strip()
        self.assertEqual(self._beneath(),
                         (1, head, "", "taken"))

    def test_main_moving_beneath_a_flagged_job_is_pulled(self):
        import psycopg

        got, _job = self._taken_course()
        self.pool.cycle(REPO, self.now)
        row_id = self.db.execute(
            "SELECT id FROM worktree_queue WHERE name = %s",
            (COURSE,),
        ).fetchone()[0]
        listener = psycopg.connect(self.dsn, autocommit=True)
        try:
            listener.execute("LISTEN gameright_domain")
            list(listener.notifies(timeout=0.2))
            head = self._advance_main({"main.txt": "moved\n"})
            result = self.pool.cycle(REPO, self.now)
            payloads = [
                n.payload for n in listener.notifies(timeout=2.0)
            ]
        finally:
            listener.close()
        self.assertEqual(len(result["main_pulled"]), 1)
        self.assertTrue(result["main_pulled"][0]["pulled"])
        tree = Path(got["path"])
        self.assertEqual((tree / "main.txt").read_text(),
                         "moved\n")
        _git("merge-base", "--is-ancestor",
             "origin/main", "HEAD", cwd=tree)
        self.assertEqual(self._beneath(),
                         (1, head, "", "taken"))
        self.assertTrue(
            any('"table":"worktree_queue"' in p
                and f'"id":{row_id}' in p
                for p in payloads),
            f"no worktree_queue notice for row {row_id} "
            f"in {payloads}")

    def test_a_conflicting_move_stands_recorded_tree_untouched(self):
        got, _job = self._taken_course()
        self.pool.cycle(REPO, self.now)
        tree = Path(got["path"])
        self._commit_in_tree(tree, {"README.md": "the job's\n"})
        job_head = _git("rev-parse", "HEAD",
                        cwd=tree).stdout.strip()
        moved_head = self._advance_main(
            {"README.md": "main's own\n"})
        result = self.pool.cycle(REPO, self.now)
        self.assertEqual(len(result["merge_conflict"]), 1)
        self.assertEqual(result["merge_conflict"][0]["files"],
                         ["README.md"])
        # The tree stands as it stood: head unmoved, no
        # merge in progress, content the job's own.
        self.assertEqual(
            _git("rev-parse", "HEAD", cwd=tree).stdout.strip(),
            job_head)
        merge_standing = subprocess.run(
            ["git", "rev-parse", "--verify", "--quiet",
             "MERGE_HEAD"],
            cwd=tree, env=GIT_ENV, capture_output=True,
            text=True)
        self.assertNotEqual(merge_standing.returncode, 0)
        self.assertEqual((tree / "README.md").read_text(),
                         "the job's\n")
        # The row records the conflict; the pulled head
        # does not advance to the head that conflicted.
        self.assertEqual(self._beneath()[2], "README.md")
        self.assertNotEqual(self._beneath()[1], moved_head)
        # A second cycle re-names the standing conflict
        # and writes nothing new.
        again = self.pool.cycle(REPO, self.now)
        self.assertEqual(len(again["merge_conflict"]), 1)
        self.assertEqual(self._beneath()[2], "README.md")
        # The worker's own resolving merge clears the
        # account at the next turn.
        merged = subprocess.run(
            ["git", "merge", "--no-edit", "origin/main"],
            cwd=tree, env=GIT_ENV, capture_output=True,
            text=True)
        self.assertNotEqual(merged.returncode, 0)
        (tree / "README.md").write_text("both, whole\n")
        _git("add", "README.md", cwd=tree)
        _git("commit", "-m", "resolve", cwd=tree)
        settled = self.pool.cycle(REPO, self.now)
        self.assertEqual(len(settled["main_pulled"]), 1)
        self.assertEqual(self._beneath()[2], "")
        self.assertEqual(
            self._beneath()[1],
            _git("rev-parse", "origin/main",
                 cwd=tree).stdout.strip())

    def test_an_unflagged_course_is_never_pulled(self):
        got, _job = self._taken_course(merge_beneath=False)
        self._advance_main({"main.txt": "moved\n"})
        result = self.pool.cycle(REPO, self.now)
        self.assertEqual(result["main_pulled"], [])
        self.assertFalse(
            (Path(got["path"]) / "main.txt").exists())
        self.assertEqual(self._beneath(), (0, "", "", "taken"))

    def test_a_pull_git_refuses_stands_deferred(self):
        got, _job = self._taken_course()
        self.pool.cycle(REPO, self.now)
        standing_head = self._beneath()[1]
        tree = Path(got["path"])
        self._advance_main({"README.md": "main's own\n"})
        # The worker's uncommitted change stands in the
        # merge's path: git refuses, the turn defers,
        # and nothing is written.
        (tree / "README.md").write_text("uncommitted\n")
        result = self.pool.cycle(REPO, self.now)
        self.assertEqual(len(result["merge_deferred"]), 1)
        self.assertEqual(result["main_pulled"], [])
        self.assertEqual(self._beneath(),
                         (1, standing_head, "", "taken"))
        self.assertEqual((tree / "README.md").read_text(),
                         "uncommitted\n")


class BeneathWriteActTests(BeneathWorld):
    """The pull's write acts name their misses and
    write nothing where a precondition does not stand."""

    def test_the_acts_name_their_misses(self):
        writer = DomainWriter(self.db)
        self.assertEqual(
            writer.worktree_main_pulled(999999, "abc"),
            ["worktree.merge_no_row"])
        self.assertEqual(
            writer.worktree_merge_conflicted(999999, "x"),
            ["worktree.merge_no_row"])
        got, _job = self._taken_course(merge_beneath=False)
        row_id = self.db.execute(
            "SELECT id FROM worktree_queue WHERE name = %s",
            (COURSE,),
        ).fetchone()[0]
        self.assertEqual(
            writer.worktree_main_pulled(row_id, "abc"),
            ["worktree.merge_not_flagged"])
        self.assertEqual(self._beneath(), (0, "", "", "taken"))
        self.pool.prepare(REPO, self.now)
        prepped = self.db.execute(
            "SELECT id FROM worktree_queue"
            " WHERE state = 'prepped' LIMIT 1",
        ).fetchone()[0]
        self.assertEqual(
            writer.worktree_merge_conflicted(prepped, "x"),
            ["worktree.merge_not_taken"])


class BeneathSchemaEnsureTests(BeneathWorld):
    """A database standing without the flag gains it
    by the schema's ensures — columns, defaults, and
    the check — in apply's standing idempotent form."""

    def test_a_standing_database_gains_the_flag(self):
        import psycopg

        for column in ("merge_beneath", "beneath_head",
                       "beneath_conflict"):
            self.db.execute(
                f"ALTER TABLE worktree_queue"
                f" DROP COLUMN {column} CASCADE")
        self.db.execute(
            "UPDATE schema_standings"
            " SET statements_hash = 'pre-beneath'"
            " WHERE id = 1")
        self.db.commit()
        domainschema.apply_schema(self.db)
        repo_id = self.db.execute(
            "SELECT id FROM repositories"
            " WHERE owner = 'ViraXVespa' AND name = 'GameRight'",
        ).fetchone()
        if repo_id is None:
            repo_id = self.db.execute(
                "INSERT INTO repositories (owner, name)"
                " VALUES ('ViraXVespa', 'GameRight') RETURNING id",
            ).fetchone()
        row = self.db.execute(
            "INSERT INTO worktree_queue"
            " (name, path, repository_id)"
            " VALUES ('slot-x', '/scratch/slot-x', %s)"
            " RETURNING merge_beneath, beneath_head,"
            " beneath_conflict",
            (repo_id[0],),
        ).fetchone()
        self.db.commit()
        self.assertEqual(row, (0, "", ""))
        with self.assertRaises(psycopg.errors.CheckViolation):
            self.db.execute(
                "UPDATE worktree_queue SET merge_beneath = 2"
                " WHERE name = 'slot-x'")
            self.db.commit()
        self.db.rollback()


if __name__ == "__main__":
    unittest.main()
