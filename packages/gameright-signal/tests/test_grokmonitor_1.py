"""GR #2340: the Grok Monitor runner's emissions leg,
over a real Postgres server — a runner built with the
deployment's emissions file polls it beside the
session store, and a wrapper's emitted started/finished
pair lands on the domain through the runner's cycle.
The first cycle is the intake's baseline: the pair is
emitted after it, and the next cycle lands it.
"""
from __future__ import annotations

import io
import os
import tempfile
import unittest
from pathlib import Path

from domainruntimekit import DSN_ENV
from grokdriverkit import PARENT, T0, write_session

WORKER = "gb-2340-specimen"


@unittest.skipUnless(os.environ.get(DSN_ENV),
                     f"{DSN_ENV} is not set — no Postgres server "
                     "stands for this proof")
class GrokMonitorEmissionsPostgresTests(unittest.TestCase):
    """The runner's emissions leg over a real Postgres
    server, in the domain suites' standing form."""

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

        cls._scratch = f"gr_grokmon_test_{uuid.uuid4().hex[:12]}"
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

        self.db = psycopg.connect(self.dsn)
        self.db.execute("DROP SCHEMA public CASCADE")
        self.db.execute("CREATE SCHEMA public")
        self.db.commit()
        domainschema.apply_schema(self.db)
        domainread.apply_read_layer(self.db)
        self._tmp = tempfile.TemporaryDirectory()
        self.store = Path(self._tmp.name) / "sessions"
        write_session(self.store, "Repo", PARENT, T0, updates=[])
        self.emissions = Path(self._tmp.name) / "emissions.jsonl"

    def tearDown(self):
        self.db.close()
        self._tmp.cleanup()

    def _emit(self, kind, **extra):
        from gameright.core import cli

        stream = io.StringIO()
        code = cli.main(
            ["signal", "emit", kind,
             "--worker", WORKER, "--issue", "GameRight#2340",
             "--desk", "Grok CLI",
             "--line", "a specimen emission",
             "--file", str(self.emissions), *extra],
            stream=stream, log_root=Path(self._tmp.name))
        self.assertEqual(code, 0, stream.getvalue())

    def _standing(self):
        row = self.db.execute(
            "SELECT standing FROM workers WHERE name = %s",
            (WORKER,)).fetchone()
        return row[0] if row else None

    def test_an_emitted_pair_lands_through_the_runner(self):
        from gameright.signal.grokmonitor import build_grok_runner

        runner = build_grok_runner(
            self.db, self.store, emissions_path=self.emissions,
            log=lambda *_: None)
        self.assertIsNotNone(runner.intake)
        runner.cycle()  # the baseline: store and file alike
        self.assertIsNone(self._standing())
        self._emit("started")
        self._emit("finished")
        runner.cycle()
        self.assertEqual(self._standing(), "finished")


if __name__ == "__main__":
    unittest.main()
