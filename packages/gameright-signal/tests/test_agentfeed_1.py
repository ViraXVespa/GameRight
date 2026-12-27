"""The Monitor's derivation over the agents folder
(GR #2009): the current runtime's standing store read by
observation, over a specimen root the test builds.

The specimens: a baseline poll over standing files lands
nothing; a proc log's growth after the baseline derives
an activity whose summary is the exec surface and the
screened first line of the new output, and a screen
stating the same act as the worker's current; a quiet
poll derives nothing; a tool-output snapshot's arrival
derives an activity under the tool its filename names;
a secret-shaped first line states the reader screen's
withholding instead of the line; the kept frontier,
handed to a second derivation, baselines silently over
the standing ground and derives the next growth; a
named-paths cycle answers for its paths alone, the
unnamed file's growth waiting for a whole-root read;
the derivation's movements land through the domain sink
as activity and screen rows; and the wake's accelerator
states its standing by name, absent or present.
"""

from __future__ import annotations

import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.signal import agentfeed  # noqa: E402
from gameright.signal.agentfeed import (  # noqa: E402
    AgentFeedMonitor, AgentFeedReader, accelerator_standing,
)
from gameright.signal.domainmonitor import (  # noqa: E402
    DomainSurfaceSink, build_monitor,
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


class _Root(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        self.agent_dir = self.root / AGENT

    def tearDown(self):
        self._tmp.cleanup()

    def monitor(self, **kw):
        return AgentFeedMonitor(AgentFeedReader(self.root), **kw)

    def log_path(self, name="proc_00000001.log"):
        return self.agent_dir / "exec-logs" / name


class AgentFeedDerivationTests(_Root):

    def test_baseline_lands_nothing(self):
        _write(self.log_path(), "earlier output\n", T0)
        mon = self.monitor()
        self.assertEqual(mon.poll(T0 + 10), [])
        self.assertEqual(mon.poll(T0 + 20), [])

    def test_proc_growth_derives_activity_and_screen(self):
        path = self.log_path()
        _write(path, "first line\n", T0)
        mon = self.monitor()
        mon.poll(T0 + 10)
        _append(path, "tests: success\n", T0 + 30)
        events = mon.poll(T0 + 40)
        self.assertEqual([e.type for e in events],
                         ["worker.activity", "worker.screen"])
        activity, screen = events
        self.assertEqual(activity.worker, AGENT)
        self.assertEqual(activity.summary, "muse.exec: tests: success")
        self.assertEqual(activity.occurred_at, T0 + 30)
        self.assertEqual(
            activity.source_key,
            f"runtime:{AGENT}:activity:"
            f"{AGENT}/exec-logs/proc_00000001.log@11-26")
        self.assertEqual(screen.summary, activity.summary)
        self.assertEqual(mon.poll(T0 + 50), [])

    def test_tool_output_arrival_names_its_tool(self):
        mon = self.monitor()
        mon.poll(T0)
        out = self.agent_dir / "tool-output" / \
            "chat.read_messages-call_01a294ce.json"
        _write(out, '{"chat_id": "x"}\n', T0 + 5)
        events = mon.poll(T0 + 10)
        activity = [e for e in events if e.type == "worker.activity"]
        self.assertEqual(len(activity), 1)
        self.assertEqual(activity[0].summary,
                         'chat.read_messages: {"chat_id": "x"}')
        self.assertEqual(activity[0].occurred_at, T0 + 5)

    def test_screen_withholds_what_the_screen_trips_on(self):
        path = self.log_path()
        _write(path, "start\n", T0)
        mon = self.monitor()
        mon.poll(T0 + 1)
        _append(path, "token ghp_0123456789abcdefghij0123456789\n",
                T0 + 2)
        events = mon.poll(T0 + 3)
        activity = [e for e in events if e.type == "worker.activity"]
        self.assertEqual(len(activity), 1)
        self.assertEqual(
            activity[0].summary,
            "muse.exec — detail withheld by the reader screen")

    def test_frontier_resumes_without_relanding(self):
        path = self.log_path()
        _write(path, "one\n", T0)
        first = self.monitor()
        first.poll(T0 + 1)
        _append(path, "two\n", T0 + 2)
        self.assertEqual(len(first.poll(T0 + 3)), 2)
        second = self.monitor(cursor=first.frontier())
        self.assertEqual(second.poll(T0 + 4), [])  # the baseline
        _append(path, "three\n", T0 + 5)
        events = second.poll(T0 + 6)
        self.assertEqual([e.type for e in events],
                         ["worker.activity", "worker.screen"])
        self.assertEqual(events[0].summary, "muse.exec: three")

    def test_named_paths_answer_for_themselves_alone(self):
        one, two = self.log_path(), self.log_path("proc_00000002.log")
        _write(one, "a\n", T0)
        _write(two, "b\n", T0)
        mon = self.monitor()
        mon.poll(T0 + 1)
        _append(one, "a2\n", T0 + 2)
        _append(two, "b2\n", T0 + 2)
        rel_one = f"{AGENT}/exec-logs/proc_00000001.log"
        events = mon.poll(T0 + 3, only={rel_one})
        self.assertEqual(len([e for e in events
                              if e.type == "worker.activity"]), 1)
        events = mon.poll(T0 + 4)
        self.assertEqual(len([e for e in events
                              if e.type == "worker.activity"]), 1)
        self.assertEqual(events[0].summary, "muse.exec: b2")


class _FakeCursor:
    rowcount = 1


class _FakeDB:
    def __init__(self):
        self.rows = []

    def execute(self, sql, params):
        self.rows.append(params)
        return _FakeCursor()

    def commit(self):
        pass

    def rollback(self):
        pass


class AgentFeedSinkTests(_Root):

    def test_movements_land_as_rows(self):
        db = _FakeDB()
        mon = self.monitor(sink=DomainSurfaceSink(db))
        path = self.log_path()
        _write(path, "one\n", T0)
        mon.poll(T0 + 1)
        _append(path, "two\n", T0 + 2)
        mon.poll(T0 + 3)
        # The landing's writes carry the liveness
        # stamp beside the observation rows since
        # GR #2239; the specimen reads the rows
        # among them (the eight-field inserts).
        landed = [row for row in db.rows if len(row) == 8]
        kinds = [row[1] for row in landed]
        self.assertEqual(kinds, ["activity", "screen"])
        worker, _, summary = landed[0][0], landed[0][1], landed[0][2]
        self.assertEqual(worker, AGENT)
        self.assertEqual(summary, "muse.exec: two")

    def test_build_monitor_stands_the_feed_form(self):
        mon = build_monitor(_FakeDB(), self.root)
        self.assertIsInstance(mon, AgentFeedMonitor)
        self.assertIsInstance(mon.sink, DomainSurfaceSink)


class AcceleratorStandingTests(unittest.TestCase):

    def test_absent_accelerator_names_its_extra(self):
        standing, agentfeed._load_watchdog = \
            agentfeed._load_watchdog, lambda: None
        try:
            text = accelerator_standing()
        finally:
            agentfeed._load_watchdog = standing
        self.assertIn("watch extra", text)
        self.assertIn("backstop alone", text)

    def test_present_accelerator_states_itself(self):
        standing, agentfeed._load_watchdog = \
            agentfeed._load_watchdog, lambda: (object, object)
        try:
            text = accelerator_standing()
        finally:
            agentfeed._load_watchdog = standing
        self.assertIn("accelerator stands", text)


if __name__ == "__main__":
    unittest.main()
