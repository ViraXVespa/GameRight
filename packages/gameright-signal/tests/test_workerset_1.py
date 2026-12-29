from __future__ import annotations
from workersetkit import *  # noqa: F401,F403
import unittest
from gameright.signal.signals import ORCHESTRATOR  # noqa: E402
from gameright.signal.sources import WorkerRecord  # noqa: E402
from gameright.signal.workerset import (  # noqa: E402
    DESK_NO_JOURNAL, GRACE_SECONDS, OUT_OF_ORDER_FILL, REPORTED_STALL,
    SEAT_DUPLICATED, SEAT_NO_RECORD, STANDING_NO_SEAT, DeclaredOrder,
    Fill, LiveSeat, ReportedWorker, StandingWorker, canonical_ids,
    compare, compare_desks, compare_fills, compare_reported,
    desks_from_record, emit_worker_flags, flag_key, live_from_workers,
    reported_from_record, standing_from_record,
)
from workersetkit import FULL, HOUR, NOW, OTHER, SHORT, live, standing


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
