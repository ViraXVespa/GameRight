from __future__ import annotations
from domainconditionskit import *  # noqa: F401,F403
import json
import unittest
from datetime import datetime, timedelta, timezone
from gameright.signal import domainconsume, domainread, domainschema
from domainconditionskit import DSN


def _scratch5_dsn() -> str:
    from urllib.parse import urlsplit, urlunsplit

    parts = urlsplit(DSN)
    return urlunsplit(parts._replace(path="/gr_conditions_test5"))


@unittest.skipUnless(DSN, "GAMERIGHT_TEST_POSTGRES_DSN is not set")
class SystemicRedPostgresTests(unittest.TestCase):
    """GR #2201's specimens: the board's own red as a
    standing condition — the same failing check set
    standing settled on three or more open pull
    requests of one repository — against one scratch
    database, in the domain suites' form. The group
    pictures once and fires once to the owning desk;
    under the threshold, across differing sets, and
    with a member unsettled it stands silent; aged
    past the standing hour uncleared it escalates to
    main; cleared, it stands down."""

    _scratch = "gr_conditions_test5"

    @classmethod
    def setUpClass(cls):
        import psycopg
        from psycopg import sql

        cls.dsn = _scratch5_dsn()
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
        db.commit()

    def _pr(self, number, failing, ago_minutes, pending=()):
        head = f"head{number}"
        stamp = (
            datetime.now(timezone.utc)
            - timedelta(minutes=ago_minutes)
        ).strftime("%Y-%m-%dT%H:%M:%SZ")
        checks = {}
        for name in failing:
            checks[name] = {
                "state": "completed", "conclusion": "failure",
                "updated_at": stamp, "head_sha": head}
        for name in pending:
            checks[name] = {
                "state": "in_progress", "conclusion": None,
                "updated_at": stamp, "head_sha": head}
        checks["roadmap"] = {
            "state": "completed", "conclusion": "success",
            "updated_at": stamp, "head_sha": head}
        pr_id = self.db.execute(
            "INSERT INTO pull_requests (repository_id, number,"
            " title, state, head, checks, opened_at, updated_at)"
            " VALUES (%s, %s, %s, 'open', %s, %s::jsonb,"
            " clock_timestamp() - interval '3 hours',"
            " clock_timestamp() - interval '3 hours')"
            " RETURNING id",
            (self.repo, number, f"PR {number}", head,
             json.dumps(checks)),
        ).fetchone()[0]
        self.db.commit()
        return pr_id

    def _pass(self):
        return self.reconciler._act([], [])

    def _pictured(self):
        return self.db.execute(
            "SELECT \"table\", row_id, key, ground, since"
            " FROM standing_conditions"
            " WHERE condition = 'systemic-red'"
        ).fetchall()

    def _wakes(self):
        return self.db.execute(
            "SELECT id, subject, pull_request_id, refs"
            " FROM wake_entries"
            " WHERE kind = 'standing-condition'"
            " AND refs ->> 'condition' = 'systemic-red'"
            " ORDER BY id"
        ).fetchall()

    def _consumer(self, wake_id):
        row = self.db.execute(
            "SELECT consumer FROM standing_wake_entries"
            " WHERE id = %s", (wake_id,)).fetchone()
        return row[0] if row else None

    # -- the raise -------------------------------------

    def test_three_settled_red_on_one_set_pictures_and_fires_once(self):
        first = self._pr(2301, ("prove", "tests"), 30)
        self._pr(2302, ("prove", "tests"), 25)
        self._pr(2303, ("prove", "tests"), 20)
        pictured = self._pictured()
        self.assertEqual(len(pictured), 1)
        table, row_id, key, ground, since = pictured[0]
        self.assertEqual(table, "pull_requests")
        self.assertEqual(row_id, first)
        self.assertEqual(key, "ViraXVespa/GameRight")
        self.assertIn("3 open pull requests", ground)
        self.assertIn("#2301, #2302, #2303", ground)
        self.assertIn("prove, tests", ground)
        result = self._pass()
        self.assertIn("ViraXVespa/GameRight", result.fired)
        wakes = self._wakes()
        self.assertEqual(len(wakes), 1)
        self.assertEqual(wakes[0][1], "ViraXVespa/GameRight")
        self.assertEqual(wakes[0][2], first)
        self.assertNotIn("escalated", wakes[0][3])
        self.assertEqual(self._consumer(wakes[0][0]), "GameRight")
        again = self._pass()
        self.assertEqual(len(self._wakes()), 1)
        self.assertNotIn("ViraXVespa/GameRight", again.fired)

    def test_two_sharing_a_set_is_silence(self):
        self._pr(2311, ("prove", "tests"), 30)
        self._pr(2312, ("prove", "tests"), 25)
        self.assertEqual(self._pictured(), [])
        result = self._pass()
        self.assertEqual(self._wakes(), [])
        self.assertNotIn("ViraXVespa/GameRight", result.fired)

    def test_differing_sets_are_not_one_root(self):
        self._pr(2321, ("tests",), 30)
        self._pr(2322, ("tests",), 25)
        self._pr(2323, ("prove",), 20)
        self.assertEqual(self._pictured(), [])
        self._pass()
        self.assertEqual(self._wakes(), [])

    def test_an_unsettled_member_breaks_the_group(self):
        self._pr(2331, ("tests",), 30)
        self._pr(2332, ("tests",), 25)
        self._pr(2333, ("tests",), 20, pending=("prove",))
        self.assertEqual(self._pictured(), [])
        self._pass()
        self.assertEqual(self._wakes(), [])

    def test_green_boards_picture_nothing(self):
        for number in (2341, 2342, 2343):
            self._pr(number, (), 30)
        self.assertEqual(self._pictured(), [])
        self._pass()
        self.assertEqual(self._wakes(), [])

    # -- the escalation --------------------------------

    def test_aged_past_the_hour_escalates_to_main(self):
        first = self._pr(2351, ("prove", "tests"), 130)
        self._pr(2352, ("prove", "tests"), 125)
        self._pr(2353, ("prove", "tests"), 120)
        result = self._pass()
        wakes = self._wakes()
        self.assertEqual(len(wakes), 2)
        desk_wake, main_wake = wakes
        self.assertEqual(desk_wake[2], first)
        self.assertNotIn("escalated", desk_wake[3])
        self.assertEqual(self._consumer(desk_wake[0]), "GameRight")
        self.assertEqual(main_wake[3].get("escalated"), "author")
        self.assertIn("escalates to the Author", main_wake[3]["ground"])
        self.assertEqual(self._consumer(main_wake[0]), "ViraXVespa")
        again = self._pass()
        self.assertEqual(len(self._wakes()), 2)
        self.assertNotIn("ViraXVespa/GameRight", again.fired)

    def test_inside_the_hour_no_escalation(self):
        self._pr(2361, ("prove", "tests"), 55)
        self._pr(2362, ("prove", "tests"), 50)
        self._pr(2363, ("prove", "tests"), 45)
        self._pass()
        wakes = self._wakes()
        self.assertEqual(len(wakes), 1)
        self.assertNotIn("escalated", wakes[0][3])

    # -- the clearing ----------------------------------

    def test_clearing_stands_the_condition_down(self):
        self._pr(2371, ("prove", "tests"), 130)
        self._pr(2372, ("prove", "tests"), 125)
        third = self._pr(2373, ("prove", "tests"), 120)
        self._pass()
        self.assertEqual(len(self._wakes()), 2)
        stamp = datetime.now(timezone.utc).strftime(
            "%Y-%m-%dT%H:%M:%SZ")
        checks = {"tests": {
            "state": "completed", "conclusion": "success",
            "updated_at": stamp, "head_sha": "head2373"}}
        self.db.execute(
            "UPDATE pull_requests SET checks = %s::jsonb"
            " WHERE id = %s",
            (json.dumps(checks), third))
        self.db.commit()
        self.assertEqual(self._pictured(), [])
        self._pass()
        self.assertEqual(len(self._wakes()), 2)
