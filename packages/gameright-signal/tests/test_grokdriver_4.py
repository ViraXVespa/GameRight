"""GR #2327: the Grok Monitor's completed form — the
store's desk carried by the build (no per-session
declaration), the store's root sessions standing as
the surface's own rows, and the runner form that
stands the Monitor in a deployment, its frontier
resuming whole across a restart.
"""
from __future__ import annotations

import json
import tempfile
import types
import unittest
from pathlib import Path

from gameright.signal.domainmonitor import (
    DomainSurfaceSink, build_grok_monitor,
)
from gameright.signal.grokdriver import GrokCliDriver
from gameright.signal.grokmonitor import (
    GrokMonitorRunner, build_grok_runner,
)
from gameright.signal.surfacemonitor import SurfaceMonitor
from grokdriverkit import (
    CHILD, PARENT, T0, tool_call, write_meta, write_session,
)

ROOT = "33333333-3333-4333-8333-333333333333"
DESK = "Grok CLI"


class _FakeCursor:
    rowcount = 1


class _FakeDB:
    def __init__(self):
        self.rows = []

    def execute(self, sql, params):
        if "FROM surfaces" in sql:
            return types.SimpleNamespace(fetchone=lambda: (DESK,))
        self.rows.append(params)
        return _FakeCursor()

    def commit(self):
        pass

    def rollback(self):
        pass


def _landed(db, kind=None, worker=None):
    rows = [row for row in db.rows if len(row) == 8]
    if kind is not None:
        rows = [row for row in rows if row[1] == kind]
    if worker is not None:
        rows = [row for row in rows if row[0] == worker]
    return rows


def _titled(store, workdir, sid, birth, title, updates=None):
    session_dir = write_session(store, workdir, sid, birth,
                                updates=updates)
    summary_path = session_dir / "summary.json"
    summary = json.loads(summary_path.read_text(encoding="utf-8"))
    summary["session_summary"] = title
    summary_path.write_text(json.dumps(summary), encoding="utf-8")
    return session_dir


class GrokDeskAttributionTests(unittest.TestCase):

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.store = Path(self.tmp.name) / "sessions"
        self.parent_dir = write_session(
            self.store, "Repo", PARENT, T0, updates=[])
        self.db = _FakeDB()

    def tearDown(self):
        self.tmp.cleanup()

    def test_children_land_under_the_registered_desk_undeclared(self):
        mon = build_grok_monitor(self.db, self.store)
        self.assertEqual(mon.desk, DESK)
        self.assertEqual(mon.poll(T0 + 10), [])
        write_session(self.store, "Repo-7", CHILD, T0 + 61,
                      updates=[])
        write_meta(self.parent_dir, CHILD,
                   prompt="TASK: Fix the widget",
                   started=T0 + 60, status="running")
        mon.poll(T0 + 120)
        started = _landed(self.db, "started", CHILD)
        self.assertEqual(len(started), 1)
        self.assertEqual(started[0][4], DESK)

    def test_a_named_roots_declaration_still_overrides(self):
        mon = build_grok_monitor(
            self.db, self.store, sub_contacts={PARENT: "GameRight"})
        mon.poll(T0 + 10)
        write_session(self.store, "Repo-7", CHILD, T0 + 61,
                      updates=[])
        write_meta(self.parent_dir, CHILD,
                   prompt="TASK: Fix the widget",
                   started=T0 + 60, status="running")
        mon.poll(T0 + 120)
        started = _landed(self.db, "started", CHILD)
        self.assertEqual(started[0][4], "GameRight")

    def test_the_transcript_rule_stands_without_the_build(self):
        # The shared Monitor, stood without the Grok
        # build's forms: a root derives nothing, and a
        # child stands under its presence key — the
        # attribution and root standing are the build's,
        # not a change to the shared derivation.
        mon = SurfaceMonitor(GrokCliDriver(self.store))
        mon.poll(T0 + 10)
        write_session(self.store, "Repo-7", CHILD, T0 + 61,
                      updates=[])
        write_meta(self.parent_dir, CHILD,
                   prompt="TASK: Fix the widget",
                   started=T0 + 60, status="running")
        events = mon.poll(T0 + 120)
        self.assertEqual(
            [e.worker for e in events if e.type == "worker.started"],
            [CHILD])
        started = [e for e in events if e.type == "worker.started"]
        self.assertNotEqual(started[0].sub_contact, DESK)
        self.assertTrue(started[0].sub_contact)


class GrokRootStandingTests(unittest.TestCase):

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.store = Path(self.tmp.name) / "sessions"
        self.db = _FakeDB()
        self.mon = build_grok_monitor(self.db, self.store)
        self.assertEqual(self.mon.poll(T0 + 10), [])

    def tearDown(self):
        self.tmp.cleanup()

    def test_a_root_stands_as_the_surfaces_row(self):
        _titled(self.store, "Repo", ROOT, T0 + 60,
                "Course 2: the test-family re-weigh",
                updates=[tool_call("c1", "read_file",
                                   {"path": "a.py"}, T0 + 90)])
        events = self.mon.poll(T0 + 120)
        started = [e for e in events
                   if e.type == "worker.started" and e.worker == ROOT]
        self.assertEqual(len(started), 1)
        self.assertEqual(started[0].sub_contact, DESK)
        self.assertEqual(started[0].label,
                         "Course 2: the test-family re-weigh")
        self.assertEqual(
            [e for e in events if e.type == "worker.finished"], [])
        landed = _landed(self.db, worker=ROOT)
        self.assertEqual(
            sorted(row[1] for row in landed),
            ["activity", "screen", "started"])
        self.assertTrue(all(row[4] == DESK for row in landed))

    def test_a_serial_root_with_no_spawns_stands_visible(self):
        # Course 2's specimen in miniature: one session,
        # tool calls only, no spawn — its standing is
        # its started, its activity, and its screen at
        # the latest call.
        _titled(self.store, "Repo", ROOT, T0 + 60, "Serial work",
                updates=[
                    tool_call("c1", "read_file",
                              {"path": "a.py"}, T0 + 90),
                    tool_call("c2", "run_terminal_command",
                              {"command": "prove"}, T0 + 150),
                ])
        events = self.mon.poll(T0 + 200)
        kinds = sorted(e.type for e in events if e.worker == ROOT)
        self.assertEqual(kinds, ["worker.activity", "worker.activity",
                                 "worker.screen", "worker.started"])
        screen = [e for e in events if e.type == "worker.screen"][0]
        # The screen stands at the latest call, stated in
        # its display form (GR #2422 slice D): the exec's
        # command's head.
        self.assertEqual(screen.summary, "prove")

    def test_a_root_standing_at_the_baseline_stays_silent(self):
        store = Path(self.tmp.name) / "sessions-2"
        _titled(store, "Repo", ROOT, T0, "Already standing",
                updates=[tool_call("c1", "read_file",
                                   {"path": "a.py"}, T0 + 30)])
        db = _FakeDB()
        mon = build_grok_monitor(db, store)
        self.assertEqual(mon.poll(T0 + 60), [])
        self.assertEqual(_landed(db), [])


class GrokRunnerTests(unittest.TestCase):

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.store = Path(self.tmp.name) / "sessions"
        self.cursor = Path(self.tmp.name) / "grok-monitor-cursor.json"
        self.parent_dir = write_session(
            self.store, "Repo", PARENT, T0, updates=[])

    def tearDown(self):
        self.tmp.cleanup()

    def test_the_runner_persists_and_resumes_the_frontier(self):
        db = _FakeDB()
        runner = build_grok_runner(
            db, self.store, cursor_path=self.cursor, log=lambda *_: None)
        self.assertIsInstance(runner, GrokMonitorRunner)
        self.assertEqual(runner.cycle(), 0)  # the baseline
        write_session(self.store, "Repo-7", CHILD, T0 + 61,
                      updates=[])
        write_meta(self.parent_dir, CHILD,
                   prompt="TASK: Fix the widget",
                   started=T0 + 60, status="running")
        self.assertGreaterEqual(runner.cycle(), 1)
        self.assertEqual(len(_landed(db, "started", CHILD)), 1)
        self.assertTrue(self.cursor.is_file())

        # A restart: a new runner over the persisted
        # frontier. The child's finish, written after
        # the restart, still derives — the scaffolding
        # resumed whole with the cursor.
        db2 = _FakeDB()
        runner2 = build_grok_runner(
            db2, self.store, cursor_path=self.cursor,
            log=lambda *_: None)
        write_meta(self.parent_dir, CHILD,
                   prompt="TASK: Fix the widget",
                   started=T0 + 60, status="completed",
                   completed=T0 + 600)
        self.assertGreaterEqual(runner2.cycle(), 1)
        finished = _landed(db2, "finished", CHILD)
        self.assertEqual(len(finished), 1)
        self.assertEqual(finished[0][4], DESK)
        # And nothing already landed derives twice.
        self.assertEqual(_landed(db2, "started", CHILD), [])

    def test_no_emissions_path_stands_no_intake(self):
        runner = build_grok_runner(
            _FakeDB(), self.store, log=lambda *_: None)
        self.assertIsNone(runner.intake)

    def test_a_named_emissions_path_stands_the_intake(self):
        emissions = Path(self.tmp.name) / "emissions.jsonl"
        runner = build_grok_runner(
            _FakeDB(), self.store, emissions_path=emissions,
            log=lambda *_: None)
        self.assertIsNotNone(runner.intake)
        # The first cycle is the intake's baseline: a
        # file that does not stand yet lands nothing
        # and refuses nothing.
        self.assertEqual(runner.cycle(), 0)


if __name__ == "__main__":
    unittest.main()
