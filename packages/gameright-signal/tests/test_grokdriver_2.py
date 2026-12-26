from __future__ import annotations
from grokdriverkit import *  # noqa: F401,F403
import tempfile
import unittest
from pathlib import Path
from gameright.signal.envelope import hash_record
from gameright.signal.grokdriver import GrokBuildDriver
from gameright.signal.surfaceadapter import (
    IngestionDriver, SurfaceAdapter, adapter_for,
)
from grokdriverkit import CHILD, ListJournal, PARENT, T0, iso_z, tool_call, write_meta, write_session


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


if __name__ == "__main__":
    unittest.main()
