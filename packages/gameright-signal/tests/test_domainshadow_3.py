from __future__ import annotations
from domainshadowkit import *  # noqa: F401,F403
from gameright.signal import (  # noqa: E402
    domainconsume,
    domainread,
    domainschema,
    domainshadow,
    domainwrite,
)


class DomainShadowPostgres_part2:
    def test_a_refill_cycle_grades_its_computation_agreement(self):
        finisher = self._seat("gr-finisher")
        done = self._issue(1901, state="closed")
        self._claimless_job(finisher, done)
        waiting = self._seat("gr-waiting")
        _umbrella, members = self._grouping(1902, [1927])
        self._tree("wt-1")
        consumer = self._consumer()
        self._finish("gr-finisher")
        result = self._wake(consumer)
        self.assertEqual(len(result.refilled), 1)
        rows = self._shadow_rows()
        self.assertEqual(len(rows), 1)
        _id, _e, _g, _m, pick, leg, grade, detail = rows[0]
        self.assertIsNone(leg)
        self.assertEqual(
            [m["issue_id"] for m in pick["members"]], members)
        self.assertEqual(grade, "agreement")
        self.assertIn("took the shadow's pick whole", detail)
        # The seating itself stands, untouched by the
        # computation that shadowed it.
        self.assertEqual(
            self._one("SELECT claimed_by FROM issues WHERE id = %s",
                      (members[0],)), (waiting,))

    def test_the_reserve_grades_a_standing_pick_shadow_unfilled(self):
        # The desk's holds stand at cap − 1 against a
        # one-member grouping: the refill holds the
        # reserve, the shadow's pick stands computed.
        self.db.execute(
            "UPDATE assignments SET seat_cap = 2"
            " WHERE root_worker_id = %s", (self.desk,))
        holder = self._seat("gr-holder")
        held = self._issue(1910)
        self.db.execute(
            "UPDATE issues SET claimed_by = %s,"
            " claimed_at = clock_timestamp() WHERE id = %s",
            (holder, held))
        self._claimless_job(holder, held)
        finisher = self._seat("gr-finisher")
        done = self._issue(1911, state="closed")
        self._claimless_job(finisher, done)
        self._seat("gr-waiting")
        _umbrella, _members = self._grouping(1912, [1913])
        self._tree("wt-1")
        self.db.commit()
        consumer = self._consumer()
        self._finish("gr-finisher")
        result = self._wake(consumer)
        self.assertEqual(result.refilled, [])
        self.assertEqual(result.unfilled[0].reason, "reserve")
        rows = self._shadow_rows()
        self.assertEqual(len(rows), 1)
        _id, _e, _g, _m, pick, leg, grade, detail = rows[0]
        self.assertIsNotNone(pick)
        self.assertIsNone(leg)
        self.assertEqual(grade, "shadow-unfilled")
        self.assertIn("the actual filled nothing", detail)

    def test_a_leg_grades_actual_over_leg_against_the_next_seating(self):
        waiting = self._seat("gr-waiting")
        _umbrella, members = self._grouping(1920, [1921])
        # No tree stands: the computation legs on the
        # head's preparation, and stands ungraded — its
        # cycle is the test's own hand, so no outcome of
        # its own grades it.
        row_id = self._compute(waiting)
        rows = self._shadow_rows()
        self.assertEqual(rows[0][5], "head-unprepared")
        self.assertEqual(rows[0][3], members[0])
        self.assertIsNone(rows[0][6])
        # Preparation lands; a finish's cycle seats the
        # grouping, and that seating grades the standing
        # row — while the cycle's own computation, made
        # with the tree standing, grades agreement.
        self._tree("wt-1")
        finisher = self._seat("gr-finisher")
        done = self._issue(1922, state="closed")
        self._claimless_job(finisher, done)
        consumer = self._consumer()
        self._finish("gr-finisher")
        result = self._wake(consumer)
        self.assertEqual(len(result.refilled), 1)
        rows = self._shadow_rows()
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0][0], row_id)
        self.assertEqual(rows[0][6], "actual-over-leg")
        self.assertIn("head-unprepared", rows[0][7])
        self.assertEqual(rows[1][6], "agreement")

    def test_a_narrowed_pick_grades_chose_differently(self):
        waiting = self._seat("gr-waiting")
        _umbrella, members = self._grouping(1930, [1931, 1932])
        self._tree("wt-1")
        self._tree("wt-2")
        self._compute(waiting)
        # One member's work lands in the interval: the
        # grouping seats its open remainder, a pick the
        # shadow did not make.
        self.db.execute(
            "UPDATE issues SET state = 'closed' WHERE id = %s",
            (members[1],))
        self.db.commit()
        finisher = self._seat("gr-finisher")
        done = self._issue(1933, state="closed")
        self._claimless_job(finisher, done)
        consumer = self._consumer()
        self._finish("gr-finisher")
        result = self._wake(consumer)
        self.assertEqual(len(result.refilled), 1)
        rows = self._shadow_rows()
        self.assertEqual(rows[0][6], "chose-differently")
        self.assertIn("the actual seated grouping", rows[0][7])
        # The grading's update closed the computation's
        # first version into the twin, ungraded as it
        # was written.
        history = self.db.execute(
            "SELECT grade FROM assignment_shadow_history"
            " WHERE id = %s ORDER BY lower(sys_period)",
            (rows[0][0],)).fetchall()
        self.assertEqual(len(history), 1)
        self.assertIsNone(history[0][0])

    def test_a_pick_taken_in_the_interval_grades_stale_face(self):
        waiting = self._seat("gr-waiting")
        _ua, members_a = self._grouping(1940, [1941])
        _ub, members_b = self._grouping(1942, [1943])
        self._tree("wt-1")
        self._compute(waiting)
        # In the interval, two seatings stand by other
        # hands, in this order: the first seats the
        # other grouping's member — the first seating
        # the grading reads against — and the second
        # takes the shadow's own member. The pick went
        # stale under the shadow between its computation
        # and its grading.
        other = self._seat("gr-other")
        self._hand_seating(other, members_b[0])
        third = self._seat("gr-third")
        self._hand_seating(third, members_a[0])
        graded = domainshadow.grade_standing_against_record(
            self.db, desk="GameRight")
        self.db.commit()
        self.assertEqual(graded, 1)
        rows = self._shadow_rows()
        self.assertEqual(rows[0][6], "stale-face")
        self.assertIn("went stale in the interval", rows[0][7])

    def test_the_record_read_returns_both_halves(self):
        finisher = self._seat("gr-finisher")
        done = self._issue(1950, state="closed")
        self._claimless_job(finisher, done)
        self._seat("gr-waiting")
        self._grouping(1951, [1952])
        self._tree("wt-1")
        consumer = self._consumer()
        self._finish("gr-finisher")
        self._wake(consumer)
        record = domainshadow.read_record(self.db)
        self.assertEqual(len(record["outcomes"]), 1)
        self.assertEqual(record["outcomes"][0]["kind"], "seat.refilled")
        self.assertEqual(len(record["shadow"]), 1)
        self.assertEqual(record["shadow"][0]["grade"], "agreement")
        self.assertEqual(
            record["shadow"][0]["experiment"], "standing-draw")
        narrowed = domainshadow.read_record(self.db, desk="GameRight")
        self.assertEqual(len(narrowed["shadow"]), 1)
        empty = domainshadow.read_record(self.db, desk="NoSuchDesk")
        self.assertEqual(empty, {"outcomes": [], "shadow": []})
