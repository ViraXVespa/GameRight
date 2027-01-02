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


class DomainRefillPostgres_part2:
    def test_the_reserve_seat_refills_only_on_priority_work(self):
        self._entry(cap=2)
        holder = self._seat("gr-holder")
        held = self._issue(1830)
        self._working(holder, held)
        finisher = self._seat("gr-finisher")
        done = self._issue(1831, state="closed")
        self._claimless_job(finisher, done)
        waiting = self._seat("gr-waiting")
        _umbrella, members = self._grouping(1901, [1832])
        head = members[0]
        self._tree("wt-1")
        consumer = self._consumer()
        # The desk's holds stand at cap − 1 (the
        # finisher's claimless finish moves no hold):
        # the refill would take the reserve seat, and
        # the grouping does not stand priority.
        self._finish("gr-finisher")
        result = self._wake(consumer)
        self.assertEqual(result.refilled, [])
        self.assertEqual(len(result.unfilled), 1)
        self.assertEqual(result.unfilled[0].reason, "reserve")
        self.assertEqual(
            self._one("SELECT claimed_by FROM issues WHERE id = %s",
                      (head,)), (None,))
        rows = self._outcomes("seat.unfilled")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0][3]["reason"], "reserve")
        # The same world with the grouping standing
        # priority (the Priority field's threshold
        # standing on its member): the
        # reserve seat is its to take.
        self.db.execute(
            "INSERT INTO issue_field_values"
            " (issue_id, field, value)"
            " VALUES (%s, 'Priority', 'high')", (head,))
        self.db.commit()
        worker2 = self._seat("gr-finisher-2")
        self._claimless_job(worker2, done)
        self._finish("gr-finisher-2", at=6000.0)
        result = self._wake(consumer)
        self.assertEqual(len(result.refilled), 1)
        self.assertEqual(result.refilled[0].seated_worker, "gr-waiting")
        self.assertEqual(
            self._one("SELECT claimed_by FROM issues WHERE id = %s",
                      (head,)), (waiting,))

    def test_no_waiting_seat_stands_named(self):
        self._entry()
        worker = self._seat("gr-only")
        issue = self._issue(1833, state="closed")
        self._claimless_job(worker, issue)
        consumer = self._consumer()
        self._finish("gr-only")
        result = self._wake(consumer)
        self.assertEqual(result.refilled, [])
        self.assertEqual(len(result.unfilled), 1)
        self.assertEqual(result.unfilled[0].reason, "no-seat")
        rows = self._outcomes("seat.unfilled")
        self.assertEqual(len(rows), 1)
        self.assertIn("no seat stands waiting", rows[0][2])

    def test_no_grouping_stands_named(self):
        self._entry()
        worker = self._seat("gr-worker")
        done = self._issue(1834, state="closed")
        self._claimless_job(worker, done)
        self._seat("gr-waiting")
        # Claimable work stands on the board, loose: the
        # draw takes groupings whole, and a card outside
        # every grouping is not its to take.
        loose = self._issue(1855)
        self._tree("wt-1")
        consumer = self._consumer()
        self._finish("gr-worker")
        result = self._wake(consumer)
        self.assertEqual(result.refilled, [])
        self.assertEqual(len(result.unfilled), 1)
        self.assertEqual(result.unfilled[0].reason, "no-grouping")
        self.assertEqual(
            self._one("SELECT claimed_by FROM issues WHERE id = %s",
                      (loose,)), (None,))

    def test_the_head_unprepared_stands_named_and_nothing_fills_past_it(self):
        other = self.db.execute(
            "INSERT INTO repositories (owner, name)"
            " VALUES ('ViraXVespa', 'DepthDriver') RETURNING id"
        ).fetchone()[0]
        self.db.commit()
        self._entry()
        self._entry(repo=other)
        worker = self._seat("gr-worker")
        done = self._issue(1835, state="closed")
        self._claimless_job(worker, done)
        self._seat("gr-waiting")
        # The head grouping's member: no tree born at a
        # dispatch for its repository.
        _u1, members = self._grouping(1902, [1836])
        head = members[0]
        _u2, ready_members = self._grouping(1903, [1837], repo=other)
        ready = ready_members[0]
        ready_tree = self._tree("wt-other", repo=other)
        consumer = self._consumer()
        self._finish("gr-worker")
        result = self._wake(consumer)
        self.assertEqual(result.refilled, [])
        self.assertEqual(len(result.unfilled), 1)
        unfilled = result.unfilled[0]
        self.assertEqual(unfilled.reason, "head-unprepared")
        self.assertIn("GameRight#1836", unfilled.detail)
        self.assertIn("dispatch is incomplete", unfilled.detail)
        # Nothing filled past the grouping: the ready
        # grouping in the other repository stands
        # untouched.
        self.assertEqual(
            self._one("SELECT claimed_by FROM issues WHERE id = %s",
                      (ready,)), (None,))
        self.assertEqual(
            self._one("SELECT state FROM worktree_queue WHERE id = %s",
                      (ready_tree,)), ("taken",))
        self.assertEqual(
            self._one("SELECT claimed_by FROM issues WHERE id = %s",
                      (head,)), (None,))

    def test_at_cap_stands_named(self):
        self._entry(cap=1)
        holder = self._seat("gr-holder")
        held = self._issue(1838)
        self._working(holder, held)
        finisher = self._seat("gr-finisher")
        done = self._issue(1839, state="closed")
        self._claimless_job(finisher, done)
        self._seat("gr-waiting")
        _umbrella, members = self._grouping(1904, [1840])
        head = members[0]
        self._tree("wt-1")
        consumer = self._consumer()
        self._finish("gr-finisher")
        result = self._wake(consumer)
        self.assertEqual(result.refilled, [])
        self.assertEqual(len(result.unfilled), 1)
        self.assertEqual(result.unfilled[0].reason, "at-cap")
        self.assertEqual(
            self._one("SELECT claimed_by FROM issues WHERE id = %s",
                      (head,)), (None,))

    def test_a_parked_workers_finish_triggers_no_refill(self):
        self._entry()
        parked = self._seat("gr-parked")
        worked = self._issue(1841, state="closed")
        self._claimless_job(parked, worked)
        domainrelay.RelayWriter(self.db).ask(
            "gr-parked", "GameRight", "which door is mine?")
        self._seat("gr-waiting")
        _umbrella, members = self._grouping(1905, [1842])
        head = members[0]
        self._tree("wt-1")
        consumer = self._consumer()
        self._finish("gr-parked")
        result = self._wake(consumer)
        self.assertEqual(result.refilled, [])
        self.assertEqual(len(result.unfilled), 1)
        self.assertEqual(result.unfilled[0].reason, "parked")
        self.assertIn("direction_requested", result.unfilled[0].detail)
        self.assertEqual(
            self._one("SELECT claimed_by FROM issues WHERE id = %s",
                      (head,)), (None,))

    def test_a_parked_seat_is_never_the_candidate(self):
        self._entry()
        worker = self._seat("gr-worker")
        done = self._issue(1843, state="closed")
        self._claimless_job(worker, done)
        parked = self._seat("gr-parked-waiting")
        domainrelay.RelayWriter(self.db).ask(
            "gr-parked-waiting", "GameRight", "which door is mine?")
        younger = self._seat("gr-younger")
        _umbrella, members = self._grouping(1906, [1844])
        head = members[0]
        self._tree("wt-1")
        consumer = self._consumer()
        self._finish("gr-worker")
        result = self._wake(consumer)
        self.assertEqual(len(result.refilled), 1)
        self.assertEqual(result.refilled[0].seated_worker, "gr-younger")
        self.assertEqual(
            self._one("SELECT claimed_by FROM issues WHERE id = %s",
                      (head,)), (younger,))
