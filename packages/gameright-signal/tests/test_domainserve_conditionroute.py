"""GR #3040 leg 7's machinery proof: the condition
route seated as a serve-estate cycle — the condition
route consumer's cycle (GR #2893, at GR #2927's
grain) standing beside the database in the serve's
composition, the landed consumer class deleted on
the Author's ruling. The specimens are the consumer
suites' (_17, _19), re-pinned at the estate grain
behaviour for behaviour: the cycle derives one
delivery per standing routed condition instance to
the desk that owns the work, writes nothing for a
worker no desk owns, dedupes a second cycle against
the standing charge, charges a re-standing instance
afresh, holds the instance as the transaction (a
mid-pass failure leaves the first instance's charge
committed, the failed instance's work rolled back,
the third unattempted), and lets a changed-view
adoption land across an item's open route — the
longest transaction the resting cycle holds is one
item's work. Against the seat's own scratch
database, in the domain suites' form."""
from __future__ import annotations

import json
import os
import threading
import unittest
from datetime import datetime, timedelta, timezone
from unittest import mock

from domainconditionskit import DSN
from domainscratchkit import create_scratch, drop_scratch, scratch_dsn
from gameright.signal import domainread, domainschema
from gameright.signal.domainread import refresh as _refresh
from gameright.signal.publish.domain_serve_conditionroute import (
    ROUTED_KINDS,
)


@unittest.skipUnless(DSN, "GAMERIGHT_TEST_POSTGRES_DSN is not set")
class ConditionRouteCyclePostgresTests(unittest.TestCase):

    _scratch = "gr_3040_test_conditionroute_cycle"

    @classmethod
    def setUpClass(cls):
        cls.dsn = scratch_dsn(DSN, cls._scratch)
        create_scratch(DSN, cls._scratch)

    @classmethod
    def tearDownClass(cls):
        drop_scratch(DSN, cls._scratch)

    def setUp(self):
        import psycopg

        from gameright.signal.publish.domain_serve import DomainServe

        self.db = psycopg.connect(self.dsn)
        self.db.execute("DROP SCHEMA public CASCADE")
        self.db.execute("CREATE SCHEMA public")
        self.db.commit()
        domainschema.apply_schema(self.db)
        domainread.apply_read_layer(self.db)
        self._fixtures()
        self.serve = DomainServe(self.dsn)
        self.addCleanup(self.serve.close)
        self.addCleanup(self.db.close)

    def _fixtures(self):
        db = self.db
        self.repo = db.execute(
            "INSERT INTO repositories (owner, name)"
            " VALUES ('ViraXVespa', 'GameRight') RETURNING id"
        ).fetchone()[0]
        self.dd_repo = db.execute(
            "INSERT INTO repositories (owner, name)"
            " VALUES ('ViraXVespa', 'DepthDriver') RETURNING id"
        ).fetchone()[0]
        self.desk = db.execute(
            "INSERT INTO workers (name, kind)"
            " VALUES ('GameRight', 'desk') RETURNING id"
        ).fetchone()[0]
        self.dd_desk = db.execute(
            "INSERT INTO workers (name, kind)"
            " VALUES ('DepthDriver', 'desk') RETURNING id"
        ).fetchone()[0]
        db.execute(
            "INSERT INTO assignments (root_worker_id, name,"
            " repository_id, door, seat_cap) VALUES"
            " (%s, 'GameRight', %s, 'signal.domain-consume', 7)",
            (self.desk, self.repo),
        )
        db.execute(
            "INSERT INTO assignments (root_worker_id, name,"
            " repository_id, door, seat_cap) VALUES"
            " (%s, 'DepthDriver', %s, 'art.drive', 7)",
            (self.dd_desk, self.dd_repo),
        )
        db.commit()

    # -- seeding --

    def _died_seat(self, name="gr-dead-seat", parent="desk"):
        parent_id = {"desk": self.desk, None: None}[parent]
        return self.db.execute(
            "INSERT INTO workers"
            " (name, kind, parent_id, standing, exit_state)"
            " VALUES (%s, 'seat', %s, 'died', 'the seat"
            " stopped mid-course') RETURNING id",
            (name, parent_id),
        ).fetchone()[0]

    def _silent_seat(self):
        seat = self.db.execute(
            "INSERT INTO workers"
            " (name, kind, parent_id, standing, alive,"
            " last_seen)"
            " VALUES ('gr-quiet-seat', 'seat', %s, 'open',"
            " TRUE, clock_timestamp() - interval '2 hours')"
            " RETURNING id",
            (self.desk,),
        ).fetchone()[0]
        issue = self.db.execute(
            "INSERT INTO issues (repository_id, number,"
            " title, state) VALUES (%s, 2893, 'the routed"
            " course', 'open') RETURNING id",
            (self.repo,),
        ).fetchone()[0]
        self.db.execute(
            "INSERT INTO work_records (worker_id, issue_id,"
            " desk, started_at) VALUES (%s, %s, 'GameRight',"
            " clock_timestamp() - interval '3 hours')",
            (seat, issue),
        )
        return seat

    def _red_pr(self, *, hours=2.0, repo="dd", number=2888):
        completed = (
            datetime.now(timezone.utc)
            - timedelta(hours=hours)).isoformat()
        checks = {"tests": {
            "state": "completed", "conclusion": "failure",
            "updated_at": completed, "head_sha": ""}}
        return self.db.execute(
            "INSERT INTO pull_requests (repository_id,"
            " number, title, state, head, draft, checks)"
            " VALUES (%s, %s, 'the standing red', 'open',"
            " 'f46189f89', FALSE, %s) RETURNING id",
            (self.dd_repo if repo == "dd" else self.repo,
             number, json.dumps(checks)),
        ).fetchone()[0]

    def _cycle(self):
        self.db.commit()
        return self.serve.derive_condition_route_cycle()

    def _deliveries(self):
        return self.db.execute(
            "SELECT desk, kind, summary, ask, refs"
            " FROM deliveries ORDER BY id").fetchall()

    def _conn(self, application_name=None):
        import psycopg

        conn = psycopg.connect(
            self.dsn, application_name=application_name or "")
        self.addCleanup(conn.close)
        return conn

    def _fresh(self, sql, params=()):
        conn = self._conn()
        row = conn.execute(sql, params).fetchone()
        conn.commit()
        return row

    def _delivery_count(self):
        return self._fresh(
            "SELECT count(*) FROM deliveries")[0]

    # -- the route (the _17 specimens) --

    def test_a_died_seats_death_routes_to_its_desk(self):
        self._died_seat()
        result = self._cycle()
        rows = self._deliveries()
        self.assertEqual(len(rows), 1)
        desk, kind, summary, ask, refs = rows[0]
        self.assertEqual(desk, "GameRight")
        self.assertEqual(kind, "condition.routed")
        self.assertIn("gr-dead-seat", summary)
        self.assertEqual(ask, ROUTED_KINDS["died-unexpectedly"])
        self.assertEqual(refs["condition"], "died-unexpectedly")
        self.assertEqual(refs["table"], "workers")
        self.assertTrue(
            refs["source_key"].startswith(
                "condition:died-unexpectedly:workers:"))
        self.assertEqual(
            [(r[0], r[2]) for r in result.routed],
            [("died-unexpectedly", "GameRight")])

    def test_a_deskless_death_writes_no_delivery(self):
        self._died_seat(name="zz-deskless", parent=None)
        result = self._cycle()
        self.assertEqual(self._deliveries(), [])
        self.assertEqual(result.routed, [])
        self.assertEqual(
            [(u[0], u[1]) for u in result.unrouted],
            [("died-unexpectedly", "zz-deskless")])

    def test_a_silent_course_routes_to_its_desk(self):
        self._silent_seat()
        result = self._cycle()
        rows = self._deliveries()
        self.assertEqual(len(rows), 1)
        desk, kind, summary, ask, refs = rows[0]
        self.assertEqual(desk, "GameRight")
        self.assertEqual(refs["condition"],
                         "open-course-silence")
        self.assertIn("gr-quiet-seat", summary)
        self.assertEqual(
            [(r[0], r[2]) for r in result.routed],
            [("open-course-silence", "GameRight")])

    def test_a_standing_red_routes_to_the_owning_desk(self):
        self._red_pr()
        result = self._cycle()
        rows = self._deliveries()
        self.assertEqual(len(rows), 1)
        desk, kind, summary, ask, refs = rows[0]
        self.assertEqual(desk, "DepthDriver")
        self.assertEqual(refs["condition"], "pr-red-standing")
        self.assertEqual(refs["table"], "pull_requests")
        self.assertEqual(refs["key"], "ViraXVespa/DepthDriver#2888")
        self.assertIn("tests", summary)

    def test_a_fresh_red_routes_nothing(self):
        self._red_pr(hours=0.1)
        result = self._cycle()
        self.assertEqual(self._deliveries(), [])
        self.assertEqual(result.routed, [])

    def test_the_second_cycle_dedupes(self):
        self._died_seat()
        first = self._cycle()
        self.assertEqual(len(first.routed), 1)
        second = self.serve.derive_condition_route_cycle()
        self.assertEqual(second.routed, [])
        self.assertEqual(second.deduped, 1)
        self.assertEqual(len(self._deliveries()), 1)

    def test_a_restanding_instance_routes_afresh(self):
        seat = self._died_seat()
        self._cycle()
        self.db.execute(
            "UPDATE workers SET exit_state = 'the seat"
            " stopped mid-course, restated' WHERE id = %s",
            (seat,))
        self.db.commit()
        result = self.serve.derive_condition_route_cycle()
        self.assertEqual(len(result.routed), 1)
        self.assertEqual(len(self._deliveries()), 2)

    # -- the grain (the _19 specimens) --

    def test_conditionroute_commits_per_instance(self):
        from gameright.signal.publish.domain_serve_conditionroute import (
            DomainServeConditionRoute,
        )

        for name in ("gr-dead-a", "gr-dead-b", "gr-dead-c"):
            self._died_seat(name)
        self.db.commit()
        original = DomainServeConditionRoute._route
        calls = []

        def flaky(serve, result, instance):
            calls.append(instance["key"])
            if len(calls) == 2:
                # The second instance's act writes, then
                # fails: its write stands or falls with
                # its own transaction alone.
                serve._write_db.execute(
                    "INSERT INTO deliveries"
                    " (desk, kind, summary, ask, refs)"
                    " VALUES ('GameRight', 'specimen.marker',"
                    " '', '', '{}')")
                raise RuntimeError(
                    "the second instance's act fails")
            return original(serve, result, instance)

        with mock.patch.object(
                DomainServeConditionRoute, "_route", flaky):
            with self.assertRaises(RuntimeError):
                self.serve.derive_condition_route_cycle()
        # Read on a fresh connection: the first
        # instance's delivery stands committed, the
        # second's marker stands rolled back, the
        # third's was never attempted.
        self.assertEqual(self._delivery_count(), 1)
        marker = self._fresh(
            "SELECT count(*) FROM deliveries"
            " WHERE kind = 'specimen.marker'")
        self.assertEqual(marker[0], 0)
        # A second cycle routes the remainder and
        # dedupes the first instance's standing charge.
        result = self.serve.derive_condition_route_cycle()
        self.assertEqual(len(result.routed), 2)
        self.assertEqual(result.deduped, 1)
        self.assertEqual(self._delivery_count(), 3)

    def _changed_relations_view(self):
        """The standing_relations view re-stated in an
        older form, its layer record falsified — the
        adoption must replace the view (GR #2867's
        staging, carried whole)."""
        statement = next(
            s for s in domainread.READ_STATEMENTS
            if s.startswith(
                "CREATE OR REPLACE VIEW standing_relations"))
        query = statement.split(
            "CREATE OR REPLACE VIEW standing_relations AS", 1)[1]
        self.db.execute(
            "CREATE OR REPLACE VIEW standing_relations AS"
            f" SELECT * FROM ({query}) AS _older")
        self.db.execute(
            "UPDATE read_layer_standings"
            " SET statements_hash = 'an-older-form' WHERE id = 1")
        self.db.commit()

    def test_an_item_long_holder_lets_the_adoption_land(self):
        from gameright.signal.publish.domain_serve_conditionroute import (
            DomainServeConditionRoute,
        )

        for number in (2901, 2902, 2903):
            self._red_pr(number=number)
        self.db.commit()
        self._changed_relations_view()
        holding = threading.Event()
        release = threading.Event()
        original = DomainServeConditionRoute._owning_desk
        calls = []

        def slow(serve, repository_id):
            desk = original(serve, repository_id)
            calls.append(repository_id)
            if len(calls) == 1:
                # The first instance's route has read
                # standing_relations inside its own
                # transaction; the item stands open
                # there while the adoption runs.
                holding.set()
                release.wait(10)
            return desk

        outcome = {}

        def run_cycle():
            try:
                outcome["result"] = (
                    self.serve.derive_condition_route_cycle())
            except Exception as exc:  # pragma: no cover
                outcome["error"] = exc

        bound = _refresh._LOCK_WAIT_BOUND
        _refresh._LOCK_WAIT_BOUND = "SET lock_timeout = '10s'"
        cycle = threading.Thread(target=run_cycle)
        patcher = mock.patch.object(
            DomainServeConditionRoute, "_owning_desk", slow)
        patcher.start()
        try:
            cycle.start()
            self.assertTrue(holding.wait(10))
            timer = threading.Timer(0.6, release.set)
            timer.start()
            report = domainread.apply_read_layer(self._conn())
            timer.join()
        finally:
            release.set()
            cycle.join(30)
            _refresh._LOCK_WAIT_BOUND = bound
            patcher.stop()
        self.assertNotIn("error", outcome)
        self.assertFalse(report["standing"])
        # No refusal stood, so no contention record
        # stands.
        row = self._fresh(
            "SELECT to_regclass('adoption_contentions')")
        if row[0] is not None:
            count = self._fresh(
                "SELECT count(*) FROM adoption_contentions")
            self.assertEqual(count[0], 0)
        again = domainread.apply_read_layer(self._conn())
        self.assertTrue(again["standing"])
        # The cycle the adoption crossed completed
        # whole: all three instances routed.
        self.assertEqual(len(outcome["result"].routed), 3)
        self.assertEqual(self._delivery_count(), 3)


if __name__ == "__main__":
    unittest.main()
