from __future__ import annotations
from domainconditionskit import *  # noqa: F401,F403
import json
import unittest
from gameright.signal import domainconsume, domainread, domainschema
from domainconditionskit import DSN


def _scratch4_dsn() -> str:
    from urllib.parse import urlsplit, urlunsplit

    parts = urlsplit(DSN)
    return urlunsplit(parts._replace(path="/gr_conditions_test4"))


@unittest.skipUnless(DSN, "GAMERIGHT_TEST_POSTGRES_DSN is not set")
class OpenCourseSilencePostgresTests(unittest.TestCase):
    """GR #2182's specimens: silence against an open
    course, in its two legs — the stall (a start
    observed, the last act aged past the hour, the
    course open) and the never-stood (a row claimed
    past the observation bound — three of the
    Monitor's whole-root sweeps, GR #2285 — the feed
    stating no act for it) — against one scratch
    database, in the domain suites' form. Each leg
    fires once per instance through the reconciler's
    pass; the exclusions (inside the leg's bound, a
    named wait, a closed course) stand as silence."""

    _scratch = "gr_conditions_test4"

    @classmethod
    def setUpClass(cls):
        import psycopg
        from psycopg import sql

        cls.dsn = _scratch4_dsn()
        maint = psycopg.connect(DSN, autocommit=True)
        drop = sql.SQL("DROP DATABASE IF EXISTS {}")
        create = sql.SQL("CREATE DATABASE {}")
        maint.execute(drop.format(sql.Identifier(cls._scratch)))
        maint.execute(create.format(sql.Identifier(cls._scratch)))
        maint.close()

    @classmethod
    def tearDownClass(cls):
        import psycopg
        from psycopg import sql

        maint = psycopg.connect(DSN, autocommit=True)
        drop = sql.SQL("DROP DATABASE IF EXISTS {}")
        maint.execute(drop.format(sql.Identifier(cls._scratch)))
        maint.close()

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
        self.reconciler = domainconsume.DomainReconciler(
            listener, self.db)
        self.addCleanup(listener.close)
        self.addCleanup(self.db.close)

    def _fixtures(self):
        db = self.db
        self.repo = db.execute(
            "INSERT INTO repositories (owner, name)"
            " VALUES ('ViraXVespa', 'GameRight') RETURNING id"
        ).fetchone()[0]
        self.desk = db.execute(
            "INSERT INTO workers (name, kind)"
            " VALUES ('GameRight', 'desk') RETURNING id"
        ).fetchone()[0]
        db.execute(
            "INSERT INTO assignments (root_worker_id, name,"
            " repository_id, door, seat_cap) VALUES"
            " (%s, 'GameRight', %s, 'signal.conditions', 2)",
            (self.desk, self.repo),
        )
        self.issue = db.execute(
            "INSERT INTO issues (repository_id, number, title,"
            " milestone) VALUES (%s, 2182, 'Silence',"
            " 'Signaling') RETURNING id",
            (self.repo,),
        ).fetchone()[0]
        db.commit()

    def _seat(self, name, aged=False, claimed_ago=None):
        if claimed_ago is not None:
            seat = self.db.execute(
                "INSERT INTO workers (name, kind, parent_id,"
                " sys_period) VALUES (%s, 'seat', %s,"
                " tstzrange(clock_timestamp()"
                " - %s::interval, NULL)) RETURNING id",
                (name, self.desk, claimed_ago),
            ).fetchone()[0]
        elif aged:
            seat = self.db.execute(
                "INSERT INTO workers (name, kind, parent_id,"
                " sys_period) VALUES (%s, 'seat', %s,"
                " tstzrange(clock_timestamp()"
                " - interval '3 hours', NULL)) RETURNING id",
                (name, self.desk),
            ).fetchone()[0]
        else:
            seat = self.db.execute(
                "INSERT INTO workers (name, kind, parent_id)"
                " VALUES (%s, 'seat', %s) RETURNING id",
                (name, self.desk),
            ).fetchone()[0]
        self.db.execute(
            "INSERT INTO work_records (worker_id, issue_id,"
            " desk) VALUES (%s, %s, 'GameRight')",
            (seat, self.issue),
        )
        return seat

    def _observe(self, worker, kind, ago):
        self.db.execute(
            "INSERT INTO surface_observations (worker, kind,"
            " summary, source_key, occurred_at) VALUES"
            " (%s, %s, 'specimen act', %s,"
            " clock_timestamp() - %s::interval)",
            (worker, kind, f"specimen:{worker}:{kind}:{ago}",
             ago),
        )
        # The Monitor's sink stamps the seat's row in
        # the same act (GR #2239): alive unless the
        # movement is a finish, last-seen the
        # movement's own moment — the conditions read
        # the stamp, not the observation rows.
        self.db.execute(
            "UPDATE workers SET alive = %s,"
            " last_seen = clock_timestamp() - %s::interval"
            " WHERE name = %s",
            (kind != "finished", ago, worker),
        )

    def _pass(self):
        return self.reconciler._act([], [])

    def _wakes(self):
        return self.db.execute(
            "SELECT subject, worker_id, refs FROM wake_entries"
            " WHERE kind = 'standing-condition' ORDER BY id"
        ).fetchall()

    def _pictured(self, name):
        # GR #2617: the course's legs stand on the
        # prepared workers panel — the refresh
        # stands the generation the view pictures,
        # as the serve's cycle stands it.
        domainread.refresh_presentation(self.db)
        return self.db.execute(
            "SELECT ground FROM standing_conditions"
            " WHERE condition = 'open-course-silence'"
            " AND key = %s",
            (name,),
        ).fetchall()

    # -- the stall leg --------------------------------

    def test_stall_fires_once_with_the_course_named(self):
        seat = self._seat("gr-seat-stalled")
        self._observe("gr-seat-stalled", "started", "3 hours")
        self._observe("gr-seat-stalled", "activity", "2 hours")
        self.db.commit()
        pictured = self._pictured("gr-seat-stalled")
        self.assertEqual(len(pictured), 1)
        self.assertIn("ViraXVespa/GameRight#2182",
                      pictured[0][0])
        self.assertIn("silent past the hour", pictured[0][0])
        result = self._pass()
        self.assertIn("gr-seat-stalled", result.fired)
        # The instance's own wake, counted apart from
        # the escalation tier's second wake (GR #2254):
        # this specimen's silence stands past that
        # tier's bound too, and the tier's specimens
        # stand in their own suite.
        wakes = [w for w in self._wakes()
                 if w[0] == "gr-seat-stalled"
                 and not w[2]["instance"].endswith(":escalated")]
        self.assertEqual(len(wakes), 1)
        self.assertEqual(wakes[0][1], seat)
        self.assertEqual(
            wakes[0][2]["condition"], "open-course-silence")
        again = self._pass()
        self.assertNotIn("gr-seat-stalled", again.fired)
        self.assertEqual(
            len([w for w in self._wakes()
                 if w[0] == "gr-seat-stalled"
                 and not w[2]["instance"].endswith(":escalated")]), 1)

    def test_stall_inside_the_hour_is_silence(self):
        self._seat("gr-seat-working")
        self._observe("gr-seat-working", "started", "3 hours")
        self._observe(
            "gr-seat-working", "activity", "30 minutes")
        self.db.commit()
        self.assertEqual(self._pictured("gr-seat-working"), [])
        result = self._pass()
        self.assertNotIn("gr-seat-working", result.fired)

    def test_stall_with_a_named_wait_is_silence(self):
        seat = self._seat("gr-seat-waiting")
        self._observe("gr-seat-waiting", "started", "3 hours")
        self._observe("gr-seat-waiting", "activity", "2 hours")
        checks = {"tests": {
            "state": "in_progress", "conclusion": "",
            "updated_at": "2026-12-27T00:00:00Z",
            "head_sha": "abc"}}
        self.db.execute(
            "INSERT INTO pull_requests (repository_id, number,"
            " title, state, head, checks, worker_id, opened_at,"
            " updated_at) VALUES (%s, 2190, 'PR 2190', 'open',"
            " 'abc', %s::jsonb, %s,"
            " clock_timestamp() - interval '2 hours',"
            " clock_timestamp() - interval '2 hours')",
            (self.repo, json.dumps(checks), seat),
        )
        self.db.commit()
        self.assertEqual(self._pictured("gr-seat-waiting"), [])
        result = self._pass()
        self.assertNotIn("gr-seat-waiting", result.fired)

    def test_stall_with_the_course_closed_is_silence(self):
        self._seat("gr-seat-done")
        self._observe("gr-seat-done", "started", "3 hours")
        self._observe("gr-seat-done", "activity", "2 hours")
        self.db.execute(
            "UPDATE issues SET state = 'closed' WHERE id = %s",
            (self.issue,))
        self.db.commit()
        self.assertEqual(self._pictured("gr-seat-done"), [])
        result = self._pass()
        self.assertNotIn("gr-seat-done", result.fired)

    # -- the never-stood leg ---------------------------

    def test_never_stood_fires_once_as_a_divergence(self):
        seat = self._seat("gr-seat-never-stood", aged=True)
        self.db.commit()
        pictured = self._pictured("gr-seat-never-stood")
        self.assertEqual(len(pictured), 1)
        self.assertIn("no act for it", pictured[0][0])
        self.assertIn("not a death", pictured[0][0])
        result = self._pass()
        self.assertIn("gr-seat-never-stood", result.fired)
        wakes = [w for w in self._wakes()
                 if w[0] == "gr-seat-never-stood"
                 and not w[2]["instance"].endswith(":escalated")]
        self.assertEqual(len(wakes), 1)
        self.assertEqual(wakes[0][1], seat)
        again = self._pass()
        self.assertNotIn("gr-seat-never-stood", again.fired)

    def test_never_stood_inside_the_sweeps_is_silence(self):
        self._seat("gr-seat-fresh", claimed_ago="2 minutes")
        self.db.commit()
        self.assertEqual(self._pictured("gr-seat-fresh"), [])
        result = self._pass()
        self.assertNotIn("gr-seat-fresh", result.fired)

    def test_never_stood_past_the_sweeps_fires_inside_the_hour(self):
        # GR #2285's specimen: a seat claimed thirty
        # minutes ago — past three observation sweeps,
        # well inside the silence hour the leg first
        # carried — stands pictured as the divergence,
        # its wake fired, on the observation bound.
        seat = self._seat(
            "gr-seat-unseen", claimed_ago="30 minutes")
        self.db.commit()
        pictured = self._pictured("gr-seat-unseen")
        self.assertEqual(len(pictured), 1)
        self.assertIn("no act for it", pictured[0][0])
        self.assertIn("three observation", pictured[0][0])
        result = self._pass()
        self.assertIn("gr-seat-unseen", result.fired)
        wakes = [w for w in self._wakes()
                 if w[0] == "gr-seat-unseen"
                 and not w[2]["instance"].endswith(":escalated")]
        self.assertEqual(len(wakes), 1)
        self.assertEqual(wakes[0][1], seat)

    def test_an_aged_act_is_the_stall_leg_only(self):
        self._seat("gr-seat-aged-act", aged=True)
        self._observe("gr-seat-aged-act", "started", "2 hours")
        self.db.commit()
        pictured = self._pictured("gr-seat-aged-act")
        self.assertEqual(len(pictured), 1)
        self.assertIn("silent past the hour", pictured[0][0])
        result = self._pass()
        self.assertIn("gr-seat-aged-act", result.fired)
        self.assertEqual(
            len([w for w in self._wakes()
                 if w[0] == "gr-seat-aged-act"
                 and not w[2]["instance"].endswith(":escalated")]), 1)
