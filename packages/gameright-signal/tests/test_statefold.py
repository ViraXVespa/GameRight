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


def record(events, now=NOW, samples=(), journal_total=None):
    pairs = [(i + 1, e) for i, e in enumerate(events)]
    return statefold.build_record(pairs, now=now, samples=list(samples),
                                  journal_total=journal_total)


class JournalEvidenceTests(unittest.TestCase):
    def test_the_journal_leg_counts_the_window(self):
        # GR #1515: the record carries the journal's own
        # intake — the window's count, the head's trailing
        # hour's, the latest entry, and the kinds' counts,
        # largest first, the kind's name breaking a tie.
        rec = record([
            ev("worker.started", NOW - 7200, worker="w-a",
               sub_contact="GameRight desk", refs={}),
            ev("worker.started", NOW - 1800, worker="w-b",
               sub_contact="GameRight desk", refs={}),
            ev("pr.merged", NOW - 60,
               repo="ViraXVespa/GameRight", refs={}),
            ev("worker.finished", NOW - 30, worker="w-a",
               sub_contact="GameRight desk", refs={}),
        ])
        j = rec["journal"]
        self.assertEqual(j["total"], 4)
        self.assertEqual(j["total"], rec["windowEvents"])
        # The head is the latest entry (NOW-30); its
        # trailing hour holds the entries at NOW-1800,
        # NOW-60 and NOW-30 — not the one at NOW-7200.
        self.assertEqual(j["lastHour"], 3)
        self.assertEqual(j["latest"],
                         {"type": "worker finished",
                          "at": NOW - 30})
        self.assertEqual(j["kinds"], [
            {"type": "worker started", "count": 2},
            {"type": "pr merged", "count": 1},
            {"type": "worker finished", "count": 1},
        ])

    def test_the_journal_leg_of_an_empty_window(self):
        rec = record([])
        self.assertEqual(rec["journal"],
                         {"total": 0, "window": 0, "lastHour": 0,
                          "latest": None, "kinds": []})

    def test_the_journal_total_is_the_journals_length(self):
        # GR #1542: the node's count is the journal's length,
        # named by the caller that read it; the window's count
        # stands under its own name beside it.
        rec = record([
            ev("worker.started", NOW - 300, worker="w1",
               sub_contact="GameRight desk"),
        ], journal_total=232098)
        self.assertEqual(rec["journal"]["total"], 232098)
        self.assertEqual(rec["journal"]["window"], 1)
        self.assertEqual(rec["windowEvents"], 1)


class WebhookEvidenceTests(unittest.TestCase):
    def test_a_refusal_receipt_is_not_a_delivery(self):
        # GR #1514: the intake's own receipts carry the
        # webhook ingress; read as payload evidence, a
        # refused delivery stood in the fold as the repo's
        # latest delivery — a movement. The receipt stands
        # in the fired evidence as what it is (a tracked
        # failure, GR #1728), and the delivery evidence does
        # not move.
        rec = record([
            ev("trigger.fired", NOW - 60, ingress="github-webhook",
               repo="ViraXVespa/GameRight",
               refs={"trigger": "webhook", "outcome": "refused",
                     "detail": "a delivery's signature did not "
                               "verify; the delivery was refused"}),
        ])
        trig = rec["triggers"]
        self.assertEqual(trig["webhooks"], {})
        self.assertEqual(len(trig["fired"]), 1)
        self.assertEqual(trig["fired"][0]["outcome"], "refused")

    def test_a_successful_receipt_folds_into_no_evidence(self):
        # GR #1728, the receipts rule, at the fold: a
        # successful firing's receipt standing in the
        # journal (the standing population the rule leaves
        # as history) folds into no standing evidence — the
        # tracked population is the failures.
        rec = record([
            ev("trigger.fired", NOW - 60, ingress="github-webhook",
               repo="ViraXVespa/GameRight",
               refs={"trigger": "webhook", "outcome": "quiet",
                     "detail": "a check_run delivery carried no "
                               "movement the journal records"}),
            ev("trigger.fired", NOW - 50, ingress="github-webhook",
               repo="ViraXVespa/GameRight",
               refs={"trigger": "webhook", "outcome": "delivered",
                     "detail": "fired and its work landed"}),
        ])
        trig = rec["triggers"]
        self.assertEqual(trig["fired"], [])
        self.assertEqual(trig["webhooks"], {})

    def test_a_derived_event_is_the_repos_latest_delivery(self):
        # The delivery evidence stands at the derived event's
        # moment — a later receipt does not overwrite it, so
        # the webhook's row reads the delivery as delivered
        # and the receipt as the later, quieter firing.
        rec = record([
            ev("issue.opened", NOW - 120, ingress="github-webhook",
               repo="ViraXVespa/GameRight", refs={"issue": 5}),
            ev("trigger.fired", NOW - 60, ingress="github-webhook",
               repo="ViraXVespa/GameRight",
               refs={"trigger": "webhook", "outcome": "quiet",
                     "detail": "a check_run delivery carried no "
                               "movement the journal records"}),
        ])
        self.assertEqual(rec["triggers"]["webhooks"],
                         {"GameRight": NOW - 120})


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

    def test_a_patch_bounds_the_triggers_evidence_to_the_latest(self):
        # GR #1497: the patch's triggers leg carries the
        # latest tracked firing per trigger and repo — the
        # only firing the page's fold reads — never the
        # window's firing history. A delta of one firing over
        # a history of hundreds patches the bounded set, so
        # the answer's size is the movement's, not the
        # window's. The history stands in failed firings —
        # the tracked population (GR #1728).
        history = [
            ev("trigger.fired", NOW - 5000 + i * 10,
               repo="ViraXVespa/GameRight",
               refs={"trigger": "wiring-consumer",
                     "outcome": "failed", "detail": ""})
            for i in range(200)
        ] + [
            ev("trigger.fired", NOW - 4000 + i * 10,
               repo="ViraXVespa/DepthDriver",
               refs={"trigger": "wiring-consumer",
                     "outcome": "failed", "detail": ""})
            for i in range(50)
        ] + [
            ev("trigger.fired", NOW - 3000 + i * 10,
               repo="ViraXVespa/GameRight",
               refs={"trigger": "router-listen",
                     "outcome": "refused", "detail": ""})
            for i in range(50)
        ]
        old = record(history)
        self.assertEqual(len(old["triggers"]["fired"]), 300)
        new = record(history + [
            ev("trigger.fired", NOW - 100,
               repo="ViraXVespa/GameRight",
               refs={"trigger": "wiring-consumer",
                     "outcome": "failed", "detail": "the delta"}),
        ])
        subjects, removals = statefold.diff_records(old, new)
        self.assertEqual(removals, {})
        fired = subjects["triggers"]["fired"]
        # Three (trigger, repo) slots stand in the history;
        # the patch carries the latest of each, no more.
        self.assertEqual(len(fired), 3)
        latest = {f["key"]: f for f in fired
                  if f["repo"] == "ViraXVespa/GameRight"}
        self.assertEqual(latest["wiring-consumer"]["at"], NOW - 100)
        self.assertEqual(latest["wiring-consumer"]["detail"],
                         "the delta")
        self.assertEqual(latest["router-listen"]["at"],
                         NOW - 3000 + 49 * 10)
        # The bounded form is the full record's own latest
        # set: what the page reads after the patch is what
        # it would read from the record itself.
        self.assertEqual(
            fired, statefold.bounded_triggers(new["triggers"])
            ["fired"])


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


class AutomaticPresenceTests(unittest.TestCase):
    """GR #1323: presence is automatic — chain activity
    under a desk key no provisioning ever named stands
    present in the record whole: the desk in the desk set,
    its workers counted, the bounded first paint carrying
    both. The Isekai specimen: a desk that was never
    provisioned, present from its activity alone. GR #1436
    carries the standing further: the desk stands in the
    record before any activity, as one of the declared
    population, and the counts' desk figure is the
    population."""

    EVENTS = [
        ev("worker.started", NOW - 600, worker="w-isekai-1",
           sub_contact="Isekai", refs={}),
        ev("worker.activity", NOW - 300, worker="w-isekai-1",
           sub_contact="Isekai", refs={}),
        ev("worker.started", NOW - 500, worker="w-gr-1",
           sub_contact="GameRight desk",
           refs={"issue_ref": "GameRight#1323"}),
    ]

    def test_the_never_provisioned_desk_stands_present(self):
        rec = record(self.EVENTS)
        self.assertIn("Isekai", rec["desks"])
        self.assertEqual(rec["desks"]["Isekai"]["workers"],
                         ["Isekai|w-isekai-1"])
        worker = rec["workers"]["Isekai|w-isekai-1"]
        self.assertTrue(worker["open"])
        self.assertEqual(worker["desk"], "Isekai")
        # The population, plus this journal's second desk
        # standing on its worker's lifecycle: the fixture
        # stamp "GameRight desk" is a name outside the
        # population (GR #1436's composition with #1323).
        self.assertEqual(rec["counts"]["desks"],
                         len(statefold.HOUSE_DESKS) + 1)
        self.assertEqual(rec["counts"]["workers"], 2)

    def test_the_bounded_record_carries_the_new_desk(self):
        bounded = statefold.bounded_record(record(self.EVENTS))
        self.assertIn("Isekai", bounded["desks"])
        self.assertIn("Isekai|w-isekai-1", bounded["workers"])


class DeskPopulationTests(unittest.TestCase):
    """GR #1436: the record's desks are the house's
    declared population — every desk of the house stands,
    working or not; a name the population does not carry
    stands only on a lifecycle-carrying worker (GR #1323's
    automatic presence), and machinery and specimen names
    key no desk; the counts' desk figure is the record's
    desk set, and the series reads the population at
    every point."""

    def test_the_population_stands_before_any_activity(self):
        rec = record([])
        self.assertEqual(set(rec["desks"]),
                         set(statefold.HOUSE_DESKS))
        self.assertEqual(rec["counts"]["desks"],
                         len(statefold.HOUSE_DESKS))
        for desk in rec["desks"].values():
            self.assertEqual(desk["workers"], [])
            self.assertIsNone(desk["last"])
            self.assertEqual(desk["style"],
                             statefold.desk_style(desk["name"]))

    def test_a_name_carried_by_no_lifecycle_keys_no_desk(self):
        rec = record([
            # A specimen's name, carried by an item alone:
            # no worker, no lifecycle.
            ev("issue.opened", NOW - 600,
               sub_contact="Specimen Desk",
               refs={"issue_ref": "GameRight#1"}),
            # Machinery: a job holder's standing, the
            # queue adapter's form — a job item and no
            # lifecycle.
            ev("job.started", NOW - 500, worker="poller-actor",
               sub_contact="queue-poller",
               refs={"job_id": "job-1",
                     "job_title": "the sizes sweep",
                     "issue": "DepthDriver#2340"}),
        ])
        self.assertEqual(set(rec["desks"]),
                         set(statefold.HOUSE_DESKS))
        # The machinery worker stands in the record whole,
        # under its own name, in no desk's list — and the
        # holder figure still reads it.
        holder = rec["workers"]["queue-poller|poller-actor"]
        self.assertTrue(holder["open"])
        self.assertTrue(holder["jobHolder"])
        for desk in rec["desks"].values():
            self.assertNotIn("queue-poller|poller-actor",
                             desk["workers"])
        self.assertEqual(rec["counts"]["workers"], 0)
        self.assertEqual(rec["counts"]["jobHolders"], 1)
        self.assertEqual(rec["counts"]["desks"],
                         len(statefold.HOUSE_DESKS))

    def test_a_foreign_desk_stands_on_its_workers_lifecycles(self):
        # GR #1323's automatic presence, composed with the
        # population: a foreign desk present from its
        # activity — its worker carries a lifecycle, so
        # the desk stands beside the population.
        rec = record([
            ev("worker.started", NOW - 600, worker="grok-w1",
               sub_contact="Grok", refs={}),
        ])
        self.assertIn("Grok", rec["desks"])
        self.assertEqual(rec["desks"]["Grok"]["workers"],
                         ["Grok|grok-w1"])
        self.assertEqual(rec["counts"]["desks"],
                         len(statefold.HOUSE_DESKS) + 1)
        self.assertEqual(rec["counts"]["workers"], 1)

    def test_a_desk_whose_last_worker_finishes_stands(self):
        rec = record([
            ev("worker.started", NOW - 600, worker="w-cutter-1",
               sub_contact="Cutter", refs={}),
            ev("worker.finished", NOW - 300, worker="w-cutter-1",
               sub_contact="Cutter", refs={}),
        ])
        self.assertIn("Cutter", rec["desks"])
        self.assertEqual(rec["desks"]["Cutter"]["workers"],
                         ["Cutter|w-cutter-1"])
        self.assertFalse(rec["workers"]["Cutter|w-cutter-1"]["open"])
        self.assertEqual(rec["counts"]["desks"],
                         len(statefold.HOUSE_DESKS))
        self.assertEqual(rec["counts"]["workers"], 0)

    def test_the_series_reads_the_population_at_every_point(self):
        rec = record([
            ev("worker.started", NOW - 300, worker="w-gr-1",
               sub_contact="GameRight", refs={}),
        ])
        for pt in rec["series"]["pts"]:
            self.assertEqual(pt["desks"],
                             len(statefold.HOUSE_DESKS))

    def test_the_bounded_record_carries_the_population(self):
        bounded = statefold.bounded_record(record([]))
        self.assertEqual(set(bounded["desks"]),
                         set(statefold.HOUSE_DESKS))


class FacepalmFoldTests(unittest.TestCase):
    """GR #1377, retired by GR #1566: the facepalm kind is
    gone from the chain — no deriver builds it, no reader
    lands it, no page carries it — but the standing
    journal's record carries its past events, and they
    remain the principal's act, not movement of any item:
    the fold skips them whole, as it skips a direction —
    they name no desk into standing, hold no worker, and
    move no desk's last movement. These specimens judge
    the record's reading rule, the one facepalm form that
    stands after the retirement."""

    FACEPALM = None  # built per test (the helper keys on fields)

    def _facepalm(self, at):
        return ev("principal.facepalm", at, provenance="observed",
                  ingress="orchestrator", sub_contact="GameRight",
                  refs={"chat": "chat-1", "message": "msg-1",
                        "form": "reaction"},
                  summary="The Author 🤦 in GameRight")

    def test_a_facepalm_alone_stands_nowhere_in_the_record(self):
        rec = record([self._facepalm(NOW - 60)])
        self.assertEqual(rec["workers"], {})
        self.assertEqual(rec["items"], {})
        # The record's desks are the declared population
        # (GR #1436), standing by existence before any
        # event: the facepalm names none into standing,
        # holds no worker under any, and moves no desk's
        # last movement — every desk stands empty and
        # unmoved, and the counts' worker figures are 0.
        self.assertEqual(set(rec["desks"]),
                         set(statefold.HOUSE_DESKS))
        for desk in rec["desks"].values():
            self.assertEqual(desk["workers"], [])
            self.assertIsNone(desk["last"])
        self.assertEqual(rec["counts"],
                         {"desks": len(statefold.HOUSE_DESKS),
                          "workers": 0, "jobHolders": 0,
                          "workersFlagStopped": 0,
                          "workersStale": 0})

    def test_a_facepalm_moves_no_standing_desk(self):
        started = ev("worker.started", NOW - 600, worker="w1",
                     sub_contact="GameRight desk",
                     refs={"issue_ref": "GameRight#1260"})
        base = record([started])
        with_fp = record([started, self._facepalm(NOW - 60)])
        self.assertEqual(with_fp["desks"], base["desks"])
        self.assertEqual(with_fp["counts"], base["counts"])


class CountKindTests(unittest.TestCase):
    """GR #1365 (its count half, folded into GR #1354's
    build): the header's worker count is the desk-worker
    open set alone. A standing that comes only from queue
    jobs — the queue adapter carries the job's submitter
    as its worker: the feeder, a machinery job, a seat's
    spill — is a job holder's, kept distinct in the record
    so no consumer re-folds the two sets."""

    EVENTS = [
        ev("worker.started", NOW - 600, worker="w1",
           sub_contact="GameRight desk",
           refs={"issue_ref": "GameRight#1260"}),
        ev("job.started", NOW - 500, worker="gpu-feeder",
           sub_contact="DepthDriver HQ",
           refs={"job_id": "job-1", "job_title": "the harvest",
                 "issue": "DepthDriver#2340"}),
    ]

    def test_a_job_only_standing_is_a_job_holder_not_a_worker(self):
        full = record(self.EVENTS)
        feeder = full["workers"]["DepthDriver|gpu-feeder"]
        self.assertTrue(feeder["open"])
        self.assertTrue(feeder["jobHolder"])
        seat = full["workers"]["GameRight desk|w1"]
        self.assertTrue(seat["open"])
        self.assertFalse(seat["jobHolder"])
        self.assertEqual(full["counts"]["workers"], 1)
        self.assertEqual(full["counts"]["jobHolders"], 1)

    def test_a_finished_job_releases_the_holder(self):
        events = self.EVENTS + [
            ev("job.finished", NOW - 100, worker="gpu-feeder",
               sub_contact="DepthDriver HQ",
               refs={"job_id": "job-1"}),
        ]
        full = record(events)
        self.assertEqual(full["counts"]["workers"], 1)
        self.assertEqual(full["counts"]["jobHolders"], 0)

    def test_the_series_counts_desk_workers_alone(self):
        ordered = statefold.order_events(
            [(i + 1, e) for i, e in enumerate(self.EVENTS)])
        counts = statefold.point_counts(ordered, NOW * 1000)
        self.assertEqual(counts["workers"], 1)


class StaleAgingTests(unittest.TestCase):
    """GR #1365 (its stale half): an open desk worker whose
    last movement stands more than the stale age behind
    the record's head moment no longer counts as running —
    it stands in the record marked stale, and the counts
    carry it in workersStale beside the running figure.
    The age is the count's backstop, not a verdict: the
    workerset flag remains the entry's reconciliation
    path, and a fresh movement un-ages the worker."""

    def test_a_worker_silent_past_the_age_is_stale(self):
        rec = record([
            ev("worker.started", NOW - 3 * 3600, worker="w-stale",
               sub_contact="GameRight desk",
               refs={"issue_ref": "GameRight#1255"}),
            ev("worker.started", NOW - 300, worker="w-live",
               sub_contact="GameRight desk",
               refs={"issue_ref": "GameRight#1260"}),
        ])
        stale = rec["workers"]["GameRight desk|w-stale"]
        self.assertTrue(stale["open"])
        self.assertTrue(stale["stale"])
        self.assertEqual(stale["staleSince"], NOW - 3 * 3600)
        live = rec["workers"]["GameRight desk|w-live"]
        self.assertFalse(live["stale"])
        self.assertIsNone(live["staleSince"])
        self.assertEqual(rec["counts"]["workers"], 1)
        self.assertEqual(rec["counts"]["workersStale"], 1)
        self.assertEqual(rec["counts"]["jobHolders"], 0)

    def test_exactly_the_age_is_not_stale(self):
        # The rule is *more than* the age: a worker whose
        # silence stands at the age exactly still counts.
        rec = record([
            ev("worker.started", NOW - 7500, worker="w-edge",
               sub_contact="GameRight desk",
               refs={"issue_ref": "GameRight#1255"}),
            ev("worker.started", NOW - 300, worker="w-live",
               sub_contact="GameRight desk",
               refs={"issue_ref": "GameRight#1260"}),
        ])
        edge = rec["workers"]["GameRight desk|w-edge"]
        self.assertFalse(edge["stale"])
        self.assertEqual(rec["counts"]["workers"], 2)
        self.assertEqual(rec["counts"]["workersStale"], 0)

    def test_a_fresh_movement_unages_the_worker(self):
        rec = record([
            ev("worker.started", NOW - 5 * 3600, worker="w-back",
               sub_contact="GameRight desk",
               refs={"issue_ref": "GameRight#1255"}),
            ev("worker.activity", NOW - 120, worker="w-back",
               sub_contact="GameRight desk",
               summary="Resumed after a long quiet build"),
            ev("worker.started", NOW - 300, worker="w-live",
               sub_contact="GameRight desk",
               refs={"issue_ref": "GameRight#1260"}),
        ])
        back = rec["workers"]["GameRight desk|w-back"]
        self.assertTrue(back["open"])
        self.assertFalse(back["stale"])
        self.assertEqual(rec["counts"]["workers"], 2)
        self.assertEqual(rec["counts"]["workersStale"], 0)

    def test_a_job_holder_never_ages(self):
        # A job holder's standing is the queue's own story:
        # however long its silence, it is not the worker
        # count's to age.
        rec = record([
            ev("job.started", NOW - 5 * 3600, worker="gpu-feeder",
               sub_contact="DepthDriver HQ",
               refs={"job_id": "job-1", "job_title": "the harvest",
                     "issue": "DepthDriver#2340"}),
            ev("worker.started", NOW - 300, worker="w-live",
               sub_contact="GameRight desk",
               refs={"issue_ref": "GameRight#1260"}),
        ])
        feeder = rec["workers"]["DepthDriver|gpu-feeder"]
        self.assertTrue(feeder["jobHolder"])
        self.assertFalse(feeder["stale"])
        self.assertEqual(rec["counts"]["jobHolders"], 1)
        self.assertEqual(rec["counts"]["workersStale"], 0)

    def test_the_series_and_point_reads_keep_the_structural_count(self):
        # The aging is the standing record's tense: the
        # series and the point read answer for a moment and
        # count the open set structurally, stale or not.
        events = [
            ev("worker.started", NOW - 3 * 3600, worker="w-stale",
               sub_contact="GameRight desk",
               refs={"issue_ref": "GameRight#1255"}),
            ev("worker.started", NOW - 300, worker="w-live",
               sub_contact="GameRight desk",
               refs={"issue_ref": "GameRight#1260"}),
        ]
        ordered = statefold.order_events(
            [(i + 1, e) for i, e in enumerate(events)])
        counts = statefold.point_counts(ordered, NOW * 1000)
        self.assertEqual(counts["workers"], 2)
        rec = record(events)
        self.assertEqual(rec["series"]["pts"][-1]["workers"], 2)

    def test_the_bounded_record_carries_the_aging(self):
        full = record([
            ev("worker.started", NOW - 3 * 3600, worker="w-stale",
               sub_contact="GameRight desk",
               refs={"issue_ref": "GameRight#1255"}),
            ev("worker.started", NOW - 300, worker="w-live",
               sub_contact="GameRight desk",
               refs={"issue_ref": "GameRight#1260"}),
        ])
        bounded = statefold.bounded_record(full)
        stale = bounded["workers"]["GameRight desk|w-stale"]
        self.assertTrue(stale["stale"])
        self.assertEqual(bounded["counts"]["workers"], 1)
        self.assertEqual(bounded["counts"]["workersStale"], 1)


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


class DeskNamingTests(unittest.TestCase):
    """GR #1367: the desks' names are their repos' names.
    A stamp in a retired name — the journal is append-only,
    so history keeps them — folds to the standing name, and
    one desk never stands as two."""

    def test_retired_stamps_fold_to_the_standing_names(self):
        rec = record([
            ev("worker.started", NOW - 300, worker="w-old",
               sub_contact="DepthDriver HQ",
               refs={"issue_ref": "DepthDriver#1260"}),
            ev("worker.started", NOW - 200, worker="w-new",
               sub_contact="DepthDriver",
               refs={"issue_ref": "DepthDriver#1261"}),
            ev("worker.started", NOW - 100, worker="w-hub",
               sub_contact="WDB hub",
               refs={"issue_ref": "WhatDwellsBelow#326"}),
        ])
        self.assertIn("DepthDriver", rec["desks"])
        self.assertNotIn("DepthDriver HQ", rec["desks"])
        self.assertIn("WhatDwellsBelow", rec["desks"])
        self.assertNotIn("WDB hub", rec["desks"])
        dd = rec["desks"]["DepthDriver"]
        self.assertEqual(
            set(dd["workers"]), {"DepthDriver|w-old", "DepthDriver|w-new"})
        self.assertIn("DepthDriver|w-old", rec["workers"])
        self.assertIn("WhatDwellsBelow|w-hub", rec["workers"])

    def test_the_root_role_name_folds_to_main_chat(self):
        # The two-Orchestrators specimen: the root's own seat
        # emitted under the role name stands in Main Chat's
        # desk, not a second desk of its own.
        rec = record([
            ev("worker.started", NOW - 300, worker="w-root",
               sub_contact="Orchestrator",
               refs={"issue_ref": "GameRight#1380"}),
            ev("worker.started", NOW - 200, worker="w-main",
               sub_contact="Main Chat",
               refs={"issue_ref": "GameRight#1381"}),
        ])
        self.assertNotIn("Orchestrator", rec["desks"])
        main = rec["desks"]["Main Chat"]
        self.assertEqual(
            set(main["workers"]), {"Main Chat|w-root", "Main Chat|w-main"})
        self.assertEqual(main["style"]["label"], "Orchestrator")

    def test_repo_derived_desks_carry_the_standing_names(self):
        rec = record([
            ev("issue.opened", NOW - 300, repo="ViraXVespa/DepthDriver",
               refs={"issue": 42}),
            ev("issue.opened", NOW - 200,
               repo="ViraXVespa/WhatDwellsBelow", refs={"issue": 43}),
        ])
        self.assertIn("DepthDriver", rec["desks"])
        self.assertIn("WhatDwellsBelow", rec["desks"])

    def test_desk_labels_read_the_repo_names(self):
        self.assertEqual(
            statefold.desk_style("DepthDriver")["label"], "DepthDriver")
        self.assertEqual(
            statefold.desk_style("WhatDwellsBelow")["label"],
            "WhatDwellsBelow")
        self.assertEqual(
            statefold.desk_style("GameRight")["label"], "GameRight")


class ReconciliationFoldTests(unittest.TestCase):
    """The chain-derivation census's cures in the fold
    (GR #1539–#1542): the figures derive from their
    primaries, not from event residue."""

    def test_a_holder_falls_the_act_its_job_closes(self):
        # GR #1540: the holder's standing reads the channel's
        # jobs map — a job the queue's events hold finished
        # confers no holder, however its item's latest reads.
        refs = {"job_id": "job-1", "feeder_entry": "entry-1",
                "job_title": "Job One"}
        standing = record([
            ev("gpu.job_queued", NOW - 600, worker="queue-actor",
               sub_contact="DepthDriver", refs=dict(refs)),
            ev("gpu.job_started", NOW - 500, worker="queue-actor",
               sub_contact="DepthDriver", refs=dict(refs)),
        ])
        self.assertEqual(standing["counts"]["jobHolders"], 1)
        closed = record([
            ev("gpu.job_queued", NOW - 600, worker="queue-actor",
               sub_contact="DepthDriver", refs=dict(refs)),
            ev("gpu.job_started", NOW - 500, worker="queue-actor",
               sub_contact="DepthDriver", refs=dict(refs)),
            ev("gpu.job_finished", NOW - 400, worker="queue-actor",
               sub_contact="DepthDriver", refs=dict(refs)),
        ])
        self.assertEqual(closed["counts"]["jobHolders"], 0)
        holder = closed["workers"]["DepthDriver|queue-actor"]
        self.assertFalse(holder["open"])
        self.assertFalse(holder["jobHolder"])

    def test_a_board_closed_item_confers_no_standing(self):
        # GR #1539: a lifecycle standing on an item the board
        # has closed is residue, not work in hand.
        rec = record([
            ev("worker.started", NOW - 600, worker="w1",
               sub_contact="GameRight desk",
               refs={"issue_ref": "GameRight#1539"}),
            ev("issue.closed", NOW - 500,
               repo="ViraXVespa/GameRight", refs={"issue": 1539}),
        ])
        worker = rec["workers"]["GameRight desk|w1"]
        self.assertFalse(worker["open"])
        self.assertEqual(rec["counts"]["workers"], 0)

    def test_stale_follows_the_runtime_record(self):
        # GR #1539: the stale figure derives from the
        # runtime's standing — a seat the runtime still holds
        # (its record seen, no death derived) does not age
        # out on silence; a seat the runtime has pronounced
        # dead ages at once.
        def build(extra):
            return record([
                ev("worker.started", NOW - 10000, worker="w1",
                   sub_contact="GameRight desk",
                   refs={"issue_ref": "GameRight#1539"}),
                *extra,
                ev("worker.started", NOW - 10, worker="w2",
                   sub_contact="GameRight desk",
                   refs={"issue_ref": "GameRight#1540"}),
            ])

        seen = build([
            ev("worker.activity", NOW - 9000, worker="w1",
               sub_contact="GameRight desk", ingress="runtime"),
        ])
        w1 = seen["workers"]["GameRight desk|w1"]
        self.assertTrue(w1["runtimeSeen"])
        self.assertFalse(w1["stale"])
        dead = build([
            ev("worker.heartbeat_missed", NOW - 8900, worker="w1",
               sub_contact="GameRight desk", ingress="runtime"),
        ])
        w1 = dead["workers"]["GameRight desk|w1"]
        self.assertTrue(w1["runtimeDead"])
        self.assertTrue(w1["stale"])
        self.assertEqual(dead["counts"]["workersStale"], 1)

    def test_the_tenant_reads_the_queue_reads_standing(self):
        # GR #1541: a retracted job holds no tenancy, and
        # while the latest queue read stands unreadable the
        # channel's tenant is unknown — no tenant, no staged
        # set, and neither rest nor held claimed.
        refs = {"job_id": "job-1", "feeder_entry": "entry-1",
                "job_title": "Job One"}
        retracted = record([
            ev("gpu.job_queued", NOW - 600, refs=dict(refs)),
            ev("gpu.job_started", NOW - 500, refs=dict(refs)),
            ev("gpu.job_retracted", NOW - 400, refs=dict(refs)),
        ])
        self.assertIsNone(retracted["gpu"]["tenant"])
        self.assertEqual(
            retracted["gpu"]["jobs"]["entry-1"]["status"], "retracted")
        unreadable = record([
            ev("gpu.job_queued", NOW - 600, refs=dict(refs)),
            ev("gpu.job_started", NOW - 500, refs=dict(refs)),
            ev("gpu.queue_unreadable", NOW - 400,
               summary="GPU queue unreadable: ssh failed"),
        ])
        gpu = unreadable["gpu"]
        self.assertIsNone(gpu["tenant"])
        self.assertEqual(gpu["staged"], [])
        self.assertFalse(gpu["rest"])
        self.assertFalse(gpu["held"])
        self.assertEqual(gpu["queueRead"]["state"], "unreadable")
        recovered = record([
            ev("gpu.job_queued", NOW - 600, refs=dict(refs)),
            ev("gpu.job_started", NOW - 500, refs=dict(refs)),
            ev("gpu.queue_unreadable", NOW - 400,
               summary="GPU queue unreadable: ssh failed"),
            ev("gpu.queue_readable", NOW - 300,
               summary="GPU queue readable: the read recovered"),
        ])
        self.assertEqual(recovered["gpu"]["tenant"], "entry-1")
        self.assertEqual(
            recovered["gpu"]["queueRead"]["state"], "readable")


class FlagStopTests(unittest.TestCase):
    """The flag stop (GR #1693): a stopped seat stands on
    the record as a named state — not working, not
    vanished — and its clearance closes the state. The
    specimen is the census's two frozen trees replayed in
    miniature: a stop, a span, a release, each transition
    read off the one record."""

    DESK = "GameRight desk"

    def started(self, worker, at, issue="GameRight#1693"):
        return ev("worker.started", at, worker=worker,
                  sub_contact=self.DESK, refs={"issue_ref": issue},
                  line="At work")

    def stopped(self, worker, at, species="review-checkpoint",
                act="the opening reads", tree="tree-1",
                issue="GameRight#1693"):
        return ev("worker.flag_stopped", at, worker=worker,
                  sub_contact=self.DESK,
                  refs={"issue_ref": issue, "species": species,
                        "act_blocked": act, "tree": tree},
                  line="Stopped on a flag")

    def cleared(self, worker, at, clearance="review-pass",
                issue="GameRight#1693"):
        return ev("worker.flag_cleared", at, worker=worker,
                  sub_contact=self.DESK,
                  refs={"issue_ref": issue, "clearance": clearance},
                  line="Cleared")

    def test_two_frozen_trees_replayed_in_miniature(self):
        span = [
            self.started("seat-a", NOW - 3600),
            self.started("seat-b", NOW - 3500),
            self.stopped("seat-a", NOW - 3000,
                         species="review-checkpoint",
                         act="the opening reads", tree="tree-a"),
            self.stopped("seat-b", NOW - 2900, species="approval",
                         act="the push", tree="tree-b"),
        ]
        rec = record(span)
        a = rec["workers"][f"{self.DESK}|seat-a"]
        b = rec["workers"][f"{self.DESK}|seat-b"]
        # Mid-span: both seats stand stopped, named whole.
        self.assertTrue(a["open"])
        self.assertEqual(a["flagStop"], {
            "species": "review-checkpoint",
            "act": "the opening reads", "tree": "tree-a",
            "at": NOW - 3000})
        self.assertEqual(b["flagStop"]["species"], "approval")
        # The count names them as what they are: not
        # working, not vanished.
        self.assertEqual(rec["counts"]["workers"], 0)
        self.assertEqual(rec["counts"]["workersFlagStopped"], 2)
        self.assertEqual(rec["counts"]["workersStale"], 0)
        # Their work reads blocked under the stop.
        item = rec["items"]["GameRight#1693"]
        self.assertEqual(item["workLatest"]["type"],
                         "worker.flag_stopped")
        self.assertEqual(
            statefold.type_class(item["workLatest"]["type"]),
            "blocked")
        # The releases close both states; the seats stand
        # working again.
        rec = record(span + [
            self.cleared("seat-a", NOW - 600,
                         clearance="review-pass"),
            self.cleared("seat-b", NOW - 500,
                         clearance="author-word"),
        ])
        self.assertIsNone(
            rec["workers"][f"{self.DESK}|seat-a"]["flagStop"])
        self.assertIsNone(
            rec["workers"][f"{self.DESK}|seat-b"]["flagStop"])
        self.assertEqual(rec["counts"]["workers"], 2)
        self.assertEqual(rec["counts"]["workersFlagStopped"], 0)

    def test_a_finish_while_stopped_closes_the_state(self):
        rec = record([
            self.started("seat-a", NOW - 3600),
            self.stopped("seat-a", NOW - 3000),
            ev("worker.finished", NOW - 600, worker="seat-a",
               sub_contact=self.DESK,
               refs={"issue_ref": "GameRight#1693"}),
        ])
        worker = rec["workers"][f"{self.DESK}|seat-a"]
        self.assertFalse(worker["open"])
        self.assertIsNone(worker["flagStop"])
        self.assertEqual(rec["counts"]["workersFlagStopped"], 0)

    def test_a_fresh_start_clears_the_stop(self):
        # The re-seating's own proof: the seat's next start
        # is the resumption, and the stop does not stand
        # over the new work.
        rec = record([
            self.started("seat-a", NOW - 3600),
            self.stopped("seat-a", NOW - 3000),
            self.started("seat-a", NOW - 600),
        ])
        worker = rec["workers"][f"{self.DESK}|seat-a"]
        self.assertTrue(worker["open"])
        self.assertIsNone(worker["flagStop"])
        self.assertEqual(rec["counts"]["workers"], 1)

    def test_a_stop_with_no_start_stands_loose(self):
        # The silence class the state exists to name: the
        # seat's start never landed, and the stop stands
        # on the worker anyway — not working, not vanished.
        rec = record([self.stopped("seat-ghost", NOW - 300)])
        worker = rec["workers"][f"{self.DESK}|seat-ghost"]
        self.assertFalse(worker["open"])
        self.assertEqual(worker["flagStop"]["species"],
                         "review-checkpoint")
        self.assertEqual(worker["flagStop"]["tree"], "tree-1")

    def test_a_stopped_worker_never_ages_stale(self):
        # The head stands far past the stale age from both
        # workers' last movements: the silent unstopped
        # worker ages stale; the stopped one's silence is
        # its named state, and it stands counted stopped.
        rec = record([
            self.started("seat-stopped", NOW - 20000),
            self.stopped("seat-stopped", NOW - 19900),
            self.started("seat-silent", NOW - 19800),
            ev("worker.started", NOW - 60, worker="seat-head",
               sub_contact=self.DESK, refs={"issue_ref": "GameRight#1"}),
        ])
        stopped = rec["workers"][f"{self.DESK}|seat-stopped"]
        silent = rec["workers"][f"{self.DESK}|seat-silent"]
        self.assertFalse(stopped["stale"])
        self.assertTrue(silent["stale"])
        self.assertEqual(rec["counts"]["workersFlagStopped"], 1)
        self.assertEqual(rec["counts"]["workersStale"], 1)
        self.assertEqual(rec["counts"]["workers"], 1)

    def test_the_bounded_record_carries_the_stopped_worker(self):
        rec = record([
            self.started("seat-a", NOW - 3600),
            self.stopped("seat-a", NOW - 3000),
        ])
        bounded = statefold.bounded_record(rec)
        worker = bounded["workers"][f"{self.DESK}|seat-a"]
        self.assertEqual(worker["flagStop"]["act"],
                         "the opening reads")
        self.assertEqual(bounded["counts"]["workersFlagStopped"], 1)

    def test_a_stop_moves_a_patch(self):
        before = record([self.started("seat-a", NOW - 3600)])
        after = record([
            self.started("seat-a", NOW - 3600),
            self.stopped("seat-a", NOW - 3000),
        ])
        subjects, _removals = statefold.diff_records(before, after)
        self.assertIn(f"{self.DESK}|seat-a", subjects["workers"])
        self.assertEqual(
            subjects["workers"][f"{self.DESK}|seat-a"]["flagStop"]
            ["species"], "review-checkpoint")


if __name__ == "__main__":
    unittest.main()
