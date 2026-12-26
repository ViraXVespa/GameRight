from __future__ import annotations
from movementsuitekit import *  # noqa: F401,F403
from gameright.signal.sources import (
    CommentRecord,
    FlagRecord,
    GateRecord,
    IssueRecord,
    JobRecord,
    PRRecord,
    WorkerRecord,
)
from suitekit import OBSERVED_BUDGET, R, R2, REPORTED_BUDGET, T0, World, check_bar
import unittest
import tempfile
from pathlib import Path
from movementsuitekit import CLAIM, PROOF, SUCCESSOR, issue, qentry, qjob
from test_movement_suite_2 import MovementSuite_part2
from test_movement_suite_3 import MovementSuite_part3
from test_movement_suite_4 import MovementSuite_part4


class MovementSuiteTests(unittest.TestCase, MovementSuite_part2, MovementSuite_part3, MovementSuite_part4):
    """The suite in unittest form — CI's suites run unittest
    discovery in a plain interpreter, the house's standing form."""

    def setUp(self):
        self._tmpdir = tempfile.TemporaryDirectory()
        self.tmp_path = Path(self._tmpdir.name)

    def tearDown(self):
        self._tmpdir.cleanup()

    def test_item1_golden_path(self):
        world = World(self.tmp_path)
        world.gh.add_issue(issue(10, body=SUCCESSOR))
        world.baseline()
        # Claim: a claim-record comment and the claimed label land.
        world.gh.add_comment(R, 10, "gameright-desk", CLAIM)
        world.gh.set_issue_labels(R, 10, ("claimed",))
        world.advance(30)
        world.poll("gh")
        # Start: the wrapper reports the worker's start in the act.
        worker = WorkerRecord(worker_id="w-1", sub_contact="GameRight desk",
                              issue_ref=f"{R}#10", started_at=world.now, last_heartbeat=world.now)
        world.ingest([world.a_runtime.report_started(worker, world.now)])
        world.process()
        # PR opens, CI goes green, the PR merges.
        world.gh.add_pr(PRRecord(repo=R, number=20, title="the build", state="open",
                                 closing_refs=(10,), head_sha="abc123"))
        world.advance(30)
        world.poll("gh")
        world.gh.set_pr(R, 20, checks="success", mergeable=True)
        world.advance(30)
        world.poll("gh")
        world.gh.set_pr(R, 20, state="closed", merged=True, merged_at=world.now)
        world.advance(30)
        world.poll("gh")
        # Finish: the proof packet lands on the face; the wrapper reports.
        world.gh.add_comment(R, 10, "gameright-desk", PROOF)
        worker.state = "finished"
        worker.finished_at = world.now
        world.ingest([world.a_runtime.report_finished(worker, world.now)])
        world.process()

        kinds = world.kinds()
        assert kinds.index("claim.taken") < kinds.index("worker.started") < kinds.index("pr.opened")
        assert kinds.index("pr.opened") < kinds.index("pr.green") < kinds.index("pr.merged")
        packets = [s for s in world.sink.signals if s.packet and s.packet.get("action") == "dispatch"]
        assert len(packets) == 1 and packets[0].packet["trigger"] == "on-merge"
        assert packets[0].packet["owner"] == "HQ desk"
        finished = world.find("worker.finished")
        assert len(finished) == 1 and finished[0].latency <= REPORTED_BUDGET
        for kind in ("claim.taken", "pr.opened", "pr.green", "pr.merged"):
            for signal in world.find(kind):
                assert signal.latency <= OBSERVED_BUDGET, f"{kind} late: {signal.latency}"
        world.close()

    def test_item2_pr_transitions(self):
        world = World(self.tmp_path)
        world.gh.add_pr(PRRecord(repo=R, number=21, title="cure me", state="open", head_sha="def456"))
        world.baseline()
        world.gh.set_pr(R, 21, checks="failure")
        world.advance(30)
        world.poll("gh")
        world.gh.set_pr(R, 21, checks="none", mergeable=False)
        world.advance(30)
        world.poll("gh")
        world.gh.set_pr(R, 21, checks="success", mergeable=True)
        world.advance(30)
        world.poll("gh")

        reds = world.find("pr.red")
        assert len(reds) == 2  # the CI red, then the conflict
        assert "Zero CI runs" in reds[1].summary  # the standing diagnosis, named
        check_bar(world, [("pr.green", OBSERVED_BUDGET, False)])
        world.close()

    def test_item3_gpu_finish_with_staged_successor(self):
        world = World(self.tmp_path)
        world.set_queue({
            "running": [qjob("job-1", title="mesh pass", issue="DepthDriver#2340")],
            "staged": [qentry("entry-2", title="next pass", issue="DepthDriver#2341")],
        })
        world.baseline()
        world.advance(300)
        world.set_queue({
            "done": [{"job": qjob("job-1", title="mesh pass", issue="DepthDriver#2340"),
                      "result": {"id": "job-1", "status": "succeeded",
                                 "started_at": T0, "finished_at": world.now}}],
            "staged": [qentry("entry-2", title="next pass", issue="DepthDriver#2341")],
        })
        world.poll("queue")
        signals = world.find("gpu.finished")
        assert len(signals) == 1 and signals[0].packet
        assert signals[0].packet["action"] == "submit_queue_job"
        assert signals[0].packet["job"] == "entry-2"  # the feeder's staged-next, from the event
        assert signals[0].critical
        world.close()

    def test_item3_gpu_finish_with_none_staged_is_critical(self):
        world = World(self.tmp_path)
        world.set_queue({"running": [qjob("job-1", title="mesh pass", issue="DepthDriver#2340")]})
        world.baseline()
        world.advance(300)
        world.set_queue({
            "done": [{"job": qjob("job-1", title="mesh pass", issue="DepthDriver#2340"),
                      "result": {"id": "job-1", "status": "succeeded",
                                 "started_at": T0, "finished_at": world.now}}],
        })
        world.poll("queue")
        # The finish and the tenant-idle edge arrive in one batch; the
        # vacancy is signaled exactly once.
        signals = world.find("gpu.finished")
        assert len(signals) == 1 and signals[0].critical
        assert "NO productive successor is staged" in signals[0].summary
        assert "staging owner: DepthDriver" in signals[0].summary  # the staging owner, named from the record
        world.close()

    def test_item3_verification_tenant_while_productive_waits(self):
        world = World(self.tmp_path)
        world.set_queue({})
        world.baseline()
        world.set_queue({
            "running": [qjob("job-v", title="smoke drain", args=["smoke", "drain"])],
            "staged": [qentry("entry-9", title="mesh pass", issue="DepthDriver#2340")],
        })
        world.poll("queue")
        signals = world.find("gpu.queued")
        assert len(signals) == 1 and "ordering problem" in signals[0].summary
        assert "verification" in signals[0].summary
        world.close()

    def test_item3_watch_tenant_while_productive_waits(self):
        # Issue #1251: the resident watcher's tenancy stands in
        # its own record, never in the queue — the ordering
        # signal fires from that surface in the same form.
        world = World(self.tmp_path)
        world.set_queue({})
        world.baseline()
        world.set_queue({
            "watch": {"live": True, "pid": 4242,
                      "activity": {"kind": "running",
                                   "case": "action:smooth@enemy/model",
                                   "since": T0}},
            "staged": [qentry("entry-9", title="mesh pass", issue="DepthDriver#2340")],
        })
        world.poll("queue")
        signals = world.find("gpu.queued")
        assert len(signals) == 1 and "ordering problem" in signals[0].summary
        assert "smoke-watch:action:smooth@enemy/model" in signals[0].summary
        world.close()

    def test_item3_repeating_job_is_a_defect_signal(self):
        world = World(self.tmp_path)
        world.set_queue({"running": [qjob("job-1", title="mesh pass", issue="DepthDriver#639")]})
        world.baseline()
        world.advance(120)
        world.set_queue({
            "done": [{"job": qjob("job-1", title="mesh pass", issue="DepthDriver#639"),
                      "result": {"id": "job-1", "status": "succeeded",
                                 "started_at": T0, "finished_at": world.now}}],
        })
        world.poll("queue")
        world.advance(60)
        # The same job id stands in running again, its terminal record
        # still on the board: the restart-loop wedge.
        world.set_queue({
            "running": [qjob("job-1", title="mesh pass", issue="DepthDriver#639",
                             started_at=world.now)],
            "done": [{"job": qjob("job-1", title="mesh pass", issue="DepthDriver#639"),
                      "result": {"id": "job-1", "status": "succeeded",
                                 "started_at": T0, "finished_at": T0 + 120}}],
        })
        world.poll("queue")
        signals = [s for s in world.find("gpu.finished") if "wedge" in s.summary]
        assert len(signals) == 1
        world.close()
