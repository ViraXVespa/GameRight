from __future__ import annotations
from statefoldkit import *  # noqa: F401,F403
import unittest
from gameright.signal import statefold  # noqa: E402
from statefoldkit import NOW, ev, record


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
