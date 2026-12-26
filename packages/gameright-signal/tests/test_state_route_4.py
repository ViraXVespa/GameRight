from __future__ import annotations
from stateroutekit import *  # noqa: F401,F403
import json
import tempfile
import threading
import unittest
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path
from gameright.signal import statefold  # noqa: E402
from gameright.signal.journal import SqliteJournal  # noqa: E402
from gameright.signal.publish import make_handler  # noqa: E402
from gameright.signal.tokens import TokenStore  # noqa: E402
from stateroutekit import NOW, apply_patch_answer, event


class PostgresPatchAccumulationTests(unittest.TestCase):
    """The same read-back over the deployment's backend,
    gated the standing way: no DSN, no proof — board CI
    carries none; the witness stands where a server is
    named (GAMERIGHT_TEST_POSTGRES_DSN), on a scratch
    database the class creates and drops."""

    DSN_ENV = "GAMERIGHT_TEST_POSTGRES_DSN"

    @classmethod
    def setUpClass(cls):
        import os
        import uuid

        dsn = os.environ.get(cls.DSN_ENV)
        if not dsn:
            raise unittest.SkipTest(
                f"{cls.DSN_ENV} is not set — no Postgres server stands "
                "for this proof (board CI carries none)")
        try:
            import psycopg
            from psycopg import conninfo
        except ImportError:
            raise unittest.SkipTest(
                "psycopg is not installed — the postgres extra is the cure")
        try:
            maint = psycopg.connect(dsn, connect_timeout=5, autocommit=True)
        except Exception as exc:
            raise unittest.SkipTest(
                f"the named Postgres server does not answer: {exc}")
        cls._scratch = f"gr_sig_test_{uuid.uuid4().hex[:12]}"
        create = psycopg.sql.SQL("CREATE DATABASE {}")
        maint.execute(create.format(psycopg.sql.Identifier(cls._scratch)))
        maint.close()
        cls._maint_dsn = dsn
        cls.dsn = conninfo.make_conninfo(dsn, dbname=cls._scratch)

    @classmethod
    def tearDownClass(cls):
        import psycopg

        maint = psycopg.connect(cls._maint_dsn, connect_timeout=5,
                                autocommit=True)
        maint.execute(
            "SELECT pg_terminate_backend(pid) FROM pg_stat_activity"
            " WHERE datname = %s", (cls._scratch,))
        drop = psycopg.sql.SQL("DROP DATABASE IF EXISTS {}")
        maint.execute(drop.format(psycopg.sql.Identifier(cls._scratch)))
        maint.close()

    def _fresh(self):
        import psycopg

        from gameright.signal.journal_postgres import PostgresJournal

        conn = psycopg.connect(self.dsn, autocommit=True)
        conn.execute(
            "DROP TABLE IF EXISTS events, standing_workers,"
            " standing_items, standing_desks, standing_triggers,"
            " standing_kinds, standing_samples,"
            " standing_figure_hits, standing_gpu, journal_census,"
            " standing_prime, viewer_samples CASCADE")
        conn.close()
        return PostgresJournal(self.dsn)

    def test_the_patch_removes_the_finished_over_postgres(self):
        journal = self._fresh()
        tmp = tempfile.TemporaryDirectory()
        tokens = TokenStore(Path(tmp.name) / "tokens.json")
        tokens.issue("reader")
        server = ThreadingHTTPServer(
            ("127.0.0.1", 0), make_handler(journal, tokens, "hook-secret"))
        port = server.server_address[1]
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            journal.append(event(
                "p1", "worker.started", NOW - 120, worker="w1",
                sub_contact="GameRight desk",
                refs={"issue_ref": "GameRight#1696"},
                summary="worker started", line="On the rows"))

            def get(path):
                with urllib.request.urlopen(
                        f"http://127.0.0.1:{port}{path}", timeout=30) as r:
                    return json.loads(r.read())

            held = get("/state?initial=1")["state"]
            self.assertEqual(set(held["workers"]),
                             {"GameRight desk|w1"})
            journal.append(event(
                "p2", "worker.finished", NOW - 60, worker="w1",
                sub_contact="GameRight desk",
                refs={"issue_ref": "GameRight#1696"},
                summary="worker finished"))
            patch = get("/state?from_seq=1")
            self.assertTrue(patch["patch"])
            self.assertEqual(patch["removals"], {
                "workers": ["GameRight desk|w1"],
                "items": ["GameRight#1696"],
            })
            held = apply_patch_answer(held, patch)
            self.assertEqual(held, get("/state")["state"])
            self.assertEqual(held["counts"]["workers"], 0)
        finally:
            server.shutdown()
            journal.close()
            tmp.cleanup()


class AutomaticPresenceRouteTests(unittest.TestCase):
    """GR #1323: presence is automatic at the endpoint, and
    the view scope is opt-in configuration the state form
    carries — never a filter on the record.

    The specimen desk is a publisher the deployment never
    provisioned: it holds a token and publishes a worker
    event naming no desk. Its worker stands on the board
    under the publisher's own name, with no desk
    declaration anywhere in the path."""

    def setUp(self):
        self._tmpdir = tempfile.TemporaryDirectory()
        self.tmp_path = Path(self._tmpdir.name)
        self.journal = SqliteJournal(self.tmp_path / "journal.db")
        self.tokens = TokenStore(self.tmp_path / "tokens.json")
        self.grok_token = self.tokens.issue("grok")
        self.server = ThreadingHTTPServer(
            ("127.0.0.1", 0),
            make_handler(self.journal, self.tokens, "hook-secret",
                         view_scope=("GameRight desk",)))
        self.port = self.server.server_address[1]
        threading.Thread(target=self.server.serve_forever,
                         daemon=True).start()
        self.journal.append(event(
            "s1", "worker.started", NOW - 120, worker="w1",
            sub_contact="GameRight desk",
            refs={"issue_ref": "GameRight#1323"},
            summary="worker started", line="Wiring automatic presence"))

    def tearDown(self):
        self.server.shutdown()
        self.journal.close()
        self._tmpdir.cleanup()

    def get(self, path):
        with urllib.request.urlopen(
                f"http://127.0.0.1:{self.port}{path}", timeout=30) as r:
            return r.status, json.loads(r.read())

    def post_event(self, body, token):
        request = urllib.request.Request(
            f"http://127.0.0.1:{self.port}/events",
            data=json.dumps(body).encode("utf-8"),
            headers={"Authorization": f"Bearer {token}",
                     "Content-Type": "application/json"},
            method="POST")
        with urllib.request.urlopen(request, timeout=30) as r:
            return r.status, json.loads(r.read())

    def test_a_deskless_worker_event_stands_under_its_publisher(self):
        status, _ = self.post_event({
            "type": "worker.started",
            "source_key": "grok:w1:started",
            "occurred_at": NOW - 60,
            "worker": "grok-w1",
            "summary": "Worker grok-w1 started",
        }, self.grok_token)
        self.assertEqual(status, 202)
        _, data = self.get("/state")
        state = data["state"]
        self.assertIn("grok", state["desks"])
        worker = state["workers"]["grok|grok-w1"]
        self.assertTrue(worker["open"])
        # The desk set (GR #1436): the declared population,
        # plus the two desks standing on their workers'
        # lifecycles in this journal — the setUp's
        # "GameRight desk" and this publisher's "grok".
        self.assertEqual(state["counts"]["desks"],
                         len(statefold.HOUSE_DESKS) + 2)
        self.assertEqual(state["counts"]["workers"], 2)

    def test_a_stated_desk_is_kept_over_the_publishers_name(self):
        status, _ = self.post_event({
            "type": "worker.started",
            "source_key": "grok:w2:started",
            "occurred_at": NOW - 60,
            "worker": "grok-w2",
            "sub_contact": "Isekai",
            "summary": "Worker grok-w2 started",
        }, self.grok_token)
        self.assertEqual(status, 202)
        _, data = self.get("/state")
        self.assertIn("Isekai", data["state"]["desks"])
        self.assertIn("Isekai|grok-w2", data["state"]["workers"])

    def test_the_view_scope_rides_the_answer_and_filters_nothing(self):
        _, data = self.get("/state")
        self.assertEqual(data["view_scope"], ["GameRight desk"])
        # The record is served whole: the scope is the
        # viewer's to honor, never the server's filter.
        self.assertIn("GameRight desk", data["state"]["desks"])
        _, initial = self.get("/state?initial=1")
        self.assertEqual(initial["view_scope"], ["GameRight desk"])


if __name__ == "__main__":
    unittest.main()
