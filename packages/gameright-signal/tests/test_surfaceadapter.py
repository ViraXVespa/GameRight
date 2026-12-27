"""The Surface Adapter (GR #1723): the app's governing
logics stand uniform while the surface's difference rides
its drivers — and a new surface is added by registering
its drivers, never by forking the app.

The Muse driver set is exercised against a specimen row
source in the runtime store's own shape (GR #2144): agent
rows keyed by agent id, and transcript item rows per agent
— a subagent's transcript keyed on its agent id, as the
store keys it.
"""

import unittest

from gameright.signal.envelope import make_event
from gameright.signal.musedriver import (
    ClaudeRealization, ClaudeTableIngestion, RowSource,
)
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


BORN = 1_800_000_000.0


class FixtureSource(RowSource):
    """The runtime store's shape in miniature: agent rows
    and per-agent item rows, appended as the work happens."""

    def __init__(self):
        self.agents = []
        self._rows = {}

    def add_agent(self, agent_id, born):
        self.agents.append({"agent_id": agent_id, "created_at": born})

    def add_item(self, agent_id, seq, item, *, source="runtime",
                 row_created_at=None):
        self._rows.setdefault(agent_id, []).append({
            "seq": seq, "source": source, "item": item,
            "row_created_at": row_created_at,
            "created_at": "2026-12-21T00:00:01+00:00",
        })

    def agents_since(self, watermark):
        return [row for row in self.agents
                if float(row["created_at"]) > watermark]

    def items(self, agent_id, after_seq):
        rows = [row for row in self._rows.get(agent_id, [])
                if int(row["seq"]) > after_seq]
        return sorted(rows, key=lambda row: int(row["seq"]))


class ClaudeDriverTest(unittest.TestCase):
    def test_ingest_reads_tables_and_keys_stably(self):
        source = FixtureSource()
        source.add_agent("a-1", BORN)
        source.add_item("a-1", 0, {"type": "message", "role": "user"},
                        row_created_at=BORN + 1)
        app = adapter_for("muse", source=source, journal=ListJournal())
        events = app.poll(T0)
        self.assertEqual([e.type for e in events],
                         ["surface.record", "surface.record"])
        self.assertEqual(events[0].source_key, "muse:a-1:a-1:@0")
        self.assertEqual(events[1].source_key, "muse:a-1:a-1:0")
        self.assertEqual(events[1].refs["item_type"], "message")
        self.assertEqual(app.poll(T0 + 1), [])  # nothing new
        # A fresh process over the same ground keys identically.
        fresh = adapter_for("muse", source=source)
        self.assertEqual([e.dedupe_key for e in fresh.poll(T0)],
                         [e.dedupe_key for e in events])

    def test_ingest_takes_only_new_rows(self):
        source = FixtureSource()
        source.add_agent("a-1", BORN)
        driver = ClaudeTableIngestion(source)
        raw, cursor = driver.read(None)
        self.assertEqual(len(raw), 1)
        self.assertEqual(raw[0]["record"]["type"], "session_header")
        source.add_item("a-1", 0, {"type": "message", "role": "user"},
                        row_created_at=BORN + 1)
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
