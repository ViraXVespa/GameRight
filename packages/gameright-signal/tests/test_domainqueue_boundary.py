"""The queue leg's boundary take (GR #3191, on
GR #3182's verdict): a take is its course's, for the
course's life. Every derivation over the queue reads
a take through its course's lifecycle, keyed on the
take's job link — no derivation substitutes a
worker's lifecycle, or an ambient standing match,
for the course's standing.

The specimens plant standing queue facts in the
record's own form (a taken row at a phase boundary:
``ready`` 0, ``job_phase`` past 0, its job link and
worker records standing as an earlier run left
them) and judge the derivations over them:

- a taken row at a phase boundary standing at a
  run's open is NOT another course's draw — the
  other course draws fresh stock and proceeds, and
  the boundary take stands untouched;
- a course's read-back finds its own take by its
  job link and no other: the take whose Job's own
  record names it reads back at the boundary (and
  ``ready`` is NOT re-stood on it — ready is the
  prep's statement for the phase being entered,
  GR #3182's form (ii) refused), and a take whose
  job link names a Job that does not name it back
  is not read back at all;
- the binding links no ambient Job: a take binds
  the Job whose own record names its row, and an
  open Job of the same worker that names nothing
  is never bound by standing match;
- the finished-read judges the course's own
  record: a mid-flight routed course whose worker
  stands finished reads not-finished, the reap
  leaves it standing, and the cycle's prep turn
  serves its next phase; the same course with its
  phases complete reads finished and is reaped;
  an unrouted course reads finished only when its
  worker's finish stands AND no worker stands in
  its tree.

The job link is placed in these specimens by the
Job's own act, in the assignment draw's form (the
Job's record names the row; the row records the
Job) — the link is an act's statement, never a
derivation's match.
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.signal import (  # noqa: E402
    domaindispatch, domainpool,
)
from test_domainpool import (  # noqa: E402
    REPO, WorktreeQueueWorld,
)
from test_domainpool_routings import RoutingWorld  # noqa: E402


class BoundaryDrawTests(WorktreeQueueWorld):
    """The draw and the read-back, over planted
    boundary takes."""

    def _dispatch(self, course, worker="seat-a"):
        return domaindispatch.create_course_tree(
            self.db, repo=REPO, course=course,
            worker=worker, at=self.now, config=self.config)

    def _taken_row(self, course):
        return self.db.execute(
            "SELECT id, path, job_id, job_phase, ready"
            " FROM worktree_queue WHERE name = %s"
            " AND state = 'taken'",
            (course,)).fetchone()

    def _open_job(self, seat, issue, names_row=None):
        job = self.db.execute(
            "INSERT INTO work_records (worker_id, issue_id,"
            " worktree_queue_id) VALUES (%s, %s, %s)"
            " RETURNING id",
            (seat, issue, names_row)).fetchone()[0]
        self.db.commit()
        return job

    def _plant_boundary(self, row_id, job_id, phase=1):
        self.db.execute(
            "UPDATE worktree_queue SET job_id = %s,"
            " job_phase = %s, ready = 0 WHERE id = %s",
            (job_id, phase, row_id))
        self.db.commit()

    def test_a_boundary_take_is_not_another_courses_draw(self):
        seat, _repo, issue = self._seat_world()
        self.pool.prepare(REPO, self.now)
        first = self._dispatch("earlier-course")
        self.assertTrue(first["took"])
        row_id, _path, _job, _phase, _ready = \
            self._taken_row("earlier-course")
        # The boundary take, in run 051319's form: the
        # prep's turn complete for phase 1, ready stood
        # down, and the row's job link naming a foreign
        # open Job — the previous run's record, which
        # does not name this row back.
        foreign = self._open_job(seat, issue)
        self._plant_boundary(row_id, foreign)
        # A new course's dispatch draws fresh stock and
        # proceeds; the boundary take is not its draw.
        second = self._dispatch("suite-course")
        self.assertTrue(second["took"])
        self.assertNotEqual(second["path"], first["path"])
        # Its binding links nothing ambient either: the
        # foreign Job stood open for its worker, naming
        # no row, and the take records no link.
        self.assertIsNone(self._taken_row("suite-course")[2])
        standing = self._taken_row("earlier-course")
        self.assertEqual(
            standing, (row_id, first["path"], foreign, 1, 0))
        # And the new course reads its own take back.
        again = self._dispatch("suite-course")
        self.assertFalse(again["created"])
        self.assertEqual(again["path"], second["path"])

    def test_a_course_reads_its_own_take_back_by_its_job_link(self):
        seat, _repo, issue = self._seat_world()
        self.pool.prepare(REPO, self.now)
        first = self._dispatch("own-course")
        row_id, _path, _job, _phase, _ready = \
            self._taken_row("own-course")
        # The course's job link, placed by the Job's
        # own act in the assignment draw's form.
        job = self._open_job(seat, issue, names_row=row_id)
        self._plant_boundary(row_id, job)
        again = self._dispatch("own-course")
        self.assertFalse(again["created"])
        self.assertEqual(again["path"], first["path"])
        # Ready is not re-stood on the read-back: it is
        # the prep's statement for the phase being
        # entered, and no prep act ran in this act.
        self.assertEqual(self._taken_row("own-course")[4], 0)
        taken = self.db.execute(
            "SELECT count(*) FROM worktree_queue"
            " WHERE state = 'taken'").fetchone()[0]
        self.assertEqual(taken, 1)

    def test_a_foreign_linked_take_is_not_read_back(self):
        seat, _repo, issue = self._seat_world()
        self.pool.prepare(REPO, self.now)
        self._dispatch("ghost-course")
        row_id, _path, _job, _phase, _ready = \
            self._taken_row("ghost-course")
        foreign = self._open_job(seat, issue)
        self._plant_boundary(row_id, foreign)
        # The read-back keys on the course's job link:
        # a link naming a Job that does not name the
        # row back is no read-back — the dispatch does
        # not return the take as its own act, and it
        # draws nothing in the attempt; the take stands
        # on the queue's record for its own course's
        # acts, refused here in plain words at the
        # course's standing branch.
        with self.assertRaises(domaindispatch.DispatchRefusal):
            self._dispatch("ghost-course")
        self.db.rollback()
        standing = self._taken_row("ghost-course")
        self.assertEqual(standing[2], foreign)
        taken = self.db.execute(
            "SELECT count(*) FROM worktree_queue"
            " WHERE state = 'taken'").fetchone()[0]
        self.assertEqual(taken, 1)

    def test_the_binding_links_no_ambient_job(self):
        seat, _repo, issue = self._seat_world()
        # An open Job of the dispatch's worker stands,
        # naming no row — the ambient standing match
        # the old binding keyed on.
        self._open_job(seat, issue)
        self.pool.prepare(REPO, self.now)
        self._dispatch("ambient-course")
        row = self._taken_row("ambient-course")
        self.assertIsNone(row[2])

    def test_an_unrouted_course_reads_finished_on_its_own_record(self):
        seat, _repo, issue = self._seat_world()
        self.pool.prepare(REPO, self.now)
        self._dispatch("plain-course")
        row_id, path, _job, _phase, _ready = \
            self._taken_row("plain-course")
        job = self._open_job(seat, issue, names_row=row_id)
        self.db.execute(
            "UPDATE worktree_queue SET job_id = %s WHERE id = %s",
            (job, row_id))
        self.db.commit()
        self._finish_job(job)
        # The worker's finish stands, but a worker
        # stands in the tree: the course is not closed.
        self.db.execute(
            "UPDATE worktree_queue SET in_use = 1 WHERE id = %s",
            (row_id,))
        self.db.commit()
        standing = domainpool.read_queue(self.db, REPO)
        row = [r for r in standing if r["path"] == path][0]
        self.assertFalse(row["job_finished"])
        self.db.execute(
            "UPDATE worktree_queue SET in_use = 0 WHERE id = %s",
            (row_id,))
        self.db.commit()
        standing = domainpool.read_queue(self.db, REPO)
        row = [r for r in standing if r["path"] == path][0]
        self.assertTrue(row["job_finished"])


class BoundaryFinishedReadTests(RoutingWorld):
    """The finished-read and the reap, over a routed
    course standing mid-flight at a phase boundary."""

    def _finish_course_worker(self, job):
        self.db.execute(
            "UPDATE workers SET standing = 'finished'"
            " WHERE name = 'seat-a'")
        self.db.commit()
        self._finish_job(job)

    def _standing_row(self, path):
        standing = domainpool.read_queue(self.db, REPO)
        return [r for r in standing if r["path"] == path][0]

    def test_a_mid_flight_course_is_neither_finished_nor_reaped(self):
        got, job = self._taken_course(
            routing="gather-uip-document")
        # The boundary: phase 1 of five stands prepped
        # behind the course, its first worker finished —
        # the ordinary mid-course event.
        self.db.execute(
            "UPDATE worktree_queue SET job_phase = 1, ready = 0"
            " WHERE path = %s", (got["path"],))
        self.db.commit()
        self._finish_course_worker(job)
        row = self._standing_row(got["path"])
        self.assertFalse(row["job_finished"])
        # The cycle leaves the course standing — and
        # its prep turn serves the phase the course
        # stands at: ready stood by the prep act, the
        # derived role the routing's second worker's.
        self.pool.cycle(REPO, self.now + 60)
        self.assertEqual(
            self._row(),
            (1, 0, 1, "taken", "uip", "gather-uip-document"))

    def test_a_course_at_its_phases_end_reads_finished_and_is_reaped(self):
        got, job = self._taken_course(
            routing="gather-uip-document")
        # The course's own record complete: every phase
        # of its routing walked (five steps), its
        # worker finished, no worker in the tree.
        self.db.execute(
            "UPDATE worktree_queue SET job_phase = 5, ready = 0"
            " WHERE path = %s", (got["path"],))
        self.db.commit()
        self._finish_course_worker(job)
        row = self._standing_row(got["path"])
        self.assertTrue(row["job_finished"])
        self.pool.cycle(REPO, self.now + 60)
        standing = domainpool.read_queue(self.db, REPO)
        taken = [r for r in standing if r["state"] == "taken"]
        self.assertEqual(taken, [])
        row = self._standing_row(got["path"])
        self.assertEqual(row["state"], "prepped")


if __name__ == "__main__":
    unittest.main()
