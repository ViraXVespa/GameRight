from __future__ import annotations
from grokdriverconformancekit import *  # noqa: F401,F403
import os
import tempfile
import unittest
from pathlib import Path
from gameright.signal.grokdriver import GrokBuildDriver
from gameright.signal.surfaceadapter import adapter_for
from gameright.signal.surfacemonitor import SurfaceMonitor
from grokdriverkit import (  # noqa: E402
    CHILD, PARENT, T0, grok_iso, tool_call, write_meta, write_session,
)
from grokdriverconformancekit import DSN_ENV, RoutingSink, _StubServe, _domain_serve, _full_outcomes, conformance_verdict


@unittest.skipUnless(os.environ.get(DSN_ENV),
                     f"{DSN_ENV} is not set — no Postgres server "
                     "stands for this proof")
class GrokDriverConformancePostgresTests(unittest.TestCase):
    """The leg over a real Postgres server, in the
    domain suites' standing form."""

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

        cls._scratch = f"gr_conformance_test_{uuid.uuid4().hex[:12]}"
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
        self.tmp = tempfile.TemporaryDirectory()
        self.store = Path(self.tmp.name) / "sessions"
        self.parent_dir = write_session(
            self.store, "Repo", PARENT, T0, updates=[])

    def tearDown(self):
        self.db.close()
        self.tmp.cleanup()

    def _spawn_child(self):
        write_session(self.store, "Repo-7", CHILD, T0 + 61, updates=[
            tool_call("call-1", "run_terminal_command",
                      {"command": "git status --short"}, T0 + 62),
            tool_call("call-2", "read_file",
                      {"target_file": "docs/x.md"}, T0 + 63),
        ])
        return write_meta(
            self.parent_dir, CHILD,
            prompt="TASK: Fix the widget — a small cure\n\nThe brief.",
            started=T0 + 60, status="running", completed=None)

    def _run_both_paths(self, sink):
        """The Monitor path whole — baseline, spawn,
        completion — then the Adapter path over the
        same store, every derived event routed."""
        monitor = SurfaceMonitor(GrokBuildDriver(self.store),
                                 sink=sink)
        monitor.poll(T0 + 10)  # the baseline: silent
        meta_path = self._spawn_child()
        monitor.poll(T0 + 120)
        import json

        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        meta["status"] = "completed"
        meta["completed_at"] = grok_iso(T0 + 590)
        meta_path.write_text(json.dumps(meta), encoding="utf-8")
        monitor.poll(T0 + 700)
        app = adapter_for("grok-build", root=str(self.store),
                          journal=sink)
        app.poll(T0 + 700)

    def test_every_form_lands_or_stands_in_the_remainder_set(self):
        sink = RoutingSink(_domain_serve(self.db))
        self._run_both_paths(sink)
        self.assertEqual(conformance_verdict(sink.outcomes), [])
        # The landing forms' rows, read back from the
        # domain tables: the child's row stands, opened
        # by the derived start and closed by the
        # derived finish.
        row = self.db.execute(
            "SELECT standing FROM workers WHERE name = %s",
            (CHILD,)).fetchone()
        self.assertIsNotNone(row)
        self.assertEqual(row[0], "finished")
        # The remainder forms wrote nothing anywhere:
        # no table holds an activity, a screen, or a
        # surface record — the child's row and its
        # parent's are the run's whole footprint in
        # the workers table.
        names = {r[0] for r in self.db.execute(
            "SELECT name FROM workers").fetchall()}
        self.assertEqual(names, {PARENT, CHILD})


class ConformanceTeethTests(unittest.TestCase):
    """The check can fail, in each failure form, named:
    a landing form's home removed, a remainder gaining
    a home, and a form the classification does not
    name. Staged over stub routings — the check's
    judgment is the subject, and it is exercised
    against the dispositions it exists to catch."""

    def test_a_landing_form_unmapped_fails_named(self):
        outcomes = _full_outcomes(_StubServe({"unmap": "worker.finished"}))
        problems = conformance_verdict(outcomes)
        self.assertTrue(any("worker.finished" in p for p in problems),
                        problems)

    def test_a_remainder_landing_fails_named(self):
        outcomes = _full_outcomes(_StubServe({"land": "worker.activity"}))
        problems = conformance_verdict(outcomes)
        self.assertTrue(any("worker.activity" in p for p in problems),
                        problems)

    def test_an_unnamed_form_fails_named(self):
        outcomes = _full_outcomes(_StubServe({}))
        outcomes["worker.teleported"] = [([], ["worker.teleported"])]
        problems = conformance_verdict(outcomes)
        self.assertTrue(any("worker.teleported" in p for p in problems),
                        problems)

    def test_the_unbent_routing_conforms(self):
        self.assertEqual(
            conformance_verdict(_full_outcomes(_StubServe({}))), [])


if __name__ == "__main__":
    unittest.main()
