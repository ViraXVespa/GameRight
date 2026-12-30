"""The reap's second read (GR #2790): a take whose
Job link never stood — the first dispatch's form,
where the emission's own ingestion opens the Job
after the binding — stands reaped on the finish of
the worker the binding recorded on the row. The
binding records the holder's name on every take
path (the dispatch binding, the assignment draw);
the cycle reaps a jobless take whose recorded
worker stands finished, and leaves one whose
worker stands open standing.
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.signal import domainassign, domaindispatch  # noqa: E402
from test_domainpool import REPO, WorktreeQueueWorld, _git  # noqa: E402


class RecordedWorkerReapTests(WorktreeQueueWorld):
    """The jobless take's reap, over the scratch world."""

    def _worker(self, name, standing="open"):
        updated = self.db.execute(
            "UPDATE workers SET standing = %s WHERE name = %s",
            (standing, name),
        ).rowcount
        if not updated:
            self.db.execute(
                "INSERT INTO workers (name, standing) VALUES (%s, %s)",
                (name, standing),
            )
        self.db.commit()

    def _dispatch(self, course, worker="seat-a"):
        return domaindispatch.create_course_tree(
            self.db, repo=REPO, course=course,
            worker=worker, at=self.now, config=self.config)

    def _row(self, course):
        return self.db.execute(
            "SELECT state, job_id, worker FROM worktree_queue"
            " WHERE name = %s ORDER BY id DESC LIMIT 1",
            (course,),
        ).fetchone()

    def test_the_dispatch_binding_records_the_holding_worker(self):
        self._worker("seat-a")
        self._dispatch("recorded-course")
        state, job_id, worker = self._row("recorded-course")
        self.assertEqual(state, "taken")
        self.assertIsNone(job_id)
        self.assertEqual(worker, "seat-a")
        standing = self.pool.state(REPO)
        taken = [r for r in standing if r["state"] == "taken"]
        self.assertEqual(taken[0]["worker"], "seat-a")
        self.assertFalse(taken[0]["job_finished"])

    def test_the_cycle_reaps_a_jobless_take_whose_worker_finished(self):
        self._worker("seat-a")
        tree = self._dispatch("reaped-course")
        self._worker("seat-a", standing="finished")
        result = self.pool.cycle(REPO, self.now + 5)
        self.assertEqual(len(result["reaped"]), 1)
        self.assertEqual(result["refused"], [])
        state, _job_id, _worker = self._row("reaped-course")
        self.assertEqual(state, "spent")
        standing = self.pool.state(REPO)
        self.assertTrue(
            all(r["state"] == "prepped" for r in standing))
        out = _git("branch", "--list", "seat/reaped-course",
                   cwd=self.clone)
        self.assertEqual(out.stdout.strip(), "")

    def test_the_cycle_leaves_a_jobless_take_whose_worker_stands_open(self):
        self._worker("seat-a")
        self._dispatch("standing-course")
        result = self.pool.cycle(REPO, self.now + 5)
        self.assertEqual(result["reaped"], [])
        state, _job_id, _worker = self._row("standing-course")
        self.assertEqual(state, "taken")

    def test_the_draw_records_the_holding_worker(self):
        seat, _repo, _issue = self._seat_world()
        self.pool.prepare(REPO, self.now)
        got = domainassign.assign_next(self.db, seat)
        row = self.db.execute(
            "SELECT worker FROM worktree_queue WHERE id = %s",
            (got.worktree_queue_id,),
        ).fetchone()
        self.assertEqual(row[0], "seat-a")


if __name__ == "__main__":
    unittest.main()
