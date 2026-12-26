from __future__ import annotations
from surfacemonitorkit import *  # noqa: F401,F403
import json
import unittest
from gameright.signal.surfacemonitor import SurfaceMonitor, activity_summary
from surfacemonitorkit import ROOT, T0, WORKER, call, handoff, header, item, monitor, spawn, spawn_output


class BaselineTests(unittest.TestCase):
    def test_the_first_poll_is_silent_over_standing_history(self):
        mon = monitor([
            [header(ROOT, T0), spawn(ROOT, 1, T0 + 1, "c1", "TASK: Old work"),
             spawn_output(ROOT, 2, T0 + 2, "c1", WORKER),
             header(WORKER, T0 + 2),
             call(WORKER, 1, T0 + 3, "muse.exec", {"command": "ls"})],
            [],
        ])
        self.assertEqual(mon.poll(T0 + 10), [])
        self.assertEqual(mon.poll(T0 + 20), [])

    def test_no_driver_derives_nothing(self):
        self.assertEqual(SurfaceMonitor().poll(T0), [])


class StartedTests(unittest.TestCase):
    def _started(self, **kwargs):
        mon = monitor([
            [header(ROOT, T0)],
            [spawn(ROOT, 1, T0 + 60, "c1",
                   "TASK: Fix the widget — a small cure\n\nThe brief."),
             spawn_output(ROOT, 2, T0 + 61, "c1", WORKER),
             header(WORKER, T0 + 61),
             call(WORKER, 1, T0 + 62, "muse.exec",
                  {"command": "git status --short"})],
        ], **kwargs)
        self.assertEqual(mon.poll(T0 + 10), [])
        return mon.poll(T0 + 120)

    def test_started_derives_from_the_records_alone(self):
        events = self._started()
        started = [e for e in events if e.type == "worker.started"]
        self.assertEqual(len(started), 1)
        event = started[0]
        self.assertEqual(event.worker, WORKER)
        self.assertEqual(event.provenance, "observed")
        self.assertEqual(event.ingress, "surfacemonitor")
        self.assertEqual(event.occurred_at, T0 + 61)
        self.assertEqual(
            event.source_key,
            f"runtime:{WORKER}:started:{T0 + 61:.3f}")
        self.assertEqual(event.refs["parent"], ROOT)
        # The label is the brief's own first line, derived —
        # the worker stated nothing.
        self.assertEqual(event.label, "Fix the widget")
        # No declared map: the lineage stands under its
        # presence key, the root's own id (GR #1323).
        self.assertEqual(event.sub_contact, ROOT)

    def test_a_declared_map_names_the_desk(self):
        events = self._started(sub_contacts={ROOT: "GameRight"})
        started = [e for e in events if e.type == "worker.started"][0]
        self.assertEqual(started.sub_contact, "GameRight")

    def test_activity_derives_with_its_readable_line(self):
        events = self._started()
        activity = [e for e in events if e.type == "worker.activity"]
        self.assertEqual(len(activity), 1)
        self.assertEqual(activity[0].summary,
                         "muse.exec: git status --short")
        self.assertEqual(activity[0].worker, WORKER)
        self.assertEqual(activity[0].source_key,
                         f"runtime:{WORKER}:activity:1")

    def test_a_movement_derives_once(self):
        mon = monitor([
            [header(ROOT, T0)],
            [spawn(ROOT, 1, T0 + 60, "c1", "TASK: Fix the widget"),
             spawn_output(ROOT, 2, T0 + 61, "c1", WORKER),
             header(WORKER, T0 + 61)],
            [],
            [],
        ])
        mon.poll(T0 + 10)
        self.assertEqual(len(mon.poll(T0 + 120)), 1)
        self.assertEqual(mon.poll(T0 + 180), [])
        self.assertEqual(mon.poll(T0 + 240), [])

    def test_the_sink_receives_what_the_poll_returns(self):
        sink = []
        mon = monitor([
            [header(ROOT, T0)],
            [spawn(ROOT, 1, T0 + 60, "c1", "TASK: Fix the widget"),
             spawn_output(ROOT, 2, T0 + 61, "c1", WORKER),
             header(WORKER, T0 + 61)],
        ], sink=sink)
        mon.poll(T0 + 10)
        events = mon.poll(T0 + 120)
        self.assertEqual(sink, events)


class FinishTests(unittest.TestCase):
    def test_the_catch_up_chain_derives_in_source_order(self):
        mon = monitor([
            [header(ROOT, T0)],
            [spawn(ROOT, 1, T0 + 60, "c1", "TASK: A quick piece"),
             spawn_output(ROOT, 2, T0 + 61, "c1", WORKER),
             header(WORKER, T0 + 61),
             handoff(ROOT, 3, T0 + 600, WORKER, T0 + 590)],
        ])
        mon.poll(T0 + 10)
        events = mon.poll(T0 + 700)
        self.assertEqual([e.type for e in events],
                         ["worker.started", "worker.finished"])
        finished = events[1]
        self.assertEqual(finished.occurred_at, T0 + 590)
        self.assertEqual(
            finished.source_key,
            f"runtime:{WORKER}:finished:{T0 + 590:.3f}")
        self.assertEqual(finished.refs["parent"], ROOT)

    def test_a_finish_after_the_start_derives_alone(self):
        mon = monitor([
            [header(ROOT, T0)],
            [spawn(ROOT, 1, T0 + 60, "c1", "TASK: A quick piece"),
             spawn_output(ROOT, 2, T0 + 61, "c1", WORKER),
             header(WORKER, T0 + 61)],
            [handoff(ROOT, 3, T0 + 600, WORKER, T0 + 590)],
        ])
        mon.poll(T0 + 10)
        self.assertEqual([e.type for e in mon.poll(T0 + 120)],
                         ["worker.started"])
        self.assertEqual([e.type for e in mon.poll(T0 + 700)],
                         ["worker.finished"])

    def test_no_handoff_no_finish_however_quiet(self):
        mon = monitor([
            [header(ROOT, T0)],
            [spawn(ROOT, 1, T0 + 60, "c1", "TASK: A quiet piece"),
             spawn_output(ROOT, 2, T0 + 61, "c1", WORKER),
             header(WORKER, T0 + 61)],
            [],
        ])
        mon.poll(T0 + 10)
        mon.poll(T0 + 120)
        # Death is the runtime adapter's one derivation
        # path; the Monitor derives no finish from silence.
        self.assertEqual(mon.poll(T0 + 100_000), [])


class JoinAndForkTests(unittest.TestCase):
    def test_a_late_join_derives_the_start_and_its_calls(self):
        mon = monitor([
            [header(ROOT, T0)],
            [header(WORKER, T0 + 61),
             call(WORKER, 1, T0 + 62, "muse.read", {"path": "docs/x.md"})],
            [spawn(ROOT, 1, T0 + 60, "c1", "TASK: Late joined work"),
             spawn_output(ROOT, 2, T0 + 63, "c1", WORKER)],
        ])
        mon.poll(T0 + 10)
        self.assertEqual(mon.poll(T0 + 120), [])
        events = mon.poll(T0 + 180)
        # The start, its calls, and its showing (GR #1732):
        # the screen derives with the chain it completes.
        self.assertEqual([e.type for e in events],
                         ["worker.started", "worker.activity",
                          "worker.screen"])
        self.assertEqual(events[1].summary, "muse.read: docs/x.md")
        self.assertEqual(events[2].summary, "muse.read: docs/x.md")

    def test_forked_items_never_stand_as_the_sessions_own(self):
        mon = monitor([
            [header(ROOT, T0)],
            [spawn(ROOT, 1, T0 + 60, "c1", "TASK: Fork guard"),
             spawn_output(ROOT, 2, T0 + 61, "c1", WORKER),
             header(WORKER, T0 + 61),
             # An inherited item: re-stamped at the fork,
             # its invariant stamp far before the birth.
             item(WORKER, 1, T0 + 61, {
                 "type": "function_call", "name": "muse.exec",
                 "call_id": "old",
                 "arguments": json.dumps({"command": "inherited"})},
                 row_at=T0 - 5000)],
        ])
        mon.poll(T0 + 10)
        events = mon.poll(T0 + 120)
        self.assertEqual([e.type for e in events], ["worker.started"])

    def test_a_root_sessions_own_calls_derive_nothing(self):
        mon = monitor([
            [header(ROOT, T0)],
            [call(ROOT, 5, T0 + 60, "muse.exec", {"command": "ls"})],
        ])
        mon.poll(T0 + 10)
        self.assertEqual(mon.poll(T0 + 120), [])
