from __future__ import annotations
import json
import os
import unittest

import domainconsumekit  # noqa: F401  (path + shared names)
from gameright.signal import domainconsume, domainread, domainschema

DSN = os.environ.get("GAMERIGHT_TEST_POSTGRES_DSN", "")


def _scratch_dsn() -> str:
    from urllib.parse import urlparse, urlunparse

    parts = urlparse(DSN)
    return urlunparse(parts._replace(path="/gr_consume_compose"))


def _checks(head):
    return {"prove": {"state": "completed",
                      "conclusion": "success",
                      "updated_at": "2026-12-28T10:00:00Z",
                      "head_sha": head}}


@unittest.skipUnless(DSN, "GAMERIGHT_TEST_POSTGRES_DSN is not set")
class CompositionConsumerPostgresTests(unittest.TestCase):
    """DD #3095 slice 2's consumer specimens
    (GR #2511): the composition consumer cranks the
    composition act once per standing ground (head,
    tip, checks) for open DepthDriver rows, gates
    every other repo's rows away, and leaves an
    unanswered crank unmarked for the next cycle —
    against one scratch database, in the domain
    suites' form."""

    _scratch = "gr_consume_compose"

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
        self.dd = self.db.execute(
            "INSERT INTO repositories (owner, name)"
            " VALUES ('ViraXVespa', 'DepthDriver') RETURNING id"
        ).fetchone()[0]
        self.gr = self.db.execute(
            "INSERT INTO repositories (owner, name)"
            " VALUES ('ViraXVespa', 'GameRight') RETURNING id"
        ).fetchone()[0]
        self.db.commit()
        self.cranks = []
        self.answer = (True, "watch compose: composed")
        self.tip = "tip-one"

        def execute(repo, number, checkout):
            self.cranks.append((repo, number))
            return self.answer

        def prepare(repo, number):
            return "/unused-checkout"

        def verdict(db, owner, name, number):
            return {"checks": ["prove:success"]}

        listener = psycopg.connect(self.dsn)
        self.consumer = domainconsume.CompositionConsumer(
            listener, self.db, checkout_root="/unused",
            execute=execute, prepare=prepare,
            tip=lambda repo: self.tip, verdict=verdict)
        self.addCleanup(listener.close)
        self.addCleanup(self.db.close)

    # -- seeding --

    def _pr(self, repo_id, number, *, state="open",
            head="abc123"):
        row = self.db.execute(
            "INSERT INTO pull_requests (repository_id, number,"
            " title, state, head, checks) VALUES"
            " (%s, %s, %s, %s, %s, %s::jsonb) RETURNING id",
            (repo_id, number, f"PR {number}", state, head,
             json.dumps(_checks(head))),
        ).fetchone()[0]
        self.db.commit()
        return row

    def _cycle(self):
        return self.consumer._act([], [])

    # -- specimens --

    def test_an_open_depthdriver_pr_is_cranked_once(self):
        self._pr(self.dd, 3100)
        result = self._cycle()
        self.assertEqual(
            self.cranks, [("ViraXVespa/DepthDriver", 3100)])
        self.assertEqual(len(result.cranked), 1)
        result = self._cycle()
        self.assertEqual(len(self.cranks), 1)
        self.assertEqual(result.deduped, 1)

    def test_another_repos_pr_is_gated_away(self):
        self._pr(self.gr, 2511)
        result = self._cycle()
        self.assertEqual(self.cranks, [])
        self.assertEqual(result.gated, 1)

    def test_a_closed_pr_is_outside_the_ground(self):
        self._pr(self.dd, 3100, state="closed")
        result = self._cycle()
        self.assertEqual(self.cranks, [])

    def test_an_unanswered_crank_is_retried_next_cycle(self):
        self._pr(self.dd, 3100)
        self.answer = (False, "the act refused: board")
        result = self._cycle()
        self.assertEqual(len(result.refused), 1)
        self.answer = (True, "watch compose: composed")
        result = self._cycle()
        self.assertEqual(len(self.cranks), 2)
        self.assertEqual(len(result.cranked), 1)

    def test_a_moved_tip_is_a_new_ground(self):
        self._pr(self.dd, 3100)
        self._cycle()
        self.tip = "tip-two"
        result = self._cycle()
        self.assertEqual(len(self.cranks), 2)
        self.assertEqual(len(result.cranked), 1)

    def test_a_moved_head_is_a_new_ground(self):
        row = self._pr(self.dd, 3100)
        self._cycle()
        self.db.execute(
            "UPDATE pull_requests SET head = 'def456'"
            " WHERE id = %s", (row,))
        self.db.commit()
        result = self._cycle()
        self.assertEqual(len(self.cranks), 2)


if __name__ == "__main__":
    unittest.main()
