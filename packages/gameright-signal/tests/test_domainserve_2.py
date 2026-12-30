from __future__ import annotations
from domainservekit import *  # noqa: F401,F403
import os
import unittest
from gameright.signal import publish
from domainservekit import DSN_ENV
from test_domainserve_3 import DomainServePostgres_part2
from test_domainserve_4 import DomainServePostgres_part3
from test_domainserve_7 import DomainServePostgres_part4
from test_domainserve_8 import DomainServePostgres_part5
from test_domainserve_next_texts import DomainServePostgres_part_next_texts
from test_domainserve_next_marks import DomainServePostgres_part_next_marks


class DomainServePostgresTests(unittest.TestCase, DomainServePostgres_part2, DomainServePostgres_part3, DomainServePostgres_part4, DomainServePostgres_part5, DomainServePostgres_part_next_texts, DomainServePostgres_part_next_marks):
    """The domain mode end to end over a real Postgres
    server, in the domain suites' standing form: the class
    stands only where ``GAMERIGHT_TEST_POSTGRES_DSN``
    names a reachable server the run may create a scratch
    database on; elsewhere it skips with the reason named.
    """

    @classmethod
    def setUpClass(cls):
        dsn = os.environ.get(DSN_ENV)
        if not dsn:
            raise unittest.SkipTest(
                f"{DSN_ENV} is not set — no Postgres server stands for this proof"
            )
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
        import uuid

        cls._scratch = f"gr_serve_test_{uuid.uuid4().hex[:12]}"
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
            " WHERE datname = %s",
            (cls._scratch,),
        )
        drop = psycopg.sql.SQL("DROP DATABASE IF EXISTS {}")
        maint.execute(drop.format(psycopg.sql.Identifier(cls._scratch)))
        maint.close()

    def setUp(self):
        import json
        import tempfile
        import threading
        from http.server import ThreadingHTTPServer

        import psycopg

        from gameright.signal import domainread, domainschema
        from gameright.signal.githubadapter import AdapterConfig
        from surfaceauthkit import registry

        self.db = psycopg.connect(self.dsn)
        self.db.execute("DROP SCHEMA public CASCADE")
        self.db.execute("CREATE SCHEMA public")
        self.db.commit()
        domainschema.apply_schema(self.db)
        domainread.apply_read_layer(self.db)
        # The layer's marks record stands, as the
        # derivation leaves it on a layer it has read
        # (GR #2580): the public read censors under
        # the record at read time (GR #2776), and a
        # layer carrying no record refuses the public
        # read by name — the marks specimens store
        # and strike their own records over this one.
        domainread.store_layer_marks(self.db, {
            "ViraXVespa/GameRight": False,
        }, read_at=1000.0)
        self.db.commit()

        self.domain = publish.DomainServe(self.dsn)
        self._tmp = tempfile.TemporaryDirectory()
        tokens, signed = registry(self._tmp.name)
        self.signed = signed["muse"]
        handler = publish.make_domain_handler(
            self.domain, tokens, "test-secret", AdapterConfig())
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
        self.port = self.server.server_address[1]
        self._thread = threading.Thread(target=self.server.serve_forever,
                                        daemon=True)
        self._thread.start()
        self._json = json

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.domain.close()
        self.db.close()
        self._tmp.cleanup()

    # -- small HTTP hands --

    def _request(self, method, path, body=None, headers=None):
        import urllib.request

        data = None
        if body is not None:
            data = self._json.dumps(body).encode("utf-8")
        request = urllib.request.Request(
            f"http://127.0.0.1:{self.port}{path}", data=data,
            headers=headers or {}, method=method)
        try:
            with urllib.request.urlopen(request, timeout=10) as response:
                return response.status, self._json.loads(
                    response.read().decode("utf-8"))
        except urllib.error.HTTPError as err:
            return err.code, self._json.loads(err.read().decode("utf-8"))

    def _auth(self):
        return {**self.signed,
                "Content-Type": "application/json"}

    # -- the mode's acts --

    def test_a_worker_publication_lands_and_the_state_reads_it(self):
        # The refresher stands listening before the write:
        # a notice reaches only the listeners standing when
        # it fires, as the serve's own thread stands.
        import psycopg

        from gameright.signal import domainread

        conn = psycopg.connect(self.dsn)
        refresher = domainread.PresentationRefresher(conn)
        refresher.listen()
        self.addCleanup(conn.close)
        status, answer = self._request("POST", "/events", {
            "type": "worker.started", "source_key": "t:1",
            "worker": "seat-1", "sub_contact": "GameRight",
            "occurred_at": 1_700_000_000.0,
            "refs": {"parent": "GameRight", "issue_ref": "GameRight#1769"},
            "door": "signal.system", "label": "GameRight#1769",
        }, self._auth())
        self.assertEqual(status, 202)
        self.assertIn("worker.opened", answer["writes"])
        self.assertEqual(answer["unmapped"], [])

        # The prepared state refreshes on the write's
        # notice, through the refresher standing above.
        record = None
        for _ in range(50):
            refresher.poll(timeout=0.2)
            record = refresher.refresh_pending()
            if record is not None:
                break
        self.assertIsNotNone(record)
        # The public leg reads the refresh's bindings
        # at the read (GR #2776): no composition stands
        # between the refresh and the public read — the
        # views the page binds are read as they stand.
        status, public = self._request("GET", "/state")
        self.assertEqual(status, 200)
        self.assertIsInstance(public["state"]["workers"], list)
        self.assertIsInstance(public["state"]["issues"], list)
        self.assertIsInstance(
            public["presentation"]["generation"], int)
        self.assertNotIn("wake_entries", public["state"])
        self.assertNotIn("keys", public["presentation"])
        self.assertEqual(
            [w["name"] for w in public["state"]["workers"]],
            ["GameRight", "seat-1"])
        status, answer = self._request(
            "GET", "/state", headers=self._auth())
        self.assertEqual(status, 200)
        workers = answer["state"]["workers"]
        self.assertEqual([w["name"] for w in workers],
                         ["GameRight", "seat-1"])
        self.assertIn("wake_entries", answer["state"])
        self.assertIn("generation", answer["presentation"])
