"""The runtime intake (GR #1882): the bounded form's
own mechanism — a runtime seat's end lands its
terminal write without the seat's own emission.

The specimens stage the runtime's own records (a
session-files tree in the source's standing fixture
shape) and the domain rows a desk's reported start
opened, and poll the intake over them:

- a finish the parent's handoff states lands the
  finish — row, Job, and the claim's clear — though
  no finished was ever emitted for the seat;
- a seat gone silent past the declared interval,
  with no handoff, lands the death in the launcher's
  form: the row died with its exit state, the Job
  closed as died, the wake row standing;
- a seat stopped on a flag lands the same write with
  the stop's species as its exit state;
- a seat already terminal — by its own emission or
  an earlier write — is landed nothing twice, and a
  seat parked on the relay is landed nothing at all:
  its silence is the park, not an ending.
"""

from __future__ import annotations

import json
import os
import unittest
from datetime import datetime, timezone
from pathlib import Path

DSN_ENV = "GAMERIGHT_TEST_POSTGRES_DSN"
REPO = "ViraXVespa/GameRight"
ROOT = "11111111-1111-1111-1111-111111111111"
CHILD = "22222222-2222-2222-2222-222222222222"
T0 = datetime(2026, 12, 22, 12, 0, tzinfo=timezone.utc).timestamp()


def iso(epoch: float) -> str:
    return datetime.fromtimestamp(epoch, timezone.utc).isoformat()


def header(epoch: float) -> dict:
    return {"type": "session_header", "created_at": iso(epoch)}


def item(seq: int, epoch: float, body: dict, *, source: str = "") -> dict:
    row = {"type": "item", "seq": seq, "created_at": iso(epoch),
           "row_created_at": epoch, "item": body}
    if source:
        row["source"] = source
    return row


def spawn_call(call_id: str, brief: str) -> dict:
    return {"type": "function_call", "name": "subagent.spawn",
            "call_id": call_id, "arguments": {"message": brief}}


def spawn_output(call_id: str, child: str) -> dict:
    return {"type": "function_call_output", "call_id": call_id,
            "output": json.dumps({"agent_id": child}), "success": True}


def handoff(worker: str, status: str, completed_epoch: float) -> dict:
    text = ("worker_completion\n"
            f"worker_agent_id: {worker}\n"
            f"worker_agent_status: {status}\n"
            f"worker_completed_at_utc: "
            f"{iso(completed_epoch).replace('+00:00', 'Z')}")
    return {"type": "message", "text": text}


def write_session(root: Path, session_id: str, rows: list[dict]) -> Path:
    path = root / f"agent-{session_id}" / "sessions" / f"{session_id}.jsonl"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(r) + "\n" for r in rows),
                    encoding="utf-8")
    return path


def append_session(path: Path, rows: list[dict]) -> None:
    with path.open("a", encoding="utf-8") as fh:
        for row in rows:
            fh.write(json.dumps(row) + "\n")


@unittest.skipUnless(os.environ.get(DSN_ENV),
                     f"{DSN_ENV} is not set — no Postgres server "
                     "stands for this proof")
class DomainRuntimeIntakePostgresTests(unittest.TestCase):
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

    def test_a_terminal_row_takes_no_second_write(self):
        self._stage_family()
        self._open_seat()
        # The seat's own emission lands its finish in
        # the ordinary course.
        self.writer.worker_event({
            "type": "worker.finished", "worker": CHILD,
            "sub_contact": "GameRight", "occurred_at": T0 + 400,
            "refs": {"issue_ref": f"{REPO}#1882", "proof_ref": "PR #1"},
        })
        intake = self._intake()
        missed = self._missed_event()
        self.assertEqual(intake._land_death(missed), [])
        self.assertEqual(self._worker(), ("finished", None))
        self.assertEqual(self._wakes(), 0)

    def test_a_parked_seat_is_not_a_dead_one(self):
        self._stage_family()
        self._open_seat()
        # The relay park: an entry standing, the seat's
        # flag set on its row — parked by its own act.
        self.db.execute(
            "INSERT INTO relay_entries (from_worker_id, target_worker_id,"
            " message) VALUES ((SELECT id FROM workers WHERE name = %s),"
            " (SELECT id FROM workers WHERE name = %s), 'which door?')",
            (CHILD, ROOT))
        self.db.execute(
            "UPDATE workers SET direction_relay_id = "
            "(SELECT max(id) FROM relay_entries) WHERE name = %s",
            (CHILD,))
        self.db.commit()
        intake = self._intake()
        self.assertEqual(intake._land_death(self._missed_event()), [])
        self.assertEqual(self._worker()[0], "open")

    def test_no_row_stands_no_death_is_minted(self):
        intake = self._intake()
        self.assertEqual(intake._land_death(self._missed_event()), [])
        self.assertIsNone(self.db.execute(
            "SELECT 1 FROM workers WHERE name = %s",
            (CHILD,)).fetchone())

    def _missed_event(self):
        from gameright.signal.envelope import make_event

        return make_event(
            "worker.heartbeat_missed", occurred_at=T0 + 1020,
            observed_at=T0 + 1100, provenance="observed",
            source_key=f"runtime:{CHILD}:heartbeat_missed:{T0 + 120:.3f}",
            worker=CHILD, sub_contact="GameRight",
            refs={"issue_ref": f"{REPO}#1882",
                  "last_heartbeat": T0 + 120, "parent": ROOT})


if __name__ == "__main__":
    unittest.main()
