from __future__ import annotations
from domainconsumekit import *  # noqa: F401,F403
from gameright.signal import (  # noqa: E402
    domainassign,
    domainconsume,
    domainread,
    domainrelay,
    domainschema,
    domainwake,
    domainwrite,
)


class DomainRefillPostgres_part3:
    def test_the_freed_seats_gate_rides_the_refill(self):
        self._entry()
        gated = self._seat("gr-gated")
        done = self._issue(1845, state="closed")
        self._claimless_job(gated, done)
        self.db.execute(
            "UPDATE work_records SET resource_queue_id = %s"
            " WHERE worker_id = %s",
            (self.db.execute(
                "INSERT INTO resource_queue (queue, kind, state, worker_id,"
                " issue_id, started_at) VALUES ('heavy-cpu', 'seat',"
                " 'started', %s, %s, clock_timestamp()) RETURNING id",
                (gated, done)).fetchone()[0], gated),
        )
        self.db.commit()
        waiting = self._seat("gr-waiting")
        _umbrella, members = self._grouping(1907, [1846])
        head = members[0]
        self._tree("wt-1")
        consumer = self._consumer()
        # No entry stands queued in the freed seat's
        # pool: the gate leg names it.
        self._finish("gr-gated")
        result = self._wake(consumer)
        self.assertEqual(result.refilled, [])
        self.assertEqual(len(result.unfilled), 1)
        self.assertEqual(result.unfilled[0].reason, "gate-empty")
        # An entry queued: the refill takes it, and the
        # new Job carries the gate.
        queued = self.db.execute(
            "INSERT INTO resource_queue (queue, kind, state)"
            " VALUES ('heavy-cpu', 'seat', 'queued') RETURNING id"
        ).fetchone()[0]
        self.db.commit()
        second = self._seat("gr-gated-2")
        self._claimless_job(second, done)
        self.db.execute(
            "UPDATE work_records SET resource_queue_id = %s"
            " WHERE worker_id = %s",
            (self._one("SELECT resource_queue_id FROM work_records"
                       " WHERE worker_id = %s", (gated,))[0], second),
        )
        self.db.commit()
        self._finish("gr-gated-2", at=6000.0)
        result = self._wake(consumer)
        self.assertEqual(len(result.refilled), 1)
        self.assertEqual(
            self._one("SELECT resource_queue_id FROM work_records"
                      " WHERE worker_id = %s AND finished_at IS NULL",
                      (waiting,)), (queued,))
        self.assertEqual(
            self._one("SELECT state, worker_id FROM resource_queue"
                      " WHERE id = %s", (queued,)),
            ("started", waiting))

    def test_a_start_notice_moves_nothing(self):
        self._entry()
        consumer = self._consumer()
        self.writer.worker_event({
            "type": "worker.started", "worker": "gr-fresh",
            "occurred_at": 5000.0, "sub_contact": "GameRight", "door": "",
            "refs": {"parent": "GameRight"},
        })
        result = self._wake(consumer)
        self.assertEqual(result.refilled, [])
        self.assertEqual(result.unfilled, [])
        self.assertEqual(self._outcomes(), [])
        self.assertGreaterEqual(result.no_row, 1)

    def test_the_same_finish_rewoken_dedupes(self):
        self._entry()
        worker = self._seat("gr-worker")
        done = self._issue(1847, state="closed")
        self._claimless_job(worker, done)
        self._seat("gr-waiting")
        self._grouping(1908, [1848])
        self._tree("wt-1")
        consumer = self._consumer()
        self._finish("gr-worker")
        result = self._wake(consumer)
        self.assertEqual(len(result.refilled), 1)
        # The same finish's notice delivered again: the
        # standing outcome answers for it, and no second
        # seating or row stands.
        payload = domainwrite.domain_payload(
            "workers", worker, "gr-worker")
        self.db.execute("SELECT pg_notify('gameright_domain', %s)",
                        (payload,))
        self.db.commit()
        result = self._wake(consumer)
        self.assertEqual(result.deduped, 1)
        self.assertEqual(result.refilled, [])
        self.assertEqual(len(self._outcomes()), 1)
        self.assertEqual(
            self._one("SELECT count(*) FROM work_records"
                      " WHERE finished_at IS NULL"), (1,))

    def test_a_grouping_seats_whole(self):
        self._entry()
        worker = self._seat("gr-worker")
        done = self._issue(1849, state="closed")
        self._claimless_job(worker, done)
        waiting = self._seat("gr-waiting")
        _umbrella, members = self._grouping(1910, [1850, 1851, 1852])
        for index in range(3):
            self._tree(f"wt-{index + 1}")
        consumer = self._consumer()
        self._finish("gr-worker")
        result = self._wake(consumer)
        self.assertEqual(result.unfilled, [])
        self.assertEqual(len(result.refilled), 1)
        refill = result.refilled[0]
        self.assertEqual(refill.grouping_ref, "GameRight#1910")
        self.assertEqual(
            refill.member_refs,
            ("GameRight#1850", "GameRight#1851", "GameRight#1852"))
        self.assertEqual(len(refill.job_ids), 3)
        # Every member stands claimed by the seat, each
        # with its own open Job and its own tree taken.
        for member in members:
            self.assertEqual(
                self._one("SELECT claimed_by FROM issues WHERE id = %s",
                          (member,)), (waiting,))
        jobs = self.db.execute(
            "SELECT issue_id FROM work_records"
            " WHERE worker_id = %s AND finished_at IS NULL"
            " ORDER BY id", (waiting,)).fetchall()
        self.assertEqual([j[0] for j in jobs], members)
        rows = self._outcomes("seat.refilled")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0][3]["grouping_ref"], "GameRight#1910")
        self.assertEqual(
            rows[0][3]["member_refs"],
            ["GameRight#1850", "GameRight#1851", "GameRight#1852"])
        self.assertEqual(len(rows[0][3]["job_ids"]), 3)

    def test_an_unready_grouping_stands_named_and_fills_nothing_past_it(self):
        self._entry()
        worker = self._seat("gr-worker")
        done = self._issue(1853, state="closed")
        self._claimless_job(worker, done)
        self._seat("gr-waiting")
        _u1, unready_members = self._grouping(
            1911, [1854], unready=True)
        _u2, ready_members = self._grouping(1912, [1855])
        self._tree("wt-1")
        consumer = self._consumer()
        self._finish("gr-worker")
        result = self._wake(consumer)
        self.assertEqual(result.refilled, [])
        self.assertEqual(len(result.unfilled), 1)
        unfilled = result.unfilled[0]
        self.assertEqual(unfilled.reason, "grouping-unready")
        self.assertIn("GameRight#1911", unfilled.detail)
        self.assertIn("triage's unfinished work", unfilled.detail)
        # Nothing filled past it: the ready grouping
        # behind it stands untouched, and the unready
        # grouping's own member stands unclaimed.
        self.assertEqual(
            self._one("SELECT claimed_by FROM issues WHERE id = %s",
                      (ready_members[0],)), (None,))
        self.assertEqual(
            self._one("SELECT claimed_by FROM issues WHERE id = %s",
                      (unready_members[0],)), (None,))

    def test_triages_order_governs_the_draw(self):
        self._entry()
        done = self._issue(1856, state="closed")
        first_finisher = self._seat("gr-finisher-1")
        self._claimless_job(first_finisher, done)
        second_finisher = self._seat("gr-finisher-2")
        self._claimless_job(second_finisher, done)
        self._seat("gr-waiting-1")
        self._seat("gr-waiting-2")
        self._grouping(1913, [1857])
        self._grouping(1914, [1858])
        self._tree("wt-1")
        self._tree("wt-2")
        consumer = self._consumer()
        self._finish("gr-finisher-1")
        result = self._wake(consumer)
        self.assertEqual(len(result.refilled), 1)
        self.assertEqual(
            result.refilled[0].grouping_ref, "GameRight#1913")
        self._finish("gr-finisher-2", at=6000.0)
        result = self._wake(consumer)
        self.assertEqual(len(result.refilled), 1)
        self.assertEqual(
            result.refilled[0].grouping_ref, "GameRight#1914")
