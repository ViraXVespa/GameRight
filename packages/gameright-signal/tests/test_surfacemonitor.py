"""The Surface Monitor (GR #1724): session-data ingestion
by observation — the lifecycle and the readable activity
derived from a surface's own session records, never from
a worker's report. The monitor datum (GR #1732) stands
derived in the same form: one screen per worker per
newest own call, keyed by the session the Monitor itself
joined.

The fixture driver yields raw records in the Muse
ingestion driver's shape (GR #1723): ``{agent, session,
at, record}`` over transcript-shaped records — a session
header, items with the invariant ``row_created_at``, the
spawn call and its output, the completion handoff in the
parent's transcript under its runtime source name.
"""

from __future__ import annotations

import datetime
import json
import unittest

from gameright.signal.surfacemonitor import SurfaceMonitor, activity_summary

ROOT = "11111111-1111-1111-1111-111111111111"
WORKER = "22222222-2222-2222-2222-222222222222"
WORKER2 = "33333333-3333-3333-3333-333333333333"


def iso(epoch: float) -> str:
    return datetime.datetime.fromtimestamp(
        epoch, datetime.timezone.utc).isoformat()


def header(session: str, at: float) -> dict:
    return {"agent": session, "session": session, "at": 0,
            "record": {"type": "session_header", "version": 1,
                       "session_id": session, "agent_id": session,
                       "created_at": iso(at)}}


def item(session: str, seq: int, at: float, body: dict,
         row_at: float | None = None) -> dict:
    return {"agent": session, "session": session, "at": seq * 10,
            "record": {"type": "item", "seq": seq,
                       "created_at": iso(at),
                       "row_created_at": at if row_at is None else row_at,
                       "item": body}}


def call(session: str, seq: int, at: float, name: str,
         arguments: dict, call_id: str = "") -> dict:
    return item(session, seq, at, {
        "type": "function_call", "name": name, "call_id": call_id,
        "arguments": json.dumps(arguments)})


def spawn(session: str, seq: int, at: float, call_id: str,
          brief: str) -> dict:
    return call(session, seq, at, "subagent.spawn",
                {"message": brief}, call_id=call_id)


def spawn_output(session: str, seq: int, at: float, call_id: str,
                 child: str) -> dict:
    return item(session, seq, at, {
        "type": "function_call_output", "call_id": call_id,
        "output": json.dumps({"ok": True, "agent_id": child})})


def handoff(session: str, seq: int, at: float, worker: str,
            completed: float) -> dict:
    text = ("## Subagent Progress\nupdate_kind: coordinator_completion\n"
            f"worker_agent_id: {worker}\n"
            "worker_agent_status: completed\n"
            f"worker_completed_at_utc: {iso(completed).replace('+00:00', 'Z')}\n")
    return {"agent": session, "session": session, "at": seq * 10,
            "record": {"type": "item", "seq": seq, "created_at": iso(at),
                       "row_created_at": at,
                       "source": "runtime.subagent_progress",
                       "item": {"type": "message", "text": text}}}


class BatchDriver:
    """An ingestion driver in GR #1723's shape over staged
    batches: each read returns the next batch and advances
    the cursor over it."""

    surface = "fixture"

    def __init__(self, batches: list[list[dict]]):
        self.batches = list(batches)

    def read(self, cursor):
        index = int(cursor or 0)
        if index >= len(self.batches):
            return [], index
        return self.batches[index], index + 1


T0 = 1_766_000_000.0  # an arbitrary standing moment


def monitor(batches, **kwargs) -> SurfaceMonitor:
    return SurfaceMonitor(BatchDriver(batches), **kwargs)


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
                  {"path": "docs/signal.md"})],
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
        self.assertEqual(screen.summary, "muse.read: docs/signal.md")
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
