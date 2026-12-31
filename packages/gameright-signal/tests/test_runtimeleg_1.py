"""The Surface Monitor's runtime leg (GR #2785): the
runtime's agent records read for lifecycle, joined by
agent id, under a deployment-triggered schema check —
and the derivation's closures over it, over specimen
stores the test builds.

The specimens: a terminal record closes an opened
worker on the record, with its moment and its status,
ahead of the stale-age derivation; a running record
leaves the worker to the filesystem form's finish; a
terminal record against movement after its moment
closes on the record with the anomaly stated; the
standing population's terminal rows, marked by no
baseline, close on the first whole-root cycle after
it; a row is created with its lifecycle binding — the
agent id and the process anchor; a schema that loses a
joined field at a deployment change stands the leg in
its named silence and closes nothing, and the cure is
taken up when the schema stands again; an empty
population verifies nothing.
"""

from __future__ import annotations

import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.signal.agentfeed import (  # noqa: E402
    AgentFeedMonitor, AgentFeedReader,
)
from gameright.signal.runtimeleg import (  # noqa: E402
    DbRuntimeSource, DictRuntimeSource, RuntimeLeg,
)
from domainscratchkit import (  # noqa: E402
    create_scratch, drop_scratch, scratch_dsn,
)

AGENT = "aaaaaaaa-1111-2222-3333-444444444444"
T0 = 1_700_000_000.0


def _write(path: Path, text: str, at: float) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
    os.utime(path, (at, at))


def _append(path: Path, text: str, at: float) -> None:
    with path.open("a") as handle:
        handle.write(text)
    os.utime(path, (at, at))


def _record(status="completed", created=T0, updated=T0 + 500,
            agent=AGENT):
    return {"agent_id": agent, "status": status,
            "created_at": created, "updated_at": updated}


class _Leg:
    def __init__(self, records=(), stamp="boot-1"):
        self.source = DictRuntimeSource(records)
        self.stamp = stamp
        self.leg = RuntimeLeg(
            self.source, trigger=lambda: self.stamp,
            where="specimen records")


class RuntimeLegDerivationTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        self.log = self.root / AGENT / "exec-logs" / "proc_00000001.log"

    def tearDown(self):
        self._tmp.cleanup()

    def monitor(self, leg, **kw):
        kw.setdefault("anchor_pid_of", lambda path: 4242)
        return AgentFeedMonitor(
            AgentFeedReader(self.root), runtime_leg=leg, **kw)

    def _standing_monitor(self, leg):
        """A monitor baselined over an empty root, then
        opened by the agent's first write after it.
        Returns the monitor and the opening cycle's
        events — a terminal record closes the worker in
        the very cycle that opens it, the first cycle
        that could have read it."""
        mon = self.monitor(leg)
        self.assertEqual(mon.poll(T0 + 10), [])
        _write(self.log, "first\n", T0 + 100)
        events = mon.poll(T0 + 110)
        self.assertEqual(
            [e.type for e in events].count("worker.started"), 1)
        return mon, events

    def test_terminal_record_closes_with_its_moment(self):
        leg = _Leg([_record()]).leg
        mon, events = self._standing_monitor(leg)
        events += mon.poll(T0 + 120)
        finishes = [e for e in events if e.type == "worker.finished"]
        self.assertEqual(len(finishes), 1)
        finish = finishes[0]
        self.assertEqual(finish.occurred_at, T0 + 500)
        self.assertEqual(finish.provenance, "observed")
        self.assertIn("completed", finish.summary)

    def test_running_record_leaves_the_stale_form(self):
        leg = _Leg([_record(status="running",
                            updated=T0 + 100)]).leg
        mon, _opening = self._standing_monitor(leg)
        self.assertEqual(mon.poll(T0 + 120), [])
        # A second agent's far-later write moves the head
        # past the stale age: the finish derives in the
        # filesystem form, its species unstated.
        other = (self.root / "bbbbbbbb-1111-2222-3333-444444444444"
                 / "exec-logs" / "proc_00000009.log")
        _write(other, "late\n", T0 + 100 + 7201 + 100)
        events = mon.poll(T0 + 100 + 7201 + 110)
        finishes = [e for e in events
                    if e.type == "worker.finished"
                    and e.worker == AGENT]
        self.assertEqual(len(finishes), 1)
        self.assertEqual(finishes[0].provenance, "derived")

    def test_terminal_against_later_movement_states_anomaly(self):
        leg = _Leg([_record(updated=T0 + 50)]).leg
        mon, events = self._standing_monitor(leg)
        events += mon.poll(T0 + 120)
        finishes = [e for e in events if e.type == "worker.finished"]
        self.assertEqual(len(finishes), 1)
        self.assertIn("anomaly", finishes[0].refs)

    def test_standing_terminal_closes_after_the_baseline(self):
        leg = _Leg([_record(updated=T0 + 40)]).leg
        _write(self.log, "standing\n", T0)
        mon = self.monitor(leg)
        self.assertEqual(mon.poll(T0 + 10), [])
        events = mon.poll(T0 + 20)
        finishes = [e for e in events if e.type == "worker.finished"]
        self.assertEqual(len(finishes), 1)
        self.assertEqual(finishes[0].occurred_at, T0 + 40)

    def test_started_carries_the_binding_and_anchor(self):
        leg = _Leg([_record(status="running",
                            updated=T0 + 100)]).leg
        mon = self.monitor(leg)
        self.assertEqual(mon.poll(T0 + 10), [])
        _write(self.log, "first\n", T0 + 100)
        events = mon.poll(T0 + 110)
        started = [e for e in events if e.type == "worker.started"]
        self.assertEqual(len(started), 1)
        self.assertEqual(started[0].refs["agent_id"], AGENT)
        # The binding stands in the kept frontier — the
        # derivation's standing state, persisted beside
        # the deployment — from the row's creation.
        anchor = mon.frontier()["agents"][AGENT]["anchor"]
        self.assertEqual(anchor["session"], "00000001")
        self.assertEqual(anchor["pid"], 4242)

    def test_schema_break_at_a_deployment_change(self):
        leg = _Leg([_record(status="running", updated=T0 + 100)])
        mon, _opening = self._standing_monitor(leg.leg)
        self.assertIsNone(mon.runtime_leg_standing())
        # The deployment changes; the new store's records
        # have lost a joined field.
        leg.stamp = "boot-2"
        leg.source.set_records(
            [{"agent_id": AGENT, "status": "completed",
              "created_at": T0}])
        standing = mon.runtime_leg_standing()
        self.assertIsNotNone(standing)
        self.assertIn("runtime leg down", standing)
        self.assertIn("updated_at", standing)
        # While the leg stands down it closes nothing.
        self.assertEqual(mon.poll(T0 + 130), [])
        # The cure: the schema stands again, the stamp
        # unchanged — the leg takes the cure up and the
        # closure lands.
        leg.source.set_records([_record(updated=T0 + 140)])
        self.assertIsNone(mon.runtime_leg_standing())
        events = mon.poll(T0 + 150)
        finishes = [e for e in events if e.type == "worker.finished"]
        self.assertEqual(len(finishes), 1)

    def test_empty_population_verifies_nothing(self):
        leg = _Leg([]).leg
        self.assertIsNotNone(leg.standing())
        self.assertEqual(leg.records(), {})

    # -- the lineage (GR #2825) ---------------------------

    def test_the_root_walk_reads_the_parent_fields(self):
        root = "eeeeeeee-1111-2222-3333-444444444444"
        mid = "ffffffff-1111-2222-3333-444444444444"
        leg = _Leg([
            _record(status="running", updated=T0 + 100),
            {"agent_id": mid, "status": "running",
             "created_at": T0, "updated_at": T0 + 100,
             "parent_agent_id": root},
            {"agent_id": AGENT, "status": "running",
             "created_at": T0, "updated_at": T0 + 100,
             "parent_agent_id": mid},
        ]).leg
        # The walk answers the highest ancestor the
        # population names — the root itself stands
        # outside the population, named by the chain.
        self.assertEqual(leg.root_of(AGENT), root)
        self.assertEqual(leg.root_of(mid), root)
        # A record stating no parent is its own root,
        # and an agent no record names has no lineage.
        solo = _Leg([_record(status="running",
                             updated=T0 + 100)]).leg
        self.assertEqual(solo.root_of(AGENT), AGENT)
        self.assertIsNone(solo.root_of(root))
        # A parent in a wrong kind breaks the check as
        # the other joined fields do.
        bad = _Leg([{"agent_id": AGENT, "status": "running",
                     "created_at": T0, "updated_at": T0,
                     "parent_agent_id": 42}]).leg
        self.assertIsNotNone(bad.standing())

    def test_the_monitor_states_the_lineage_desk(self):
        root = "eeeeeeee-1111-2222-3333-444444444444"
        leg = _Leg([
            {"agent_id": root, "status": "running",
             "created_at": T0, "updated_at": T0 + 100},
            {"agent_id": AGENT, "status": "running",
             "created_at": T0, "updated_at": T0 + 100,
             "parent_agent_id": root},
        ]).leg
        mon = self.monitor(leg, sub_contacts={root: "GameRight"})
        mon2 = self.monitor(leg)
        self.assertEqual(mon.poll(T0 + 10), [])
        self.assertEqual(mon2.poll(T0 + 10), [])
        _write(self.log, "first\n", T0 + 100)
        events = mon.poll(T0 + 110)
        started = [e for e in events if e.type == "worker.started"]
        self.assertEqual(len(started), 1)
        self.assertEqual(started[0].sub_contact, "GameRight")
        # Undeclared, the root stands under its presence
        # key — the root's own id, never the seat's.
        events2 = mon2.poll(T0 + 110)
        started2 = [e for e in events2
                    if e.type == "worker.started"]
        self.assertEqual(started2[0].sub_contact, root)

    def test_the_reconcile_hands_the_pairs_once(self):
        root = "eeeeeeee-1111-2222-3333-444444444444"
        leg = _Leg([
            {"agent_id": root, "status": "running",
             "created_at": T0, "updated_at": T0 + 100},
            {"agent_id": AGENT, "status": "running",
             "created_at": T0, "updated_at": T0 + 100,
             "parent_agent_id": root},
        ]).leg

        class Sink:
            def __init__(self):
                self.appended = []
                self.handed = []

            def append(self, event):
                self.appended.append(event)
                return True

            def reconcile_worker_desks(self, pairs):
                self.handed.append(dict(pairs))
                return 0

        sink = Sink()
        mon = self.monitor(leg, sub_contacts={root: "GameRight"},
                           sink=sink)
        # The baseline poll returns before the cycle's
        # end; the first whole-root cycle hands the
        # pairs.
        mon.poll(T0 + 10)
        mon.poll(T0 + 20)
        self.assertEqual(
            sink.handed,
            [{root: "GameRight", AGENT: "GameRight"}])
        # The resolution unmoved, the hand does not run
        # again on the next whole-root cycle.
        mon.poll(T0 + 30)
        self.assertEqual(len(sink.handed), 1)


@unittest.skipUnless(
    os.environ.get("GAMERIGHT_TEST_POSTGRES_DSN"),
    "no scratch Postgres named")
class DbRuntimeSourceTests(unittest.TestCase):
    """The database source (Step 6e, GR #2993): the
    export's records land in deployment.runtime_records
    whole on each read, and the read answers from the
    table — the file the runtime writes stands as
    ingress alone, never as the record."""

    def setUp(self):
        self.base = os.environ["GAMERIGHT_TEST_POSTGRES_DSN"]
        self.name = "runtimeleg_scratch"
        create_scratch(self.base, self.name)
        self.dsn = scratch_dsn(self.base, self.name)
        import psycopg

        self._psycopg = psycopg
        db = psycopg.connect(self.dsn)
        try:
            db.execute("CREATE SCHEMA deployment")
            db.execute(
                "CREATE TABLE deployment.runtime_records ("
                " position INTEGER PRIMARY KEY,"
                " agent_id TEXT, status TEXT,"
                " record JSON NOT NULL)")
            db.commit()
        finally:
            db.close()

    def tearDown(self):
        drop_scratch(self.base, self.name)

    def _source(self, export):
        return DbRuntimeSource(
            lambda: self._psycopg.connect(self.dsn),
            export)

    def test_records_land_in_the_table_and_read_from_it(self):
        export = DictRuntimeSource([_record(), _record(
            status="running", agent="bbbbbbbb-1111-2222-3333-444444444444")])
        source = self._source(export)
        records = source.read_records()
        self.assertEqual(
            [r["agent_id"] for r in records],
            [AGENT, "bbbbbbbb-1111-2222-3333-444444444444"])
        db = self._psycopg.connect(self.dsn)
        try:
            rows = db.execute(
                "SELECT position, agent_id, status FROM"
                " deployment.runtime_records ORDER BY position"
            ).fetchall()
        finally:
            db.close()
        self.assertEqual(
            rows, [(0, AGENT, "completed"),
                   (1, "bbbbbbbb-1111-2222-3333-444444444444",
                    "running")])

    def test_a_moved_export_replaces_the_population_whole(self):
        export = DictRuntimeSource([_record()])
        source = self._source(export)
        source.read_records()
        export.set_records([_record(status="shutdown")])
        records = source.read_records()
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["status"], "shutdown")


if __name__ == "__main__":
    unittest.main()
