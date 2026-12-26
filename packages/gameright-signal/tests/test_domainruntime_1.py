from __future__ import annotations
from domainruntimekit import *  # noqa: F401,F403
import os
import unittest
from pathlib import Path
from domainruntimekit import CHILD, DSN_ENV, REPO, ROOT, T0, append_session, handoff, header, item, spawn_call, spawn_output, write_session
from test_domainruntime_2 import DomainRuntimeIntakePostgres_part2


@unittest.skipUnless(os.environ.get(DSN_ENV),
                     f"{DSN_ENV} is not set — no Postgres server "
                     "stands for this proof")
class DomainRuntimeIntakePostgresTests(unittest.TestCase, DomainRuntimeIntakePostgres_part2):
    """The intake over a real Postgres server, in the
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

        cls._scratch = f"gr_runtime_test_{uuid.uuid4().hex[:12]}"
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
        import tempfile

        import psycopg

        from gameright.signal import domainread, domainschema
        from gameright.signal.domainwrite import DomainWriter

        self.db = psycopg.connect(self.dsn)
        self.db.execute("DROP SCHEMA public CASCADE")
        self.db.execute("CREATE SCHEMA public")
        self.db.commit()
        domainschema.apply_schema(self.db)
        domainread.apply_read_layer(self.db)
        self.writer = DomainWriter(self.db)
        self._tmp = tempfile.TemporaryDirectory()
        self.agents = Path(self._tmp.name) / "agents"

    def tearDown(self):
        self.db.close()
        self._tmp.cleanup()

    # -- the staged world --------------------------------

    def _open_seat(self, *, with_claim=True):
        """The desk's reported start, as the emissions
        land it: the issue standing, the seat's row
        open with its Job, and the claim standing
        against the seat."""
        self.writer.github_webhook("issues", {
            "action": "opened",
            "repository": {"full_name": REPO},
            "issue": {"number": 1882, "title": "the silent-end cure",
                      "state": "open", "body": "",
                      "created_at": "2026-12-22T11:00:00Z",
                      "updated_at": "2026-12-22T11:00:00Z",
                      "labels": [], "milestone": None,
                      "user": {"login": "ViraXVespa"}},
        })
        self.writer.worker_event({
            "type": "worker.started", "worker": CHILD,
            "sub_contact": "GameRight", "occurred_at": T0 + 10,
            "refs": {"issue_ref": f"{REPO}#1882", "parent": ROOT},
        })
        if with_claim:
            self.db.execute(
                "UPDATE issues SET claimed_by = "
                "(SELECT id FROM workers WHERE name = %s),"
                " claimed_at = now() WHERE number = 1882", (CHILD,))
            self.db.commit()

    def _intake(self):
        from gameright.signal.domainruntime import DomainRuntimeIntake
        from gameright.signal.runtimeadapter import RuntimeAdapter
        from gameright.signal.runtime_source import SessionFilesSource

        source = SessionFilesSource(self.agents,
                                    sub_contacts={ROOT: "GameRight"})
        return DomainRuntimeIntake(self.db, RuntimeAdapter(source=source))

    def _stage_family(self, *, child_last=T0 + 120):
        parent = write_session(self.agents, ROOT, [
            header(T0),
            item(1, T0 + 5, spawn_call("c1", "Build the silent-end cure")),
            item(2, T0 + 6, spawn_output("c1", CHILD)),
        ])
        write_session(self.agents, CHILD, [
            header(T0 + 10),
            item(1, child_last,
                 {"type": "message", "role": "assistant", "text": "working"}),
        ])
        return parent

    def _worker(self):
        return self.db.execute(
            "SELECT standing, exit_state FROM workers WHERE name = %s",
            (CHILD,)).fetchone()

    def _job(self):
        return self.db.execute(
            "SELECT j.outcome, j.proof FROM work_records j"
            " JOIN workers w ON w.id = j.worker_id"
            " WHERE w.name = %s", (CHILD,)).fetchone()

    def _claim(self):
        return self.db.execute(
            "SELECT claimed_by FROM issues WHERE number = 1882"
        ).fetchone()[0]

    def _wakes(self):
        return self.db.execute(
            "SELECT count(*) FROM wake_entries").fetchone()[0]

    # -- the specimens -----------------------------------

    def test_a_silent_finish_lands_from_the_parents_handoff(self):
        parent = self._stage_family()
        self._open_seat()
        intake = self._intake()
        intake.poll(T0 + 300)  # the baseline: silent
        self.assertEqual(self._worker()[0], "open")
        # The handoff arrives in the parent's record —
        # the seat emitted no finish anywhere.
        append_session(parent, [
            item(3, T0 + 1800, handoff(CHILD, "complete", T0 + 1700),
                 source="runtime.subagent_progress")])
        writes, unlanded = intake.poll(T0 + 1800)
        self.assertIn("worker.finished", writes)
        self.assertEqual(unlanded, [])
        self.assertEqual(self._worker(), ("finished", None))
        self.assertEqual(self._job()[0], "finished")
        self.assertIsNone(self._claim())

    def test_a_silent_death_lands_in_the_launchers_form(self):
        self._stage_family()
        self._open_seat()
        intake = self._intake()
        intake.poll(T0 + 300)
        # No handoff ever arrives; the seat's own last
        # item stands at T0+120, and the declared
        # interval is 900 — past T0+1020 the silence is
        # the derivation's ground.
        writes, _ = intake.poll(T0 + 1100)
        self.assertIn("worker.died_unexpectedly", writes)
        standing, exit_state = self._worker()
        self.assertEqual(standing, "died")
        self.assertTrue(exit_state.startswith("heartbeat missed"))
        self.assertIn("2026-12-22T12:02:00Z", exit_state)
        job_outcome, job_proof = self._job()
        self.assertEqual(job_outcome, "died")
        self.assertEqual(job_proof, exit_state)
        self.assertIsNone(self._claim())
        self.assertEqual(self._wakes(), 1)

    def test_a_flag_stopped_seat_lands_the_write_with_its_species(self):
        self._stage_family()
        self._open_seat()
        # The stop, reported by the surface that saw it,
        # in the act — the flag machinery's own write.
        self.writer.worker_event({
            "type": "worker.flag_stopped", "worker": CHILD,
            "sub_contact": "GameRight", "occurred_at": T0 + 200,
            "refs": {"issue_ref": f"{REPO}#1882",
                     "species": "checkpoint",
                     "act_blocked": "a push", "tree": "seat/1882"},
        })
        intake = self._intake()
        intake.poll(T0 + 300)
        writes, _ = intake.poll(T0 + 1100)
        self.assertIn("worker.died_unexpectedly", writes)
        self.assertEqual(self._worker(),
                         ("died", "flag stop: checkpoint"))


    def _missed_event(self):
        from gameright.signal.envelope import make_event

        return make_event(
            "worker.heartbeat_missed", occurred_at=T0 + 1020,
            observed_at=T0 + 1100, provenance="observed",
            source_key=f"runtime:{CHILD}:heartbeat_missed:{T0 + 120:.3f}",
            worker=CHILD, sub_contact="GameRight",
            refs={"issue_ref": f"{REPO}#1882",
                  "last_heartbeat": T0 + 120, "parent": ROOT})
