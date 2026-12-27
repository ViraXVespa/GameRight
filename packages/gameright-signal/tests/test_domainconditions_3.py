from __future__ import annotations
from domainconditionskit import *  # noqa: F401,F403
import json
import unittest
from datetime import datetime, timedelta, timezone
from gameright.signal import domainconsume, domainread, domainschema
from domainconditionskit import DSN


def _scratch3_dsn() -> str:
    from urllib.parse import urlsplit, urlunsplit

    parts = urlsplit(DSN)
    return urlunsplit(parts._replace(path="/gr_conditions_test3"))


def _fact(state, conclusion, ago_hours, head):
    return {
        "state": state,
        "conclusion": conclusion,
        "updated_at": (
            datetime.now(timezone.utc)
            - timedelta(hours=ago_hours)).isoformat(),
        "head_sha": head,
    }


@unittest.skipUnless(DSN, "GAMERIGHT_TEST_POSTGRES_DSN is not set")
class StaleCoursePostgresTests(unittest.TestCase):
    """GR #1976's specimens: the stale-course
    derivation in the standing conditions view, its
    firing through the reconciler's pass, and the
    course consumer's crank — against one scratch
    database, in the domain suites' form."""

    _scratch = "gr_conditions_test3"

    @classmethod
    def setUpClass(cls):
        import psycopg
        from psycopg import sql

        cls.dsn = _scratch3_dsn()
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
        self.repo = self.db.execute(
            "INSERT INTO repositories (owner, name)"
            " VALUES ('ViraXVespa', 'GameRight') RETURNING id"
        ).fetchone()[0]
        self.db.commit()
        listener = psycopg.connect(self.dsn)
        self.reconciler = domainconsume.DomainReconciler(
            listener, self.db)
        self.addCleanup(listener.close)
        self.addCleanup(self.db.close)

    def _pr(self, number, checks, *, state="open", head="head-a",
            updated_ago="0 minutes", merged_ago=None):
        merged = (
            "clock_timestamp() - %s::interval"
            if merged_ago else "NULL")
        row = self.db.execute(
            "INSERT INTO pull_requests (repository_id, number,"
            " title, state, head, checks, opened_at, merged_at,"
            f" updated_at) VALUES (%s, %s, %s, %s, %s, %s::jsonb,"
            " clock_timestamp() - interval '3 days', "
            + merged
            + ", clock_timestamp() - %s::interval) RETURNING id",
            (self.repo, number, f"PR {number}", state, head,
             json.dumps(checks),
             *(((merged_ago,) if merged_ago else ())
               + (updated_ago,))),
        ).fetchone()[0]
        self.db.commit()
        return row

    def _pass(self):
        return self.reconciler._act([], [])

    def _course_wakes(self):
        return self.db.execute(
            "SELECT subject, pull_request_id, refs, disposition"
            " FROM wake_entries"
            " WHERE refs ->> 'condition' = 'stale-course'"
            " ORDER BY id"
        ).fetchall()

    # -- the unsettled form (clause 2, first form) --

    def test_settled_red_past_its_bound_fires_once(self):
        pr = self._pr(2101, {
            "tests": _fact("completed", "failure", 2, "head-a"),
            "prove": _fact("completed", "success", 2, "head-a"),
        }, updated_ago="2 hours")
        result = self._pass()
        key = "ViraXVespa/GameRight#2101"
        self.assertIn(key, result.fired)
        wakes = self._course_wakes()
        self.assertEqual(len(wakes), 1)
        self.assertEqual(wakes[0][0], key)
        self.assertEqual(wakes[0][1], pr)
        self.assertIn("tests (failure)", wakes[0][2]["ground"])
        again = self._pass()
        self.assertNotIn(key, again.fired)
        self.assertEqual(len(self._course_wakes()), 1)

    def test_settled_red_inside_its_bound_is_silence(self):
        self._pr(2102, {
            "tests": _fact("completed", "failure", 0.05, "head-a"),
        }, updated_ago="3 minutes")
        self._pass()
        self.assertEqual(self._course_wakes(), [])

    def test_unsettled_checks_are_silence(self):
        self._pr(2103, {
            "tests": _fact("in_progress", None, 2, "head-a"),
            "prove": _fact("completed", "failure", 2, "head-a"),
        }, updated_ago="2 hours")
        self._pass()
        self.assertEqual(self._course_wakes(), [])

    def test_facts_on_an_old_head_are_silence(self):
        self._pr(2104, {
            "tests": _fact("completed", "failure", 2, "head-old"),
        }, head="head-new", updated_ago="2 hours")
        self._pass()
        self.assertEqual(self._course_wakes(), [])

    def test_a_closed_pull_request_is_silence(self):
        self._pr(2105, {
            "tests": _fact("completed", "failure", 2, "head-a"),
        }, state="closed", updated_ago="2 hours")
        self._pass()
        self.assertEqual(self._course_wakes(), [])

    # -- the landed-base form (clause 6) -------------

    def test_a_landed_base_fires_the_child(self):
        self._pr(2106, {
            "tests": _fact("completed", "success", 3, "head-a"),
            "prove": _fact("completed", "success", 3, "head-a"),
        }, updated_ago="2 hours")
        self._pr(2107, {}, state="merged", head="head-b",
                 merged_ago="2 hours 30 minutes")
        result = self._pass()
        key = "ViraXVespa/GameRight#2106"
        self.assertIn(key, result.fired)
        wakes = self._course_wakes()
        self.assertEqual(len(wakes), 1)
        self.assertIn("#2107", wakes[0][2]["ground"])
        again = self._pass()
        self.assertNotIn(key, again.fired)

    def test_green_and_settled_without_a_landing_is_silence(self):
        self._pr(2108, {
            "tests": _fact("completed", "success", 2, "head-a"),
        }, updated_ago="2 hours")
        self._pass()
        self.assertEqual(self._course_wakes(), [])

    # -- the consumer's crank (leg B) ----------------

    def _course_consumer(self, prepare, execute):
        import psycopg

        listener = psycopg.connect(self.dsn)
        self.addCleanup(listener.close)
        return domainconsume.CourseConsumer(
            listener, self.db, checkout_root="/nonexistent",
            prepare=prepare, execute=execute)

    def _standing_wake(self, subject, pr_id, condition="stale-course"):
        from gameright.signal import domainwake

        wake_id = domainwake.record_wake(
            self.db, domainwake.KIND_STANDING_CONDITION, subject,
            pull_request_id=pr_id,
            refs={"condition": condition, "table": "pull_requests",
                  "row_id": pr_id})
        self.db.commit()
        return wake_id

    def test_the_consumer_cranks_the_course_and_ends_acted(self):
        pr = self._pr(2109, {}, updated_ago="2 hours")
        wake = self._standing_wake("ViraXVespa/GameRight#2109", pr)
        calls = []

        def execute(repo, number, checkout):
            calls.append((repo, number, str(checkout)))
            return True, "PASS"

        consumer = self._course_consumer(
            lambda repo, number: "/checkout/pr", execute)
        result = consumer._act([], [])
        self.assertEqual(
            calls, [("ViraXVespa/GameRight", 2109, "/checkout/pr")])
        self.assertEqual(
            result.cranked, ["ViraXVespa/GameRight#2109"])
        row = self.db.execute(
            "SELECT disposition FROM wake_entries WHERE id = %s",
            (wake,)).fetchone()
        self.assertEqual(row[0], "acted")

    def test_a_crank_holds_no_read_transaction_across_its_work(self):
        # GR #2210: the consumer's opening read closes
        # before the cranks' long work begins — a
        # course run prepares a checkout and executes
        # for minutes, and the read's share locks must
        # not span it (the standing holder's second
        # form). The execute fake reads the acting
        # connection's state from inside the crank:
        # no transaction may stand open there.
        from psycopg.pq import TransactionStatus

        pr = self._pr(2112, {}, updated_ago="2 hours")
        self._standing_wake("ViraXVespa/GameRight#2112", pr)
        seen = []

        def execute(repo, number, checkout):
            seen.append(self.db.info.transaction_status)
            return True, "PASS"

        consumer = self._course_consumer(
            lambda repo, number: "/checkout/pr", execute)
        result = consumer._act([], [])
        self.assertEqual(
            result.cranked, ["ViraXVespa/GameRight#2112"])
        self.assertEqual(seen, [TransactionStatus.IDLE])

    def test_a_course_that_cannot_run_ends_no_act_with_its_reason(self):
        pr = self._pr(2110, {}, updated_ago="2 hours")
        wake = self._standing_wake("ViraXVespa/GameRight#2110", pr)
        consumer = self._course_consumer(
            lambda repo, number: "/checkout/pr",
            lambda repo, number, checkout: (
                False, "the course refused: board unreadable"))
        result = consumer._act([], [])
        self.assertEqual(result.cranked, [])
        self.assertEqual(
            result.refused,
            [("ViraXVespa/GameRight#2110",
              "the course refused: board unreadable")])
        row = self.db.execute(
            "SELECT disposition, disposition_reason"
            " FROM wake_entries WHERE id = %s", (wake,)).fetchone()
        self.assertEqual(
            row, ("no-act", "the course refused: board unreadable"))

    def test_other_conditions_wakes_are_not_the_consumers(self):
        pr = self._pr(2111, {}, updated_ago="2 hours")
        wake = self._standing_wake(
            "ViraXVespa/GameRight#2111", pr,
            condition="heavy-job-overrun")
        consumer = self._course_consumer(
            lambda repo, number: "/checkout/pr",
            lambda repo, number, checkout: (True, "PASS"))
        result = consumer._act([], [])
        self.assertEqual(result.cranked, [])
        row = self.db.execute(
            "SELECT disposition FROM wake_entries WHERE id = %s",
            (wake,)).fetchone()
        self.assertIsNone(row[0])


if __name__ == "__main__":
    unittest.main()
