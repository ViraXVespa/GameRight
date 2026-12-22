"""The Surface Realizer (GR #1725): consumption contained
in the per-surface Adapter. The start pull stands a fresh
Realizer at the journal's head; the consume cycle realizes
the delta past the kept cursor through the surface's
realization driver and advances over exactly that ground;
the push form drives the cycle from the journal's own
appended-row notices; and a journal entry's accompanying
fields — the flags value among them — ride its notice
whole.

The journal is the standing SQLite store in a temp dir;
the surface is a specimen driver in GR #1723's shape, and
the Muse driver set stands as the registry's proof.
"""

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.signal.envelope import make_event  # noqa: E402
from gameright.signal.journal import ReadResult, SqliteJournal  # noqa: E402
from gameright.signal.surfaceadapter import (  # noqa: E402
    RealizationDriver, SurfaceAdapter, SurfaceNotice,
)
from gameright.signal.surfacerealizer import (  # noqa: E402
    SurfaceRealizer, realizer_for,
)

T0 = 1_800_000_000.0


def movement(kind, key, at=T0, **fields):
    fields.setdefault("refs", {"surface": "specimen"})
    return make_event(
        kind, occurred_at=at, observed_at=at, provenance="reported",
        source_key=key, ingress="specimen",
        summary=f"specimen {kind}", **fields)


class SpecimenRealization(RealizationDriver):
    """A specimen surface's outbound driver: every event
    becomes a notice, except the kind it declines."""

    surface = "specimen"

    def make_surface(self, event):
        if event.type == "specimen.declined":
            return None
        return SurfaceNotice(
            surface="specimen", kind="notify", event_type=event.type,
            summary=event.summary, refs=dict(event.refs), target="specimen")


def specimen_realizer(journal, delivered, cursor=None):
    adapter = SurfaceAdapter(
        "specimen", realization=SpecimenRealization(), deliver=delivered.append)
    return SurfaceRealizer(adapter, journal, cursor=cursor)


class ConsumeCycleTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.journal = SqliteJournal(Path(self.tmp.name) / "journal.db")
        self.delivered = []

    def tearDown(self):
        self.journal.close()
        self.tmp.cleanup()

    def test_start_pull_stands_at_head_and_consume_takes_only_new(self):
        self.journal.append(movement("worker.started", "k:1"))
        realizer = specimen_realizer(self.journal, self.delivered)
        self.assertEqual(realizer.start(), 1)
        notices, dead = realizer.consume()
        self.assertEqual(notices, [])  # history is the views' business
        self.assertEqual(dead, [])
        self.journal.append(movement("worker.finished", "k:2"))
        notices, _dead = realizer.consume()
        self.assertEqual([n.event_type for n in notices], ["worker.finished"])
        self.assertEqual(self.delivered, notices)
        self.assertEqual(realizer.frontier(), 2)
        self.assertEqual(realizer.consume(), ([], []))  # no new ground

    def test_kept_cursor_resumes_over_the_gap(self):
        self.journal.append(movement("worker.started", "k:1"))
        self.journal.append(movement("worker.finished", "k:2"))
        realizer = specimen_realizer(self.journal, self.delivered, cursor=1)
        notices, _dead = realizer.consume()
        self.assertEqual([n.event_type for n in notices], ["worker.finished"])
        self.assertEqual(realizer.frontier(), 2)

    def test_declined_events_are_consumed_with_their_ground(self):
        realizer = specimen_realizer(self.journal, self.delivered, cursor=0)
        self.journal.append(movement("specimen.declined", "k:1"))
        self.journal.append(movement("worker.started", "k:2"))
        notices, _dead = realizer.consume()
        self.assertEqual([n.event_type for n in notices], ["worker.started"])
        self.assertEqual(realizer.frontier(), 2)
        self.assertEqual(realizer.consume(), ([], []))

    def test_follow_refused_in_plain_words_where_no_push_stands(self):
        realizer = specimen_realizer(self.journal, self.delivered)
        with self.assertRaises(ValueError) as caught:
            list(realizer.follow())
        self.assertIn("cannot push", str(caught.exception))
        self.assertIn("consume cycle polled", str(caught.exception))


class FakePushJournal:
    """A journal in the interface's shape that pushes: its
    subscribe yields appended-row notices for the rows its
    script names, and its read serves them as events."""

    def __init__(self, rows):
        self.rows = rows  # [(seq, event)]
        self.dead = []

    def tail(self, n=1):
        result = ReadResult()
        if self.rows:
            result.events = self.rows[-n:]
        return result

    def read(self, from_seq=1, limit=None):
        result = ReadResult()
        result.events = [row for row in self.rows if row[0] >= from_seq]
        if limit is not None:
            result.events = result.events[:limit]
        return result

    def subscribe(self, timeout=None):
        for seq, _event in self.rows:
            yield type("AppendNotice", (), {"seq": seq})()


class PushFormTest(unittest.TestCase):
    def test_follow_drives_a_cycle_per_notice(self):
        journal = FakePushJournal([
            (1, movement("worker.started", "k:1")),
            (2, movement("worker.finished", "k:2")),
        ])
        delivered = []
        realizer = specimen_realizer(journal, delivered, cursor=0)
        cycles = list(realizer.follow())
        self.assertEqual(len(cycles), 2)
        self.assertEqual(
            [n.event_type for notices, _ in cycles for n in notices],
            ["worker.started", "worker.finished"])
        self.assertEqual(realizer.frontier(), 2)

    def test_dead_letter_stands_in_the_result_and_the_cursor_passes(self):
        journal = FakePushJournal([(2, movement("worker.started", "k:2"))])
        journal.read = lambda from_seq=1, limit=None: ReadResult(
            events=[(2, movement("worker.started", "k:2"))],
            dead_letters=[(1, "UnknownSchema: specimen")])
        delivered = []
        realizer = specimen_realizer(journal, delivered, cursor=0)
        notices, dead = realizer.consume()
        self.assertEqual([n.event_type for n in notices], ["worker.started"])
        self.assertEqual(dead, [(1, "UnknownSchema: specimen")])
        self.assertEqual(realizer.frontier(), 2)


class AccompanyingFieldsTest(unittest.TestCase):
    def test_the_entry_fields_ride_the_notice_whole(self):
        delivered = []
        adapter = SurfaceAdapter(
            "specimen", realization=SpecimenRealization(),
            deliver=delivered.append)
        event = movement(
            "principal.directed", "k:9", sub_contact="GameRight",
            refs={"surface": "specimen", "flags": "facepalm",
                  "issue_ref": "GameRight#1730"},
            line="the author directs a desk", label="a piece of work",
            phase="implement", door="signal.adapter")
        notices = adapter.notify([event])
        self.assertEqual(len(notices), 1)
        notice = notices[0]
        self.assertEqual(notice.fields["flags"], "facepalm")
        self.assertEqual(notice.fields["line"], "the author directs a desk")
        self.assertEqual(notice.fields["label"], "a piece of work")
        self.assertEqual(notice.fields["phase"], "implement")
        self.assertEqual(notice.fields["door"], "signal.adapter")
        # Refs ride whole beside the fields, the flags among them.
        self.assertEqual(notice.refs["flags"], "facepalm")
        self.assertEqual(notice.to_dict()["fields"]["flags"], "facepalm")

    def test_a_driver_stated_field_stands_over_the_apps_fill(self):
        class StatingDriver(RealizationDriver):
            surface = "specimen"

            def make_surface(self, event):
                return SurfaceNotice(
                    surface="specimen", kind="notify",
                    event_type=event.type, summary=event.summary,
                    refs=dict(event.refs), target="specimen",
                    fields={"line": "the driver's own words"})

        adapter = SurfaceAdapter("specimen", realization=StatingDriver())
        event = movement("worker.started", "k:1", line="the event's line")
        notice = adapter.notify([event])[0]
        self.assertEqual(notice.fields["line"], "the driver's own words")

    def test_an_event_carrying_nothing_yields_empty_fields(self):
        adapter = SurfaceAdapter(
            "specimen", realization=SpecimenRealization())
        notice = adapter.notify([movement("worker.started", "k:1")])[0]
        self.assertEqual(notice.fields, {})


class RegistryTest(unittest.TestCase):
    def test_realizer_for_the_registered_surface(self):
        with tempfile.TemporaryDirectory() as tmp:
            journal = SqliteJournal(Path(tmp) / "journal.db")
            try:
                realizer = realizer_for("muse", journal, root=tmp)
                self.assertEqual(realizer.surface, "muse")
                self.assertEqual(realizer.start(), 0)
            finally:
                journal.close()

    def test_unregistered_surface_refused_in_plain_words(self):
        with tempfile.TemporaryDirectory() as tmp:
            journal = SqliteJournal(Path(tmp) / "journal.db")
            try:
                with self.assertRaises(ValueError) as caught:
                    realizer_for("no-such-surface", journal)
                self.assertIn("registering", str(caught.exception))
            finally:
                journal.close()


if __name__ == "__main__":
    unittest.main()
