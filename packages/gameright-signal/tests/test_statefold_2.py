from __future__ import annotations
from statefoldkit import *  # noqa: F401,F403
import unittest
from gameright.signal import statefold  # noqa: E402
from statefoldkit import NOW, ev, record


class ReadonlyStandingTests(unittest.TestCase):
    """The read-only standing's carry through the fold
    (GR #1455): the marking GR #1453 put on the started
    event's refs stands on the worker record the page
    renders from — the same refs the staffing comparison
    reads, no second derivation."""

    def test_a_marked_started_stands_readonly(self):
        rec = record([
            ev("worker.started", NOW - 600, worker="w-audit",
               sub_contact="GameRight desk",
               refs={"issue_ref": "GameRight#1455",
                     "readonly": True}),
            ev("worker.started", NOW - 500, worker="w-build",
               sub_contact="GameRight desk",
               refs={"issue_ref": "GameRight#1455"}),
        ])
        audit = rec["workers"]["GameRight desk|w-audit"]
        build = rec["workers"]["GameRight desk|w-build"]
        self.assertTrue(audit["readonly"])
        (lc,) = audit["lifecycles"].values()
        self.assertTrue(lc["readonly"])
        # The default is the standing form, never a third
        # state: an unmarked worker is a write worker.
        self.assertFalse(build["readonly"])

    def test_a_duplicate_started_keeps_the_standing(self):
        # The two forms of one start do not all carry the
        # ref: the desk-emitted form states the standing,
        # the reader-observed duplicate states nothing,
        # and the lifecycle keeps what it carries.
        rec = record([
            ev("worker.started", NOW - 600, worker="w-audit",
               sub_contact="GameRight desk",
               refs={"issue_ref": "GameRight#1455",
                     "readonly": True}),
            ev("worker.started", NOW - 550, worker="w-audit",
               sub_contact="GameRight desk",
               refs={"issue_ref": "GameRight#1455"}),
        ])
        worker = rec["workers"]["GameRight desk|w-audit"]
        self.assertTrue(worker["readonly"])

    def test_a_fresh_lifecycle_states_its_own(self):
        # A worker whose read-only lifecycle finished and
        # who starts again unmarked is a write worker:
        # the standing is the lifecycle's, not the name's.
        rec = record([
            ev("worker.started", NOW - 900, worker="w-audit",
               sub_contact="GameRight desk",
               refs={"issue_ref": "GameRight#1455",
                     "readonly": True}),
            ev("worker.finished", NOW - 800, worker="w-audit",
               sub_contact="GameRight desk",
               refs={"issue_ref": "GameRight#1455"}),
            ev("worker.started", NOW - 700, worker="w-audit",
               sub_contact="GameRight desk",
               refs={"issue_ref": "GameRight#1456"}),
        ])
        worker = rec["workers"]["GameRight desk|w-audit"]
        self.assertTrue(worker["open"])
        self.assertFalse(worker["readonly"])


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
        # Desks: the population plus the fixture stamp
        # "GameRight desk", a name outside it standing on
        # its workers' lifecycles (GR #1436 with #1323).
        self.assertEqual(rec["counts"],
                         {"desks": len(statefold.HOUSE_DESKS) + 1,
                          "workers": 2, "jobHolders": 0,
                          "workersFlagStopped": 0,
                          "workersStale": 0})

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


class BoundedRecordTests(unittest.TestCase):
    """GR #1354: the bounded initial record — the first
    paint's slice of the standing state, derived from the
    whole record, so the paint and the record it previews
    cannot disagree about the present."""

    EVENTS = [
        ev("worker.started", NOW - 600, worker="w1",
           sub_contact="GameRight desk",
           refs={"issue_ref": "GameRight#1260"}),
        ev("worker.started", NOW - 500, worker="w2",
           sub_contact="GameRight desk",
           refs={"issue_ref": "GameRight#1261"}),
        ev("worker.finished", NOW - 100, worker="w2",
           sub_contact="GameRight desk",
           refs={"issue_ref": "GameRight#1261"}),
        ev("issue.opened", NOW - 300,
           sub_contact="GameRight desk",
           repo="ViraXVespa/GameRight",
           refs={"issue": 77},
           summary="Issue #77 opened — A desk-level thing"),
        ev("trigger.fired", NOW - 400,
           refs={"trigger": "warden", "outcome": "failed"}),
        ev("trigger.fired", NOW - 200,
           refs={"trigger": "warden", "outcome": "failed"}),
    ]

    def test_the_bounded_record_carries_the_open_set_whole(self):
        full = record(self.EVENTS)
        bounded = statefold.bounded_record(full)
        self.assertEqual(
            bounded["workers"],
            {k: w for k, w in full["workers"].items() if w["open"]})
        self.assertIn("GameRight desk|w1", bounded["workers"])
        self.assertNotIn("GameRight desk|w2", bounded["workers"])
        for desk in bounded["desks"].values():
            self.assertTrue(all(
                key in bounded["workers"] for key in desk["workers"]))

    def test_the_bounded_record_keeps_what_the_paint_reads(self):
        full = record(self.EVENTS)
        bounded = statefold.bounded_record(full)
        self.assertEqual(bounded["counts"], full["counts"])
        self.assertEqual(bounded["gpu"], full["gpu"])
        self.assertEqual(bounded["figures"], full["figures"])
        self.assertEqual(bounded["series"], full["series"])
        self.assertEqual(bounded["windowEvents"],
                         full["windowEvents"])
        # The open worker's item rides; the finished
        # worker's does not; the desk-level item still
        # standing open does.
        self.assertIn("GameRight#1260", bounded["items"])
        self.assertNotIn("GameRight#1261", bounded["items"])
        self.assertIn("GameRight#77", bounded["items"])
        # The triggers' evidence is the latest tracked
        # firing per trigger: the page's fold reads no other.
        self.assertEqual(len(bounded["triggers"]["fired"]), 1)
        self.assertEqual(
            bounded["triggers"]["fired"][0]["at"],
            full["triggers"]["fired"][-1]["at"])

    def test_the_bounded_record_does_not_mutate_the_whole(self):
        full = record(self.EVENTS)
        statefold.bounded_record(full)
        self.assertIn("GameRight desk|w2", full["workers"])
        self.assertEqual(len(full["triggers"]["fired"]), 2)
