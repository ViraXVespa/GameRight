"""The state fold (GR #1260): the host-side port of the
page's fold, held to the page's own derivations — the
lifecycle matching (#1222), the GPU aliasing (#1179), the
figures' counting, the monitors' derived series, and the
patch between two records.

The suite in unittest form — CI's suites run unittest
discovery in a plain interpreter, the house's standing form.
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.signal import statefold  # noqa: E402
from gameright.signal.envelope import make_event  # noqa: E402

NOW = 1_800_000_000.0


def ev(type_, at, **fields):
    fields.setdefault("provenance", "reported")
    fields.setdefault("ingress", "test")
    return make_event(
        type_, occurred_at=at, observed_at=at,
        source_key=fields.pop("source_key", f"{type_}:{at}:{len(str(fields))}"),
        source_record={}, **fields)


def record(events, now=NOW, samples=()):
    pairs = [(i + 1, e) for i, e in enumerate(events)]
    return statefold.build_record(pairs, now=now, samples=list(samples))


class LifecycleMatchingTests(unittest.TestCase):
    def test_split_forms_close_one_lifecycle(self):
        # A started carrying no item ref and a finished
        # carrying one are one lifecycle (#1222): the worker
        # stands nowhere in the open set.
        rec = record([
            ev("worker.started", NOW - 3000, worker="w-split",
               sub_contact="GameRight desk", refs={"issue_ref": ""}),
            ev("worker.finished", NOW - 2000, worker="w-split",
               sub_contact="GameRight desk",
               refs={"issue_ref": "GameRight#1244"}),
        ])
        worker = rec["workers"]["GameRight desk|w-split"]
        self.assertFalse(worker["open"])

    def test_duplicate_started_keeps_the_earliest_start(self):
        rec = record([
            ev("worker.started", NOW - 3600, worker="w-dupe",
               sub_contact="GameRight desk",
               refs={"issue_ref": "GameRight#1243"}),
            ev("worker.started", NOW - 3540, worker="w-dupe",
               sub_contact="GameRight desk",
               refs={"issue_ref": "GameRight#1243"}),
        ])
        worker = rec["workers"]["GameRight desk|w-dupe"]
        self.assertTrue(worker["open"])
        (lc,) = worker["lifecycles"].values()
        self.assertEqual(lc["startedAt"], (NOW - 3600) * 1000)
        self.assertEqual(lc["segmentAt"], (NOW - 3540) * 1000)

    def test_phase_and_door_ride_the_open_lifecycle(self):
        rec = record([
            ev("worker.started", NOW - 600, worker="w1",
               sub_contact="GameRight desk",
               refs={"issue_ref": "GameRight#1260"},
               phase="implement", door="state batch"),
        ])
        worker = rec["workers"]["GameRight desk|w1"]
        self.assertEqual(worker["statedPhase"], "implement")
        self.assertEqual(worker["statedDoor"], "state batch")
        self.assertEqual(worker["openItem"], "GameRight#1260")


class GpuAliasingTests(unittest.TestCase):
    def test_a_late_alias_merges_the_job_id_keyed_record(self):
        rec = record([
            ev("gpu.job_started", NOW - 900, provenance="observed",
               refs={"job_id": "job-7", "job_title": "mesh bake",
                     "job_class": "productive"}),
            ev("gpu.job_queued", NOW - 800, provenance="observed",
               refs={"job_id": "job-7", "feeder_entry": "entry-3",
                     "job_title": "mesh bake"}),
        ])
        jobs = rec["gpu"]["jobs"]
        self.assertEqual(list(jobs), ["entry-3"])
        job = jobs["entry-3"]
        self.assertEqual(job["status"], "running")
        self.assertEqual(job["startedAt"], (NOW - 900) * 1000)
        self.assertEqual(rec["gpu"]["tenant"], "entry-3")

    def test_a_queued_job_stands_staged_and_the_lane_held(self):
        rec = record([
            ev("gpu.job_queued", NOW - 60, provenance="observed",
               refs={"job_id": "job-8", "job_title": "smoke run"}),
        ])
        self.assertIsNone(rec["gpu"]["tenant"])
        self.assertEqual(rec["gpu"]["staged"], ["job-8"])
        self.assertTrue(rec["gpu"]["held"])
        self.assertFalse(rec["gpu"]["rest"])


class FiguresAndSeriesTests(unittest.TestCase):
    EVENTS = [
        ev("issue.opened", NOW - 3 * 3600, repo="ViraXVespa/GameRight",
           refs={"issue": 1260},
           summary="ViraXVespa/GameRight#1260 Issue opened: State feed"),
        ev("worker.started", NOW - 300, worker="w1",
           sub_contact="GameRight desk",
           refs={"issue_ref": "GameRight#1260"}),
        ev("worker.started", NOW - 2 * 3600, worker="w-old",
           sub_contact="GameRight desk",
           refs={"issue_ref": "GameRight#1255"}),
    ]

    def test_figures_count_the_hour_and_the_day(self):
        rec = record(self.EVENTS)
        # FIG order: issues, PRs, landings, started, finished.
        self.assertEqual(rec["figures"]["hour"], [0, 0, 0, 1, 0])
        self.assertEqual(rec["figures"]["day"], [1, 0, 0, 2, 0])
        self.assertEqual(rec["counts"], {"desks": 1, "workers": 2})

    def test_the_default_series_reads_the_last_ten_minutes(self):
        rec = record(self.EVENTS)
        series = rec["series"]
        self.assertEqual(len(series["pts"]), 41)
        self.assertEqual(series["t1"] - series["t0"], 600_000)
        # The worker started five minutes ago stands open at
        # the tail of the series and not at its head; the old
        # worker stands open throughout.
        self.assertEqual(series["pts"][0]["workers"], 1)
        self.assertEqual(series["pts"][-1]["workers"], 2)

    def test_the_long_series_spans_the_window_as_points(self):
        ordered = statefold.order_events(
            [(i + 1, e) for i, e in enumerate(self.EVENTS)])
        series = statefold.long_series(ordered, NOW * 1000, [])
        self.assertEqual(len(series["pts"]), 97)
        self.assertEqual(series["t1"] - series["t0"], 24 * 3600 * 1000)
        self.assertEqual(series["pts"][-1]["workers"], 2)
        self.assertEqual(series["pts"][0]["workers"], 0)

    def test_point_counts_fold_at_the_moment(self):
        ordered = statefold.order_events(
            [(i + 1, e) for i, e in enumerate(self.EVENTS)])
        before = statefold.point_counts(ordered, (NOW - 400) * 1000)
        after = statefold.point_counts(ordered, (NOW - 100) * 1000)
        self.assertEqual(before["workers"], 1)
        self.assertEqual(after["workers"], 2)


class PatchTests(unittest.TestCase):
    def test_a_patch_carries_the_changed_subject_and_the_removal(self):
        first = [
            ev("worker.started", NOW - 600, worker="w1",
               sub_contact="GameRight desk",
               refs={"issue_ref": "GameRight#1260"}),
            ev("worker.started", NOW - 500, worker="w2",
               sub_contact="GameRight desk",
               refs={"issue_ref": "GameRight#1261"}),
        ]
        second = first + [
            ev("worker.finished", NOW - 100, worker="w1",
               sub_contact="GameRight desk",
               refs={"issue_ref": "GameRight#1260"}),
        ]
        old = record(first)
        new = record(second)
        subjects, removals = statefold.diff_records(old, new)
        self.assertIn("GameRight desk|w1", subjects["workers"])
        self.assertFalse(subjects["workers"]["GameRight desk|w1"]["open"])
        self.assertNotIn("GameRight desk|w2",
                         subjects.get("workers", {}))
        self.assertEqual(removals, {})

    def test_an_unchanged_record_diffs_empty(self):
        events = [
            ev("worker.started", NOW - 600, worker="w1",
               sub_contact="GameRight desk",
               refs={"issue_ref": "GameRight#1260"}),
        ]
        subjects, removals = statefold.diff_records(
            record(events), record(events))
        self.assertEqual(subjects, {})
        self.assertEqual(removals, {})


class ServedShapeTests(unittest.TestCase):
    def test_the_served_event_derives_its_line(self):
        event = ev("worker.started", NOW - 60, worker="w1",
                   sub_contact="GameRight desk",
                   refs={"issue_ref": "GameRight#1260"},
                   line="Building the state feed")
        served = statefold.served_event(event, 3)
        self.assertEqual(served["line"], "Building the state feed")
        self.assertEqual(served["line_source"], "authored")
        self.assertEqual(served["seq"], 3)

    def test_a_lineless_event_carries_no_line_fields(self):
        event = ev("worker.started", NOW - 60, worker="w1",
                   sub_contact="GameRight desk",
                   refs={"issue_ref": "GameRight#1260"})
        served = statefold.served_event(event, 3)
        self.assertNotIn("line", served)
        self.assertNotIn("label", served)


if __name__ == "__main__":
    unittest.main()
