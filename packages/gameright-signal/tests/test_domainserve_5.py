from __future__ import annotations
from domainservekit import *  # noqa: F401,F403
import os
import unittest
from gameright.signal import publish
from domainservekit import DSN_ENV, _Http, _free_port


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
