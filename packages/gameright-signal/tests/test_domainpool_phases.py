"""The phase choreography on the domain layer
(GR #2361, slice 2 of the worktree queue's full
form): a taken row is a job's item, and its course
stands on the row as three flags — ``ready``,
``in_use``, ``job_phase``. The take writes the
flags' start; a worker enters a tree that stands
ready, advances the phase within it, and exits at
the boundary (in_use and ready cleared, job_phase
incremented, one act); the pool cycle's prep turn
stands ready again for the next phase; every flag
change fires the item's NOTIFY on the domain
channel. The scratch world is the pool suites'
shared world, imported whole below.
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.signal import (  # noqa: E402
    domainassign, domaindispatch, domainschema,
)
from gameright.signal.domainwrite import DomainWriter  # noqa: E402
from test_domainpool import (  # noqa: E402
    DomainPoolWorld, REPO,
)

COURSE = "phase-course"


class PhaseWorld(DomainPoolWorld):
    """The pool world with a course taken by the
    dispatch act, its worker's Job standing open and
    linked — the smallest standing a job's course
    has."""

    def _flags(self, name=COURSE):
        return self.db.execute(
            "SELECT ready, in_use, job_phase, state"
            " FROM worktree_queue WHERE name = %s"
            " ORDER BY id DESC LIMIT 1",
            (name,),
        ).fetchone()

    def _taken_course(self):
        seat, _repo, issue = self._seat_world()
        job = self.db.execute(
            "INSERT INTO work_records (worker_id, issue_id)"
            " VALUES (%s, %s) RETURNING id",
            (seat, issue),
        ).fetchone()[0]
        self.db.commit()
        self.pool.prepare(REPO, self.now)
        got = domaindispatch.create_course_tree(
            self.db, repo=REPO, course=COURSE,
            worker="seat-a", at=self.now, config=self.config)
        # The course's job link, placed by the Job's
        # own act in the assignment draw's form
        # (GR #3191): the Job's record names the taken
        # row, and the row records the Job — the
        # binding honors a link so placed and no
        # ambient other.
        row_id = self.db.execute(
            "SELECT id FROM worktree_queue WHERE path = %s"
            " AND state = 'taken'",
            (got["path"],)).fetchone()[0]
        self.db.execute(
            "UPDATE work_records SET worktree_queue_id = %s"
            " WHERE id = %s", (row_id, job))
        self.db.execute(
            "UPDATE worktree_queue SET job_id = %s"
            " WHERE id = %s", (job, row_id))
        self.db.commit()
        return got, job


class PhaseFlagStartTests(PhaseWorld):
    """The take writes the flags' start, on both
    take paths; stock carries no job's standing."""

    def test_prepped_stock_stands_at_the_flag_defaults(self):
        self.pool.prepare(REPO, self.now)
        standing = self.pool.state(REPO)
        self.assertEqual(len(standing), 2)
        for row in standing:
            self.assertEqual(
                (row["ready"], row["in_use"], row["job_phase"]),
                (0, 0, 0))

    def test_the_dispatch_take_stands_ready_at_phase_zero(self):
        got, _job = self._taken_course()
        self.assertTrue(got["took"])
        self.assertEqual(self._flags(), (1, 0, 0, "taken"))

    def test_the_draw_stands_ready_at_phase_zero(self):
        seat, _repo, _issue = self._seat_world()
        self.pool.prepare(REPO, self.now)
        got = domainassign.assign_next(self.db, seat)
        self.assertIsNotNone(got)
        row = self.db.execute(
            "SELECT ready, in_use, job_phase"
            " FROM worktree_queue WHERE id = %s",
            (got.worktree_queue_id,),
        ).fetchone()
        self.assertEqual(row, (1, 0, 0))


class PhaseChoreographyTests(PhaseWorld):
    """The course walked whole: enter, advance, the
    boundary exit, the queue's prep turn, and the
    release at the job's finish."""

    def test_the_course_walks_its_phases(self):
        _got, job = self._taken_course()
        writer = DomainWriter(self.db)
        self.assertEqual(
            writer.worktree_phase_entered(COURSE),
            ["worktree.phase_entered"])
        self.assertEqual(self._flags(), (1, 1, 0, "taken"))
        self.assertEqual(
            writer.worktree_phase_entered(COURSE),
            ["worktree.phase_in_use"])
        self.assertEqual(
            writer.worktree_phase_advanced(COURSE),
            ["worktree.phase_advanced"])
        self.assertEqual(self._flags(), (1, 1, 1, "taken"))
        self.assertEqual(
            writer.worktree_phase_exited(COURSE),
            ["worktree.phase_exited"])
        self.assertEqual(self._flags(), (0, 0, 2, "taken"))
        # At the boundary no worker enters: the queue
        # has not prepped the next phase yet.
        self.assertEqual(
            writer.worktree_phase_entered(COURSE),
            ["worktree.phase_not_ready"])
        # The cycle's prep turn stands ready again.
        result = self.pool.cycle(REPO, self.now + 10)
        self.assertEqual(
            [a["job_phase"] for a in result["phase_prepped"]],
            [2])
        self.assertEqual(self._flags(), (1, 0, 2, "taken"))
        self.assertEqual(
            writer.worktree_phase_entered(COURSE),
            ["worktree.phase_entered"])
        self.assertEqual(
            writer.worktree_phase_exited(COURSE),
            ["worktree.phase_exited"])
        self.assertEqual(self._flags(), (0, 0, 3, "taken"))
        # The job finishes: the cycle reaps the take,
        # the spent row keeps the course's final
        # standing, and the slot's fresh row stands at
        # the defaults, carrying no job.
        self._finish_job(job)
        result = self.pool.cycle(REPO, self.now + 20)
        self.assertEqual(len(result["reaped"]), 1)
        self.assertEqual(self._flags(), (0, 0, 3, "spent"))
        standing = self.pool.state(REPO)
        self.assertTrue(
            all(r["state"] == "prepped" for r in standing))
        for row in standing:
            self.assertEqual(
                (row["ready"], row["in_use"], row["job_phase"]),
                (0, 0, 0))

    def test_the_acts_name_their_misses_and_write_nothing(self):
        writer = DomainWriter(self.db)
        for act in (writer.worktree_phase_entered,
                    writer.worktree_phase_advanced,
                    writer.worktree_phase_exited):
            self.assertEqual(act("no-such-course"),
                             ["worktree.phase_no_take"])
        _got, _job = self._taken_course()
        # No worker stands in the tree yet: advance
        # and exit are a standing worker's movements.
        self.assertEqual(
            writer.worktree_phase_advanced(COURSE),
            ["worktree.phase_not_in_use"])
        self.assertEqual(
            writer.worktree_phase_exited(COURSE),
            ["worktree.phase_not_in_use"])
        self.assertEqual(self._flags(), (1, 0, 0, "taken"))
        # The queue's prep act on a row not standing
        # at a boundary names its miss the same way.
        row_id = self.db.execute(
            "SELECT id FROM worktree_queue WHERE name = %s",
            (COURSE,),
        ).fetchone()[0]
        self.assertEqual(
            writer.worktree_phase_prepared(row_id),
            ["worktree.phase_not_at_boundary"])
        self.assertEqual(
            writer.worktree_phase_prepared(999999),
            ["worktree.phase_no_row"])

    def test_each_flag_change_fires_the_items_notify(self):
        import psycopg

        _got, _job = self._taken_course()
        row_id = self.db.execute(
            "SELECT id FROM worktree_queue WHERE name = %s",
            (COURSE,),
        ).fetchone()[0]
        listener = psycopg.connect(self.dsn, autocommit=True)
        try:
            listener.execute("LISTEN gameright_domain")
            # Drain whatever the take itself fired.
            list(listener.notifies(timeout=0.2))
            writer = DomainWriter(self.db)
            writer.worktree_phase_entered(COURSE)
            payloads = [
                n.payload for n in listener.notifies(timeout=2.0)
            ]
            self.assertTrue(
                any('"table":"worktree_queue"' in p
                    and f'"id":{row_id}' in p
                    for p in payloads),
                f"no worktree_queue notice for row {row_id} "
                f"in {payloads}")
        finally:
            listener.close()


class PhaseSchemaEnsureTests(PhaseWorld):
    """A database standing without the flags gains
    them by the schema's ensures — columns, defaults,
    and checks — in apply's standing idempotent form."""

    def test_a_standing_database_gains_the_flags(self):
        import psycopg

        for column in ("ready", "in_use", "job_phase"):
            self.db.execute(
                f"ALTER TABLE worktree_queue"
                f" DROP COLUMN {column} CASCADE")
        # The standing record names the previous
        # build's form, as a database stood by the
        # build before this one carries it — the
        # disagreement is what takes the apply down
        # its diff path (GR #2210), where the column
        # ensures' probes find the flags missing.
        self.db.execute(
            "UPDATE schema_standings"
            " SET statements_hash = 'pre-choreography'"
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
            " RETURNING ready, in_use, job_phase",
            (repo_id[0],),
        ).fetchone()
        self.db.commit()
        self.assertEqual(row, (0, 0, 0))
        with self.assertRaises(psycopg.errors.CheckViolation):
            self.db.execute(
                "UPDATE worktree_queue SET ready = 2"
                " WHERE name = 'slot-x'")
            self.db.commit()
        self.db.rollback()


if __name__ == "__main__":
    unittest.main()
