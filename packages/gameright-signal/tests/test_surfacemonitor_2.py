from __future__ import annotations
from surfacemonitorkit import *  # noqa: F401,F403
import json
import unittest
from gameright.signal.surfacemonitor import SurfaceMonitor, activity_summary
from surfacemonitorkit import ROOT, T0, WORKER, call, handoff, header, item, monitor, spawn, spawn_output


class ActivitySummaryTests(unittest.TestCase):
    def test_the_screen_withholds_a_credential_shaped_digest(self):
        mon = monitor([
            [header(ROOT, T0)],
            [spawn(ROOT, 1, T0 + 60, "c1", "TASK: Screened work"),
             spawn_output(ROOT, 2, T0 + 61, "c1", WORKER),
             header(WORKER, T0 + 61),
             call(WORKER, 1, T0 + 62, "muse.exec",
                  {"command": "deploy --token = abcdefgh12345678"})],
        ])
        mon.poll(T0 + 10)
        events = mon.poll(T0 + 120)
        activity = [e for e in events if e.type == "worker.activity"]
        self.assertEqual(len(activity), 1)
        self.assertEqual(
            activity[0].summary,
            "muse.exec — detail withheld by the reader screen")
        self.assertNotIn("abcdefgh", activity[0].summary)

    def test_summary_forms(self):
        self.assertIsNone(activity_summary({"type": "function_call"}))
        self.assertEqual(
            activity_summary({"name": "muse.read",
                              "arguments": json.dumps({"path": "a/b.md"})}),
            "muse.read: a/b.md")
        self.assertEqual(
            activity_summary({"name": "muse.exec", "arguments": "{}"}),
            "muse.exec")


class ScreenTests(unittest.TestCase):
    """The monitor datum (GR #1732): the screen derived in
    the Monitor's form — one event per worker per newest
    own call, keyed by the session the Monitor itself
    joined, where the retired relay's agent_id join read
    zero rows for the same workers."""

    def _standing(self, **kwargs):
        """A worker standing at baseline with one call
        already standing, then polled once more."""
        mon = monitor([
            [header(ROOT, T0),
             spawn(ROOT, 1, T0 + 1, "c1", "TASK: Standing work"),
             spawn_output(ROOT, 2, T0 + 2, "c1", WORKER),
             header(WORKER, T0 + 2),
             call(WORKER, 1, T0 + 3, "muse.exec",
                  {"command": "git status --short"})],
            [],
        ], **kwargs)
        self.assertEqual(mon.poll(T0 + 10), [])
        self.assertEqual(mon.poll(T0 + 20), [])
        return mon

    def test_the_baseline_states_no_standing_screen(self):
        # _standing's two polls are the proof: the first
        # is the silent baseline, the second derives
        # nothing — the standing showing is not news.
        self._standing()

    def test_a_new_call_fires_one_screen_with_its_line(self):
        mon = monitor([
            [header(ROOT, T0),
             spawn(ROOT, 1, T0 + 1, "c1", "TASK: Standing work"),
             spawn_output(ROOT, 2, T0 + 2, "c1", WORKER),
             header(WORKER, T0 + 2),
             call(WORKER, 1, T0 + 3, "muse.exec",
                  {"command": "git status --short"})],
            [call(WORKER, 2, T0 + 30, "muse.read",
                  {"path": "design/signal.md"})],
            [],
        ])
        mon.poll(T0 + 10)
        events = mon.poll(T0 + 40)
        screens = [e for e in events if e.type == "worker.screen"]
        self.assertEqual(len(screens), 1)
        screen = screens[0]
        self.assertEqual(screen.worker, WORKER)
        self.assertEqual(screen.provenance, "observed")
        self.assertEqual(screen.ingress, "surfacemonitor")
        self.assertEqual(screen.occurred_at, T0 + 30)
        self.assertEqual(screen.source_key,
                         f"runtime:{WORKER}:screen:2")
        self.assertEqual(screen.summary, "muse.read: design/signal.md")
        self.assertEqual(screen.refs["screen_status"], "standing")
        self.assertEqual(screen.refs["parent"], ROOT)
        # And the showing stands: a quiet poll fires none.
        self.assertEqual(mon.poll(T0 + 50), [])

    def test_the_screen_advances_only_with_the_newest_call(self):
        mon = self._standing()
        events = mon.poll(T0 + 30)
        self.assertEqual(events, [])

    def test_a_finished_workers_screen_states_its_finish(self):
        mon = monitor([
            [header(ROOT, T0)],
            [spawn(ROOT, 1, T0 + 60, "c1", "TASK: A quick piece"),
             spawn_output(ROOT, 2, T0 + 61, "c1", WORKER),
             header(WORKER, T0 + 61),
             call(WORKER, 1, T0 + 62, "muse.exec",
                  {"command": "make the thing"}),
             handoff(ROOT, 3, T0 + 600, WORKER, T0 + 590)],
        ])
        mon.poll(T0 + 10)
        events = mon.poll(T0 + 700)
        screens = [e for e in events if e.type == "worker.screen"]
        self.assertEqual(len(screens), 1)
        self.assertEqual(screens[0].refs["screen_status"], "finished")
        self.assertEqual(screens[0].summary,
                         "muse.exec: make the thing")
        # The chain stands in source order: the screen
        # stands at its call's own moment, before the
        # finish it precedes in the thread's life.
        self.assertLess(events.index(screens[0]),
                        [e.type for e in events].index("worker.finished"))

    def test_a_worker_with_no_call_has_no_screen(self):
        mon = monitor([
            [header(ROOT, T0)],
            [spawn(ROOT, 1, T0 + 60, "c1", "TASK: Quiet work"),
             spawn_output(ROOT, 2, T0 + 61, "c1", WORKER),
             header(WORKER, T0 + 61)],
        ])
        mon.poll(T0 + 10)
        events = mon.poll(T0 + 120)
        self.assertEqual([e.type for e in events], ["worker.started"])

    def test_a_forked_call_never_becomes_the_screen(self):
        mon = monitor([
            [header(ROOT, T0),
             spawn(ROOT, 1, T0 + 1, "c1", "TASK: Standing work"),
             spawn_output(ROOT, 2, T0 + 2, "c1", WORKER),
             header(WORKER, T0 + 100)],
            # An item stamped before the session's birth is
            # inherited context, never this session's showing.
            [item(WORKER, 9, T0 + 300, {
                "type": "function_call", "name": "muse.exec",
                "call_id": "cx",
                "arguments": json.dumps({"command": "inherited"})},
                row_at=T0 - 500)],
        ])
        mon.poll(T0 + 10)
        self.assertEqual(mon.poll(T0 + 400), [])


if __name__ == "__main__":
    unittest.main()
