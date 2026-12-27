"""The Muse driver's table form (GR #2144): the Monitor
deriving the lifecycle from the runtime store's rows —
agents keyed by agent id, a subagent's transcript items
keyed on its agent id as the store keys them, its birth
the header the driver synthesizes.

The specimens: the spawn chain staged as table rows
derives the worker's started, its label from its brief,
and its activity — the subagent's inherited pre-birth
items, which the store carries at the head of its
transcript, deriving nothing; the parent's progress
handoff, staged as a context row on the root, derives
the finish at the handoff's own completed stamp; and a
second read over the same ground derives nothing twice.
"""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.signal.musedriver import (  # noqa: E402
    ClaudeTableIngestion, RowSource,
)
from gameright.signal.surfacemonitor import SurfaceMonitor  # noqa: E402
from surfacemonitorkit import ROOT, T0, WORKER, iso  # noqa: E402


class StagedSource(RowSource):
    """The store in miniature: agent rows, and item rows
    per agent, appended in stages as the work happens."""

    def __init__(self):
        self.agents = []
        self._rows = {}

    def add_agent(self, agent_id, born):
        self.agents.append({"agent_id": agent_id, "created_at": born})

    def add_item(self, agent_id, seq, item, *, at, source="runtime",
                 row_at=None):
        self._rows.setdefault(agent_id, []).append({
            "seq": seq, "source": source, "item": item,
            "row_created_at": at if row_at is None else row_at,
            "created_at": iso(at),
        })

    def agents_since(self, watermark):
        return [row for row in self.agents
                if float(row["created_at"]) > watermark]

    def items(self, agent_id, after_seq):
        rows = [row for row in self._rows.get(agent_id, [])
                if int(row["seq"]) > after_seq]
        return sorted(rows, key=lambda row: int(row["seq"]))


def _spawn_chain(source):
    source.add_item(
        ROOT, 1, {"type": "function_call", "name": "subagent.spawn",
                  "call_id": "c1",
                  "arguments": json.dumps(
                      {"message": "TASK: Fix the widget — a small cure"})},
        at=T0 + 60)
    source.add_item(
        ROOT, 2, {"type": "function_call_output", "call_id": "c1",
                  "output": json.dumps({"ok": True, "agent_id": WORKER})},
        at=T0 + 61)
    source.add_agent(WORKER, T0 + 61)
    # The store carries the parent's inherited history at
    # the head of a subagent's transcript, stamped before
    # its birth: no activity derives from it.
    source.add_item(
        WORKER, 0, {"type": "function_call", "name": "muse.exec",
                    "call_id": "old",
                    "arguments": json.dumps({"command": "ls"})},
        at=T0 + 62, row_at=T0 + 5)
    source.add_item(
        WORKER, 1, {"type": "function_call", "name": "muse.exec",
                    "call_id": "own",
                    "arguments": json.dumps(
                        {"command": "git status --short"})},
        at=T0 + 62)


class TableDriverMonitorTests(unittest.TestCase):
    def test_the_lifecycle_derives_from_table_rows(self):
        source = StagedSource()
        source.add_agent(ROOT, T0)
        sink = []
        mon = SurfaceMonitor(ClaudeTableIngestion(source), sink=sink)
        self.assertEqual(mon.poll(T0 + 10), [])  # the silent baseline

        _spawn_chain(source)
        events = mon.poll(T0 + 120)
        started = [e for e in events if e.type == "worker.started"]
        self.assertEqual(len(started), 1)
        self.assertEqual(started[0].worker, WORKER)
        self.assertEqual(started[0].label, "Fix the widget")
        self.assertEqual(started[0].occurred_at, T0 + 61)
        activity = [e for e in events if e.type == "worker.activity"]
        self.assertEqual(len(activity), 1)
        self.assertEqual(activity[0].summary,
                         "muse.exec: git status --short")
        self.assertEqual(sink, events)

        text = ("## Subagent Progress\n"
                "update_kind: coordinator_completion\n"
                f"worker_agent_id: {WORKER}\n"
                "worker_agent_status: completed\n"
                f"worker_completed_at_utc: "
                f"{iso(T0 + 590).replace('+00:00', 'Z')}\n")
        source.add_item(ROOT, 3, {"type": "message", "text": text},
                        at=T0 + 600, source="runtime.subagent_progress")
        events = mon.poll(T0 + 700)
        finished = [e for e in events if e.type == "worker.finished"]
        self.assertEqual(len(finished), 1)
        self.assertEqual(finished[0].worker, WORKER)
        self.assertEqual(finished[0].occurred_at, T0 + 590)
        self.assertEqual(mon.poll(T0 + 800), [])


if __name__ == "__main__":
    unittest.main()
