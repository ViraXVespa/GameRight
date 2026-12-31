from __future__ import annotations
from domaininitkit import *  # noqa: F401,F403
import os
import unittest
from gameright.signal import domaininit  # noqa: E402
from domaininitkit import DOCUMENTS, DSN_ENV, FixtureFetcher, REPO
from test_domaininit_10 import FullRepullLockForm_part2


@unittest.skipUnless(os.environ.get(DSN_ENV),
                     f"{DSN_ENV} is not set — no Postgres server "
                     "stands for this proof")
class FullRepullLockFormTests(unittest.TestCase, FullRepullLockForm_part2):
    """The full re-pull's lock form (GR #1889): the
    re-pull completes against a live-shaped database —
    one standing populated, with the serve's own
    wake listener standing beside it and the state poll
    reading — and the read layer's application holds
    no lock across its statements, the shape whose
    absence deadlocked the desk's two runs against
    the live database. The class stands only where
    the DSN names a reachable server the run may
    create a scratch database on."""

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

        cls._scratch = f"gr_fullform_test_{uuid.uuid4().hex[:12]}"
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

        self.db = psycopg.connect(self.dsn)
        self.db.execute("DROP SCHEMA public CASCADE")
        self.db.execute("CREATE SCHEMA public")
        self.db.commit()

    def tearDown(self):
        self.db.close()

    def _stand_quiet(self):
        """A populated database with its read layer
        standing, before any reader stands beside it:
        the live database's shape at the moment the
        desk's re-pulls ran."""
        domaininit.initialize(self.db, REPO, FixtureFetcher())
        domaininit.apply_read_layer_or_refuse(self.db)

    def test_full_repull_completes_beside_standing_readers(self):
        import threading

        import psycopg

        from gameright.signal import domainread

        self._stand_quiet()
        stop = threading.Event()
        errors: list[BaseException] = []

        def listener() -> None:
            """The serve's own wake listener, in
            domain_serve_health's form since Step 6e
            (GR #2993): it holds the layer's ear and
            publishes the standing generation as the
            writes' notices land — the refresher's
            cycling form stood here until the
            composition retired."""
            from gameright.signal.publish.domain_serve import (
                DomainServe)

            class _Hub:
                def publish(self, generation):
                    pass

            serve = DomainServe(self.dsn)
            serve.wake_hub = _Hub()
            try:
                serve.start_wake_listener(stop)
                serve._refresher_thread.join(timeout=120)
            except BaseException as exc:  # the thread's
                # record is the test's to judge
                errors.append(exc)
            finally:
                serve.close()

        def poller() -> None:
            """The serve's state poll: the bindings
            answer, read at the asking, on a standing
            cadence — each read its own transaction, as
            a request's read is: the share stands for
            the read's duration and releases with it."""
            conn = psycopg.connect(self.dsn, autocommit=True)
            try:
                while not stop.is_set():
                    domainread.read_page_state(conn)
                    stop.wait(0.05)
            except BaseException as exc:
                errors.append(exc)
            finally:
                conn.close()

        threads = [threading.Thread(target=listener, daemon=True),
                   threading.Thread(target=poller, daemon=True)]
        for thread in threads:
            thread.start()
        try:
            manifest = domaininit.initialize(
                self.db, REPO, FixtureFetcher(), full=True)
            domaininit.apply_read_layer_or_refuse(self.db)
        finally:
            stop.set()
            for thread in threads:
                thread.join(timeout=30)
        self.assertEqual(manifest["act"], "full-repull")
        self.assertTrue(manifest["reconciliation"]["reconciled"])
        # No reader was stopped by hand, and none died
        # in the path: the listener and the poll stand
        # error-free at the end of the run.
        self.assertEqual(errors, [])
        for thread in threads:
            self.assertFalse(thread.is_alive())
        # The specimens' repo reads back whole: its
        # documents stand and its watermark stands.
        self.assertEqual(
            self.db.execute(
                "SELECT count(*) FROM repo_documents").fetchone()[0],
            len(DOCUMENTS))
        self.assertIsNotNone(domaininit.read_watermark(self.db, REPO))
        state = domainread.read_page_state(self.db)
        self.assertIn("issues", state["state"])
