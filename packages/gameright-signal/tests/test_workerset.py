"""The standing worker-set check (issue #1285): the
comparison's three divergence classes, the canonical join,
the grace, and the emission's episode discipline — proven
against staged sets, in the triage flags' standing form.

The journal half is proven as the board flags' is: a firing
appended into a real journal and read back from the journal
itself.
"""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.signal.flagemit import KIND  # noqa: E402
from gameright.signal.journal import open_journal  # noqa: E402
from gameright.signal.router import ORCHESTRATOR  # noqa: E402
from gameright.signal.sources import WorkerRecord  # noqa: E402
from gameright.signal.workerset import (  # noqa: E402
    DESK_NO_JOURNAL, GRACE_SECONDS, OUT_OF_ORDER_FILL, REPORTED_STALL,
    SEAT_DUPLICATED, SEAT_NO_RECORD, STANDING_NO_SEAT, DeclaredOrder,
    Fill, LiveSeat, ReportedWorker, StandingWorker, canonical_ids,
    compare, compare_desks, compare_fills, compare_reported,
    desks_from_record, emit_worker_flags, flag_key, live_from_workers,
    reported_from_record, standing_from_record,
)

NOW = 1_800_000_000.0
HOUR = 3600.0

FULL = "c793378f-1fd9-4a17-b044-42102efe7b93"
SHORT = "c793378f"
OTHER = "24a61c82-29c3-4c7c-b302-2a056596ba5b"
THIRD = "0b2c22b2-1111-4222-8333-444455556666"


def standing(name, desk="GameRight", last=NOW - 2 * HOUR, lifecycles=1):
    return StandingWorker(name=name, desk=desk, open_item="GameRight#1",
                          last=last, lifecycles=lifecycles)


def live(worker_id, desk="GameRight", started_at=NOW - 2 * HOUR):
    return LiveSeat(worker_id=worker_id, desk=desk, started_at=started_at)


class CanonicalJoin(unittest.TestCase):
    def test_short_and_full_join_on_the_shortest(self):
        canon = canonical_ids([FULL, SHORT])
        self.assertEqual(canon[FULL], SHORT)
        self.assertEqual(canon[SHORT], SHORT)

    def test_unrelated_ids_stand_apart(self):
        canon = canonical_ids([FULL, OTHER])
        self.assertEqual(canon[FULL], FULL)
        self.assertEqual(canon[OTHER], OTHER)

    def test_a_lone_full_form_is_its_own_canonical(self):
        self.assertEqual(canonical_ids([FULL])[FULL], FULL)


class Comparison(unittest.TestCase):
    def test_a_converged_set_diverges_nowhere(self):
        divs = compare([standing(SHORT)], [live(FULL)], NOW)
        self.assertEqual(divs, [])

    def test_standing_with_no_live_seat_flags(self):
        divs = compare([standing(SHORT)], [], NOW)
        self.assertEqual([d.form for d in divs], [STANDING_NO_SEAT])
        self.assertEqual(divs[0].canonical, SHORT)
        self.assertEqual(divs[0].desk, "GameRight")

    def test_a_fresh_standing_record_is_within_grace(self):
        divs = compare([standing(SHORT, last=NOW - 60.0)], [], NOW)
        self.assertEqual(divs, [])

    def test_a_live_seat_with_no_record_flags(self):
        divs = compare([], [live(FULL)], NOW)
        self.assertEqual([d.form for d in divs], [SEAT_NO_RECORD])
        self.assertEqual(divs[0].canonical, FULL)

    def test_a_just_spawned_seat_is_within_grace(self):
        divs = compare([], [live(FULL, started_at=NOW - 30.0)], NOW)
        self.assertEqual(divs, [])

    def test_a_seat_standing_twice_flags_duplicated(self):
        divs = compare(
            [standing(SHORT), standing(FULL)], [live(FULL)], NOW)
        self.assertEqual([d.form for d in divs], [SEAT_DUPLICATED])
        self.assertEqual(divs[0].canonical, SHORT)
        self.assertEqual(divs[0].evidence["forms"], [SHORT, FULL])

    def test_a_duplicated_unlived_seat_flags_both_classes(self):
        divs = compare([standing(SHORT), standing(FULL)], [], NOW)
        self.assertEqual({d.form for d in divs},
                         {SEAT_DUPLICATED, STANDING_NO_SEAT})

    def test_grace_is_the_stated_constant(self):
        self.assertEqual(GRACE_SECONDS, 600.0)
        divs = compare([standing(SHORT, last=NOW - GRACE_SECONDS - 1.0)],
                       [], NOW)
        self.assertEqual([d.form for d in divs], [STANDING_NO_SEAT])


class RecordAdapters(unittest.TestCase):
    def test_standing_from_record_takes_seat_form_only(self):
        record = {"workers": {
            "GameRight|" + SHORT: {
                "name": SHORT, "desk": "GameRight", "open": True,
                "openItem": "GameRight#1", "last": NOW - HOUR,
                "lifecycles": {"GameRight#1": {"last": "worker started"}},
            },
            "DepthDriver HQ|gpu-feeder": {
                "name": "gpu-feeder", "desk": "DepthDriver HQ",
                "open": True, "openItem": "job:1", "last": NOW - HOUR,
                "lifecycles": {},
            },
            "GameRight|" + OTHER: {
                "name": OTHER, "desk": "GameRight", "open": False,
                "openItem": None, "last": NOW - HOUR,
                "lifecycles": {"GameRight#2": {"last": "worker started"}},
            },
        }}
        out = standing_from_record(record)
        self.assertEqual([w.name for w in out], [SHORT])
        self.assertEqual(out[0].lifecycles, 1)

    def test_live_from_workers_takes_running_seats(self):
        records = [
            WorkerRecord(worker_id=FULL, sub_contact="GameRight",
                         state="running", started_at=NOW - HOUR,
                         last_heartbeat=NOW - 60.0),
            WorkerRecord(worker_id=OTHER, sub_contact="GameRight",
                         state="finished", started_at=NOW - HOUR,
                         last_heartbeat=NOW - 60.0),
        ]
        out = live_from_workers(records, NOW)
        self.assertEqual([s.worker_id for s in out], [FULL])

    def test_live_from_workers_drops_the_heartbeat_missed(self):
        # A running record whose heartbeat stands older than
        # its declared interval is dead by the runtime
        # adapter's derivation — a seat whose parent died
        # with it leaves exactly this shape, and it is no
        # live seat.
        records = [
            WorkerRecord(worker_id=FULL, sub_contact="GameRight",
                         state="running", started_at=NOW - 30 * HOUR,
                         last_heartbeat=NOW - 30 * HOUR),
            WorkerRecord(worker_id=OTHER, sub_contact="GameRight",
                         state="running", started_at=NOW - HOUR,
                         last_heartbeat=NOW - 30.0),
        ]
        out = live_from_workers(records, NOW)
        self.assertEqual([s.worker_id for s in out], [OTHER])


class DeskComparison(unittest.TestCase):
    def test_desks_from_record_reads_the_records_desk_map(self):
        # Presence is read as the record evidences it
        # (GR #1436): the record's desk map carries the
        # declared population whole, so a standing entry
        # alone is not presence — a last moment or a
        # worker is. Cutter stands in the map unmoved and
        # reads absent; GameRight and Isekai carry
        # presence and read present.
        record = {"desks": {
                      "GameRight": {"name": "GameRight",
                                    "workers": ["GameRight|w1"],
                                    "last": 1700000000.0},
                      "Isekai": {"name": "Isekai",
                                 "workers": [],
                                 "last": 1700000000.0},
                      "Cutter": {"name": "Cutter",
                                 "workers": [], "last": None}},
                  "workers": {}}
        self.assertEqual(desks_from_record(record),
                         {"GameRight", "Isekai"})
        self.assertEqual(desks_from_record({}), set())

    def test_a_live_seat_under_an_absent_desk_flags_by_desk(self):
        divs = compare_desks([live(FULL, desk="Isekai")],
                             {"GameRight"}, NOW)
        self.assertEqual([d.form for d in divs], [DESK_NO_JOURNAL])
        self.assertEqual(divs[0].canonical, "Isekai")
        self.assertEqual(divs[0].desk, "Isekai")
        self.assertTrue(divs[0].by_desk)
        self.assertEqual(
            [s["worker_id"] for s in divs[0].evidence["live"]], [FULL])

    def test_a_present_desk_flags_nowhere(self):
        divs = compare_desks([live(FULL, desk="GameRight")],
                             {"GameRight"}, NOW)
        self.assertEqual(divs, [])

    def test_a_young_desk_is_within_grace(self):
        divs = compare_desks(
            [live(FULL, desk="Isekai", started_at=NOW - 60.0)],
            {"GameRight"}, NOW)
        self.assertEqual(divs, [])

    def test_an_unattributed_seat_groups_under_no_desk(self):
        divs = compare_desks([live(FULL, desk="")], {"GameRight"}, NOW)
        self.assertEqual(divs, [])

    def test_the_desk_firing_is_by_desk_not_by_worker(self):
        div = compare_desks([live(FULL, desk="Isekai")],
                            {"GameRight"}, NOW)[0]
        emission, _state = emit_worker_flags([div], {}, NOW)
        self.assertEqual(len(emission.events), 1)
        event = emission.events[0]
        self.assertEqual(event.type, "triage.flagged")
        self.assertEqual(event.refs["desk"], "Isekai")
        self.assertEqual(event.refs["flag"], DESK_NO_JOURNAL)
        self.assertEqual(event.refs["class"], DESK_NO_JOURNAL)
        self.assertNotIn("worker", event.refs)
        self.assertTrue(event.source_key.startswith(
            f"triage-flag:desk:Isekai:{DESK_NO_JOURNAL}:"))
        self.assertEqual(emission.fired, [flag_key(div)])
        self.assertEqual(flag_key(div),
                         f"desk:Isekai:{DESK_NO_JOURNAL}")
        receivers = [s.receiver for s in emission.signals]
        self.assertEqual(receivers, ["Isekai", ORCHESTRATOR])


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
