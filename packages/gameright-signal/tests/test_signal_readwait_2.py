from __future__ import annotations
from domainconditionskit import *  # noqa: F401,F403
import threading
import time
import unittest
from types import SimpleNamespace
from gameright.signal import domainread, domainschema
from gameright.signal.commands import (
    signal_read_cmd, signal_wait_cmd,
)
from domainconditionskit import DSN


def _scratch_dsn() -> str:
    from urllib.parse import urlsplit, urlunsplit

    parts = urlsplit(DSN)
    return urlunsplit(parts._replace(path="/gr_readwait_test2"))


def _ctx(**args):
    base = dict(deployment=None, dsn=None, panel=None,
                repo=None, pr=None, issue=None, limit=None,
                pr_ci=False, key=None, field=None,
                equals=None, timeout=None)
    base.update(args)
    return SimpleNamespace(
        args=SimpleNamespace(**base), out=[])


@unittest.skipUnless(DSN, "GAMERIGHT_TEST_POSTGRES_DSN is not set")
class SignalReadWaitPostgresTests(unittest.TestCase):
    """GR #2006's specimens, part 2: the standing
wait against the domain layer — woken by a
change written from a second connection, never
by sleeping: the writer's pause only sequences
the write, and the wait's return is the
notice's act, bounded by a generous timeout the
met cases never approach. The read's specimens
stand in test_signal_readwait_1.py. Against one
scratch database, in the domain suites' form."""

    _scratch = "gr_readwait_test2"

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
        self.db.commit()
        self.addCleanup(self.db.close)
        self.repo = self.db.execute(
            "INSERT INTO repositories (owner, name)"
            " VALUES ('ViraXVespa', 'GameRight')"
            " RETURNING id").fetchone()[0]
        self.db.commit()

    def _pr(self, number=7, state="open", head="abc123",
            checks=None, merged=False):
        import json

        row = self.db.execute(
            "INSERT INTO pull_requests (repository_id,"
            " number, title, state, head, checks,"
            " opened_at, merged_at) VALUES (%s, %s, %s,"
            " %s, %s, %s::jsonb, clock_timestamp(),"
            " CASE WHEN %s THEN clock_timestamp()"
            " ELSE NULL END) RETURNING id",
            (self.repo, number, "A specimen PR.", state,
             head, json.dumps(checks or {}), merged),
        ).fetchone()[0]
        self.db.commit()
        return row

    def _issue(self, number=9, state="open", repo=None,
               closed=False):
        row = self.db.execute(
            "INSERT INTO issues (repository_id, number,"
            " title, state, opened_at, closed_at) VALUES"
            " (%s, %s, %s, %s, clock_timestamp(),"
            " CASE WHEN %s THEN clock_timestamp()"
            " ELSE NULL END) RETURNING id",
            (repo or self.repo, number, "A specimen issue.",
             state, closed),
        ).fetchone()[0]
        self.db.commit()
        return row

    def _read(self, **args):
        ctx = _ctx(dsn=self.dsn, **args)
        status, fields = signal_read_cmd(ctx)
        return status, fields, ctx.out

    def _wait(self, **args):
        ctx = _ctx(dsn=self.dsn, **args)
        status, fields = signal_wait_cmd(ctx)
        return status, fields, ctx.out

    # -- the wait -------------------------------------

    def test_wait_on_a_state_that_already_stands(self):
        self._pr(state="merged", merged=True)
        status, fields, out = self._wait(
            repo="ViraXVespa/GameRight", pr=7, timeout=5)
        self.assertEqual(status, "PASS")
        self.assertTrue(fields["met"])
        self.assertEqual(fields["exit_code"], 0)
        self.assertIn("already stands", out[0])

    def test_wait_woken_by_a_second_connections_write(self):
        self._pr()
        outcome = {}

        def run_wait():
            outcome["result"] = self._wait(
                repo="ViraXVespa/GameRight", pr=7,
                timeout=30)

        thread = threading.Thread(target=run_wait)
        thread.start()
        time.sleep(1.0)
        import psycopg

        writer = psycopg.connect(self.dsn)
        writer.execute(
            "UPDATE pull_requests SET state = 'merged',"
            " merged_at = clock_timestamp()")
        writer.commit()
        writer.close()
        thread.join(timeout=35)
        self.assertFalse(thread.is_alive())
        status, fields, out = outcome["result"]
        self.assertEqual(status, "PASS")
        self.assertTrue(fields["met"])
        self.assertEqual(fields["exit_code"], 0)
        self.assertIn("RESULT met", out[0])

    def test_wait_on_a_settled_verdict(self):
        self._pr(checks={
            "tests": {"state": "completed",
                      "conclusion": "success",
                      "updated_at": "", "head_sha": "abc123"}})
        status, fields, _out = self._wait(
            repo="ViraXVespa/GameRight", pr=7, pr_ci=True,
            timeout=5)
        self.assertEqual(status, "PASS")
        self.assertTrue(fields["met"])

    def test_wait_cut_at_its_bound(self):
        self._pr()
        status, fields, out = self._wait(
            repo="ViraXVespa/GameRight", pr=7, timeout=1)
        self.assertEqual(status, "INFO")
        self.assertFalse(fields["met"])
        self.assertEqual(fields["exit_code"], 2)
        self.assertIn("not met at its", out[0])

    def test_wait_on_an_issues_close(self):
        self._issue(number=9, state="closed", closed=True)
        status, fields, _out = self._wait(issue=9, timeout=5)
        self.assertEqual(status, "PASS")
        self.assertTrue(fields["met"])

    def test_wait_on_a_panel_row_landing(self):
        # The row judged is named by the panel's key
        # column (id, for the triggers panel); the
        # waited field's new value lands from a
        # second connection while the wait hangs.
        row = self.db.execute(
            "INSERT INTO triggers (name) VALUES"
            " ('early-route') RETURNING id").fetchone()[0]
        self.db.commit()
        outcome = {}

        def run_wait_on_row():
            outcome["result"] = self._wait(
                panel="triggers", key=str(row),
                field="name", equals="late-route",
                timeout=30)

        thread = threading.Thread(target=run_wait_on_row)
        thread.start()
        time.sleep(1.0)
        import psycopg

        writer = psycopg.connect(self.dsn)
        writer.execute(
            "UPDATE triggers SET name = 'late-route'"
            " WHERE id = %s", (row,))
        writer.commit()
        writer.close()
        thread.join(timeout=35)
        self.assertFalse(thread.is_alive())
        status, fields, _out = outcome["result"]
        self.assertEqual(status, "PASS")
        self.assertTrue(fields["met"])

    def test_wait_refuses_a_panel_the_layer_does_not_hold(self):
        status, fields, _out = self._wait(
            panel="no-such-panel", key="1", field="name",
            equals="x", timeout=5)
        self.assertEqual(status, "FAIL")
        self.assertEqual(fields["exit_code"], 3)


if __name__ == "__main__":
    unittest.main()



if __name__ == "__main__":
    unittest.main()
