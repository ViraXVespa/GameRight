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
    return urlunsplit(parts._replace(path="/gr_readwait_test"))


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
    """GR #2006's specimens: the standing read and
    wait commands against the domain layer. The
    read answers one named thing in one read; the
    wait hangs on the domain channel and is woken
    by a change written from a second connection —
    never by sleeping: the writer's pause only
    sequences the write, and the wait's return is
    the notice's act, bounded by a generous timeout
    the met cases never approach. The verdict's
    fields carry the row's state and merged fact,
    the members the serve form copies. Against one
    scratch database, in the domain suites' form.
    """

    _scratch = "gr_readwait_test"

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

    # -- the read ------------------------------------

    def test_read_a_merged_pull_request(self):
        self._pr(state="merged", merged=True)
        status, fields, out = self._read(
            repo="ViraXVespa/GameRight", pr=7)
        self.assertEqual(status, "PASS")
        self.assertEqual(fields["state"], "merged")
        self.assertTrue(fields["merged"])
        self.assertIn("merged at", out[0])

    def test_read_an_open_pull_request(self):
        self._pr()
        status, fields, out = self._read(
            repo="ViraXVespa/GameRight", pr=7)
        self.assertEqual(status, "PASS")
        self.assertFalse(fields["merged"])
        self.assertIn("opened at", out[0])

    def test_read_a_pull_request_the_layer_does_not_hold(self):
        status, fields, out = self._read(
            repo="ViraXVespa/GameRight", pr=404)
        self.assertEqual(status, "FAIL")
        self.assertFalse(fields["ok"])
        self.assertIn("no pull request row stands", out[0])

    def test_read_an_issue_open_and_closed(self):
        self._issue(number=9, state="closed", closed=True)
        status, fields, _out = self._read(issue=9)
        self.assertEqual(status, "PASS")
        self.assertEqual(fields["state"], "closed")
        self.assertNotEqual(fields["closed_at"], "never")
        self._issue(number=10)
        _status, fields, _out = self._read(issue=10)
        self.assertEqual(fields["closed_at"], "never")

    def test_read_an_issue_standing_in_two_repos_refuses(self):
        other = self.db.execute(
            "INSERT INTO repositories (owner, name)"
            " VALUES ('ViraXVespa', 'DepthDriver')"
            " RETURNING id").fetchone()[0]
        self.db.commit()
        self._issue(number=9)
        self._issue(number=9, repo=other)
        status, fields, out = self._read(issue=9)
        self.assertEqual(status, "FAIL")
        self.assertEqual(fields["exit_code"], 3)
        self.assertIn("more than one repo", out[0])
        status, fields, _out = self._read(
            issue=9, repo="ViraXVespa/DepthDriver")
        self.assertEqual(status, "PASS")
        self.assertEqual(fields["repo"], "ViraXVespa/DepthDriver")

    def test_read_a_panel_bounded_by_limit(self):
        # A panel is the prepared state: the read
        # answers the panel as it stands prepared,
        # so the specimen performs the layer's own
        # refresh act after seeding — the act the
        # deployment's serve performs on the wake.
        for index in range(3):
            self.db.execute(
                "INSERT INTO triggers (name) VALUES (%s)",
                (f"specimen-{index}",))
        self.db.commit()
        domainread.refresh_presentation(self.db)
        self.db.commit()
        status, fields, out = self._read(
            panel="triggers", limit=2)
        self.assertEqual(status, "PASS")
        self.assertEqual(fields["rows"], 3)
        self.assertEqual(fields["shown"], 2)
        self.assertEqual(len(out), 3)  # two rows + the bound line
        self.assertIn("more rows stand", out[-1])

    def test_read_names_exactly_one_thing(self):
        status, fields, _out = self._read(
            panel="triggers", issue=9)
        self.assertEqual(status, "FAIL")
        self.assertEqual(fields["exit_code"], 3)

    # -- the verdict's fields -------------------------

    def test_the_verdict_fields_carry_the_merge(self):
        self._pr(state="merged", merged=True, checks={
            "tests": {"state": "completed",
                      "conclusion": "success",
                      "updated_at": "", "head_sha": "abc123"}})
        verdict = domainread.pr_verdict(
            self.db, "ViraXVespa", "GameRight", 7)
        self.assertEqual(verdict["fields"]["pr_state"], "merged")
        self.assertTrue(verdict["fields"]["merged"])
        self.assertEqual(verdict["state"], "green")

    def test_the_verdict_fields_carry_a_headless_row(self):
        self._pr(number=8, head="")
        verdict = domainread.pr_verdict(
            self.db, "ViraXVespa", "GameRight", 8)
        self.assertEqual(verdict["fields"]["pr_state"], "open")
        self.assertFalse(verdict["fields"]["merged"])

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
