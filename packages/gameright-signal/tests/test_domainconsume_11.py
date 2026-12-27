from __future__ import annotations
from domainconsumekit import *  # noqa: F401,F403
import json
import os
import unittest
from urllib.parse import urlsplit, urlunsplit
from gameright.signal import domainconsume, domainread, domainschema


DSN = os.environ.get("GAMERIGHT_TEST_POSTGRES_DSN", "")


def _scratch_dsn() -> str:
    parts = urlsplit(DSN)
    return urlunsplit(parts._replace(path="/gr_consume_test11"))


def _checks(head, *, tests="success", prove="success",
            changelog="success"):
    def fact(conclusion, status="completed"):
        return {"state": status, "conclusion": conclusion,
                "updated_at": "2026-12-27T10:00:00Z",
                "head_sha": head}
    return {"tests": fact(tests), "prove": fact(prove),
            "changelog-entry": fact(changelog)}


@unittest.skipUnless(DSN, "GAMERIGHT_TEST_POSTGRES_DSN is not set")
class LandingConsumerPostgresTests(unittest.TestCase):
    """GR #2188's specimens: the landing consumer
    cranks the standing landing act once per standing
    green ground, gates on the read layer's verdict,
    and leaves every other row uncranked — against
    one scratch database, in the domain suites'
    form."""

    _scratch = "gr_consume_test11"

    @classmethod
    def setUpClass(cls):
        import psycopg
        from psycopg import sql

        cls.dsn = _scratch_dsn()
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
        self.cranks = []
        self.answer = (True, "watch land: landed")

        def execute(repo, number):
            self.cranks.append((repo, number))
            return self.answer

        listener = psycopg.connect(self.dsn)
        self.consumer = domainconsume.LandingConsumer(
            listener, self.db, execute=execute)
        self.addCleanup(listener.close)
        self.addCleanup(self.db.close)

    # -- seeding --

    def _pr(self, number, *, state="open", head="abc123",
            checks=None):
        row = self.db.execute(
            "INSERT INTO pull_requests (repository_id, number,"
            " title, state, head, checks) VALUES"
            " (%s, %s, %s, %s, %s, %s::jsonb) RETURNING id",
            (self.repo, number, f"PR {number}", state, head,
             json.dumps(checks if checks is not None
                        else _checks(head))),
        ).fetchone()[0]
        self.db.commit()
        return row

    def _cycle(self):
        return self.consumer._act([], [])

    # -- specimens --

    def test_a_green_open_pr_is_cranked_once(self):
        self._pr(2200)
        result = self._cycle()
        self.assertEqual(
            self.cranks, [("ViraXVespa/GameRight", 2200)])
        self.assertEqual(len(result.cranked), 1)
        again = self._cycle()
        self.assertEqual(len(self.cranks), 1)
        self.assertEqual(again.deduped, 1)

    def test_the_judging_pass_closes_before_any_crank(self):
        # GR #2240: the cycle's judging reads are one
        # transaction, closed before an execution runs —
        # an execution is a subprocess act and must not
        # hold the judging read's locks across its run,
        # nor leave them standing across the idle.
        from psycopg.pq import TransactionStatus

        seen = []
        consumer = self.consumer

        def execute(repo, number):
            seen.append(self.db.info.transaction_status)
            return True, "watch land: landed"

        consumer._execute_fn = execute
        self._pr(2207)
        result = self._cycle()
        self.assertEqual(len(result.cranked), 1)
        self.assertEqual(seen, [TransactionStatus.IDLE])
        self.assertEqual(
            self.db.info.transaction_status,
            TransactionStatus.IDLE)

    def test_a_red_pr_is_not_cranked(self):
        self._pr(2201, checks=_checks("abc123", tests="failure"))
        result = self._cycle()
        self.assertEqual(self.cranks, [])
        self.assertEqual(result.not_green, 1)

    def test_an_unsettled_pr_is_not_cranked(self):
        checks = _checks("abc123")
        checks["prove"] = {"state": "in_progress",
                           "conclusion": None,
                           "updated_at": "2026-12-27T10:00:00Z",
                           "head_sha": "abc123"}
        self._pr(2202, checks=checks)
        result = self._cycle()
        self.assertEqual(self.cranks, [])
        self.assertEqual(result.not_green, 1)

    def test_a_merged_pr_is_outside_the_ground(self):
        self._pr(2203, state="merged")
        result = self._cycle()
        self.assertEqual(self.cranks, [])
        self.assertEqual(result.not_green, 0)

    def test_a_checks_fact_off_the_head_judges_nothing(self):
        # GR #1899's form: a fact attributed to another
        # head is not this head's run — the verdict
        # stands unknown and the gate turns the row
        # away.
        checks = _checks("another-head")
        self._pr(2204, checks=checks)
        result = self._cycle()
        self.assertEqual(self.cranks, [])
        self.assertEqual(result.not_green, 1)

    def test_an_unanswered_crank_is_retried_next_cycle(self):
        self._pr(2205)
        self.answer = (False, "the act could not be run")
        result = self._cycle()
        self.assertEqual(len(result.refused), 1)
        self.answer = (True, "watch land: landed")
        retried = self._cycle()
        self.assertEqual(len(self.cranks), 2)
        self.assertEqual(len(retried.cranked), 1)

    def test_a_moved_head_is_a_new_ground(self):
        self._pr(2206)
        self._cycle()
        self.db.execute(
            "UPDATE pull_requests SET head = 'def456',"
            " checks = %s::jsonb WHERE number = 2206",
            (json.dumps(_checks("def456")),))
        self.db.commit()
        result = self._cycle()
        self.assertEqual(len(self.cranks), 2)
        self.assertEqual(len(result.cranked), 1)


if __name__ == "__main__":
    unittest.main()
