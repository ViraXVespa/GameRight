from __future__ import annotations
from domainorderkit import *  # noqa: F401,F403
import unittest


class DomainOrderPostgres_part2:
    def test_an_out_of_pool_pick_stands_unfilled_on_the_order(self):
        order = self._order(1960, labels=("pool:task:signal",))
        waiting, _umbrella, members = self._refill_world(1961, [1962])
        result = self._run_refill()
        self.assertEqual(result.refilled, [])
        self.assertEqual(len(result.unfilled), 1)
        unfilled = result.unfilled[0]
        self.assertEqual(unfilled.reason, "order")
        self.assertIn("GameRight#1960", unfilled.detail)
        self.assertIn("task:signal", unfilled.detail)
        # The outbox row carries the order in its refs.
        kind, refs = self._one(
            "SELECT kind, refs FROM deliveries"
            " WHERE kind = 'seat.unfilled'")
        self.assertEqual(refs["reason"], "order")
        self.assertEqual(refs["order_issue_id"], order)
        self.assertEqual(refs["order_ref"], "GameRight#1960")
        # Nothing was taken past the order: no claim,
        # no Job for the waiting seat.
        self.assertEqual(
            self._one("SELECT claimed_by FROM issues WHERE id = %s",
                      (members[0],)), (None,))
        self.assertEqual(
            self._one("SELECT count(*) FROM work_records"
                      " WHERE worker_id = %s", (waiting,)), (0,))
        # The shadow's computation of the same cycle
        # grades against the outcome's own words, which
        # name the order (GR #1187's design, §3).
        grade, detail = self._one(
            "SELECT grade, grade_detail FROM assignment_shadow")
        self.assertEqual(grade, "shadow-unfilled")
        self.assertIn("standing order", detail)

    def test_an_excepted_grouping_seats_despite_the_order(self):
        self._order(1970, labels=(
            "pool:task:signal", "except:lane:held-out"))
        waiting, _umbrella, members = self._refill_world(
            1971, [1972], umbrella_labels=("lane:held-out",))
        result = self._run_refill()
        self.assertEqual(len(result.refilled), 1)
        self.assertEqual(
            self._one("SELECT claimed_by FROM issues WHERE id = %s",
                      (members[0],)), (waiting,))

    def test_a_desk_the_order_excepts_stands_unscoped(self):
        self._order(1980, labels=(
            "pool:task:signal", "except:GameRight"))
        self._refill_world(1981, [1982])
        result = self._run_refill()
        self.assertEqual(len(result.refilled), 1)

    def test_an_order_scoped_elsewhere_binds_nothing_here(self):
        self._order(1990, labels=(
            "pool:task:signal", "scope:DepthDriver"))
        self._refill_world(1991, [1992])
        result = self._run_refill()
        self.assertEqual(len(result.refilled), 1)

    def test_a_pool_less_order_binds_nothing(self):
        self._order(2000)
        self._refill_world(2001, [2002])
        result = self._run_refill()
        self.assertEqual(len(result.refilled), 1)

    def test_a_lifted_order_binds_nothing(self):
        # The lift label's open population stands
        # empty: no open issue carries task:signal.
        self._order(2010, labels=(
            "pool:task:signal", "lift:task:signal"))
        self._refill_world(2011, [2012])
        result = self._run_refill()
        self.assertEqual(len(result.refilled), 1)

    def test_an_unlifted_order_stands(self):
        self._order(2020, labels=(
            "pool:task:docs", "lift:task:signal"))
        # The lift population stands: an open issue
        # carries the named label.
        self._issue(2023, labels=("task:signal",))
        self._refill_world(2021, [2022])
        result = self._run_refill()
        self.assertEqual(result.refilled, [])
        self.assertEqual(result.unfilled[0].reason, "order")

    def test_the_orders_closing_lifts_it(self):
        order = self._order(2030, labels=("pool:task:signal",))
        self._refill_world(2031, [2032])
        self.db.execute(
            "UPDATE issues SET state = 'closed' WHERE id = %s",
            (order,))
        self.db.commit()
        result = self._run_refill()
        self.assertEqual(len(result.refilled), 1)

    def test_the_standing_orders_view_states_the_terms(self):
        order = self._order(
            2040,
            labels=("pool:task:signal", "scope:GameRight",
                    "except:lane:held-out", "lift:task:signal"),
            body="The order.\n\nMechanics: immediate\n")
        # The lift population stands, so the order stands.
        self._issue(2041, labels=("task:signal",))
        row = self._one(
            "SELECT pool, scope, exceptions, lift, mechanics, standing"
            " FROM standing_orders WHERE id = %s", (order,))
        self.assertEqual(
            row, (["task:signal"], ["GameRight"], ["lane:held-out"],
                  ["task:signal"], "immediate", True))
        self.db.execute(
            "UPDATE issues SET state = 'closed' WHERE id = %s",
            (order,))
        self.db.commit()
        self.assertEqual(
            self._one("SELECT standing FROM standing_orders"
                      " WHERE id = %s", (order,)), (False,))

    def test_nonconformance_stands_in_the_conditions(self):
        self._order(2050, labels=("pool:task:signal",))
        outside = self._seat("gr-outside")
        outside_issue = self._issue(2051)
        outside_job = self._claimless_job(outside, outside_issue)
        inside = self._seat("gr-inside")
        inside_issue = self._issue(2052, labels=("task:signal",))
        self._claimless_job(inside, inside_issue)
        rows = self.db.execute(
            "SELECT row_id, \"key\", ground FROM standing_conditions"
            " WHERE condition = 'order-nonconformance'").fetchall()
        self.assertEqual(len(rows), 1)
        row_id, key, ground = rows[0]
        self.assertEqual(row_id, outside_job)
        self.assertEqual(key, "gr-outside")
        self.assertIn("GameRight#2050", ground)
        # The Job's finish dissolves the condition:
        # a finished seat no longer stands outside.
        self.db.execute(
            "UPDATE work_records SET finished_at = clock_timestamp(),"
            " outcome = 'landed' WHERE id = %s", (outside_job,))
        self.db.commit()
        self.assertEqual(
            self._one("SELECT count(*) FROM standing_conditions"
                      " WHERE condition = 'order-nonconformance'"),
            (0,))


if __name__ == "__main__":
    unittest.main()
