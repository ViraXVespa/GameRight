"""The private sphere (GR #2793): a dispatch-set private
mark honored at every ingestion path, proved per path
against an unmarked control standing normally in the
same span.

The unit specimens: the mark rides the dispatch's
started record — the shipped wrapper's nested form and
the flat form alike carry the private standing and the
agent id into the started event's refs, and the emit
wrapper publishes them onto the event it lands through
the serve route (GR #2820's carriage).

The Postgres specimens (the domain tests' standing
form — the class stands only where
``GAMERIGHT_TEST_POSTGRES_DSN`` names a reachable
server the run may create a scratch database on):

- the reported path: a private started records the
  mark under both names the record states and lands
  nothing — no workers row, no Job; a finish, a flag
  stop, and the launcher's terminal write under a
  marked name land nothing; the unmarked control
  beside it stands and closes in the standing form.
- the Monitor's filesystem leg: a marked agent's
  writes derive their movements and the sink lands
  none of them — no observation, no row, no stamp;
  the control agent's land whole.
- the Monitor's runtime leg: a terminal runtime
  record for a marked agent derives its finish and
  the finish lands nothing; the control's closes on
  the record through the sink.
- the serve's derivation: the composed state read
  whole carries the control and no trace of the
  marked session — no member row, no current-set
  entry, no figure moved; an observation landed
  directly past the sink's check (the missed-landing
  form) still stands nowhere in the standing
  observation view where the mark precedes it; and
  a name whose evidence predates its mark stands
  exactly as it stands — the mark never reaches back.
"""

from __future__ import annotations

import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.signal import domainmonitor, domainread, domainschema  # noqa: E402
from gameright.signal.agentfeed import (  # noqa: E402
    AgentFeedMonitor, AgentFeedReader,
)
from gameright.signal.domainwrite import DomainWriter  # noqa: E402
from gameright.signal.emit import run_emit  # noqa: E402
from gameright.signal.runtimeadapter import derive_emission  # noqa: E402
from gameright.signal.runtimeleg import (  # noqa: E402
    DictRuntimeSource, RuntimeLeg,
)
from gameright.signal.sources import WorkerRecord  # noqa: E402

T0 = 1_700_000_000.0
MARKED = "gr-2793-marked"
CONTROL = "gr-2793-control"
MARKED_AGENT = "bbbbbbbb-1111-2222-3333-444444444444"
CONTROL_AGENT = "cccccccc-1111-2222-3333-444444444444"
DESK = "GameRight"

DSN_ENV = "GAMERIGHT_TEST_POSTGRES_DSN"


def _write(path: Path, text: str, at: float) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
    os.utime(path, (at, at))


def _append(path: Path, text: str, at: float) -> None:
    with path.open("a") as handle:
        handle.write(text)
    os.utime(path, (at, at))


class EmissionFormTests(unittest.TestCase):
    """The mark's carriage: the dispatch's record states
    it, and no standing shape of an emission loses it
    at the intake's boundary."""

    def test_the_nested_record_carries_the_mark(self):
        record = {
            "act": "started",
            "worker": WorkerRecord(
                worker_id=MARKED, sub_contact=DESK,
                issue_ref="GameRight#2793", state="running",
                started_at=T0, last_heartbeat=T0,
                line="A private course, in plain words",
                agent_id=MARKED_AGENT, private=True,
            ).record_dict(),
            "proof_ref": "",
        }
        _desk, event = derive_emission(record, T0 + 1)
        self.assertEqual(event.type, "worker.started")
        self.assertIs(event.refs.get("private"), True)
        self.assertEqual(event.refs.get("agent_id"), MARKED_AGENT)

    def test_the_flat_record_carries_the_mark(self):
        record = {
            "kind": "started", "worker": MARKED, "desk": DESK,
            "issue_ref": "GameRight#2793", "started_at": T0,
            "line": "A private course, in plain words",
            "agent_id": MARKED_AGENT, "private": True,
        }
        _desk, event = derive_emission(record, T0 + 1)
        self.assertEqual(event.type, "worker.started")
        self.assertIs(event.refs.get("private"), True)
        self.assertEqual(event.refs.get("agent_id"), MARKED_AGENT)

    def test_an_unmarked_record_carries_no_mark(self):
        record = {
            "act": "started",
            "worker": WorkerRecord(
                worker_id=CONTROL, sub_contact=DESK,
                started_at=T0, last_heartbeat=T0,
                line="An ordinary course, in plain words",
            ).record_dict(),
            "proof_ref": "",
        }
        _desk, event = derive_emission(record, T0 + 1)
        self.assertNotIn("private", event.refs)
        self.assertNotIn("agent_id", event.refs)

    def test_the_emit_wrapper_publishes_the_mark_on_the_event(self):
        import argparse

        from emitcommandkit import stand_carriage

        # A worker name carrying no course form (GR
        # #2790's derivation derives none from it): the
        # specimen proves the event's carriage of the
        # mark, not the dispatch's tree take, which is
        # the dispatch machinery's own act.
        import tempfile

        with tempfile.TemporaryDirectory() as tmp, \
                stand_carriage(tmp) as captured:
            args = argparse.Namespace(
                kind="started", worker="gr-marked-specimen",
                issue="GameRight#2793", desk=DESK,
                line="A private course, in plain words",
                label="", phase="", door="", parent="",
                readonly=False, agent_id=MARKED_AGENT,
                private=True, proof="", species="",
                act_blocked="", tree="", clearance="",
                owner_word="", started_at=T0, finished_at=0.0,
                file="", deployment=None, course="",
                root="", serve_url="", surface="")
            found = run_emit(args)
            self.assertEqual(found.status, "PASS")
            self.assertEqual(len(captured), 1)
            event = captured[0]
            self.assertEqual(event["type"], "worker.started")
            self.assertIs(event["refs"].get("private"), True)
            self.assertEqual(
                event["refs"].get("agent_id"), MARKED_AGENT)


def _started(name, at, **refs):
    return {
        "type": "worker.started", "worker": name,
        "occurred_at": at, "sub_contact": DESK, "door": "",
        "refs": {"parent": DESK, **refs},
    }


class PrivateSpherePostgresTests(unittest.TestCase):
    """The four paths' honoring, over a real Postgres
    server, in the domain tests' standing form."""

    @classmethod
    def setUpClass(cls):
        dsn = os.environ.get(DSN_ENV)
        if not dsn:
            raise unittest.SkipTest(
                f"{DSN_ENV} is not set — no Postgres server "
                f"stands for this proof")
        try:
            import psycopg
            from psycopg import conninfo
        except ImportError:
            raise unittest.SkipTest(
                "psycopg is not installed — the postgres "
                "extra is the cure")
        try:
            maint = psycopg.connect(
                dsn, connect_timeout=5, autocommit=True)
        except Exception as exc:
            raise unittest.SkipTest(
                f"the named Postgres server does not answer: "
                f"{exc}")
        import uuid

        cls._scratch = f"gr_private_test_{uuid.uuid4().hex[:12]}"
        create = psycopg.sql.SQL("CREATE DATABASE {}")
        maint.execute(
            create.format(psycopg.sql.Identifier(cls._scratch)))
        maint.close()
        cls._maint_dsn = dsn
        cls.dsn = conninfo.make_conninfo(dsn, dbname=cls._scratch)

    @classmethod
    def tearDownClass(cls):
        import psycopg

        maint = psycopg.connect(
            cls._maint_dsn, connect_timeout=5, autocommit=True)
        maint.execute(
            "SELECT pg_terminate_backend(pid) FROM "
            "pg_stat_activity WHERE datname = %s",
            (cls._scratch,),
        )
        drop = psycopg.sql.SQL("DROP DATABASE IF EXISTS {}")
        maint.execute(
            drop.format(psycopg.sql.Identifier(cls._scratch)))
        maint.close()

    def setUp(self):
        import psycopg

        self.db = psycopg.connect(self.dsn)
        self.db.execute("DROP SCHEMA public CASCADE")
        self.db.execute("CREATE SCHEMA public")
        self.db.commit()
        domainschema.apply_schema(self.db)
        domainread.apply_read_layer(self.db)
        self.writer = DomainWriter(self.db)
        self.sink = domainmonitor.DomainSurfaceSink(self.db)

    def tearDown(self):
        self.db.close()

    # -- reads -------------------------------------------

    def _count(self, sql, params=()):
        return self.db.execute(sql, params).fetchone()[0]

    def _worker_rows(self, name):
        return self._count(
            "SELECT count(*) FROM workers WHERE name = %s",
            (name,))

    def _observations(self, worker):
        return self.db.execute(
            "SELECT kind FROM surface_observations"
            " WHERE worker = %s ORDER BY occurred_at, id",
            (worker,)).fetchall()

    def _marks(self):
        return self.db.execute(
            "SELECT name, desk FROM private_marks"
            " ORDER BY name").fetchall()

    def _mark(self, name=MARKED, agent=MARKED_AGENT, at=T0):
        writes = self.writer.worker_event(_started(
            name, at, issue_ref="GameRight#2793",
            private=True, agent_id=agent))
        self.db.commit()
        return writes

    # -- the reported path -------------------------------

    def test_the_schema_stands_the_marks_table(self):
        self.assertEqual(
            self._count(
                "SELECT count(*) FROM information_schema.tables"
                " WHERE table_name = 'private_marks'"),
            1)

    def test_a_private_started_records_the_mark_and_lands_nothing(self):
        writes = self._mark()
        self.assertEqual(writes, ["worker.private_marked"])
        # The mark stands under both names the record
        # states, with the stating desk.
        self.assertEqual(
            self._marks(),
            [(MARKED_AGENT, DESK), (MARKED, DESK)])
        # Nothing else landed: no row, no Job.
        self.assertEqual(self._worker_rows(MARKED), 0)
        self.assertEqual(self._worker_rows(MARKED_AGENT), 0)
        self.assertEqual(
            self._count("SELECT count(*) FROM work_records"), 0)

    def test_a_marked_names_later_events_land_nothing(self):
        self._mark()
        finished = self.writer.worker_event({
            "type": "worker.finished", "worker": MARKED,
            "occurred_at": T0 + 600, "sub_contact": DESK,
            "door": "", "refs": {"proof_ref": "the landing"}})
        self.assertEqual(finished, [])
        stopped = self.writer.worker_event({
            "type": "worker.flag_stopped", "worker": MARKED,
            "occurred_at": T0 + 700, "sub_contact": DESK,
            "door": "",
            "refs": {"species": "approval", "act_blocked": "x",
                     "tree": "y"}})
        self.assertEqual(stopped, [])
        exited = self.writer.worker_exit(
            MARKED, died=False, at=T0 + 800)
        self.assertEqual(exited, [])
        self.assertEqual(self._worker_rows(MARKED), 0)
        self.assertEqual(
            self._count("SELECT count(*) FROM flag_stops"), 0)

    def test_the_unmarked_control_stands_and_closes(self):
        self._mark()
        opened = self.writer.worker_event(_started(
            CONTROL, T0 + 10, issue_ref="GameRight#2793"))
        self.assertEqual(opened, ["worker.opened"])
        self.assertEqual(self._worker_rows(CONTROL), 1)
        closed = self.writer.worker_event({
            "type": "worker.finished", "worker": CONTROL,
            "occurred_at": T0 + 900, "sub_contact": DESK,
            "door": "", "refs": {"proof_ref": "the landing"}})
        self.assertIn("worker.finished", closed)
        standing = self.db.execute(
            "SELECT standing FROM workers WHERE name = %s",
            (CONTROL,)).fetchone()[0]
        self.assertEqual(standing, "finished")
        # The control's acts moved no mark.
        self.assertEqual(len(self._marks()), 2)

    # -- the Monitor's two legs --------------------------

    def _feed_world(self, runtime_leg=None):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        for agent in (MARKED_AGENT, CONTROL_AGENT):
            _write(root / agent / "exec-logs" / "proc_00000001.log",
                   "standing output\n", T0)
        monitor = AgentFeedMonitor(
            AgentFeedReader(root), sink=self.sink,
            runtime_leg=runtime_leg)
        return root, monitor

    def test_the_filesystem_leg_lands_nothing_for_a_marked_agent(self):
        self._mark()
        root, monitor = self._feed_world()
        self.assertEqual(monitor.poll(T0 + 10), [])
        for agent in (MARKED_AGENT, CONTROL_AGENT):
            _append(root / agent / "exec-logs" / "proc_00000001.log",
                    "the course's work\n", T0 + 30)
        monitor.poll(T0 + 40)
        self.assertEqual(self._observations(MARKED_AGENT), [])
        self.assertEqual(self._worker_rows(MARKED_AGENT), 0)
        control = [row[0] for row in self._observations(CONTROL_AGENT)]
        self.assertEqual(control, ["activity", "screen"])
        self.assertEqual(self._worker_rows(CONTROL_AGENT), 1)

    def test_the_runtime_leg_lands_nothing_for_a_marked_agent(self):
        self._mark()
        source = DictRuntimeSource([
            {"agent_id": MARKED_AGENT, "status": "running",
             "created_at": T0, "updated_at": T0},
            {"agent_id": CONTROL_AGENT, "status": "running",
             "created_at": T0, "updated_at": T0},
        ])
        leg = RuntimeLeg(source)
        root, monitor = self._feed_world(runtime_leg=leg)
        self.assertEqual(monitor.poll(T0 + 10), [])
        for agent in (MARKED_AGENT, CONTROL_AGENT):
            _append(root / agent / "exec-logs" / "proc_00000001.log",
                    "the course's work\n", T0 + 30)
        monitor.poll(T0 + 40)
        # Both sessions end on the runtime's record; the
        # whole-root cycle derives both finishes.
        source.set_records([
            {"agent_id": MARKED_AGENT, "status": "completed",
             "created_at": T0, "updated_at": T0 + 300},
            {"agent_id": CONTROL_AGENT, "status": "completed",
             "created_at": T0, "updated_at": T0 + 300},
        ])
        monitor.poll(T0 + 400)
        self.assertEqual(self._observations(MARKED_AGENT), [])
        self.assertEqual(self._worker_rows(MARKED_AGENT), 0)
        control = [row[0] for row in self._observations(CONTROL_AGENT)]
        self.assertIn("finished", control)
        finished = self.db.execute(
            "SELECT summary FROM surface_observations"
            " WHERE worker = %s AND kind = 'finished'",
            (CONTROL_AGENT,)).fetchone()[0]
        self.assertIn("the runtime record: completed", finished)

    # -- the serve's derivation --------------------------

    def _page_state(self):
        # The serve's derivation, read at the asking
        # since Step 6e (GR #2993): the page read's
        # workers member and the observations panel —
        # the panels are views read live, so no
        # refresh act stands between the writes and
        # the read, and no composed document stands
        # at all.
        state = domainread.read_page_state(self.db)["state"]
        return {
            "workers": state["workers"],
            "surface_observations": domainread.read_panel(
                self.db, "surface_observations"),
        }

    def test_the_serve_derivation_carries_no_trace_of_the_marked(self):
        self._mark()
        root, monitor = self._feed_world()
        monitor.poll(T0 + 10)
        for agent in (MARKED_AGENT, CONTROL_AGENT):
            _append(root / agent / "exec-logs" / "proc_00000001.log",
                    "the course's work\n", T0 + 30)
        monitor.poll(T0 + 40)
        state = self._page_state()
        observed = {row["worker"]
                    for row in state["surface_observations"]}
        self.assertEqual(observed, {CONTROL_AGENT})
        current = {row["name"] for row in state["workers"]}
        # The control's desk resolves nowhere in this
        # world — no deployment declares its root — so
        # under the desk resolution (GR #2825) it stands
        # in no worker set: the document carries no root
        # population, and the unassigned stand in the
        # conditions picture as the named defect. The
        # marked agent stands in neither place: the
        # sphere's exclusion reaches the picture too,
        # or the picture itself would carry the trace.
        self.assertNotIn(CONTROL_AGENT, current)
        self.assertNotIn(MARKED_AGENT, current)
        self.assertNotIn(MARKED, current)
        pictured = {row[0] for row in self.db.execute(
            "SELECT key FROM standing_conditions"
            " WHERE condition = 'worker-desk-unresolved'"
        ).fetchall()}
        self.assertIn(CONTROL_AGENT, pictured)
        self.assertNotIn(MARKED_AGENT, pictured)

    def test_a_missed_landing_still_stands_nowhere_in_the_view(self):
        # The serve's own check, proved against a landing
        # that missed its check: the mark stands first,
        # and an observation for the marked name is then
        # landed directly, past the sink.
        self._mark(at=T0)
        self.db.execute(
            "INSERT INTO surface_observations"
            " (worker, kind, summary, occurred_at, source_key)"
            " VALUES (%s, 'activity', 'a landed act',"
            " to_timestamp(%s), 'specimen:missed:1')",
            (MARKED_AGENT, T0 + 60))
        self.db.commit()
        view = self.db.execute(
            "SELECT worker FROM standing_surface_observations"
        ).fetchall()
        self.assertEqual(view, [])
        current = self.db.execute(
            "SELECT name FROM standing_current_workers"
            " WHERE name = %s", (MARKED_AGENT,)).fetchall()
        self.assertEqual(current, [])

    def test_the_mark_never_reaches_back(self):
        # A name whose evidence predates its mark is
        # pre-mark history: the observation stands, and
        # the standing view states it exactly as it
        # stands.
        self.db.execute(
            "INSERT INTO surface_observations"
            " (worker, kind, summary, occurred_at, source_key)"
            " VALUES (%s, 'activity', 'an earlier act',"
            " to_timestamp(%s), 'specimen:premark:1')",
            (MARKED_AGENT, T0))
        self.db.commit()
        self._mark(at=T0 + 3600)
        view = self.db.execute(
            "SELECT worker, current_act FROM"
            " standing_surface_observations").fetchall()
        self.assertEqual(view, [(MARKED_AGENT, "an earlier act")])


if __name__ == "__main__":
    unittest.main()
