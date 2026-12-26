from __future__ import annotations
from workersetkit import *  # noqa: F401,F403
import tempfile
import unittest
from pathlib import Path
from gameright.signal.journal import open_journal  # noqa: E402
from gameright.signal.workerset import (  # noqa: E402
    DESK_NO_JOURNAL, GRACE_SECONDS, OUT_OF_ORDER_FILL, REPORTED_STALL,
    SEAT_DUPLICATED, SEAT_NO_RECORD, STANDING_NO_SEAT, DeclaredOrder,
    Fill, LiveSeat, ReportedWorker, StandingWorker, canonical_ids,
    compare, compare_desks, compare_fills, compare_reported,
    desks_from_record, emit_worker_flags, flag_key, live_from_workers,
    reported_from_record, standing_from_record,
)
from workersetkit import FULL, HOUR, NOW, standing


class ReportedPath(unittest.TestCase):
    """Issue #1389: the reported-path-only ingress — its
    workers judged on their reported path alone, a missing
    finish read as an observed stall, never a death."""

    def reported(self, name="slice-12", desk="Grok",
                 last=NOW - 2 * HOUR, lifecycles=1):
        return ReportedWorker(name=name, desk=desk,
                              open_item="GameRight#1390", last=last,
                              lifecycles=lifecycles)

    def test_a_declared_desks_worker_escapes_the_seat_comparison(self):
        # A UUID-named worker under a declared desk, standing
        # with no live seat: the seat comparison would call
        # it a seat that failed to dissolve. Under the
        # declaration it is not judged there at all.
        seated = [standing(FULL, desk="Grok")]
        self.assertEqual(
            [d.form for d in compare(seated, [], NOW)],
            [STANDING_NO_SEAT])
        self.assertEqual(
            compare(seated, [], NOW, reported_desks={"Grok"}), [])

    def test_an_undeclared_desk_reads_exactly_as_before(self):
        seated = [standing(FULL, desk="GameRight")]
        self.assertEqual(
            [d.form for d in compare(seated, [], NOW,
                                     reported_desks={"Grok"})],
            [STANDING_NO_SEAT])

    def test_reported_from_record_takes_declared_desks_any_name(self):
        record = {"workers": {
            "Grok|slice-12": {
                "name": "slice-12", "desk": "Grok", "open": True,
                "openItem": "GameRight#1390", "last": NOW - 2 * HOUR,
                "lifecycles": {"k": 1}},
            "Grok|done-1": {
                "name": "done-1", "desk": "Grok", "open": False,
                "openItem": None, "last": NOW - HOUR,
                "lifecycles": {"k": 1}},
            "GameRight|" + FULL: {
                "name": FULL, "desk": "GameRight", "open": True,
                "openItem": "GameRight#1", "last": NOW - 2 * HOUR,
                "lifecycles": {"k": 1}},
        }}
        out = reported_from_record(record, {"Grok"})
        self.assertEqual([w.name for w in out], ["slice-12"])
        self.assertEqual(out[0].desk, "Grok")
        self.assertEqual(reported_from_record(record, set()), [])

    def test_a_missing_finish_past_the_timer_is_an_observed_stall(self):
        divs = compare_reported([self.reported()], NOW)
        self.assertEqual([d.form for d in divs], [REPORTED_STALL])
        div = divs[0]
        self.assertTrue(div.by_reported)
        self.assertEqual(div.canonical, "slice-12")
        self.assertEqual(div.desk, "Grok")
        self.assertEqual(div.evidence["reading"], "observed")
        self.assertIn("no death is inferred", div.detail)

    def test_inside_the_timer_flags_nowhere(self):
        fresh = self.reported(last=NOW - 60.0)
        self.assertEqual(compare_reported([fresh], NOW), [])

    def test_a_declared_timer_overrides_the_default(self):
        worker = self.reported(last=NOW - 120.0)
        self.assertEqual(compare_reported([worker], NOW), [])
        divs = compare_reported([worker], NOW, timers={"Grok": 60.0})
        self.assertEqual([d.form for d in divs], [REPORTED_STALL])
        self.assertEqual(divs[0].evidence["stall_after"], 60.0)

    def test_the_stall_firing_is_marked_observed_and_latches(self):
        div = compare_reported([self.reported()], NOW)[0]
        self.assertEqual(flag_key(div),
                         f"reported:Grok:slice-12:{REPORTED_STALL}")
        emission, state = emit_worker_flags([div], {}, NOW)
        self.assertEqual(len(emission.events), 1)
        event = emission.events[0]
        self.assertEqual(event.type, "triage.flagged")
        self.assertEqual(event.refs["flag"], REPORTED_STALL)
        self.assertEqual(event.refs["worker"], "slice-12")
        self.assertEqual(event.refs["desk"], "Grok")
        self.assertEqual(event.refs["observed"], "reported-path")
        self.assertTrue(event.source_key.startswith(
            f"triage-flag:reported:Grok:slice-12:{REPORTED_STALL}:"))
        # Latched while it stands; cleared when the finish lands.
        emission, state = emit_worker_flags([div], state, NOW + 1800.0)
        self.assertEqual(emission.events, [])
        self.assertEqual(emission.latched, [flag_key(div)])
        emission, state = emit_worker_flags([], state, NOW + 3600.0)
        self.assertEqual(emission.cleared, [flag_key(div)])

    def test_the_stall_firing_reads_back_from_a_real_journal(self):
        div = compare_reported([self.reported()], NOW)[0]
        emission, _state = emit_worker_flags([div], {}, NOW)
        with tempfile.TemporaryDirectory() as tmp:
            journal = open_journal(str(Path(tmp) / "journal.db"))
            for event in emission.events:
                journal.append(event)
            tail = journal.tail(10).events
            self.assertEqual(len(tail), 1)
            _seq, read = tail[0]
            self.assertEqual(read.type, "triage.flagged")
            self.assertEqual(read.refs["flag"], REPORTED_STALL)
            self.assertEqual(read.refs["observed"], "reported-path")


if __name__ == "__main__":
    unittest.main()
