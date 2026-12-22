"""The serve's domain mode (GR #1769): where a deployment
declares the settled domain layer, the publish endpoint
stands on the domain tables — the webhook intake writes
through the domain write side, the token publications
route to the domain writers by type with every unmapped
type named in the answer, /state answers the read layer's
prepared document, and the journal is never written.

Two proof forms stand here, in the neighbourhood's
standing shapes: the routing's dispositions over a stub
writer (no database — the routing is a pure function of
the publication's type), and the end-to-end form over a
real Postgres server in the domain suites' DSN-gated
form, where the handler answers over HTTP against a
scratch database the run creates and drops.
"""

from __future__ import annotations

import os
import unittest

from gameright.signal import publish

DSN_ENV = "GAMERIGHT_TEST_POSTGRES_DSN"


class _StubWriter:
    """Records the domain writer calls a routing makes."""

    def __init__(self):
        self.calls: list[tuple] = []

    def worker_event(self, event):
        self.calls.append(("worker_event", event.get("type")))
        return ["worker.stubbed"]

    def resource_transition(self, queue, record, kind, reason=""):
        self.calls.append(("resource_transition", queue, kind))
        return ["resource.stubbed"]

    def trigger_firing(self, name, outcome, detail=""):
        self.calls.append(("trigger_firing", name, outcome))
        return ["trigger.stubbed"]

    def github_webhook(self, event_name, payload, config=None):
        self.calls.append(("github_webhook", event_name))
        return ["github.stubbed"]


def _bare_serve(writer) -> publish.DomainServe:
    serve = object.__new__(publish.DomainServe)
    import threading

    serve._write_lock = threading.Lock()
    serve._writer = writer
    return serve


class RouteEventTests(unittest.TestCase):
    """The publication routing's dispositions, by type."""

    def setUp(self):
        self.writer = _StubWriter()
        self.serve = _bare_serve(self.writer)

    def test_worker_lifecycle_lands_through_worker_event(self):
        writes, unmapped = self.serve.route_event(
            {"type": "worker.started", "worker": "seat-1", "refs": {}})
        self.assertEqual(writes, ["worker.stubbed"])
        self.assertEqual(unmapped, [])
        self.assertEqual(self.writer.calls,
                         [("worker_event", "worker.started")])

    def test_heartbeat_missed_takes_the_death_turn(self):
        writes, unmapped = self.serve.route_event(
            {"type": "worker.heartbeat_missed", "worker": "seat-1",
             "refs": {}})
        self.assertEqual(writes, ["worker.stubbed"])
        self.assertEqual(self.writer.calls,
                         [("worker_event", "worker.died")])

    def test_journal_only_worker_data_is_named_unmapped(self):
        for etype in ("worker.screen", "worker.activity"):
            writes, unmapped = self.serve.route_event(
                {"type": etype, "worker": "seat-1", "refs": {}})
            self.assertEqual(writes, [])
            self.assertEqual(unmapped, [etype])
        self.assertEqual(self.writer.calls, [])

    def test_gpu_job_movements_land_on_the_resource_queue(self):
        event = {
            "type": "gpu.job_failed", "occurred_at": 1_700_000_000.0,
            "refs": {"job": {"id": "j1", "kind": "mesh",
                             "issue": "DepthDriver#1013",
                             "created_at": "2026-12-22T00:00:00Z",
                             "feeder_entry": "feeder-1"}},
        }
        writes, unmapped = self.serve.route_event(event)
        self.assertEqual(writes, ["resource.stubbed"])
        self.assertEqual(unmapped, [])
        self.assertEqual(self.writer.calls,
                         [("resource_transition", "gpu", "failed")])

    def test_gpu_channel_derivations_are_named_unmapped(self):
        for etype in ("gpu.tenant_idle", "gpu.tenant_verification_only",
                      "gpu.chain_stalled"):
            writes, unmapped = self.serve.route_event(
                {"type": etype, "refs": {}})
            self.assertEqual(writes, [])
            self.assertEqual(unmapped, [etype])

    def test_trigger_fired_lands_through_trigger_firing(self):
        writes, unmapped = self.serve.route_event(
            {"type": "trigger.fired",
             "refs": {"trigger": "queue-poller", "outcome": "failed",
                      "detail": "the read refused"}})
        self.assertEqual(writes, ["trigger.stubbed"])
        self.assertEqual(self.writer.calls,
                         [("trigger_firing", "queue-poller", "failed")])

    def test_an_unknown_type_is_named_never_dropped(self):
        writes, unmapped = self.serve.route_event(
            {"type": "staffing.wake", "refs": {}})
        self.assertEqual(writes, [])
        self.assertEqual(unmapped, ["staffing.wake"])


class _StubJournal:
    """The journal beside a domain serve: only its health
    is read by the domain branches under test."""

    def health(self):
        class _Health:
            events = 0
            chain_ok = True
            chain_verified_through = 0
            chain_verified_at = None
            chain_first_bad_seq = None
            store_state = "stub"
            store_detail = ""

        return _Health()

    def count(self):
        return 0


class DomainServePostgresTests(unittest.TestCase):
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
        from gameright.signal.tokens import TokenStore

        self.db = psycopg.connect(self.dsn)
        self.db.execute("DROP SCHEMA public CASCADE")
        self.db.execute("CREATE SCHEMA public")
        self.db.commit()
        domainschema.apply_schema(self.db)
        domainread.apply_read_layer(self.db)

        self.domain = publish.DomainServe(self.dsn)
        self._tmp = tempfile.TemporaryDirectory()
        tokens = TokenStore(os.path.join(self._tmp.name, "tokens.json"))
        self.token = tokens.issue("gameright")
        handler = publish.make_handler(
            _StubJournal(), tokens, "test-secret",
            AdapterConfig(), domain=self.domain)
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
        return {"Authorization": f"Bearer {self.token}",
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
        status, answer = self._request("GET", "/state")
        self.assertEqual(status, 200)
        workers = answer["state"]["workers"]
        self.assertEqual([w["name"] for w in workers],
                         ["GameRight", "seat-1"])
        self.assertIn("generation", answer["presentation"])

    def test_an_unmapped_publication_is_named_and_writes_nothing(self):
        status, answer = self._request("POST", "/events", {
            "type": "worker.screen", "source_key": "t:2",
            "worker": "seat-1", "refs": {"screen": "text"},
        }, self._auth())
        self.assertEqual(status, 202)
        self.assertEqual(answer["writes"], [])
        self.assertEqual(answer["unmapped"], ["worker.screen"])
        count = self.db.execute("SELECT count(*) FROM workers").fetchone()[0]
        self.assertEqual(count, 0)

    def test_the_webhook_writes_through_the_domain_side(self):
        import hashlib
        import hmac as hmac_module

        payload = {
            "action": "opened",
            "issue": {"number": 1769, "title": "Cutover",
                      "state": "open", "labels": [], "milestone": None,
                      "user": {"login": "ViraXVespa"}},
            "repository": {"full_name": "ViraXVespa/GameRight"},
            "sender": {"login": "ViraXVespa"},
        }
        raw = self._json.dumps(payload).encode("utf-8")
        signature = "sha256=" + hmac_module.new(
            b"test-secret", raw, hashlib.sha256).hexdigest()
        status, answer = self._request("POST", "/webhooks/github", None, {})
        self.assertEqual(status, 401)  # no signature, no read
        import urllib.request

        request = urllib.request.Request(
            f"http://127.0.0.1:{self.port}/webhooks/github", data=raw,
            headers={"X-Hub-Signature-256": signature,
                     "X-GitHub-Event": "issues",
                     "Content-Type": "application/json"}, method="POST")
        with urllib.request.urlopen(request, timeout=10) as response:
            answer = self._json.loads(response.read().decode("utf-8"))
            self.assertEqual(response.status, 200)
        self.assertTrue(answer["writes"])
        row = self.db.execute(
            "SELECT title FROM issues WHERE number = 1769").fetchone()
        self.assertEqual(row[0], "Cutover")

    def test_trigger_firing_follows_the_receipts_rule(self):
        writer = self.domain._writer
        self.assertEqual(
            writer.trigger_firing("queue-poller", "delivered"),
            ["trigger.stamped"])
        self.assertEqual(
            self.db.execute(
                "SELECT count(*) FROM trigger_fires").fetchone()[0], 0)
        stamp = self.db.execute(
            "SELECT last_success_at FROM triggers"
            " WHERE name = 'queue-poller'").fetchone()[0]
        self.assertIsNotNone(stamp)
        self.assertEqual(
            writer.trigger_firing("queue-poller", "failed", "the read refused"),
            ["trigger.fire_recorded"])
        self.assertEqual(
            self.db.execute(
                "SELECT count(*) FROM trigger_fires").fetchone()[0], 1)
        self.assertEqual(
            writer.trigger_firing("queue-poller", "mystery"),
            ["trigger.fire_recorded"])

    def test_the_feed_refuses_with_the_retirement_named(self):
        status, answer = self._request("GET", "/feed")
        self.assertEqual(status, 410)
        self.assertIn("retired journal layer", answer["error"])

    def test_the_health_answer_carries_the_domain_standing(self):
        status, answer = self._request("GET", "/health")
        self.assertEqual(status, 200)
        self.assertEqual(answer["domain"]["tables_standing"], 6)
        self.assertIsNotNone(answer["domain"]["presentation_generation"])


if __name__ == "__main__":
    unittest.main()
