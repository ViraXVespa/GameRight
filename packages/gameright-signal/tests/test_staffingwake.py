"""The staffing consumer's feed read (issue #1309): which
journal events become wakes to the owning desk.

The acceptance shape, per feed: a failed queue job wakes the
desk its event denominates — and the fallback, named
unattributed, when none does; a worker-set divergence flag
(GR #1285's forms, in the one `triage.flagged` family) wakes
its desk, while a board flag in the same family plans no wake;
everything else plans none. A wake's identity is stable, so a
re-read never delivers twice.
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.signal.staffingwake import (  # noqa: E402
    FALLBACK_DESK,
    FEED_DIVERGENCE,
    FEED_JOB_FAILED,
    plan_wake,
)


def job_failed(desk="DepthDriver", **over):
    event = {
        "type": "gpu.job_failed",
        "occurred_at": 1_800_000_100.0,
        "event_id": "ev-fail-1",
        "source_key": "gpu-queue:job:20261219-2200-dd-1-pilot:result:123.5",
        "sub_contact": desk,
        "summary": "GPU job failed: the pilot render (failed: boom)",
        "refs": {"result_status": "failed", "exit_code": 1,
                 "reason": "boom", "staging_owner": "DepthDriver"},
    }
    event.update(over)
    return event


def flag(form, desk="GameRight", **over):
    event = {
        "type": "triage.flagged",
        "occurred_at": 1_800_000_200.0,
        "event_id": "ev-flag-1",
        "source_key": f"triage-flag:ViraXVespa/GameRight:seat:{form}",
        "sub_contact": desk,
        "summary": "Worker-set divergence stands on GameRight",
        "refs": {"flag": form, "worker": "6909ffe0",
                 "desk": desk, "fingerprint": "abc123"},
    }
    event.update(over)
    return event


class JobFailedFeed(unittest.TestCase):
    def test_denominated_job_wakes_its_desk(self):
        wake = plan_wake(job_failed())
        self.assertIsNotNone(wake)
        self.assertEqual(wake.feed, FEED_JOB_FAILED)
        self.assertEqual(wake.desk, "DepthDriver")
        self.assertTrue(wake.attributed)
        self.assertEqual(wake.receiver, "DepthDriver")
        self.assertEqual(wake.refs["job"], "20261219-2200-dd-1-pilot")
        self.assertEqual(wake.refs["result_status"], "failed")
        self.assertEqual(wake.refs["source_event"], "ev-fail-1")

    def test_unattributed_job_routes_to_main_named(self):
        wake = plan_wake(job_failed(desk=""))
        self.assertIsNotNone(wake)
        self.assertEqual(wake.desk, FALLBACK_DESK)
        self.assertFalse(wake.attributed)
        self.assertEqual(wake.receiver, "orchestrator")
        self.assertEqual(
            wake.summary,
            "GPU job failed: the pilot render (failed: boom) "
            "(unattributed — the job names no desk; routed to main)")

    def test_finished_job_plans_no_wake(self):
        self.assertIsNone(plan_wake(job_failed(type="gpu.job_finished")))

    def test_wake_identity_is_the_source_events(self):
        wake = plan_wake(job_failed())
        self.assertEqual(wake.source_key, "staffing-wake:ev-fail-1")
        again = plan_wake(job_failed())
        self.assertEqual(again.source_key, wake.source_key)


class DivergenceFeed(unittest.TestCase):
    def test_each_workerset_form_wakes_its_desk(self):
        for form in ("worker-standing-no-seat", "worker-seat-no-record",
                     "worker-seat-duplicated", "desk-no-journal-presence",
                     "out-of-order-fill", "worker-reported-stall"):
            wake = plan_wake(flag(form))
            self.assertIsNotNone(wake, form)
            self.assertEqual(wake.feed, FEED_DIVERGENCE)
            self.assertEqual(wake.desk, "GameRight")
            self.assertEqual(wake.refs["flag"], form)
            self.assertEqual(wake.refs["worker"], "6909ffe0")

    def test_desk_scale_flag_needs_no_worker_ref(self):
        event = flag("desk-no-journal-presence")
        del event["refs"]["worker"]
        wake = plan_wake(event)
        self.assertIsNotNone(wake)
        self.assertEqual(wake.desk, "GameRight")

    def test_board_flag_in_the_same_family_plans_no_wake(self):
        for form in ("grouping-no-milestone", "filing-no-acceptance",
                     "blocked-unnamed"):
            self.assertIsNone(plan_wake(flag(form)), form)

    def test_flag_with_no_desk_routes_to_main_named(self):
        event = flag("worker-seat-no-record", desk="")
        event["refs"]["desk"] = ""
        wake = plan_wake(event)
        self.assertIsNotNone(wake)
        self.assertEqual(wake.desk, FALLBACK_DESK)
        self.assertFalse(wake.attributed)


class SuccessorFeed(unittest.TestCase):
    def test_a_finish_without_a_declaration_plans_none(self):
        self.assertIsNone(plan_wake(
            {"type": "worker.finished", "event_id": "ev-fin",
             "refs": {}}))

    def test_a_declared_successor_wakes_the_desk(self):
        event = {
            "type": "worker.finished",
            "event_id": "ev-fin-2",
            "source_key": "runtime:w-1:finished:10",
            "sub_contact": "GameRight",
            "summary": "Worker w-1 finished GameRight#1309",
            "refs": {},
        }
        face = ["Successor declaration (§4.2): GR #1400 "
                "(owner: GameRight), on-finish"]
        wake = plan_wake(event, face_texts=face)
        self.assertIsNotNone(wake)
        self.assertEqual(wake.feed, "successor")
        self.assertEqual(wake.desk, "GameRight")
        self.assertIn("GR #1400", wake.refs["successor"])
        self.assertEqual(wake.refs["successor_owner"], "GameRight")
        self.assertTrue(wake.attributed)

    def test_an_unattributed_finish_names_no_desk(self):
        event = {
            "type": "worker.finished",
            "event_id": "ev-fin-5",
            "source_key": "runtime:w-2:finished:11",
            "summary": "Worker w-2 finished GameRight#1309",
            "refs": {},
        }
        face = ["Successor declaration (§4.2): GR #1400, on-finish"]
        wake = plan_wake(event, face_texts=face)
        self.assertIsNotNone(wake)
        self.assertEqual(wake.desk, FALLBACK_DESK)
        self.assertFalse(wake.attributed)
        self.assertEqual(
            wake.summary,
            "Worker w-2 finished GameRight#1309; "
            "the declared next item is GR #1400, on-finish "
            "(unattributed — the finish names no desk; routed to main)")

    def test_a_standing_order_declaration_carries_the_head(self):
        event = {
            "type": "worker.finished",
            "event_id": "ev-fin-3",
            "sub_contact": "GameRight",
            "summary": "Worker finished",
            "refs": {},
        }
        face = ["Successor declaration (§4.2): the pool's "
                "standing order record (owner: GameRight), on-finish"]
        wake = plan_wake(event, face_texts=face, standing_head=1326)
        self.assertIn("#1326", wake.refs["successor"])
        self.assertIsNone(plan_wake(event, face_texts=face))

    def test_an_on_merge_declaration_is_not_this_feed(self):
        event = {"type": "worker.finished", "event_id": "ev-fin-4",
                 "sub_contact": "GameRight", "refs": {}}
        face = ["Successor declaration (§4.2): the release act "
                "(owner: main), on-merge"]
        self.assertIsNone(plan_wake(event, face_texts=face))


class NoWake(unittest.TestCase):
    def test_unrelated_events_plan_none(self):
        for etype in ("worker.finished", "worker.started",
                      "assignment.shadow", "wiring.fired",
                      "staffing.wake", "pr.merged", ""):
            self.assertIsNone(plan_wake({"type": etype, "refs": {}}),
                              etype)


if __name__ == "__main__":
    unittest.main()
