from __future__ import annotations
from domainconsumekit import *  # noqa: F401,F403
from domainscratchkit import create_scratch, drop_scratch, scratch_dsn
import json
import os
import threading
import unittest
from datetime import datetime, timedelta, timezone
from unittest import mock
from gameright.signal import domainconsume, domainread, domainschema
from gameright.signal.domainread import refresh as _refresh


DSN = os.environ.get("GAMERIGHT_TEST_POSTGRES_DSN", "")


@unittest.skipUnless(DSN, "GAMERIGHT_TEST_POSTGRES_DSN is not set")
class ConditionRouteGrainPostgresTests(unittest.TestCase):
    """GR #2927's specimens: the condition route
    consumer at GR #2867's cured grain — the item is
    the transaction.

    The grain specimen plants a pass of three routed
    instances, fails the second instance's act after
    it has written, and reads the standing state on a
    fresh connection: the first instance's delivery
    stands committed, the second's stands rolled
    back, the third's was never attempted — where the
    pass-long form this course replaced would have
    held all three in one span and lost the first's
    work to the second's failure. A second cycle
    routes the remainder and dedupes the first.

    The adoption specimen stands GR #2867's
    acceptance form against this consumer's live
    cycle: a pull-request instance's route holds its
    item transaction open on its standing_relations
    read while a changed-view adoption runs against
    it — the adoption waits inside its bound, lands
    whole, and no contention row stands, because the
    longest transaction the resting consumer holds
    is one item's work.
    """

    _scratch = "gr_consume_test18"

    @classmethod
    def setUpClass(cls):
        cls.dsn = scratch_dsn(DSN, cls._scratch)
        create_scratch(DSN, cls._scratch)

    @classmethod
    def tearDownClass(cls):
        drop_scratch(DSN, cls._scratch)

    def setUp(self):
        import psycopg

        self.db = psycopg.connect(self.dsn)
        self.db.execute("DROP SCHEMA public CASCADE")
        self.db.execute("CREATE SCHEMA public")
        self.db.commit()
        domainschema.apply_schema(self.db)
        domainread.apply_read_layer(self.db)
        self._fixtures()
        listener = psycopg.connect(self.dsn)
        self.consumer = domainconsume.ConditionRouteConsumer(
            listener, self.db)
        self.addCleanup(listener.close)
        self.addCleanup(self.db.close)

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

    def _died_seat(self, name):
        return self.db.execute(
            "INSERT INTO workers"
            " (name, kind, parent_id, standing, exit_state)"
            " VALUES (%s, 'seat', %s, 'died', 'the seat"
            " stopped mid-course') RETURNING id",
            (name, self.desk),
        ).fetchone()[0]

    def _red_pr(self, number):
        completed = (
            datetime.now(timezone.utc)
            - timedelta(hours=2)).isoformat()
        checks = {"tests": {
            "state": "completed", "conclusion": "failure",
            "updated_at": completed, "head_sha": ""}}
        return self.db.execute(
            "INSERT INTO pull_requests (repository_id,"
            " number, title, state, head, draft, checks)"
            " VALUES (%s, %s, 'the standing red', 'open',"
            " 'f46189f89', FALSE, %s) RETURNING id",
            (self.dd_repo, number, json.dumps(checks)),
        ).fetchone()[0]

    def _prepare(self):
        self.db.commit()
        domainread.refresh_presentation(self.db)
        self.db.commit()

    def _delivery_count(self):
        return self._fresh(
            "SELECT count(*) FROM deliveries")[0]

    # -- the grain --

    def test_conditionroute_commits_per_instance(self):
        for name in ("gr-dead-a", "gr-dead-b", "gr-dead-c"):
            self._died_seat(name)
        self._prepare()
        original = domainconsume.ConditionRouteConsumer._route
        calls = []

        def flaky(consumer, result, instance):
            calls.append(instance["key"])
            if len(calls) == 2:
                # The second instance's act writes, then
                # fails: its write stands or falls with
                # its own transaction alone.
                consumer.db.execute(
                    "INSERT INTO deliveries"
                    " (desk, kind, summary, ask, refs)"
                    " VALUES ('GameRight', 'specimen.marker',"
                    " '', '', '{}')")
                raise RuntimeError(
                    "the second instance's act fails")
            return original(consumer, result, instance)

        with mock.patch.object(
                domainconsume.ConditionRouteConsumer,
                "_route", flaky):
            with self.assertRaises(RuntimeError):
                self.consumer._act([], [])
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
        result = self.consumer._act([], [])
        self.assertEqual(len(result.routed), 2)
        self.assertEqual(result.deduped, 1)
        self.assertEqual(self._delivery_count(), 3)

    # -- the adoption, against the live cycle --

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
        for number in (2901, 2902, 2903):
            self._red_pr(number)
        self._prepare()
        consumer = domainconsume.ConditionRouteConsumer(
            self._conn(), self._conn("consumer-conditionroute"))
        self._changed_relations_view()
        holding = threading.Event()
        release = threading.Event()
        original = domainconsume.ConditionRouteConsumer._owning_desk
        calls = []

        def slow(consumer_, repository_id):
            desk = original(consumer_, repository_id)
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
                outcome["result"] = consumer._act([], [])
            except Exception as exc:  # pragma: no cover
                outcome["error"] = exc

        bound = _refresh._LOCK_WAIT_BOUND
        _refresh._LOCK_WAIT_BOUND = "SET lock_timeout = '10s'"
        cycle = threading.Thread(target=run_cycle)
        patcher = mock.patch.object(
            domainconsume.ConditionRouteConsumer,
            "_owning_desk", slow)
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
