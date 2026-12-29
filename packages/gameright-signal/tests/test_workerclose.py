"""The closing derivation (GR #1419): an open worker record
whose item the board shows closed or merged receives a
derived worker.finished in the journal, and the fold then
closes the lifecycle by its own matching.

The suite in unittest form — CI's suites run unittest
discovery in a plain interpreter, the house's standing form.
"""

from __future__ import annotations

import sys
import time
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.signal import workerclose  # noqa: E402
from gameright.signal.envelope import make_event  # noqa: E402


def worker_event(kind: str, worker: str, ref: str, at: float,
                 source_key: str):
    return make_event(
        kind,
        occurred_at=at, observed_at=at, provenance="reported",
        source_key=source_key, source_record={},
        ingress="test", sub_contact="GameRight", worker=worker,
        refs={"issue_ref": ref} if ref else {},
        summary=f"{worker} {kind} {ref}",
    )


def record_of(events: list, now: float) -> dict:
    """The standing record over the specimen events, in the
    served shape the derivation reads. The fold that built
    it at test time is retired (GR #2699); the record stands
    here as a specimen built from the events' own facts —
    a started worker's open lifecycle and its item, a
    finished worker's closed standing, a queued job's
    standing entry. The legs that asserted the fold's own
    matching of a derived closing (the lifecycle closing in
    the fold, the job's terminal transition) retired with
    the fold: they were the fold's specimens, and the
    domain layer's lifecycle matching carries its own."""
    workers: dict = {}
    items: dict = {}
    gpu_jobs: dict = {}
    staged: list = []
    for event in events:
        refs = event.refs or {}
        if event.type == "worker.started":
            ref = refs.get("issue_ref") or ""
            key = f"{event.sub_contact}|{event.worker}"
            workers[key] = {
                "open": True, "jobHolder": False,
                "desk": event.sub_contact, "name": event.worker,
                "lifecycles": {ref: {
                    "last": "worker started",
                    "startedAt": int(event.occurred_at * 1000)}},
            }
            if ref:
                repo, _, number = ref.rpartition("#")
                items[ref] = {"kind": "issue", "repo": repo,
                              "number": int(number)}
        elif event.type == "worker.finished":
            key = f"{event.sub_contact}|{event.worker}"
            if key in workers:
                workers[key]["open"] = False
        elif event.type in ("gpu.job_queued", "gpu.job_started"):
            job_id = refs.get("job_id") or ""
            job = gpu_jobs.setdefault(job_id, {
                "id": job_id, "title": refs.get("job_title") or "",
                "cls": refs.get("job_class") or "",
                "issue": refs.get("issue") or "",
                "feederEntry": None,
                "queuedAt": int(event.occurred_at * 1000),
                "status": "queued"})
            if event.type == "gpu.job_started":
                job["status"] = "started"
            elif job_id not in staged:
                staged.append(job_id)
    return {"workers": workers, "items": items,
            "gpu": {"jobs": gpu_jobs, "staged": staged}}


class CandidateTests(unittest.TestCase):
    def setUp(self):
        self.now = time.time()

    def test_open_lifecycle_on_a_closed_item_is_a_candidate(self):
        record = record_of(
            [worker_event("worker.started", "seat-1", "GameRight#100",
                          self.now - 600, "cand:1")], self.now)
        candidates = workerclose.open_candidates(record)
        self.assertEqual(len(candidates), 1)
        self.assertEqual(candidates[0]["worker"], "seat-1")
        self.assertEqual(candidates[0]["item"], "GameRight#100")
        self.assertEqual(candidates[0]["number"], 100)

    def test_job_holder_and_refless_lifecycles_are_not_candidates(self):
        record = {"workers": {
            "GameRight|holder": {
                "open": True, "jobHolder": True, "desk": "GameRight",
                "name": "holder",
                "lifecycles": {"GameRight#100": {"last": "worker started"}}},
            "GameRight|seat": {
                "open": True, "jobHolder": False, "desk": "GameRight",
                "name": "seat",
                "lifecycles": {"": {"last": "worker started"}}}},
            "items": {"GameRight#100": {"kind": "issue", "repo": "GameRight",
                                         "number": 100}}}
        self.assertEqual(workerclose.open_candidates(record), [])

    def test_job_item_lifecycle_is_not_a_candidate(self):
        record = {"workers": {
            "GameRight|seat": {
                "open": True, "jobHolder": False, "desk": "GameRight",
                "name": "seat",
                "lifecycles": {"job:9": {"last": "worker started"}}}},
            "items": {"job:9": {"kind": "job", "repo": "", "number": None}}}
        self.assertEqual(workerclose.open_candidates(record), [])


class DerivationTests(unittest.TestCase):
    def setUp(self):
        self.now = time.time()
        self.start = worker_event(
            "worker.started", "seat-1", "GameRight#100",
            self.now - 600, "derive:1")

    def test_closed_item_derives_a_closing(self):
        record = record_of([self.start], self.now)
        events = workerclose.derive_closings(
            record, lambda repo, number, kind: "CLOSED", self.now)
        self.assertEqual(len(events), 1)
        closing = events[0]
        self.assertEqual(closing.type, "worker.finished")
        self.assertEqual(closing.provenance, "derived")
        self.assertEqual(closing.ingress, "reconciler")
        self.assertEqual(closing.worker, "seat-1")
        self.assertEqual(closing.refs["issue_ref"], "GameRight#100")

    def test_open_or_unnamed_states_derive_nothing(self):
        record = record_of([self.start], self.now)
        for state in ("OPEN", None, ""):
            self.assertEqual(
                workerclose.derive_closings(
                    record, lambda repo, number, kind, s=state: s,
                    self.now),
                [])

    def test_merged_pr_derives_a_closing(self):
        record = record_of([self.start], self.now)
        events = workerclose.derive_closings(
            record, lambda repo, number, kind: "MERGED", self.now)
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0].refs["board_state"], "MERGED")

    def test_the_closing_is_idempotent_by_source_key(self):
        record = record_of([self.start], self.now)
        first = workerclose.derive_closings(
            record, lambda repo, number, kind: "CLOSED", self.now)
        second = workerclose.derive_closings(
            record, lambda repo, number, kind: "CLOSED", self.now + 60)
        self.assertEqual(first[0].source_key, second[0].source_key)


def gpu_event(kind: str, job_id: str, at: float, source_key: str,
              title: str = "a job"):
    return make_event(
        kind,
        occurred_at=at, observed_at=at, provenance="observed",
        source_key=source_key, source_record={},
        ingress="queue-poller", worker="feeder-worker",
        refs={"job_id": job_id, "job_title": title,
              "job_class": "gpu", "issue": "DepthDriver#2340"},
        summary=f"{title} {kind}",
    )


class GpuDerivationTests(unittest.TestCase):
    def setUp(self):
        self.now = time.time()
        self.queued = gpu_event("gpu.job_queued", "job-1",
                                self.now - 3600, "gpu:1")

    def test_a_withdrawn_entry_derives_a_terminal(self):
        record = record_of([self.queued], self.now)
        candidates = workerclose.queued_candidates(record)
        self.assertEqual([c["id"] for c in candidates], ["job-1"])
        events = workerclose.derive_gpu_closings(
            record, lambda candidate: "staged-withdrawn", self.now)
        self.assertEqual(len(events), 1)
        closing = events[0]
        self.assertEqual(closing.type, "gpu.job_finished")
        self.assertEqual(closing.provenance, "derived")
        self.assertEqual(closing.refs["job_id"], "job-1")

    def test_dispatched_pending_and_unnamed_states_derive_nothing(self):
        record = record_of([self.queued], self.now)
        for state in ("staged-dispatched", "pending", "running",
                      "staged", None, ""):
            self.assertEqual(
                workerclose.derive_gpu_closings(
                    record, lambda candidate, s=state: s, self.now),
                [])

    def test_done_and_absent_derive_a_terminal(self):
        record = record_of([self.queued], self.now)
        for state in ("done", "absent"):
            events = workerclose.derive_gpu_closings(
                record, lambda candidate, s=state: s, self.now)
            self.assertEqual(len(events), 1)
            self.assertEqual(events[0].refs["queue_state"], state)

    def test_a_started_job_is_not_a_candidate(self):
        started = gpu_event("gpu.job_started", "job-1",
                            self.now - 1800, "gpu:2")
        record = record_of([self.queued, started], self.now)
        self.assertEqual(workerclose.queued_candidates(record), [])


if __name__ == "__main__":
    unittest.main()
