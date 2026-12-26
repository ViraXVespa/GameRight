from __future__ import annotations
from statefoldkit import *  # noqa: F401,F403
import unittest
from statefoldkit import NOW, ev, record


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
