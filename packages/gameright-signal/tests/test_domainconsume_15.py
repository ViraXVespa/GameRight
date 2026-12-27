from __future__ import annotations
from domainconsumekit import *  # noqa: F401,F403


class DomainRefillPostgres_part8:
    """The standing-rows derivation (GR #2252,
    stoppage step 2a): the cycle's candidates derive
    from the workers rows themselves, so a finish no
    notice reached and a seat that simply stopped
    derive their refill in the next cycle that runs,
    whatever woke it — and answer once, against the
    same span keys the notice paths key on."""

    def _world(self):
        """The smallest staged world: the desk's
        relation, a waiting seat, a ready grouping,
        and a dispatch-born tree standing for it."""
        self._entry()
        self._seat("gr-waiting")
        self._grouping(2252, [2253])
        return self._tree("2252-refill-leg")

    def _wake_unrelated(self, consumer, name="gr-bystander"):
        """A cycle woken by a notice that names no
        exit: another seat's start, written through
        the write side after the consumer listens."""
        self.writer.worker_event({
            "type": "worker.started", "worker": name,
            "occurred_at": 7000.0, "sub_contact": "GameRight",
            "door": "", "refs": {},
        })
        return self._wake(consumer)

    def test_a_finish_no_notice_reached_derives_its_refill(self):
        tree = self._world()
        worker = self._seat("gr-finisher")
        done = self._issue(2250, state="closed")
        self._working(worker, done)
        # The finish lands before the consumer
        # listens: its notice fires into a channel
        # nobody hears, and is lost — the standing row
        # is all that remains of it.
        self._finish("gr-finisher")
        consumer = self._consumer()
        result = self._wake_unrelated(consumer)
        self.assertGreaterEqual(result.derived, 1)
        self.assertEqual(len(result.refilled), 1)
        rows = self._outcomes("seat.refilled")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0][3]["freed_worker"], "gr-finisher")
        self.assertEqual(rows[0][3]["finish_form"], "written")
        # The seating's Job stands linked to the
        # dispatch-born tree the draw drew.
        job = rows[0][3]["job_ids"][0]
        self.assertEqual(
            self._one("SELECT worktree_queue_id FROM work_records"
                      " WHERE id = %s", (job,)), (tree,))
        self.assertEqual(
            self._one("SELECT job_id FROM worktree_queue"
                      " WHERE id = %s", (tree,)), (job,))
        # A second cycle derives nothing again: the
        # outcome stands, and the sweep passes it.
        result = self._wake_unrelated(consumer, "gr-bystander-2")
        self.assertEqual(result.derived, 0)
        self.assertEqual(len(self._outcomes("seat.refilled")), 1)

    def test_a_stopped_seat_derives_its_refill(self):
        tree = self._world()
        worker = self._seat("gr-stopped")
        live = self._issue(2251)
        self._working(worker, live)
        # The seat simply stops: the observation's
        # stamp reads not-alive on its standing-open
        # row (GR #2239), and no finish is written or
        # observed anywhere.
        self.db.execute(
            "UPDATE workers SET alive = FALSE,"
            " last_seen = clock_timestamp() WHERE id = %s",
            (worker,))
        self.db.commit()
        consumer = self._consumer()
        result = self._wake_unrelated(consumer)
        self.assertGreaterEqual(result.derived, 1)
        self.assertEqual(len(result.refilled), 1)
        rows = self._outcomes("seat.refilled")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0][3]["freed_worker"], "gr-stopped")
        self.assertEqual(rows[0][3]["finish_form"], "derived")
        job = rows[0][3]["job_ids"][0]
        self.assertEqual(
            self._one("SELECT worktree_queue_id FROM work_records"
                      " WHERE id = %s", (job,)), (tree,))

    def test_a_living_seat_derives_nothing(self):
        self._world()
        worker = self._seat("gr-living")
        live = self._issue(2254)
        self._working(worker, live)
        self.db.execute(
            "UPDATE workers SET alive = TRUE,"
            " last_seen = clock_timestamp() WHERE id = %s",
            (worker,))
        self.db.commit()
        consumer = self._consumer()
        result = self._wake_unrelated(consumer)
        self.assertEqual(result.derived, 0)
        self.assertEqual(self._outcomes(), [])
