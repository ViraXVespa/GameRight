from __future__ import annotations
from workersetkit import *  # noqa: F401,F403
import tempfile
import unittest
from pathlib import Path
from gameright.signal.flagemit import KIND  # noqa: E402
from gameright.signal.journal import open_journal  # noqa: E402
from gameright.signal.router import ORCHESTRATOR  # noqa: E402
from gameright.signal.workerset import (  # noqa: E402
    DESK_NO_JOURNAL, GRACE_SECONDS, OUT_OF_ORDER_FILL, REPORTED_STALL,
    SEAT_DUPLICATED, SEAT_NO_RECORD, STANDING_NO_SEAT, DeclaredOrder,
    Fill, LiveSeat, ReportedWorker, StandingWorker, canonical_ids,
    compare, compare_desks, compare_fills, compare_reported,
    desks_from_record, emit_worker_flags, flag_key, live_from_workers,
    reported_from_record, standing_from_record,
)
from workersetkit import HOUR, NOW, SHORT, standing


class FillComparison(unittest.TestCase):
    ORDER = DeclaredOrder(desk="GameRight", items=[
        "GameRight#1234", "GameRight#1315", "GameRight#1318"])

    def fill(self, item, reason="", at=NOW - 2 * HOUR):
        return Fill(desk="GameRight", item=item, reason=reason, at=at)

    def test_an_in_order_fill_flags_nowhere(self):
        divs = compare_fills([self.ORDER],
                             [self.fill("GameRight#1234")], NOW)
        self.assertEqual(divs, [])

    def test_a_deviating_fill_with_its_reason_flags_nowhere(self):
        divs = compare_fills(
            [self.ORDER],
            [self.fill("GameRight#1315", reason="the Author's word")],
            NOW)
        self.assertEqual(divs, [])

    def test_a_deviating_fill_without_a_reason_flags(self):
        divs = compare_fills([self.ORDER],
                             [self.fill("GameRight#1315")], NOW)
        self.assertEqual([d.form for d in divs], [OUT_OF_ORDER_FILL])
        self.assertEqual(divs[0].canonical, "GameRight#1315")
        self.assertEqual(divs[0].desk, "GameRight")
        self.assertTrue(divs[0].by_fill)
        self.assertEqual(divs[0].evidence["expected"], "GameRight#1234")

    def test_a_fill_the_order_never_declared_flags(self):
        divs = compare_fills([self.ORDER],
                             [self.fill("GameRight#9999")], NOW)
        self.assertEqual([d.form for d in divs], [OUT_OF_ORDER_FILL])
        self.assertEqual(divs[0].evidence["expected"], "GameRight#1234")

    def test_a_young_fill_is_within_grace(self):
        divs = compare_fills(
            [self.ORDER],
            [self.fill("GameRight#1315", at=NOW - 60.0)], NOW)
        self.assertEqual(divs, [])

    def test_fills_consume_the_order_as_they_stand(self):
        # The head is taken in order; the next head becomes
        # #1315, and a fill of #1318 ahead of it flags.
        divs = compare_fills(
            [self.ORDER],
            [self.fill("GameRight#1234", at=NOW - 3 * HOUR),
             self.fill("GameRight#1318", at=NOW - 2 * HOUR)], NOW)
        self.assertEqual([d.form for d in divs], [OUT_OF_ORDER_FILL])
        self.assertEqual(divs[0].evidence["expected"], "GameRight#1315")

    def test_the_fill_firing_is_by_fill_at_its_desk(self):
        div = compare_fills([self.ORDER],
                            [self.fill("GameRight#1315")], NOW)[0]
        emission, _state = emit_worker_flags([div], {}, NOW)
        self.assertEqual(len(emission.events), 1)
        event = emission.events[0]
        self.assertEqual(event.type, "triage.flagged")
        self.assertEqual(event.refs["desk"], "GameRight")
        self.assertEqual(event.refs["item"], "GameRight#1315")
        self.assertEqual(event.refs["expected"], "GameRight#1234")
        self.assertEqual(event.refs["flag"], OUT_OF_ORDER_FILL)
        self.assertEqual(event.refs["class"], OUT_OF_ORDER_FILL)
        self.assertNotIn("worker", event.refs)
        self.assertTrue(event.source_key.startswith(
            "triage-flag:fill:GameRight:GameRight#1315:"
            f"{OUT_OF_ORDER_FILL}:"))
        self.assertEqual(flag_key(div),
                         f"fill:GameRight:GameRight#1315:"
                         f"{OUT_OF_ORDER_FILL}")
        receivers = [s.receiver for s in emission.signals]
        self.assertEqual(receivers, ["GameRight", ORCHESTRATOR])


class Emission(unittest.TestCase):
    def divergence(self):
        return compare([standing(SHORT)], [], NOW)[0]

    def test_first_sight_fires_in_the_triage_flag_form(self):
        div = self.divergence()
        emission, _state = emit_worker_flags([div], {}, NOW)
        self.assertEqual(len(emission.events), 1)
        event = emission.events[0]
        self.assertEqual(event.type, KIND)
        self.assertEqual(event.type, "triage.flagged")
        self.assertEqual(event.provenance, "derived")
        self.assertEqual(event.ingress, "reconciler")
        self.assertEqual(event.sub_contact, "GameRight")
        self.assertEqual(event.refs["worker"], SHORT)
        self.assertEqual(event.refs["flag"], STANDING_NO_SEAT)
        self.assertEqual(event.refs["class"], STANDING_NO_SEAT)
        self.assertEqual(event.refs["desk"], "GameRight")
        self.assertTrue(event.source_key.startswith(
            f"triage-flag:worker:{SHORT}:{STANDING_NO_SEAT}:"))
        receivers = [s.receiver for s in emission.signals]
        self.assertEqual(receivers, ["GameRight", ORCHESTRATOR])
        self.assertTrue(all(s.kind == KIND for s in emission.signals))
        self.assertEqual(emission.fired, [flag_key(div)])

    def test_a_standing_episode_latches_then_clears(self):
        div = self.divergence()
        _e1, state = emit_worker_flags([div], {}, NOW)
        emission, state = emit_worker_flags([div], state, NOW + 1800.0)
        self.assertEqual(emission.events, [])
        self.assertEqual(emission.latched, [flag_key(div)])
        emission, state = emit_worker_flags([], state, NOW + 3600.0)
        self.assertEqual(emission.cleared, [flag_key(div)])
        self.assertEqual(state, {})
        # A recurrence is a new episode and fires again.
        emission, _state = emit_worker_flags([div], state, NOW + 5400.0)
        self.assertEqual(emission.fired, [flag_key(div)])

    def test_the_firing_reads_back_from_a_real_journal(self):
        div = self.divergence()
        emission, _state = emit_worker_flags([div], {}, NOW)
        with tempfile.TemporaryDirectory() as tmp:
            journal = open_journal(str(Path(tmp) / "journal.db"))
            for event in emission.events:
                journal.append(event)
            tail = journal.tail(10).events
            self.assertEqual(len(tail), 1)
            _seq, read = tail[0]
            self.assertEqual(read.type, "triage.flagged")
            self.assertEqual(read.source_key,
                             emission.events[0].source_key)
            self.assertEqual(read.refs["flag"], STANDING_NO_SEAT)
