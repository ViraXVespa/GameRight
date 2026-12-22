"""The Surface Adapter (GR #1723): the app's governing
logics stand uniform while the surface's difference rides
its drivers — and a new surface is added by registering
its drivers, never by forking the app.

The Muse driver set is exercised against a specimen
agents root in the surface's own layout: one folder per
agent, one transcript per session under ``sessions/``.
"""

import json
import tempfile
import unittest
from pathlib import Path

from gameright.signal.envelope import make_event
from gameright.signal.musedriver import ClaudeIngestion, ClaudeRealization
from gameright.signal.surfaceadapter import (
    IngestionDriver, RealizationDriver, SurfaceAdapter, SurfaceNotice,
    adapter_for, register_driver,
)

T0 = 1_800_000_000.0


class ListJournal:
    def __init__(self):
        self.events = []

    def append(self, event):
        self.events.append(event)


class CountingDriver(IngestionDriver, RealizationDriver):
    """A specimen surface in miniature: records are words,
    each made ingestible as an event keyed by the word."""

    surface = "specimen"

    def __init__(self, words):
        self.words = list(words)

    def read(self, cursor):
        cursor = int(cursor or 0)
        return self.words[cursor:], len(self.words)

    def make_ingestible(self, raw, now):
        return make_event(
            "surface.record", occurred_at=now, observed_at=now,
            provenance="observed", source_key=f"specimen:{raw}",
            source_record={"word": raw}, ingress="specimen",
            refs={"surface": "specimen"}, summary=f"specimen record {raw}")

    def make_surface(self, event):
        return SurfaceNotice(
            surface="specimen", kind="notify", event_type=event.type,
            summary=event.summary, refs=dict(event.refs), target="specimen")


class AppTest(unittest.TestCase):
    def test_poll_appends_dedupes_and_keeps_cursor(self):
        journal = ListJournal()
        driver = CountingDriver(["a", "b"])
        app = SurfaceAdapter("specimen", ingestion=driver, journal=journal)
        events = app.poll(T0)
        self.assertEqual([e.source_key for e in events],
                         ["specimen:a", "specimen:b"])
        self.assertEqual(len(journal.events), 2)
        self.assertEqual(app.poll(T0 + 1), [])  # cursor kept: no new ground
        driver.words.append("c")
        self.assertEqual([e.source_key for e in app.poll(T0 + 2)], ["specimen:c"])

    def test_notify_delivers_notices(self):
        delivered = []
        driver = CountingDriver([])
        app = SurfaceAdapter("specimen", realization=driver,
                             deliver=delivered.append)
        event = driver.make_ingestible("a", T0)
        notices = app.notify([event])
        self.assertEqual(len(notices), 1)
        self.assertEqual(delivered, notices)
        self.assertEqual(notices[0].target, "specimen")

    def test_new_surface_by_registration_only(self):
        register_driver("specimen", lambda **kw: SurfaceAdapter(
            "specimen", ingestion=CountingDriver(["x"]), **kw))
        app = adapter_for("specimen")
        self.assertEqual(app.surface, "specimen")
        self.assertEqual(len(app.poll(T0)), 1)

    def test_unregistered_surface_refused_in_plain_words(self):
        with self.assertRaises(ValueError) as caught:
            adapter_for("no-such-surface")
        self.assertIn("registering", str(caught.exception))


def write_session(root: Path, agent: str, session: str, lines: list) -> Path:
    folder = root / f"agent-{agent}" / "sessions"
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{session}.jsonl"
    path.write_text("".join(json.dumps(line) + "\n" for line in lines),
                    encoding="utf-8")
    return path


HEADER = {"type": "session_header", "version": 1, "session_id": "s-1",
          "agent_id": "a-1", "created_at": "2026-12-21T00:00:00+00:00"}
ITEM = {"type": "item", "seq": 0, "source": "runtime",
        "created_at": "2026-12-21T00:00:01+00:00",
        "item": {"type": "message", "role": "user"}}


class ClaudeDriverTest(unittest.TestCase):
    def test_ingest_reads_sessions_and_keys_stably(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_session(root, "a-1", "s-1", [HEADER, ITEM])
            app = adapter_for("muse", root=str(root), journal=ListJournal())
            events = app.poll(T0)
            self.assertEqual([e.type for e in events],
                             ["surface.record", "surface.record"])
            self.assertEqual(events[0].source_key, "muse:a-1:s-1:@0")
            self.assertEqual(events[1].source_key, "muse:a-1:s-1:0")
            self.assertEqual(events[1].refs["item_type"], "message")
            self.assertEqual(app.poll(T0 + 1), [])  # nothing new
            # A fresh process over the same ground keys identically.
            fresh = adapter_for("muse", root=str(root))
            self.assertEqual([e.dedupe_key for e in fresh.poll(T0)], 
                             [e.dedupe_key for e in events])

    def test_ingest_takes_only_new_lines(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = write_session(root, "a-1", "s-1", [HEADER])
            driver = ClaudeIngestion(root)
            raw, cursor = driver.read(None)
            self.assertEqual(len(raw), 1)
            with path.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(ITEM) + "\n")
            raw, cursor = driver.read(cursor)
            self.assertEqual(len(raw), 1)
            self.assertEqual(raw[0]["record"]["type"], "item")
            raw, _ = driver.read(cursor)
            self.assertEqual(raw, [])

    def test_realization_addresses_the_named_session(self):
        event = make_event(
            "worker.started", occurred_at=T0, observed_at=T0,
            provenance="reported", source_key="k",
            refs={"session": "s-9"}, summary="a worker started")
        notice = ClaudeRealization().make_surface(event)
        self.assertEqual(notice.surface, "muse")
        self.assertEqual(notice.target, "s-9")
        self.assertEqual(notice.event_type, "worker.started")


if __name__ == "__main__":
    unittest.main()
