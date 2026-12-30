from __future__ import annotations
from domainconsumekit import *  # noqa: F401,F403
from domainscratchkit import create_scratch, drop_scratch, scratch_dsn
import json
import os
import unittest
from datetime import datetime, timedelta, timezone
from gameright.signal import domainconsume, domainread, domainschema
from gameright.signal.domainconsume.conditionroute import ROUTED_KINDS


DSN = os.environ.get("GAMERIGHT_TEST_POSTGRES_DSN", "")


@unittest.skipUnless(DSN, "GAMERIGHT_TEST_POSTGRES_DSN is not set")
class ConditionRouteConsumerPostgresTests(unittest.TestCase):
    """GR #2893's specimens: the condition route
    consumer derives one delivery per standing routed
    condition instance to the desk that owns the work
    — a died seat's charge to its desk, a silent
    course's charge to its desk, a standing red's
    charge to the pull request's owning desk — writes
    nothing for a worker no desk owns, dedupes a
    second cycle against the standing charge, and
    charges a re-standing instance afresh. Against
    one scratch database, in the domain suites' form.
    """

    _scratch = "gr_consume_test17"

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

    def _red_pr(self, *, hours=2.0, repo="dd"):
        completed = (
            datetime.now(timezone.utc)
            - timedelta(hours=hours)).isoformat()
        checks = {"tests": {
            "state": "completed", "conclusion": "failure",
            "updated_at": completed, "head_sha": ""}}
        return self.db.execute(
            "INSERT INTO pull_requests (repository_id,"
            " number, title, state, head, draft, checks)"
            " VALUES (%s, 2888, 'the standing red', 'open',"
            " 'f46189f89', FALSE, %s) RETURNING id",
            (self.dd_repo if repo == "dd" else self.repo,
             json.dumps(checks)),
        ).fetchone()[0]

    def _cycle(self):
        self.db.commit()
        domainread.refresh_presentation(self.db)
        return self.consumer._act([], [])

    def _deliveries(self):
        return self.db.execute(
            "SELECT desk, kind, summary, ask, refs"
            " FROM deliveries ORDER BY id").fetchall()

    # -- the specimens --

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
        second = self.consumer._act([], [])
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
        result = self.consumer._act([], [])
        self.assertEqual(len(result.routed), 1)
        self.assertEqual(len(self._deliveries()), 2)
