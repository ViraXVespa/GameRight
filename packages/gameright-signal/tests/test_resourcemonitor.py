"""The Resource Monitor's read (GR #1726): the fold over the
queue system's own carriage.

The fold is a pure function of the journal's resource.*
events, in order: a queued job waits, a started job holds
its resource, a terminal event frees it and stands as the
last outcome, a refusal stands as the last refusal. The
snapshot over a live journal names its basis.
"""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.signal.envelope import make_event  # noqa: E402
from gameright.signal.journal import SqliteJournal  # noqa: E402
from gameright.signal.resourcequeue import QueueConfig, ResourceQueue  # noqa: E402
from gameright.signal.resourcemonitor import fold_resources, monitor_snapshot  # noqa: E402

T0 = 1_700_000_000.0


def _event(kind: str, job: str, at: float, resource: str = "gpu", **refs):
    return make_event(
        f"resource.job_{kind}", occurred_at=at, observed_at=at,
        provenance="reported", source_key=f"resource:{resource}:{job}",
        source_record={"id": job}, ingress="resource-monitor",
        refs={"resource": resource, "job": job, **refs})


class FoldTests(unittest.TestCase):
    def test_fold_tracks_tenant_waiting_and_last_outcome(self):
        events = [
            _event("queued", "a", T0),
            _event("queued", "b", T0 + 1),
            _event("started", "a", T0 + 2),
            _event("finished", "a", T0 + 3),
            _event("started", "b", T0 + 4),
        ]
        state = fold_resources(events)["gpu"]
        self.assertEqual(state["tenant"], "b")
        self.assertEqual(state["waiting"], [])
        self.assertEqual(state["last_terminal"]["job"], "a")
        self.assertEqual(state["last_terminal"]["outcome"], "finished")
        self.assertEqual(state["counts"]["queued"], 2)

    def test_fold_names_the_last_refusal(self):
        events = [_event("refused", "x", T0, reason="unknown class 'bogus'")]
        state = fold_resources(events)["gpu"]
        self.assertEqual(state["last_refusal"]["reason"], "unknown class 'bogus'")
        self.assertIsNone(state["tenant"])

    def test_fold_passes_other_events_by(self):
        other = make_event("worker.started", occurred_at=T0, observed_at=T0,
                           provenance="reported", source_key="w:1",
                           source_record={})
        self.assertEqual(fold_resources([other]), {})

    def test_snapshot_over_a_live_journals_carriage(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            path = tmp / "queues.json"
            path.write_text(json.dumps({"resources": [{
                "name": "gpu", "state_dir": "gpu-state", "cap": 1,
                "enforcement": "on", "classes": [{"name": "gpu"}],
                "journal": str(tmp / "journal.db")}]}), encoding="utf-8")
            queue = ResourceQueue(QueueConfig.load(path).entry("gpu"))
            job = queue.submit(title="carried", submitted_by="seat",
                               job_class="gpu", command="true")
            queue.run_one(job["id"])
            journal = SqliteJournal(tmp / "journal.db")
            snapshot = monitor_snapshot(journal, "gpu")
            state = snapshot["resources"]["gpu"]
            self.assertIsNone(state["tenant"])
            self.assertEqual(state["last_terminal"]["job"], job["id"])
            self.assertGreaterEqual(snapshot["events_folded"], 2)
            absent = monitor_snapshot(journal, "heavy-cpu")
            self.assertEqual(absent["resources"]["heavy-cpu"]["counts"], {})
            journal.close()


if __name__ == "__main__":
    unittest.main()
