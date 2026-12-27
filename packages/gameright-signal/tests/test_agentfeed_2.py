"""The Monitor's lifecycle derivation over the agents
folder (GR #2168): the started and finished this feed
states no event for, derived on the feed's own ground
over a specimen root the test builds.

The specimens: a worker's first recorded act after the
baseline derives a started, provenance derived, at the
write's own stamp; a worker whose last act stands more
than the stale age behind the feed's head derives a
finished at its last act, and inside the age derives
none; a write landing after a derived finish derives a
fresh started — the worker stands again — and the
worker can finish again; the baseline marks the
standing lifecycle and lands none of it, a worker
already past the age at the baseline never landing its
finish; the kept frontier carries the scaffolding
whole, so a restart's monitor resumes it — no finish
re-derives, and a crossing after the restart lands;
the lifecycle lands through the domain sink as started
and finished rows; the reader's census states each
standing worker's first and last stamps by stat alone;
and a worker with no directory states nothing at all.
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
from gameright.signal.domainmonitor import (  # noqa: E402
    DomainSurfaceSink,
)

A = "aaaaaaaa-1111-2222-3333-444444444444"
B = "bbbbbbbb-1111-2222-3333-444444444444"
C = "cccccccc-1111-2222-3333-444444444444"
ABSENT = "dddddddd-1111-2222-3333-444444444444"
T0 = 1_700_000_000.0
AGE = 7200.0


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

    def tearDown(self):
        self._tmp.cleanup()

    def monitor(self, **kw):
        return AgentFeedMonitor(AgentFeedReader(self.root), **kw)

    def log_path(self, agent, name="proc_00000001.log"):
        return self.root / agent / "exec-logs" / name

    def baseline(self, mon, *writes, at=T0):
        for agent in writes:
            _write(self.log_path(agent), "one\n", at)
        self.assertEqual(mon.poll(at + 10), [])


class AgentFeedLifecycleTests(_Root):

    def test_started_derives_at_the_first_recorded_act(self):
        mon = self.monitor()
        self.assertEqual(mon.poll(T0), [])
        _write(self.log_path(A), "hello\n", T0 + 100)
        events = mon.poll(T0 + 110)
        self.assertEqual(
            [e.type for e in events],
            ["worker.started", "worker.activity", "worker.screen"])
        started = events[0]
        self.assertEqual(started.worker, A)
        self.assertEqual(started.provenance, "derived")
        self.assertEqual(started.occurred_at, T0 + 100)
        self.assertEqual(
            started.source_key,
            f"runtime:{A}:started:{T0 + 100:.3f}")
        self.assertEqual(started.label, "")
        self.assertEqual(mon.poll(T0 + 120), [])

    def test_finished_derives_past_the_stale_age(self):
        mon = self.monitor()
        self.baseline(mon, A, B)
        _append(self.log_path(B), "two\n", T0 + AGE + 100)
        events = mon.poll(T0 + AGE + 110)
        finished = [e for e in events if e.type == "worker.finished"]
        self.assertEqual(len(finished), 1)
        self.assertEqual(finished[0].worker, A)
        self.assertEqual(finished[0].provenance, "derived")
        self.assertEqual(finished[0].occurred_at, T0)
        self.assertEqual(
            finished[0].source_key,
            f"runtime:{A}:finished:{T0:.3f}")
        self.assertEqual(mon.poll(T0 + AGE + 120), [])

    def test_finished_waits_inside_the_age(self):
        mon = self.monitor()
        self.baseline(mon, A, B)
        _append(self.log_path(B), "two\n", T0 + AGE - 100)
        events = mon.poll(T0 + AGE - 90)
        self.assertEqual(
            [e for e in events if e.type == "worker.finished"], [])

    def test_return_derives_a_fresh_started(self):
        mon = self.monitor()
        self.baseline(mon, A, B)
        _append(self.log_path(B), "two\n", T0 + AGE + 100)
        mon.poll(T0 + AGE + 110)
        _append(self.log_path(A), "back\n", T0 + AGE + 200)
        events = mon.poll(T0 + AGE + 210)
        started = [e for e in events if e.type == "worker.started"]
        self.assertEqual(len(started), 1)
        self.assertEqual(started[0].worker, A)
        self.assertEqual(started[0].occurred_at, T0 + AGE + 200)
        self.assertIn("return", started[0].summary)
        _append(self.log_path(B), "three\n", T0 + 2 * AGE + 300)
        events = mon.poll(T0 + 2 * AGE + 310)
        finished = [e for e in events if e.type == "worker.finished"]
        self.assertEqual(len(finished), 1)
        self.assertEqual(finished[0].occurred_at, T0 + AGE + 200)

    def test_baseline_marks_the_lifecycle_and_lands_none(self):
        _write(self.log_path(A), "old\n", T0)
        _write(self.log_path(B), "fresh\n", T0 + AGE + 100)
        mon = self.monitor()
        self.assertEqual(mon.poll(T0 + AGE + 110), [])
        state = mon.frontier()["agents"][A]
        self.assertTrue(state["opened"])
        self.assertTrue(state["finished"])
        _append(self.log_path(B), "more\n", T0 + AGE + 200)
        events = mon.poll(T0 + AGE + 210)
        self.assertEqual(
            [e for e in events if e.type == "worker.finished"], [])

    def test_frontier_carries_the_lifecycle_whole(self):
        mon = self.monitor()
        _write(self.log_path(A), "one\n", T0)
        _write(self.log_path(B), "one\n", T0)
        _write(self.log_path(C), "one\n", T0 + AGE)
        self.assertEqual(mon.poll(T0 + AGE + 10), [])
        _append(self.log_path(B), "two\n", T0 + AGE + 100)
        mon.poll(T0 + AGE + 110)  # A finishes here; C stands
        second = self.monitor(cursor=mon.frontier())
        self.assertEqual(second.poll(T0 + AGE + 120), [])
        _append(self.log_path(B), "three\n", T0 + AGE + 200)
        events = second.poll(T0 + AGE + 210)
        self.assertEqual(
            [e for e in events if e.type == "worker.finished"], [])
        _append(self.log_path(B), "four\n", T0 + 2 * AGE + 300)
        events = second.poll(T0 + 2 * AGE + 310)
        finished = [e for e in events if e.type == "worker.finished"]
        self.assertEqual(len(finished), 1)
        self.assertEqual(finished[0].worker, C)
        self.assertEqual(finished[0].occurred_at, T0 + AGE)

    def test_a_worker_with_no_directory_states_nothing(self):
        mon = self.monitor()
        self.baseline(mon, B)
        _append(self.log_path(B), "two\n", T0 + AGE + 100)
        events = mon.poll(T0 + AGE + 110)
        self.assertEqual(
            [e for e in events if e.worker == ABSENT], [])
        self.assertNotIn(ABSENT, mon.frontier()["agents"])


class AgentFeedCensusTests(_Root):

    def test_census_states_first_and_last_by_stat(self):
        _write(self.log_path(A), "one\n", T0 + 50)
        _write(self.root / A / "tool-output" / "exec-call_x.json",
               "{}\n", T0 + 10)
        _write(self.log_path(B), "one\n", T0 + 90)
        census = AgentFeedReader(self.root).census()
        self.assertEqual(census[A], (T0 + 10, T0 + 50))
        self.assertEqual(census[B], (T0 + 90, T0 + 90))
        self.assertNotIn(ABSENT, census)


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


class AgentFeedLifecycleSinkTests(_Root):

    def test_lifecycle_lands_as_rows(self):
        db = _FakeDB()
        mon = self.monitor(sink=DomainSurfaceSink(db))
        self.baseline(mon, B)
        _write(self.log_path(A), "hello\n", T0 + 100)
        mon.poll(T0 + 110)
        _append(self.log_path(B), "two\n", T0 + AGE + 200)
        mon.poll(T0 + AGE + 210)
        # The landing's writes carry the liveness
        # stamp beside the observation rows since
        # GR #2239; the specimen reads the rows
        # among them (the eight-field inserts).
        landed = [row for row in db.rows if len(row) == 8]
        kinds = [row[1] for row in landed]
        self.assertEqual(
            kinds, ["started", "activity", "screen",
                    "finished", "activity", "screen"])
        started, finished = landed[0], landed[3]
        self.assertEqual(started[0], A)
        self.assertEqual(started[6], T0 + 100)
        self.assertEqual(finished[0], A)
        self.assertEqual(finished[6], T0 + 100)


if __name__ == "__main__":
    unittest.main()
