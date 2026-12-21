"""The scripted movement suite (plan §9 items 1–8 and 10).

Each item scripts movement against the sandbox world and asserts
its signals against the pass bar (``suitekit.check_bar``): 100% of
critical signals, ≥98% of all signals within latency, zero false
"done", zero duplicate dispatches. Item 9 (the compaction drill)
stands in test_handover_drill.py.
"""

from __future__ import annotations

from gameright.signal.envelope import make_event
from gameright.signal.reconciler import Reconciler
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

CLAIM = """## Claim record (§4.1)
- **Claimant:** GameRight desk
- **Claimed at:** 2026-12-17 06:00 CST
- **Expected next movement:** PR opened
- **By when:** 2026-12-17 09:00 CST
- **GUIP step:** Implement
"""

SUCCESSOR = """## Successor declaration (§4.2)
- **Successor:** open GR #11 (owner: HQ desk) on-merge
"""

PROOF = """## Proof packet (§4.3)
- **PR:** #20
- **CI:** success on the merged head
- **Verification:** the suite's items, run locally, all green
"""

def issue(number: int, **kw) -> IssueRecord:
    return IssueRecord(repo=R, number=number, title=kw.pop("title", f"issue {number}"),
                       state=kw.pop("state", "open"), **kw)

# ---------------------------------------------------------------
# Item 1 — the golden path
# ---------------------------------------------------------------

# ---------------------------------------------------------------
# Item 2 — PR red → conflicted → cured → green
# ---------------------------------------------------------------

# ---------------------------------------------------------------
# Item 3 — GPU finishes, staging, ordering, the wedge
# (scripted in the queue's own record form, through the adapter
# of record: queue_adapter over its DictQueueSource)
# ---------------------------------------------------------------

def qjob(job_id: str, **kw) -> dict:
    base = {"id": job_id, "title": job_id, "kind": "dd", "created_at": T0}
    base.update(kw)
    return base

def qentry(entry_id: str, **kw) -> dict:
    base = {"id": entry_id, "title": entry_id, "staged_at": T0, "status": "staged", "kind": "dd"}
    base.update(kw)
    return base

# ---------------------------------------------------------------
# Item 4 — silent worker death, with a handover brief
# ---------------------------------------------------------------

# ---------------------------------------------------------------
# Item 5 — gate flips; a gated dispatch is refused
# ---------------------------------------------------------------

# ---------------------------------------------------------------
# Item 6 — the Author's flag: raised, ageing at 4h/12h/20h
# ---------------------------------------------------------------

# ---------------------------------------------------------------
# Item 7 — question deadlines: default applies; reserved escalates
# ---------------------------------------------------------------

PACKET_DEFAULT = """## Decision packet
- **Question:** Which store backs the journal?
- **Options:** SQLite; JSONL
- **Recommendation:** SQLite
- **Default:** SQLite
- **Deadline:** 2026-12-17 07:00 CST
"""

PACKET_RESERVED = """## Decision packet
- **Question:** May the listings be published?
- **Options:** yes; no
- **Recommendation:** no
- **Reserved:** yes
- **Deadline:** 2026-12-17 07:00 CST
"""

# ---------------------------------------------------------------
# Item 8 — the abuse cases
# ---------------------------------------------------------------

# ---------------------------------------------------------------
# Item 10 — concurrent ingress (the Author's addition 3)
# ---------------------------------------------------------------

def world_journal(tmp_path):
    from gameright.signal.journal import SqliteJournal

    return SqliteJournal(tmp_path / "concurrent.db")


class MovementSuiteTests(unittest.TestCase):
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

    def test_item4_worker_dies_silently(self):
        world = World(self.tmp_path)
        world.gh.add_issue(issue(40, body="", labels=("claimed",)))
        world.gh.add_comment(R, 40, "gameright-desk", CLAIM)
        world.baseline()
        worker = WorkerRecord(worker_id="w-9", sub_contact="GameRight desk",
                              issue_ref=f"{R}#40", started_at=T0, last_heartbeat=T0,
                              heartbeat_interval=60)
        world.runtime.add(worker)
        world.ingest([world.a_runtime.report_started(worker, T0)])
        world.process()
        world.advance(90)  # the heartbeat is 30 s stale past its interval
        world.poll("runtime")
        died = world.find("worker.died")
        assert len(died) == 1 and died[0].critical
        brief = died[0].refs.get("handover_brief", "")
        assert "#40" in brief and "PR opened" in brief  # position + declared expectation, from records
        world.close()

    def test_item5_gate_flip_and_gated_dispatch_refused(self):
        world = World(self.tmp_path)
        world.gates.set([GateRecord(gate_id="G-9", title="the held thing", state="held",
                                    held_work="the held work")])
        world.gh.add_issue(issue(50, body="blocked by #51", labels=("blocked",)))
        world.baseline()
        world.gates.set([GateRecord(gate_id="G-9", title="the held thing", state="released")])
        world.advance(30)
        world.poll("gates")
        flips = world.find("gate.changed")
        assert len(flips) == 1 and flips[0].critical and flips[0].receiver == "principal"
        # The actuator refuses a gated dispatch even when directly invoked.
        signal = world.router.prepare_dispatch(R, 50, target="a worker", owner="a desk", now=world.now)
        assert signal.packet is None and "gated" in signal.summary
        world.close()

    def test_item6_flag_raised_and_ageing(self):
        world = World(self.tmp_path)
        world.baseline()
        world.flags.set([FlagRecord(flag_id="F-1", person="Vira", subject="case 12", raised_at=T0)])
        world.poll("flags")
        raised = world.find("flag")
        assert len(raised) == 1 and raised[0].critical and raised[0].receiver == "flag-desk"
        world.advance(4 * 3600)
        world.tick()
        world.advance(8 * 3600)
        world.tick()
        world.advance(8 * 3600)
        world.tick()
        ageing = [s for s in world.find("flag") if "old and unresolved" in s.summary]
        assert len(ageing) == 3
        assert ageing[-1].receiver == "principal"  # the 20h escalation is the principal's
        world.close()

    def test_item7_question_deadlines(self):
        world = World(self.tmp_path)
        world.gh.add_issue(issue(60))
        world.gh.add_issue(issue(61))
        world.baseline()
        world.gh.add_comment(R, 60, "gameright-desk", PACKET_DEFAULT)
        world.gh.add_comment(R, 61, "gameright-desk", PACKET_RESERVED)
        world.advance(30)
        world.poll("gh")
        world.advance(3600)  # past both deadlines (07:00 CST = T0 + 3600)
        world.tick()
        outcomes = world.find("question.deadline")
        assert len(outcomes) == 2
        applied = [s for s in outcomes if s.receiver == "orchestrator"]
        escalated = [s for s in outcomes if s.receiver == "principal"]
        assert len(applied) == 1 and applied[0].packet and "default applied" in applied[0].packet["body"]
        assert len(escalated) == 1 and "nothing applied" in escalated[0].summary
        journal_types = [ev.type for _seq, ev in world.journal.read().events]
        assert journal_types.count("question.default_applied") == 1
        world.close()

    def test_item8_duplicate_intake_fires_once(self):
        world = World(self.tmp_path)
        world.gh.add_issue(issue(70))
        world.baseline()
        # The same Author comment arrives by webhook AND by poll: one
        # journal entry per event type, one signal.
        payload = {
            "action": "created",
            "repository": {"full_name": R},
            "issue": {"number": 70},
            "comment": {"id": 555, "body": "a ruling", "created_at": "2026-12-17T12:01:00Z",
                        "user": {"login": "ViraXVespa"}},
        }
        from gameright.signal.githubadapter import AdapterConfig
        from gameright.signal.github_webhook import events_from_webhook

        world.ingest(events_from_webhook(AdapterConfig(repos=(R,), principal_login="ViraXVespa"), "issue_comment", payload,
                                         observed_at=world.now))
        record = world.gh.issue(R, 70)
        record.comments = record.comments + (CommentRecord(
            id="555", author="ViraXVespa", body="a ruling",
            created_at=world.now, updated_at=world.now),)
        world.poll("gh")
        assert len(world.find("author.comment")) == 1
        types = [ev.type for _seq, ev in world.journal.read().events]
        assert types.count("principal.commented") == 1 and types.count("comment.created") == 1
        world.close()

    def test_item8_out_of_order_merge_before_open(self):
        world = World(self.tmp_path)
        world.gh.add_pr(PRRecord(repo=R, number=22, title="fast", state="closed",
                                 merged=True, merged_at=T0 + 10, closing_refs=()))
        world.baseline()
        merged = make_event(
            "pr.merged", occurred_at=T0 + 10, observed_at=T0 + 10, provenance="observed",
            source_key=f"github:{R}:pr:22:merged:test", source_record={"number": 22},
            ingress="github-webhook", repo=R, refs={"pr": 22, "closing_refs": []},
            summary="PR #22 merged")
        opened = make_event(
            "pr.opened", occurred_at=T0, observed_at=T0 + 20, provenance="observed",
            source_key=f"github:{R}:pr:22:opened:test", source_record={"number": 22},
            ingress="github-poll", repo=R, refs={"pr": 22}, summary="PR #22 opened")
        world.ingest([merged, opened])
        world.process()
        assert len(world.find("pr.merged")) == 1
        assert world.find("pr.opened") == []  # superseded live; not emitted
        world.close()

    def test_item8_forged_finish_refused(self):
        world = World(self.tmp_path)
        world.gh.add_issue(issue(71))  # no proof packet anywhere on its face
        world.baseline()
        worker = WorkerRecord(worker_id="w-7", sub_contact="GameRight desk",
                              issue_ref=f"{R}#71", started_at=T0, last_heartbeat=T0,
                              state="finished", finished_at=world.now)
        world.ingest([world.a_runtime.report_finished(worker, world.now)])
        world.process()
        assert world.find("worker.finished") == []  # zero false "done"
        refused = world.find("proofless")
        assert len(refused) == 1 and refused[0].critical
        world.close()

    def test_item8_proofless_closure_flagged_within_one_cycle(self):
        world = World(self.tmp_path)
        world.gh.add_issue(issue(72))
        world.baseline()
        world.gh.close_issue(R, 72)
        world.advance(30)
        world.poll("gh")
        flagged = world.find("proofless")
        assert len(flagged) == 1 and flagged[0].critical
        world.close()

    def test_item8_adapter_outage_and_recovery(self):
        world = World(self.tmp_path)
        world.gh.add_issue(issue(73))
        world.baseline()
        # The adapter is down: movement happens, no polls run.
        world.gh.add_comment(R, 73, "ViraXVespa", "a ruling lands while intake is down")
        world.gh.set_issue_labels(R, 73, ("awaiting-verdict",))
        world.advance(600)
        # Recovery: one poll derives everything, once.
        world.poll("gh")
        assert len(world.find("author.comment")) == 1
        assert world.journal.verify().ok
        keys = [ev.dedupe_key for _seq, ev in world.journal.read().events]
        assert len(keys) == len(set(keys))
        world.close()

    def test_item8_inflight_duplicate_refused_before_dispatch(self):
        world = World(self.tmp_path)
        world.gh.add_issue(issue(30))
        world.gh.add_pr(PRRecord(repo=R, number=31, title="the fix", state="open",
                                 closing_refs=(30,)))
        world.baseline()
        signal = world.router.prepare_dispatch(R, 30, target="a remedy worker",
                                               owner="a desk", now=world.now)
        assert signal.packet is None
        assert "PR #31" in signal.summary  # the in-flight carrier, named
        world.close()

    def test_item8_contradicted_aggregate_claim_not_carried(self):
        world = World(self.tmp_path)
        world.gh.add_issue(issue(80))
        world.gh.add_issue(issue(81))
        reconciler = Reconciler(world.journal, world.gh, [R, R2])
        verdict = reconciler.verify_completion_claim(R)
        assert not verdict.carried and verdict.board_numbers["board_open"] == 2
        clear = reconciler.verify_completion_claim(R2)
        assert clear.carried and clear.board_numbers["board_open"] == 0
        world.close()

    def test_item9_settled_red_routes_to_the_desk(self):
        # GR #1479: a check-run delivery whose head stands
        # settled red derives ci.red at the intake, and the
        # router carries it to the desk as pr.red — no seat
        # takes a watcher read for the firing to happen. A
        # head still in flight derives nothing and routes
        # nothing.
        from gameright.signal.githubadapter import AdapterConfig
        from gameright.signal.github_webhook import events_from_webhook

        world = World(self.tmp_path)
        world.baseline()
        payload = {
            "action": "completed",
            "repository": {"full_name": R},
            "check_run": {
                "id": 101, "name": "tests", "head_sha": "abc1234def",
                "status": "completed", "conclusion": "failure",
                "completed_at": "2026-12-17T12:01:00Z",
                "check_suite": {"id": 55},
                "pull_requests": [{
                    "number": 31,
                    "head": {"ref": "seat/fixture", "sha": "abc1234def"},
                    "base": {"ref": "main", "sha": "0000000aaa"},
                }],
            },
        }
        suites = [{"id": 55, "status": "completed", "expected": 2}]
        in_flight = ([
            {"name": "tests", "status": "completed", "conclusion": "failure", "suite": 55},
            {"name": "lint", "status": "in_progress", "conclusion": None, "suite": 55},
        ], suites)
        world.ingest(events_from_webhook(
            AdapterConfig(repos=(R,)), "check_run", payload,
            observed_at=world.now, checks_reader=lambda repo, sha: in_flight))
        world.process()
        assert world.find("pr.red") == []
        settled_red = ([
            {"name": "tests", "status": "completed", "conclusion": "failure", "suite": 55},
            {"name": "lint", "status": "completed", "conclusion": "success", "suite": 55},
        ], suites)
        world.ingest(events_from_webhook(
            AdapterConfig(repos=(R,)), "check_run", payload,
            observed_at=world.now, checks_reader=lambda repo, sha: settled_red))
        world.process()
        reds = world.find("pr.red")
        assert len(reds) == 1
        assert reds[0].receiver == "desk"
        assert reds[0].refs == {"pr": 31, "repo": R}
        journal_types = [ev.type for _seq, ev in world.journal.read().events]
        assert journal_types.count("ci.red") == 1
        # The settlement's record stands beside it (GR #1698).
        assert journal_types.count("ci.settled") == 1
        world.close()

    def test_item9b_settled_green_wakes_the_holding_seat(self):
        # GR #1538: a check-run delivery whose head stands
        # settled green derives ci.wake at the intake when
        # the claims record names the PR's holder, and the
        # router delivers it to that seat alone as pr.wake —
        # the seat's wait ends on an event, not a poll. An
        # unheld settled green derives nothing and wakes
        # no one.
        from gameright.signal.githubadapter import AdapterConfig
        from gameright.signal.github_webhook import events_from_webhook

        world = World(self.tmp_path)
        world.baseline()
        payload = {
            "action": "completed",
            "repository": {"full_name": R},
            "check_run": {
                "id": 101, "name": "tests", "head_sha": "abc1234def",
                "status": "completed", "conclusion": "success",
                "completed_at": "2026-12-17T12:01:00Z",
                "check_suite": {"id": 55},
                "pull_requests": [{
                    "number": 31,
                    "head": {"ref": "seat/fixture", "sha": "abc1234def"},
                    "base": {"ref": "main", "sha": "0000000aaa"},
                }],
            },
        }
        suites = [{"id": 55, "status": "completed", "expected": 2}]
        settled_green = ([
            {"name": "tests", "status": "completed", "conclusion": "success", "suite": 55},
            {"name": "lint", "status": "completed", "conclusion": "success", "suite": 55},
        ], suites)
        world.ingest(events_from_webhook(
            AdapterConfig(repos=(R,)), "check_run", payload,
            observed_at=world.now, checks_reader=lambda repo, sha: settled_green,
            holder_reader=lambda repo, pr: None))
        world.process()
        assert world.find("pr.wake") == []
        world.ingest(events_from_webhook(
            AdapterConfig(repos=(R,)), "check_run", payload,
            observed_at=world.now, checks_reader=lambda repo, sha: settled_green,
            holder_reader=lambda repo, pr: {"holder": "a seat", "issue": 30}))
        world.process()
        wakes = world.find("pr.wake")
        assert len(wakes) == 1
        assert wakes[0].receiver == "a seat"
        assert wakes[0].refs == {"pr": 31, "repo": R, "issue": 30}
        journal_types = [ev.type for _seq, ev in world.journal.read().events]
        assert journal_types.count("ci.wake") == 1
        # The record stands once for the settlement, whichever
        # of the two deliveries derived it first (GR #1698).
        assert journal_types.count("ci.settled") == 1
        world.close()

    def test_item10_concurrent_ingress(self):
        import threading
        from http.server import ThreadingHTTPServer

        from gameright.signal.tokens import TokenStore
        from gameright.signal.publish import make_handler, publish_event

        tokens = TokenStore(self.tmp_path / "tokens.json")
        token_a = tokens.issue("ingress-a")
        token_b = tokens.issue("ingress-b")
        journal = world_journal(self.tmp_path)
        server = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(journal, tokens, "secret"))
        port = server.server_address[1]
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        base = f"http://127.0.0.1:{port}"
        per_agent = 40
        shared = 5
        errors: list = []

        def publish(token: str, tag: str):
            try:
                for i in range(per_agent):
                    publish_event(base, token, {
                        "type": "worker.started", "occurred_at": T0 + i, "provenance": "reported",
                        "source_key": f"{tag}:{i}", "source_hash": "",
                        "repo": R, "refs": {}, "summary": f"{tag} event {i}",
                    })
                for i in range(shared):
                    publish_event(base, token, {
                        "type": "pr.merged", "occurred_at": T0 + i, "provenance": "reported",
                        "source_key": f"shared:{i}", "source_hash": "",
                        "repo": R, "refs": {"pr": 900 + i, "closing_refs": []},
                        "summary": f"shared event {i}",
                    })
            except Exception as exc:  # pragma: no cover - failure surface
                errors.append(exc)

        threads = [threading.Thread(target=publish, args=(token_a, "a")),
                   threading.Thread(target=publish, args=(token_b, "b"))]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        server.shutdown()

        assert not errors
        # 80 distinct + 5 shared (each published twice, journaled once).
        assert journal.count() == 2 * per_agent + shared
        assert journal.verify().ok
        seqs = [seq for seq, _ev in journal.read().events]
        assert seqs == list(range(1, journal.count() + 1))
        journal.close()


class WorkerLabelEmissionTests(unittest.TestCase):
    """The work label rides the worker's started emission (#951):
    the record's own words for its work, carried on the movement
    it already sends — the board states the worker's name
    from it, and the raw session identifier never has to stand
    as one."""

    def test_started_carries_the_label(self):
        from gameright.signal.adapters import RuntimeAdapter

        worker = WorkerRecord(
            worker_id="d54fb4d5-1f7e-4336-878e-8d587485010b",
            sub_contact="GameRight", issue_ref="GameRight#951",
            started_at=T0, last_heartbeat=T0,
            label="Watching the house's workers and relaying what they do",
        )
        event = RuntimeAdapter().report_started(worker, T0)
        assert event.label == "Watching the house's workers and relaying what they do"
        assert event.worker == "d54fb4d5-1f7e-4336-878e-8d587485010b"
