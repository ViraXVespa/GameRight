"""The Grok Build ingestion driver (GR #1742): the
Surface Monitor's second driver, written from the
surface's own specimens — a Grok Build session store
(working directory first, session id second) translated
into the raw records the Monitor consumes, so the same
observed movement derives from Grok Build's records as
from Muse's: the session's birth, the spawn record that
joins it to its parent, the completion its parent's
spawn record states, and the work label from the child's
own brief.

The fixture store is built in the surface's layout from
minimal structural extracts; the specimen tests read the
house's extracted Grok session trees whole, where they
stand.

GR #1749 adds the Adapter app's half: the driver under
the landed IngestionDriver, its records made ingestible
as surface.record events, its factory registered — the
AdapterHalfTests below stage a store and poll it through
``adapter_for("grok-build")``.
"""

from __future__ import annotations

import datetime
import json
import os
import tempfile
import unittest
from pathlib import Path

from gameright.signal.envelope import hash_record
from gameright.signal.grokdriver import GrokBuildDriver
from gameright.signal.surfaceadapter import (
    IngestionDriver, SurfaceAdapter, adapter_for,
)
from gameright.signal.surfacemonitor import SurfaceMonitor

PARENT = "11111111-1111-4111-8111-111111111111"
CHILD = "22222222-2222-4222-8222-222222222222"
T0 = 1_766_000_000.0


def iso(epoch: float) -> str:
    return datetime.datetime.fromtimestamp(
        epoch, datetime.timezone.utc).isoformat()


def grok_iso(epoch: float) -> str:
    """The surface's own stamp form: Z with a nanosecond
    fraction."""
    base = datetime.datetime.fromtimestamp(
        epoch, datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S")
    return f"{base}.{int((epoch % 1) * 1_000_000):06d}000Z"


def iso_z(epoch: float) -> str:
    """The driver's own item-stamp form: UTC isoformat
    with the Z suffix."""
    return datetime.datetime.fromtimestamp(
        epoch, datetime.timezone.utc).isoformat().replace("+00:00", "Z")


def write_session(store: Path, workdir: str, sid: str, birth: float,
                  updates: list[dict] | None = None) -> Path:
    session_dir = store / workdir / sid
    session_dir.mkdir(parents=True, exist_ok=True)
    (session_dir / "summary.json").write_text(json.dumps({
        "info": {"id": sid, "cwd": f"C:\\work\\{workdir}"},
        "created_at": grok_iso(birth),
        "updated_at": grok_iso(birth)}), encoding="utf-8")
    if updates is not None:
        (session_dir / "updates.jsonl").write_text(
            "".join(json.dumps(u) + "\n" for u in updates),
            encoding="utf-8")
    return session_dir


def tool_call(call_id: str, name: str, raw: dict, at: float) -> dict:
    return {"timestamp": int(at), "timestamp_us": int(at * 1_000_000),
            "method": "_x.ai/session/update",
            "params": {"sessionId": "",
                       "update": {"sessionUpdate": "tool_call",
                                  "toolCallId": call_id, "title": name,
                                  "rawInput": raw,
                                  "_meta": {"x.ai/tool": {"name": name}}}}}


def write_meta(parent_dir: Path, child: str, *, prompt: str,
               started: float, status: str = "running",
               completed: float | None = None) -> Path:
    meta_dir = parent_dir / "subagents" / child
    meta_dir.mkdir(parents=True, exist_ok=True)
    meta = {"subagent_id": child, "parent_session_id": "",
            "child_session_id": child, "subagent_type": "general-purpose",
            "description": "Fixture work", "prompt": prompt,
            "status": status, "started_at": grok_iso(started)}
    if completed is not None:
        meta["completed_at"] = grok_iso(completed)
    path = meta_dir / "meta.json"
    path.write_text(json.dumps(meta), encoding="utf-8")
    return path


class FixtureStoreTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.store = Path(self.tmp.name) / "sessions"
        self.parent_dir = write_session(
            self.store, "Repo", PARENT, T0, updates=[])

    def tearDown(self):
        self.tmp.cleanup()

    def _spawn_child(self, *, completed: float | None = None,
                     in_store: bool = True):
        if in_store:
            write_session(self.store, "Repo-7", CHILD, T0 + 61, updates=[
                tool_call("call-1", "run_terminal_command",
                          {"command": "git status --short"}, T0 + 62),
                tool_call("call-2", "read_file",
                          {"target_file": "docs/x.md"}, T0 + 63),
            ])
        return write_meta(
            self.parent_dir, CHILD,
            prompt="TASK: Fix the widget — a small cure\n\nThe brief.",
            started=T0 + 60,
            status="completed" if completed else "running",
            completed=completed)

    def test_baseline_silence_over_a_standing_store(self):
        self._spawn_child(completed=T0 + 600)
        mon = SurfaceMonitor(GrokBuildDriver(self.store))
        self.assertEqual(mon.poll(T0 + 700), [])
        self.assertEqual(mon.poll(T0 + 800), [])

    def test_a_spawn_after_baseline_derives_started_label_activity(self):
        mon = SurfaceMonitor(GrokBuildDriver(self.store))
        self.assertEqual(mon.poll(T0 + 10), [])  # the baseline
        self._spawn_child()
        events = mon.poll(T0 + 120)
        started = [e for e in events if e.type == "worker.started"]
        self.assertEqual(len(started), 1)
        event = started[0]
        self.assertEqual(event.worker, CHILD)
        self.assertEqual(event.provenance, "observed")
        self.assertEqual(event.ingress, "surfacemonitor")
        self.assertEqual(event.occurred_at, T0 + 61)
        self.assertEqual(event.source_key,
                         f"runtime:{CHILD}:started:{T0 + 61:.3f}")
        self.assertEqual(event.refs["parent"], PARENT)
        # The label is the brief's own first line, derived
        # by the Monitor's stated form — the driver carried
        # the brief; the worker stated nothing.
        self.assertEqual(event.label, "Fix the widget")
        self.assertEqual(event.sub_contact, PARENT)
        activity = [e for e in events if e.type == "worker.activity"]
        self.assertEqual([a.summary for a in activity], [
            "run_terminal_command: git status --short",
            # No digest key names target_file; the call
            # states its name alone, as the Monitor states.
            "read_file",
        ])

    def test_the_finish_derives_from_the_spawn_record(self):
        mon = SurfaceMonitor(GrokBuildDriver(self.store))
        mon.poll(T0 + 10)
        meta_path = self._spawn_child()
        mon.poll(T0 + 120)
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        meta["status"] = "completed"
        meta["completed_at"] = grok_iso(T0 + 590)
        meta_path.write_text(json.dumps(meta), encoding="utf-8")
        events = mon.poll(T0 + 700)
        self.assertEqual([e.type for e in events], ["worker.finished"])
        finished = events[0]
        self.assertEqual(finished.occurred_at, T0 + 590)
        self.assertEqual(
            finished.source_key,
            f"runtime:{CHILD}:finished:{T0 + 590:.3f}")
        self.assertEqual(finished.refs["parent"], PARENT)

    def test_a_meta_named_child_off_store_still_derives(self):
        mon = SurfaceMonitor(GrokBuildDriver(self.store))
        mon.poll(T0 + 10)
        self._spawn_child(in_store=False)
        events = mon.poll(T0 + 120)
        started = [e for e in events if e.type == "worker.started"]
        self.assertEqual(len(started), 1)
        # Its birth is the spawn record's started_at — the
        # only birth the records state for it.
        self.assertEqual(started[0].occurred_at, T0 + 60)

    def test_the_cursor_resumes_without_replay(self):
        self._spawn_child(completed=T0 + 600)
        driver = GrokBuildDriver(self.store)
        records, cursor = driver.read(None)
        self.assertTrue(records)
        again, _ = driver.read(cursor)
        self.assertEqual(again, [])

    def test_a_missing_store_reads_empty(self):
        driver = GrokBuildDriver(Path(self.tmp.name) / "absent")
        records, _ = driver.read(None)
        self.assertEqual(records, [])


class ListJournal:
    def __init__(self):
        self.events = []

    def append(self, event):
        self.events.append(event)


class AdapterHalfTests(unittest.TestCase):
    """GR #1749, form (a): the grok-build surface stands
    in the Adapter app — the driver under the landed
    interface, its records ingestible, its factory
    registered — proved by adapter_for polling a staged
    store, in the Muse driver's executable form."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.store = Path(self.tmp.name) / "sessions"
        self.parent_dir = write_session(
            self.store, "Repo", PARENT, T0, updates=[])

    def tearDown(self):
        self.tmp.cleanup()

    def _stage_family(self, *, completed: float | None = None):
        write_session(self.store, "Repo-7", CHILD, T0 + 61, updates=[
            tool_call("call-1", "run_terminal_command",
                      {"command": "git status --short"}, T0 + 62),
            tool_call("call-2", "read_file",
                      {"target_file": "docs/x.md"}, T0 + 63),
        ])
        write_meta(self.parent_dir, CHILD,
                   prompt="TASK: Fix the widget — a small cure\n\nThe brief.",
                   started=T0 + 60,
                   status="completed" if completed else "running",
                   completed=completed)

    def test_the_driver_stands_under_the_landed_interface(self):
        self.assertIsInstance(GrokBuildDriver(self.store), IngestionDriver)

    def test_adapter_for_polls_a_staged_store(self):
        self._stage_family()
        journal = ListJournal()
        app = adapter_for("grok-build", root=str(self.store),
                          journal=journal)
        self.assertIsInstance(app, SurfaceAdapter)
        self.assertEqual(app.surface, "grok-build")
        events = app.poll(T0 + 700)
        # Two headers, the spawn call and its output, the
        # child's two tool calls — every record the read
        # states, made ingestible exactly once.
        self.assertEqual(len(events), 6)
        self.assertEqual(len(journal.events), 6)
        for event in events:
            self.assertEqual(event.type, "surface.record")
            self.assertEqual(event.ingress, "grok-build")
            self.assertEqual(event.provenance, "observed")
            self.assertEqual(event.refs["surface"], "grok-build")
        keys = {e.source_key for e in events}
        self.assertEqual(keys, {
            f"grok-build:{PARENT}:{PARENT}:@0",
            f"grok-build:{CHILD}:{CHILD}:@0",
            f"grok-build:{PARENT}:{PARENT}:1",
            f"grok-build:{PARENT}:{PARENT}:2",
            f"grok-build:{CHILD}:{CHILD}:1",
            f"grok-build:{CHILD}:{CHILD}:2",
        })
        headers = {e.refs["session"]: e for e in events
                   if e.refs["record_type"] == "session_header"}
        self.assertEqual(headers[PARENT].occurred_at, T0)
        self.assertEqual(headers[CHILD].occurred_at, T0 + 61)
        # The cursor is kept: a second poll finds no new
        # ground, and a fresh Adapter over the same store
        # keys the same records identically.
        self.assertEqual(app.poll(T0 + 800), [])
        fresh = adapter_for("grok-build", root=str(self.store))
        self.assertEqual([e.dedupe_key for e in fresh.poll(T0 + 700)],
                         [e.dedupe_key for e in events])

    def test_the_handoff_record_carries_identity_only(self):
        # The finish discipline carries into make_ingestible
        # unchanged: the completion handoff's record states
        # its header's fields, and the event the app derives
        # from it carries the record's identity alone — no
        # item body rides it.
        self._stage_family(completed=T0 + 600)
        app = adapter_for("grok-build", root=str(self.store))
        events = app.poll(T0 + 700)
        handoffs = [e for e in events
                    if e.refs["item_type"] == "message"]
        self.assertEqual(len(handoffs), 1)
        event = handoffs[0]
        # The event carries the record's identity as its
        # hashed source — the identity dict and nothing
        # else is what the hash stands over.
        self.assertEqual(event.source_hash, hash_record({
            "agent": PARENT, "session": PARENT, "seq": "3",
            "type": "item", "item_type": "message",
            "created_at": iso_z(T0 + 600)}))
        self.assertNotIn("Subagent Progress", event.summary)
        self.assertEqual(event.occurred_at, T0 + 600)


SPECIMENS = (Path(os.path.expanduser(
    "~/workspace/goals/agent-coordination-system-on-github-projects"
    "/hidden_files/grok-session-2026-12-21/extracted/dd/repos")))
SPEC_PARENT = "01a296fd-9b2c-7a20-a831-98f28a1254ed"
SPEC_CHILD = "01a29747-fe04-7971-9e25-073a76cc964a"


class BatchDriver:
    """The Monitor tests' staging form: staged batches
    over a fixed record stream."""

    surface = "fixture"

    def __init__(self, batches):
        self.batches = list(batches)

    def read(self, cursor):
        index = int(cursor or 0)
        if index >= len(self.batches):
            return [], index
        return self.batches[index], index + 1


@unittest.skipUnless(SPECIMENS.is_dir(),
                     "the extracted Grok specimens do not stand here")
class SpecimenTests(unittest.TestCase):
    def test_the_specimen_store_reads_whole(self):
        driver = GrokBuildDriver(SPECIMENS)
        records, _ = driver.read(None)
        headers = [r for r in records
                   if r["record"].get("type") == "session_header"]
        summaries = list(SPECIMENS.glob("*/*/summary.json"))
        self.assertEqual(len(headers), len(summaries))
        sessions = {r["session"] for r in headers}
        self.assertIn(SPEC_PARENT, sessions)
        self.assertIn(SPEC_CHILD, sessions)
        # The known lineage's join and finish stand in the
        # parent's stream, keyed as the Monitor consumes:
        # the spawn output names the child, and its call
        # is the spawn call under the same call id.
        outputs = [r for r in records if r["session"] == SPEC_PARENT
                   and r["record"].get("item", {}).get("type")
                   == "function_call_output"
                   and SPEC_CHILD in r["record"]["item"]["output"]]
        self.assertEqual(len(outputs), 1)
        call_id = outputs[0]["record"]["item"]["call_id"]
        calls = [r for r in records if r["session"] == SPEC_PARENT
                 and r["record"].get("item", {}).get("name")
                 == "subagent.spawn"
                 and r["record"]["item"].get("call_id") == call_id]
        self.assertEqual(len(calls), 1)
        handoffs = [r for r in records if r["session"] == SPEC_PARENT
                    and r["record"].get("source")
                    == "runtime.subagent_progress"
                    and SPEC_CHILD in r["record"]["item"]["text"]]
        self.assertEqual(len(handoffs), 1)

    def test_specimen_movement_derives_through_the_monitor(self):
        driver = GrokBuildDriver(SPECIMENS)
        records, _ = driver.read(None)
        headers = [r for r in records
                   if r["record"].get("type") == "session_header"]
        rest = [r for r in records
                if r["record"].get("type") != "session_header"]
        mon = SurfaceMonitor(BatchDriver([headers, rest]))
        mon.poll(1_800_000_000.0)  # baseline over the headers
        events = mon.poll(1_800_000_100.0)
        started = [e for e in events
                   if e.type == "worker.started" and e.worker == SPEC_CHILD]
        self.assertEqual(len(started), 1)
        self.assertEqual(started[0].provenance, "observed")
        self.assertEqual(started[0].refs["parent"], SPEC_PARENT)
        # The stated label form over the brief's first
        # line, whole as the records state it: the line
        # runs on past its first sentence, and the form's
        # clause cut falls at the path's colon.
        self.assertEqual(
            started[0].label,
            "You are implementing DepthDriver issue #1853 "
            "in your own git worktree. Do not touch C")
        finished = [e for e in events
                    if e.type == "worker.finished"
                    and e.worker == SPEC_CHILD]
        self.assertEqual(len(finished), 1)


if __name__ == "__main__":
    unittest.main()
