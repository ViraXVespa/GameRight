"""The domain serve (GR #1769; the separate composition
is GR #1813's cure): where a deployment declares the
settled domain layer, the domain serve stands on the
domain tables — the webhook intake writes through the
domain write side, the token publications route to the
domain writers by type with every unmapped type named in
the answer, /state answers the read layer's prepared
document, and no journal stands in its process.

Three proof forms stand here, in the neighbourhood's
standing shapes: the routing's dispositions over a stub
writer (no database — the routing is a pure function of
the publication's type); the end-to-end form over a
real Postgres server in the domain suites' DSN-gated
form, where the domain handler answers over HTTP against
a scratch database the run creates and drops; and the
composed form (GR #1813), where ``serve_domain`` itself
stands against the cutover window's post-archive
database — the domain layer in public, the old layer
archived in its own schema — and stands unchanged when
the archive is dropped mid-flight, the behavioural proof
that no part of the old system stands in its process.
The journal serve's composed stand-up stands proved in
its own class below, in its unchanged form.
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

    def test_the_refresher_thread_survives_a_dropped_panel_and_a_dead_ear(self):
        # GR #1891: the serve's refresher loop survives
        # its cycles. A panel dropped under the standing
        # ear (the read layer's re-application window)
        # defers a cycle and the retry recomposes whole
        # when the panel stands again; the ear's own
        # connection killed under it, the loop re-stands
        # and its stand's refresh closes the window —
        # a write whose notice no ear heard still lands
        # in the composed state. The frozen census stood
        # on this thread dying silently at its first
        # error while the serve answered on.
        import threading
        import time

        import psycopg

        from gameright.signal import domainread

        # The watching connection stands in autocommit:
        # each poll reads the record as it stands now,
        # never a snapshot the first poll froze.
        watch = psycopg.connect(self.dsn, autocommit=True)
        self.addCleanup(watch.close)

        def await_state(names, deadline=20.0):
            end = time.monotonic() + deadline
            while time.monotonic() < end:
                drawn = domainread.read_state(watch)
                standing = [w["name"]
                            for w in drawn["state"]["workers"]]
                if all(name in standing for name in names):
                    return drawn
                time.sleep(0.25)
            self.fail(f"the composed state never carried {names}")

        def await_record(predicate, deadline=20.0):
            end = time.monotonic() + deadline
            while time.monotonic() < end:
                rows = watch.execute(
                    "SELECT keys, form FROM presentation_refreshes"
                    " ORDER BY generation DESC LIMIT 5").fetchall()
                if any(predicate(keys, form) for keys, form in rows):
                    return
                time.sleep(0.25)
            self.fail("the refresh record never stood as awaited")

        desk = self.db.execute(
            "INSERT INTO workers (name, kind)"
            " VALUES ('GameRight', 'desk') RETURNING id").fetchone()[0]
        self.db.commit()
        stop = threading.Event()
        self.domain.start_refresher(stop)
        try:
            # The stand's own refresh: its record names
            # the stand among its keys.
            await_record(lambda keys, form: "restand" in keys)
            self.db.execute(
                "INSERT INTO workers (name, kind, parent_id)"
                " VALUES ('gr-loop-seat', 'seat', %s)", (desk,))
            self.db.commit()
            await_state(["gr-loop-seat"])
            # The panel drops under the standing ear:
            # a cycle defers, its record naming the form.
            self.db.execute(
                "DROP MATERIALIZED VIEW presentation_workers")
            self.db.commit()
            self.db.execute(
                "INSERT INTO workers (name, kind, parent_id)"
                " VALUES ('gr-loop-seat-2', 'seat', %s)", (desk,))
            self.db.commit()
            await_record(lambda keys, form: form == "deferred")
            # The re-application stands the panel again;
            # the standing keys' retry recomposes whole.
            domainread.apply_read_layer(self.db)
            await_state(["gr-loop-seat-2"])
            # The ear's connection dies under the loop:
            # it re-stands, and the write that lands in
            # the window still reaches the composed state.
            gen0 = watch.execute(
                "SELECT max(generation) FROM presentation_refreshes"
            ).fetchone()[0]
            # Every backend on this database but the
            # test's own two: the ear's among them, and
            # the serve's write connection beside it —
            # no serve write stands past this point, and
            # the ear is the death under proof.
            own = [
                self.db.execute(
                    "SELECT pg_backend_pid()").fetchone()[0],
                watch.execute(
                    "SELECT pg_backend_pid()").fetchone()[0],
            ]
            victims = watch.execute(
                "SELECT pid FROM pg_stat_activity"
                " WHERE datname = current_database()"
                " AND pid <> ALL(%s)", (own,)).fetchall()
            self.assertTrue(victims)
            for (victim,) in victims:
                watch.execute("SELECT pg_terminate_backend(%s)",
                              (victim,))
            self.db.execute(
                "INSERT INTO workers (name, kind, parent_id)"
                " VALUES ('gr-loop-seat-3', 'seat', %s)", (desk,))
            self.db.commit()
            await_state(["gr-loop-seat-3"])
            # The re-stand's own refresh stands in the
            # record past the generation the kill left.
            rows = watch.execute(
                "SELECT generation, keys FROM presentation_refreshes"
                " WHERE generation > %s ORDER BY generation",
                (gen0,)).fetchall()
            self.assertTrue(
                any("restand" in keys for _gen, keys in rows),
                "no re-stand refresh followed the ear's death")
        finally:
            stop.set()

    def test_the_domain_answers_carry_no_journal_head_field(self):
        # GR #1837 (census D3): "latest" is the journal
        # envelope's head-seq field; the domain answers
        # carry no seq for it to hold, and the field does
        # not stand in them as a standing null.
        status, answer = self._request("GET", "/state")
        self.assertEqual(status, 200)
        self.assertNotIn("latest", answer)
        status, answer = self._request(
            "GET", "/claims", headers=self._auth())
        self.assertEqual(status, 200)
        self.assertNotIn("latest", answer)

    def test_pr_verdict_refuses_the_journal_forms_issue_parameter(self):
        # GR #1837 (census D5): issue= names the journal
        # form's issue walk, which does not stand in this
        # composition; the route refuses it in plain words
        # rather than accepting it unused.
        status, answer = self._request(
            "GET", "/pr-verdict?repo=ViraXVespa/GameRight&pr=1&issue=2")
        self.assertEqual(status, 400)
        self.assertIn("does not stand here", answer["error"])

    def test_the_state_answer_carries_the_samples_series(self):
        # The monitors' serving (GR #1818, the truth
        # pass): a state read notes its sample in the
        # standing figures — the open, parented workers
        # and their desks, not the workers table's whole
        # extents — and the answer carries the series
        # read from the samples table beside the
        # document, so the next read's series holds the
        # first read's point.
        import psycopg

        from gameright.signal import domainread

        conn = psycopg.connect(self.dsn)
        refresher = domainread.PresentationRefresher(conn)
        refresher.listen()
        self.addCleanup(conn.close)
        status, answer = self._request("POST", "/events", {
            "type": "worker.started", "source_key": "t:series",
            "worker": "seat-1", "sub_contact": "GameRight",
            "occurred_at": 1_700_000_000.0,
            "refs": {"parent": "GameRight", "issue_ref": "GameRight#1769"},
            "door": "signal.system", "label": "GameRight#1769",
        }, self._auth())
        self.assertEqual(status, 202)
        record = None
        for _ in range(50):
            refresher.poll(timeout=0.2)
            record = refresher.refresh_pending()
            if record is not None:
                break
        self.assertIsNotNone(record)
        status, answer = self._request("GET", "/state")
        self.assertEqual(status, 200)
        self.assertIn("series", answer)
        rows = self.db.execute(
            "SELECT desks, workers FROM samples").fetchall()
        self.assertEqual(rows, [(1, 1)])
        status, answer = self._request("GET", "/state")
        self.assertEqual(status, 200)
        pts = answer["series"]["pts"]
        self.assertEqual(len(pts), 1)
        self.assertEqual(pts[0]["desks"], 1)
        self.assertEqual(pts[0]["workers"], 1)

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


def _free_port() -> int:
    import socket

    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    return port


class _Http:
    """Small HTTP hands for the composed classes, over a
    base URL (the composed serves bind a real port)."""

    def __init__(self, base: str, token: str | None = None):
        import json

        self._base = base
        self._token = token
        self._json = json

    def call(self, method, path, body=None):
        import urllib.error
        import urllib.request

        data = None
        headers = {}
        if body is not None:
            data = self._json.dumps(body).encode("utf-8")
            headers["Content-Type"] = "application/json"
        if self._token:
            headers["Authorization"] = f"Bearer {self._token}"
        request = urllib.request.Request(
            self._base + path, data=data, headers=headers,
            method=method)
        try:
            with urllib.request.urlopen(request, timeout=10) as response:
                return response.status, self._json.loads(
                    response.read().decode("utf-8"))
        except urllib.error.HTTPError as err:
            return err.code, self._json.loads(err.read().decode("utf-8"))

    def wait_for_health(self):
        """Poll /health until the serve answers 200, and
        return that answer."""
        import time

        deadline = time.time() + 30
        while time.time() < deadline:
            try:
                status, answer = self.call("GET", "/health")
                if status == 200:
                    return answer
            except Exception:
                pass
            time.sleep(0.2)
        raise AssertionError("the serve did not answer /health in 30s")


class ComposedDomainServePostgresTests(unittest.TestCase):
    """GR #1813's composed specimen: ``serve_domain``
    standing against the cutover window's post-archive
    database — a journal stood and archived into
    ``retired_journal`` in the cutover script's form, the
    domain layer applied in public beside it — serving
    /state from the read layer's prepared document and
    /health from the domain standing alone, and standing
    unchanged when the archive schema is dropped
    mid-flight: the behavioural proof that no part of the
    old system stands in its process. DSN-gated like the
    class above. The serve runs in a daemon thread (the
    composed function serves forever, as it should); the
    scratch database's teardown terminates its backends.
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

        cls._scratch = f"gr_serve_composed_{uuid.uuid4().hex[:12]}"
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

    def test_the_domain_serve_stands_with_no_old_system_in_its_process(self):
        import tempfile
        import threading
        import time

        import psycopg

        from gameright.signal import domainread, domainschema
        from gameright.signal.envelope import make_event
        from gameright.signal.journal_postgres import PostgresJournal
        from gameright.signal.tokens import TokenStore

        db = psycopg.connect(self.dsn)
        self.addCleanup(db.close)
        db.execute("DROP SCHEMA public CASCADE")
        db.execute("CREATE SCHEMA public")
        db.commit()

        # The old layer stands, in its own form: a journal
        # opened on the database, two events appended, the
        # projection stood over them by the open itself.
        journal = PostgresJournal(self.dsn)
        for n in (1, 2):
            journal.append(make_event(
                "worker.started",
                occurred_at=1_700_000_000.0 + n,
                observed_at=1_700_000_000.0 + n,
                provenance="reported",
                source_key=f"composed:{n}",
                source_record={"n": n},
                ingress="endpoint",
                sub_contact="GameRight",
                worker=f"old-seat-{n}",
                summary=f"Worker old-seat-{n} started."))
        journal.close()

        # The archive move, in the cutover script's form:
        # every public table the domain schema does not own
        # moves to retired_journal. No domain table stands
        # yet, so every public table moves.
        db.execute("CREATE SCHEMA retired_journal")
        rows = db.execute(
            "SELECT table_name FROM information_schema.tables"
            " WHERE table_schema = 'public'"
            " AND table_type = 'BASE TABLE'").fetchall()
        self.assertTrue(rows)
        for (name,) in rows:
            db.execute(
                f'ALTER TABLE public."{name}" SET SCHEMA retired_journal')
        db.commit()
        self.assertEqual(
            db.execute(
                "SELECT count(*) FROM retired_journal.events"
            ).fetchone()[0], 2)

        # The domain layer stands in public, beside the
        # archive — the state the window's restart faces.
        domainschema.apply_schema(db)
        domainread.apply_read_layer(db)

        # The domain serve stands, as its own composition.
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        tokens_path = os.path.join(tmp.name, "tokens.json")
        token = TokenStore(tokens_path).issue("gameright")
        port = _free_port()
        thread = threading.Thread(
            target=publish.serve_domain,
            args=(self.dsn, tokens_path, "test-secret",
                  "127.0.0.1", port),
            daemon=True, name="composed-domain-serve")
        thread.start()
        http = _Http(f"http://127.0.0.1:{port}", token)

        # /health answers the domain standing alone: no
        # journal field stands in the answer, because no
        # journal stands in the process to state one.
        answer = http.wait_for_health()
        self.assertEqual(set(answer), {"domain"})
        self.assertEqual(answer["domain"]["tables_standing"], 6)
        self.assertIsNotNone(answer["domain"]["presentation_generation"])

        # A publication lands through the domain writers,
        # and the serve's own refresher carries it into
        # the prepared state /state answers from.
        status, answer = http.call("POST", "/events", {
            "type": "worker.started", "source_key": "composed:live:1",
            "worker": "seat-1", "sub_contact": "GameRight",
            "occurred_at": 1_700_000_100.0,
            "refs": {"parent": "GameRight",
                     "issue_ref": "GameRight#1813"},
            "door": "signal.system", "label": "GameRight#1813",
        })
        self.assertEqual(status, 202)
        self.assertIn("worker.opened", answer["writes"])
        workers: list = []
        deadline = time.time() + 30
        while time.time() < deadline:
            status, answer = http.call("GET", "/state")
            self.assertEqual(status, 200)
            workers = [w["name"] for w in answer["state"]["workers"]]
            if "seat-1" in workers:
                break
            time.sleep(0.5)
        self.assertIn("seat-1", workers)
        self.assertIn("GameRight", workers)

        # The archive stands untouched by the serve, and
        # no journal table stands in public: no journal
        # was opened, so nothing re-stood the old layer
        # over the read layer's names — or anywhere.
        self.assertEqual(
            db.execute(
                "SELECT count(*) FROM retired_journal.events"
            ).fetchone()[0], 2)
        self.assertEqual(
            db.execute(
                "SELECT count(*) FROM information_schema.tables"
                " WHERE table_schema = 'public'"
                " AND table_name IN ('events', 'standing_workers',"
                " 'standing_triggers', 'standing_flag_stops')"
                " AND table_type = 'BASE TABLE'").fetchone()[0], 0)

        # The archive drops mid-flight, and the serve
        # stands unchanged: /state still answers from the
        # prepared document, /health from the domain
        # standing. A process holding the old system would
        # feel the loss; this one never held it.
        db.execute("DROP SCHEMA retired_journal CASCADE")
        db.commit()
        status, answer = http.call("GET", "/state")
        self.assertEqual(status, 200)
        self.assertIn(
            "seat-1", [w["name"] for w in answer["state"]["workers"]])
        status, answer = http.call("GET", "/health")
        self.assertEqual(status, 200)
        self.assertEqual(set(answer), {"domain"})


class ComposedJournalServeTests(unittest.TestCase):
    """The journal serve's composed stand-up, in its
    unchanged form (GR #1813's second acceptance leg):
    ``serve()`` over a journal in a temp dir opens it and
    serves the journal form — the health answer carries
    the journal's fields, a publication appends, the feed
    and the state fold read it back. No Postgres stands
    for this proof: the JSONL backend carries it."""

    def test_the_journal_serve_stands_as_it_always_has(self):
        import tempfile
        import threading
        import time

        from gameright.signal.tokens import TokenStore

        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        journal_path = os.path.join(tmp.name, "journal.jsonl")
        tokens_path = os.path.join(tmp.name, "tokens.json")
        token = TokenStore(tokens_path).issue("gameright")
        port = _free_port()
        thread = threading.Thread(
            target=publish.serve,
            args=(journal_path, tokens_path, "test-secret",
                  "127.0.0.1", port),
            daemon=True, name="composed-journal-serve")
        thread.start()
        http = _Http(f"http://127.0.0.1:{port}", token)

        answer = http.wait_for_health()
        self.assertIn("events", answer)
        self.assertIn("chain_ok", answer)
        self.assertNotIn("domain", answer)

        status, answer = http.call("POST", "/events", {
            "type": "worker.started", "source_key": "composed:journal:1",
            "worker": "seat-1", "sub_contact": "GameRight",
            "occurred_at": time.time(),
            "refs": {"issue_ref": "GameRight#1813"},
            "summary": "Worker seat-1 started.",
        })
        self.assertEqual(status, 202)
        self.assertTrue(answer["inserted"])

        status, answer = http.call("GET", "/feed")
        self.assertEqual(status, 200)
        self.assertEqual(len(answer["events"]), 1)
        self.assertEqual(answer["journalTotal"], 1)

        status, answer = http.call("GET", "/state")
        self.assertEqual(status, 200)
        self.assertIn("state", answer)


class _FakeDocumentFetcher:
    """The push trigger's read seam, standing in the
    platform's place: the documents it holds, by path;
    a path it does not hold is the platform's positive
    absence; a path in ``refusing`` fails the read."""

    def __init__(self, documents=None, refusing=()):
        self.documents = documents or {}
        self.refusing = set(refusing)
        self.reads: list[str] = []

    def fetch_document(self, repo, path):
        self.reads.append(path)
        if path in self.refusing:
            raise RuntimeError("the read was refused")
        return self.documents.get(path)


def _push_payload(*, ref="refs/heads/main", commits=()):
    return {
        "ref": ref,
        "repository": {"full_name": "ViraXVespa/GameRight",
                       "default_branch": "main"},
        "commits": list(commits),
    }


@unittest.skipUnless(os.environ.get(DSN_ENV),
                     f"{DSN_ENV} is not set — no Postgres server "
                     "stands for this proof")
class PushTriggerPostgresTests(unittest.TestCase):
    """The documents' standing trigger (GR #1883): a
    push delivery moving a design document lands its
    new form in the delivery's own write, the serve
    reading exactly the moved documents through the
    fetcher seam; a push to another ref, or moving no
    design document, writes nothing; a read that
    cannot answer refuses the write whole."""

    @classmethod
    def setUpClass(cls):
        try:
            import psycopg
            from psycopg import conninfo
        except ImportError:
            raise unittest.SkipTest(
                "psycopg is not installed — the postgres extra "
                "is the cure")
        dsn = os.environ[DSN_ENV]
        try:
            maint = psycopg.connect(dsn, connect_timeout=5,
                                     autocommit=True)
        except Exception as exc:
            raise unittest.SkipTest(
                f"the named Postgres server does not answer: {exc}")
        import uuid

        cls._scratch = f"gr_push_test_{uuid.uuid4().hex[:12]}"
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

    def setUp(self):
        import psycopg

        from gameright.signal import domainread, domainschema
        from gameright.signal.githubadapter import AdapterConfig

        self.db = psycopg.connect(self.dsn)
        self.db.execute("DROP SCHEMA public CASCADE")
        self.db.execute("CREATE SCHEMA public")
        self.db.commit()
        domainschema.apply_schema(self.db)
        domainread.apply_read_layer(self.db)
        self.config = AdapterConfig()
        self.domain = publish.DomainServe(self.dsn)

    def tearDown(self):
        self.db.close()

    def _documents(self):
        return self.db.execute(
            "SELECT path, body, sha FROM standing_status_documents"
            " ORDER BY path").fetchall()

    def test_a_push_lands_the_moved_documents_new_form(self):
        self.domain.document_fetcher = _FakeDocumentFetcher({
            "design/roadmap.yaml": {"body": "milestones: [one]\n",
                                    "sha": "newsha"}})
        writes = self.domain.write_webhook("push", _push_payload(
            commits=[{"added": [], "modified": ["design/roadmap.yaml",
                                                 "src/x.py"],
                      "removed": []}]), self.config)
        self.assertEqual(writes, ["document.upsert"])
        rows = self._documents()
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0][0], "design/roadmap.yaml")
        self.assertEqual(rows[0][1], "milestones: [one]\n")
        self.assertEqual(rows[0][2], "newsha")
        # Exactly the moved design document was read —
        # no other path, no other repo surface.
        self.assertEqual(self.domain.document_fetcher.reads,
                         ["design/roadmap.yaml"])

    def test_a_push_to_another_ref_writes_nothing(self):
        self.domain.document_fetcher = _FakeDocumentFetcher({
            "design/roadmap.yaml": {"body": "x", "sha": "s"}})
        writes = self.domain.write_webhook("push", _push_payload(
            ref="refs/heads/seat/some-branch",
            commits=[{"modified": ["design/roadmap.yaml"]}]), self.config)
        self.assertEqual(writes, [])
        self.assertEqual(self._documents(), [])
        self.assertEqual(self.domain.document_fetcher.reads, [])

    def test_a_removed_document_leaves_the_table(self):
        self.domain.document_fetcher = _FakeDocumentFetcher({
            "design/routes.yaml": {"body": "doors: {}\n", "sha": "r1"}})
        self.domain.write_webhook("push", _push_payload(
            commits=[{"added": ["design/routes.yaml"]}]), self.config)
        self.assertEqual(len(self._documents()), 1)
        writes = self.domain.write_webhook("push", _push_payload(
            commits=[{"removed": ["design/routes.yaml"]}]), self.config)
        self.assertEqual(writes, ["document.removed"])
        self.assertEqual(self._documents(), [])

    def test_an_unreadable_document_refuses_the_write_whole(self):
        self.domain.document_fetcher = _FakeDocumentFetcher(
            refusing={"design/roadmap.yaml"})
        with self.assertRaises(Exception):
            self.domain.write_webhook("push", _push_payload(
                commits=[{"modified": ["design/roadmap.yaml"]}]),
                self.config)
        self.assertEqual(self._documents(), [])

    def test_a_moved_document_handed_no_form_is_refused(self):
        """The writer's own guard, under the serve: a
        push whose payload carries no documents at all
        (the enrichment bypassed) refuses in plain
        words — a sha never lands without its body."""
        from gameright.signal.domainwrite import DomainWriter

        writer = DomainWriter(self.db)
        with self.assertRaises(ValueError):
            writer.github_webhook("push", _push_payload(
                commits=[{"modified": ["design/roadmap.yaml"]}]),
                config=self.config)
        self.db.rollback()
        self.assertEqual(self._documents(), [])


if __name__ == "__main__":
    unittest.main()
