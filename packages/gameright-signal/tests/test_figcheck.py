"""The standing figure reconciliation pass (GR #1539–#1542):
each served figure compared against its primary derivation
on the deployment's own cycle — the runtime's live seats,
the queue's own snapshot, the journal's own count — with a
divergence standing as a journal event of its own and the
queue figures carrying their corrections.

The suite in unittest form — CI's suites run unittest
discovery in a plain interpreter, the house's standing form.
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.signal import figcheck, statefold  # noqa: E402
from gameright.signal.envelope import make_event  # noqa: E402
from gameright.signal.queue_source import DictQueueSource  # noqa: E402

NOW = 1_800_000_000.0
JOB_REFS = {"job_id": "job-1", "feeder_entry": "entry-1",
            "job_title": "Job One"}
JOB_DICT = {"id": "job-1", "title": "Job One",
            "feeder_entry": "entry-1", "submitted_by": "queue-actor"}


def ev(type_, at, **fields):
    fields.setdefault("provenance", "reported")
    fields.setdefault("ingress", "test")
    return make_event(
        type_, occurred_at=at, observed_at=at,
        source_key=fields.pop("source_key", f"{type_}:{at}"),
        source_record={}, **fields)


def record(events, journal_total=None):
    pairs = [(i + 1, e) for i, e in enumerate(events)]
    return statefold.build_record(
        pairs, now=NOW, samples=[],
        journal_total=len(events) if journal_total is None
        else journal_total)


def evaluate(rec, queue_state, runtime_records=(), total=None,
             window=None):
    return figcheck.evaluate_figcheck(
        record=rec,
        journal_total=len(rec["journal"]) and
        (rec["windowEvents"] if total is None else total),
        journal_window=rec["windowEvents"] if window is None else window,
        runtime_records=list(runtime_records),
        queue_source=DictQueueSource(queue_state),
        now=NOW)


def tenant_events():
    return [
        ev("gpu.job_queued", NOW - 600, worker="queue-actor",
           sub_contact="DepthDriver", refs=dict(JOB_REFS)),
        ev("gpu.job_started", NOW - 500, worker="queue-actor",
           sub_contact="DepthDriver", refs=dict(JOB_REFS)),
    ]


class FigcheckTests(unittest.TestCase):
    def test_agreement_is_quiet(self):
        rec = record(tenant_events())
        evaluation = evaluate(rec, {"running": [JOB_DICT]})
        self.assertEqual(evaluation.divergences, [])
        self.assertEqual(evaluation.corrections, [])
        self.assertEqual(evaluation.outcome, "quiet")
        # GR #1728, the receipts rule: the pass writes no
        # receipt for its own cycle — a quiet cycle emits
        # nothing at all.
        events = figcheck.figcheck_events(evaluation, now=NOW)
        self.assertEqual(events, [])

    def test_a_closed_job_diverges_and_earns_its_terminal(self):
        # GR #1540/#1541: the record holds the job running;
        # the queue's own record holds it done. The figures
        # diverge, and the correction is the adapter's own
        # terminal event, under the adapter's source key.
        rec = record(tenant_events())
        evaluation = evaluate(rec, {"done": [{
            "job": JOB_DICT,
            "result": {"id": "job-1", "status": "succeeded",
                       "exit_code": 0, "finished_at": NOW - 400},
        }]})
        figures = {d.figure for d in evaluation.divergences}
        self.assertIn("gpu.tenant", figures)
        self.assertIn("jobHolders", figures)
        (correction,) = evaluation.corrections
        self.assertEqual(correction.type, "gpu.job_finished")
        self.assertEqual(
            correction.source_key,
            f"gpu-queue:job:job-1:result:{NOW - 400}")
        events = figcheck.figcheck_events(evaluation, now=NOW)
        diverged = [e for e in events if e.type == "reconcile.diverged"]
        self.assertEqual(len(diverged), len(evaluation.divergences))
        for event in diverged:
            self.assertIn("figure", event.refs)
            self.assertIn("derived", event.refs)
            self.assertIn("primary", event.refs)

    def test_a_ghost_job_is_retracted_once_it_ages(self):
        # GR #1541: the record holds a job the queue has no
        # record of anywhere; past the retraction age the
        # pass retracts it — and a younger ghost is left
        # standing, unread rather than guessed at.
        rec = record(tenant_events())
        evaluation = evaluate(rec, {})
        self.assertEqual(evaluation.corrections, [])
        old = record([
            ev("gpu.job_queued", NOW - 8000, worker="queue-actor",
               sub_contact="DepthDriver", refs=dict(JOB_REFS)),
            ev("gpu.job_started", NOW - 7900, worker="queue-actor",
               sub_contact="DepthDriver", refs=dict(JOB_REFS)),
        ])
        evaluation = evaluate(old, {})
        (correction,) = evaluation.corrections
        self.assertEqual(correction.type, "gpu.job_retracted")
        self.assertEqual(correction.refs["job_id"], "entry-1")

    def test_an_unreadable_queue_names_its_figures_unreadable(self):
        rec = record(tenant_events())
        evaluation = figcheck.evaluate_figcheck(
            record=rec, journal_total=2, journal_window=2,
            runtime_records=[], queue_source=DictQueueSource(None),
            now=NOW)
        self.assertEqual(evaluation.queue_state, "unreadable")
        self.assertEqual(evaluation.corrections, [])
        primaries = {d.figure: d.primary
                     for d in evaluation.divergences}
        self.assertTrue(
            str(primaries["gpu.tenant"]).startswith("unreadable"))
        self.assertTrue(
            str(primaries["jobHolders"]).startswith("unreadable"))
        events = figcheck.figcheck_events(evaluation, now=NOW)
        types = [e.type for e in events]
        self.assertIn("gpu.queue_unreadable", types)
        # GR #1728: the failed read stands in its own event;
        # no cycle receipt rides beside it.
        self.assertNotIn("trigger.fired", types)

    def test_the_journal_figure_reads_the_journals_count(self):
        # GR #1542: a served total that is not the journal's
        # length diverges against the count the pass read.
        rec = record(tenant_events(), journal_total=149185)
        evaluation = evaluate(rec, {"running": [JOB_DICT]},
                              total=232098)
        (divergence,) = [d for d in evaluation.divergences
                         if d.figure == "journal"]
        self.assertEqual(divergence.derived["total"], 149185)
        self.assertEqual(divergence.primary["total"], 232098)
        # The fingerprint is the judged state: the same
        # divergence re-derived carries the same key, so the
        # journal dedupes its re-firing.
        again = evaluate(rec, {"running": [JOB_DICT]}, total=232098)
        (repeat,) = [d for d in again.divergences
                     if d.figure == "journal"]
        self.assertEqual(divergence.fingerprint, repeat.fingerprint)

    def test_the_worker_figure_reads_the_runtime_record(self):
        # GR #1539: a seat standing in the record with no live
        # seat in the runtime's record diverges, past the
        # grace, against that record.
        uuid = "27f2f457-1111-4222-8333-444455556666"
        rec = record([
            ev("worker.started", NOW - 10000, worker=uuid,
               sub_contact="DepthDriver",
               refs={"issue_ref": "DepthDriver#1898"}),
        ])
        evaluation = evaluate(rec, {}, runtime_records=[])
        self.assertIn("workers",
                      {d.figure for d in evaluation.divergences})
        live = SimpleNamespace(
            state="running", worker_id=uuid, sub_contact="DepthDriver",
            started_at=NOW - 10000, last_heartbeat=NOW - 60,
            heartbeat_interval=900.0)
        evaluation = evaluate(rec, {}, runtime_records=[live])
        self.assertNotIn("workers",
                         {d.figure for d in evaluation.divergences})


if __name__ == "__main__":
    unittest.main()
