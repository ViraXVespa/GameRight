from __future__ import annotations
from domainconsumekit import *  # noqa: F401,F403
import unittest
from test_domainconsume_6 import DomainRefillPostgres_part2
from test_domainconsume_7 import DomainRefillPostgres_part3
from test_domainconsume_8 import DomainRefillPostgres_part4
from test_domainconsume_9 import DomainRefillPostgres_part5
from test_domainconsume_12 import DomainRefillPostgres_part6
from test_domainconsume_13 import DomainRefillPostgres_part7
from test_domainconsume_15 import DomainRefillPostgres_part8
from domainconsumerefillbase import DomainRefillBase


class DomainRefillPostgresTests(DomainRefillPostgres_part2, DomainRefillPostgres_part3, DomainRefillPostgres_part4, DomainRefillPostgres_part5, DomainRefillPostgres_part6, DomainRefillPostgres_part7, DomainRefillPostgres_part8, DomainRefillBase, unittest.TestCase):
    """The seat-refill loop (GR #1826) over a real
    Postgres server: a worker's finish — written through
    the write side, so the notice is the layer's own —
    wakes the loop, and the freed seat's refill stands
    in the record: the seating the act opened and the
    outbox row naming it, or the row naming why the seat
    stands unfilled. The class stands only where
    ``GAMERIGHT_TEST_POSTGRES_DSN`` names a reachable
    server, in the standing form.

    The workers table's relay flag (GR #1821) is stood
    in the fixture in the schema's ensure idiom — the
    column the relay's build carries onto the table,
    referenced here in its standing form; the ensure is
    a no-op once the schema carries it."""


    # -- the world --


    # -- the proofs --

    def test_a_finish_at_capacity_refills_the_seat(self):
        # The Author's behaviour: the desk's working
        # seats stand full (holds at cap − 1, the reserve
        # seat standing empty), a seat waits, and a
        # finish refills the freed seat with no prod.
        self._entry(cap=3)
        seat_a = self._seat("gr-seat-a")
        seat_b = self._seat("gr-seat-b")
        seat_c = self._seat("gr-seat-c")
        first = self._issue(1826)
        second = self._issue(1827)
        _umbrella, members = self._grouping(1900, [1828])
        third = members[0]
        self._tree("wt-3")
        self._working(seat_a, first)
        self._working(seat_b, second)
        # The finisher's own work stands done: its issue
        # closed before its finish, the landing's form.
        self.db.execute(
            "UPDATE issues SET state = 'closed' WHERE id = %s", (first,))
        self.db.commit()
        consumer = self._consumer()
        self._finish("gr-seat-a")
        result = self._wake(consumer)
        self.assertEqual(result.unfilled, [])
        self.assertEqual(len(result.refilled), 1)
        refill = result.refilled[0]
        self.assertEqual(refill.freed_worker, "gr-seat-a")
        self.assertEqual(refill.seated_worker, "gr-seat-c")
        self.assertEqual(refill.grouping_ref, "GameRight#1900")
        self.assertEqual(refill.member_refs, ("GameRight#1828",))
        # The seating stands in the record: the claim,
        # the open Job, the tree taken and named back.
        self.assertEqual(
            self._one("SELECT claimed_by FROM issues WHERE id = %s",
                      (third,)), (seat_c,))
        job = self._one(
            "SELECT issue_id, worktree_queue_id FROM work_records"
            " WHERE worker_id = %s AND finished_at IS NULL", (seat_c,))
        self.assertEqual(job[0], third)
        self.assertEqual(
            self._one("SELECT state, job_id FROM worktree_queue"
                      " WHERE id = %s", (job[1],)),
            ("taken", refill.job_ids[0]))
        # The finisher's claim cleared at its finish
        # (GR #1823) and the refill did not re-take the
        # closed work.
        self.assertEqual(
            self._one("SELECT claimed_by FROM issues WHERE id = %s",
                      (first,)), (None,))
        # And the outcome stands in the outbox, addressed
        # to the desk.
        rows = self._outcomes("seat.refilled")
        self.assertEqual(len(rows), 1)
        desk, _kind, summary, refs = rows[0]
        self.assertEqual(desk, "GameRight")
        self.assertIn("gr-seat-c", summary)
        self.assertEqual(refs["freed_worker"], "gr-seat-a")
        self.assertEqual(refs["seated_worker"], "gr-seat-c")
        self.assertEqual(refs["grouping_ref"], "GameRight#1900")
        self.assertEqual(refs["member_refs"], ["GameRight#1828"])
        self.assertEqual(refs["job_ids"], list(refill.job_ids))


    # -- the discharge wakes' consumption (GR #1890) --
