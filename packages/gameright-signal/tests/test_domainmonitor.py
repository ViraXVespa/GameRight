"""The Surface Monitor's domain landing (GR #1957):
the Monitor's derived movements standing as
surface_observations rows, and the composed state's
surface_observations member the page reads — over a
real Postgres server, the Monitor driven by the
standing fixture transcripts the Monitor's own suite
carries (imported below).

The specimens: a baseline poll lands nothing; the
spawn chain's poll lands the started, activity, and
screen rows, keyed by the Monitor's own source keys;
the same movement appended twice lands once; the
composed member states the worker's last movement,
its current act, and its lifecycle state — standing
while it works, finished once the handoff lands; and
an event of no movement kind refuses loudly. The
liveness stamp (GR #2239) stands proved beside them:
a landed chain stands the worker's row up alive with
its last-seen at the newest movement, a handoff's
finish flips the row not-alive, and a replayed
movement re-stamps nothing.
"""

from __future__ import annotations

import os
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.signal import domainmonitor, domainread, domainschema  # noqa: E402
from gameright.signal.surfacemonitor import SurfaceMonitor  # noqa: E402
from surfacemonitorkit import (  # noqa: E402
    BatchDriver, ROOT, T0, WORKER, call, handoff, header,
    spawn, spawn_output,
)

DSN_ENV = "GAMERIGHT_TEST_POSTGRES_DSN"


def _world(batches, sink):
    return SurfaceMonitor(BatchDriver(batches), sink=sink)


def _spawn_chain():
    return [
        [header(ROOT, T0)],
        [spawn(ROOT, 1, T0 + 60, "c1",
               "TASK: Fix the widget — a small cure\n\nThe brief."),
         spawn_output(ROOT, 2, T0 + 61, "c1", WORKER),
         header(WORKER, T0 + 61),
         call(WORKER, 1, T0 + 62, "muse.exec",
              {"command": "git status --short"})],
    ]


class DomainMonitorPostgresTests(unittest.TestCase):
    """The Monitor's landing over a real Postgres
    server: the class stands only where
    ``GAMERIGHT_TEST_POSTGRES_DSN`` names a reachable
    server the run may create a scratch database on;
    elsewhere it skips with the reason named, in the
    domain tests' standing form."""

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

        cls._scratch = f"gr_monitor_test_{uuid.uuid4().hex[:12]}"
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
        self.sink = domainmonitor.DomainSurfaceSink(self.db)

    def tearDown(self):
        self.db.close()

    def _rows(self):
        return self.db.execute(
            "SELECT worker, kind, summary FROM "
            "surface_observations ORDER BY occurred_at, id",
        ).fetchall()

    def _member(self):
        import psycopg

        # The observations are a view read at the
        # asking since Step 6e (GR #2993) — the
        # scoped refresh stood them before it.
        drawn = domainread.read_page_state(self.db)
        return drawn["state"]["surface_observations"]

    # -- the proofs ---------------------------------------

    def test_the_baseline_lands_nothing_and_the_chain_lands(self):
        mon = _world(_spawn_chain(), self.sink)
        self.assertEqual(mon.poll(T0 + 10), [])
        self.assertEqual(self._rows(), [])
        events = mon.poll(T0 + 120)
        self.assertTrue(events)
        kinds = [r[1] for r in self._rows()]
        self.assertEqual(kinds, ["started", "activity", "screen"])
        started = self.db.execute(
            "SELECT label, desk FROM surface_observations"
            " WHERE kind = 'started'",
        ).fetchone()
        self.assertEqual(started, ("Fix the widget", ROOT))

    def test_the_same_movement_lands_once(self):
        mon = _world(_spawn_chain(), self.sink)
        mon.poll(T0 + 10)
        events = mon.poll(T0 + 120)
        self.assertTrue(events)
        before = len(self._rows())
        for event in events:
            self.assertFalse(self.sink.append(event))
        self.assertEqual(len(self._rows()), before)

    def test_the_composed_member_states_the_observation(self):
        mon = _world(_spawn_chain(), self.sink)
        mon.poll(T0 + 10)
        mon.poll(T0 + 120)
        member = self._member()
        self.assertEqual(len(member), 1)
        row = member[0]
        self.assertEqual(row["worker"], WORKER)
        self.assertEqual(row["state"], "standing")
        self.assertEqual(row["label"], "Fix the widget")
        # The current act stands in the call's display
        # form (GR #2422 slice D): the exec's head.
        self.assertEqual(
            row["current_act"], "git status --short")
        self.assertIsNotNone(row["last_movement_at"])

    def test_a_handoff_turns_the_member_finished(self):
        batches = _spawn_chain() + [
            [handoff(ROOT, 3, T0 + 300, WORKER, T0 + 290)],
        ]
        mon = _world(batches, self.sink)
        mon.poll(T0 + 10)
        mon.poll(T0 + 120)
        mon.poll(T0 + 400)
        kinds = [r[1] for r in self._rows()]
        self.assertIn("finished", kinds)
        member = self._member()
        self.assertEqual(member[0]["state"], "finished")

    def _worker_row(self, name=WORKER):
        return self.db.execute(
            "SELECT standing, alive,"
            " extract(epoch FROM last_seen) FROM workers"
            " WHERE name = %s",
            (name,),
        ).fetchone()

    def test_a_landed_chain_stands_the_row_up_alive(self):
        # GR #2239: the sink stamps the worker's row in
        # the landing's own transaction — the row
        # stands up at the first landed movement,
        # alive, its last-seen the newest movement's
        # own moment.
        mon = _world(_spawn_chain(), self.sink)
        mon.poll(T0 + 10)
        self.assertIsNone(self._worker_row())
        mon.poll(T0 + 120)
        standing, alive, last_seen = self._worker_row()
        self.assertEqual(standing, "open")
        self.assertTrue(alive)
        self.assertEqual(last_seen, T0 + 62)

    def test_a_handoff_flips_the_row_not_alive(self):
        batches = _spawn_chain() + [
            [handoff(ROOT, 3, T0 + 300, WORKER, T0 + 290)],
        ]
        mon = _world(batches, self.sink)
        mon.poll(T0 + 10)
        mon.poll(T0 + 120)
        mon.poll(T0 + 400)
        standing, alive, last_seen = self._worker_row()
        self.assertEqual(standing, "open")
        self.assertFalse(alive)
        self.assertGreaterEqual(last_seen, T0 + 290)

    def test_a_replay_does_not_restamp(self):
        mon = _world(_spawn_chain(), self.sink)
        mon.poll(T0 + 10)
        events = mon.poll(T0 + 120)
        self.assertTrue(events)
        self.db.execute(
            "UPDATE workers SET last_seen = to_timestamp(%s)"
            " WHERE name = %s",
            (T0 + 600, WORKER),
        )
        self.db.commit()
        for event in events:
            self.assertFalse(self.sink.append(event))
        _standing, _alive, last_seen = self._worker_row()
        self.assertEqual(last_seen, T0 + 600)

    def test_an_unknown_event_type_refuses(self):
        class Event:
            type = "worker.teleported"
            worker = WORKER
            summary = ""
            sub_contact = ""
            refs = {}
            occurred_at = T0
            source_key = "runtime:x:teleported:1"

        with self.assertRaises(ValueError):
            self.sink.append(Event())

    def _started_event(self, worker, desk, key):
        class Event:
            type = "worker.started"
            summary = "The brief"
            refs = {}
            occurred_at = T0 + 60
        event = Event()
        event.worker = worker
        event.sub_contact = desk
        event.source_key = key
        return event

    def _desk_row(self):
        desk = self.db.execute(
            "INSERT INTO workers (name, kind)"
            " VALUES ('GameRight', 'desk') RETURNING id"
        ).fetchone()[0]
        # The desk stands enrolled in the record's own
        # form (GR #3074): registered under muse, muse
        # enrolled, its mode automatic — the derivation
        # the Monitor's join matches against reads the
        # records, and a bare workers row enrols nothing.
        self.db.execute(
            "INSERT INTO surface_enrolments"
            " (surface, standing, at, source, source_key)"
            " VALUES ('muse', 'enrolled', now(), 'registry',"
            " 'registry:muse:enrolled:monitor-test')"
            " ON CONFLICT (source_key) DO NOTHING")
        self.db.execute(
            "INSERT INTO desk_parents"
            " (desk_name, parent_surface, standing, source,"
            " source_key)"
            " VALUES ('GameRight', 'muse', 'stated', 'declaration',"
            " 'declaration:link:GameRight')"
            " ON CONFLICT (source_key) DO NOTHING")
        self.db.execute(
            "INSERT INTO desk_parent_modes"
            " (parent_surface, mode, source, source_key)"
            " VALUES ('muse', 'automatic', 'declaration',"
            " 'declaration:mode:muse')"
            " ON CONFLICT (source_key) DO NOTHING")
        return desk

    def test_a_landing_parents_its_row_under_the_stated_desk(self):
        # GR #2825: a movement landing through the sink
        # parents its worker's row under the desk-kind
        # row the event's stated desk names — the join
        # WorkerWrites carries on the reported path,
        # carried to the Monitor's landing point.
        desk = self._desk_row()
        self.db.commit()
        event = self._started_event(
            "agent-under-test", "GameRight", "specimen:land:1")
        self.assertTrue(self.sink.append(event))
        parent = self.db.execute(
            "SELECT parent_id FROM workers"
            " WHERE name = 'agent-under-test'",
        ).fetchone()[0]
        self.assertEqual(parent, desk)

    def test_the_reconcile_parents_the_standing_row(self):
        # GR #2825: the lineage reconcile parents a
        # standing parentless row under its resolved
        # desk, once; a pair naming no standing desk row
        # parents nothing, and a row already parented
        # stands untouched.
        desk = self._desk_row()
        event = self._started_event(
            "agent-under-test", "", "specimen:land:2")
        self.assertTrue(self.sink.append(event))
        self.assertEqual(
            self.sink.reconcile_worker_desks(
                {"agent-under-test": "GameRight"}), 1)
        parent = self.db.execute(
            "SELECT parent_id FROM workers"
            " WHERE name = 'agent-under-test'",
        ).fetchone()[0]
        self.assertEqual(parent, desk)
        self.assertEqual(
            self.sink.reconcile_worker_desks(
                {"agent-under-test": "GameRight"}), 0)
        self.assertEqual(
            self.sink.reconcile_worker_desks(
                {"agent-under-test": "No Such Desk"}), 0)


if __name__ == "__main__":
    unittest.main()
