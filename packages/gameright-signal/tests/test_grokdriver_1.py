from __future__ import annotations
from grokdriverkit import *  # noqa: F401,F403
import json
import tempfile
import unittest
from pathlib import Path
from gameright.signal.grokdriver import GrokCliDriver
from gameright.signal.surfacemonitor import SurfaceMonitor
from grokdriverkit import BatchDriver, CHILD, PARENT, SPECIMENS, SPEC_CHILD, SPEC_PARENT, T0, grok_iso, tool_call, write_meta, write_session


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
        mon = SurfaceMonitor(GrokCliDriver(self.store))
        self.assertEqual(mon.poll(T0 + 700), [])
        self.assertEqual(mon.poll(T0 + 800), [])

    def test_a_spawn_after_baseline_derives_started_label_activity(self):
        mon = SurfaceMonitor(GrokCliDriver(self.store))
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
            # The per-tool display forms (GR #2422 slice D):
            # an exec states its command's head; a read
            # states `read {filename}` over target_file,
            # the key no digest key named before the rule.
            "git status --short",
            "read x.md",
        ])

    def test_the_finish_derives_from_the_spawn_record(self):
        mon = SurfaceMonitor(GrokCliDriver(self.store))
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
        mon = SurfaceMonitor(GrokCliDriver(self.store))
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
        driver = GrokCliDriver(self.store)
        records, cursor = driver.read(None)
        self.assertTrue(records)
        again, _ = driver.read(cursor)
        self.assertEqual(again, [])

    def test_a_missing_store_reads_empty(self):
        driver = GrokCliDriver(Path(self.tmp.name) / "absent")
        records, _ = driver.read(None)
        self.assertEqual(records, [])


@unittest.skipUnless(SPECIMENS.is_dir(),
                     "the extracted Grok specimens do not stand here")
class SpecimenTests(unittest.TestCase):
    def test_the_specimen_store_reads_whole(self):
        driver = GrokCliDriver(SPECIMENS)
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
        driver = GrokCliDriver(SPECIMENS)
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
