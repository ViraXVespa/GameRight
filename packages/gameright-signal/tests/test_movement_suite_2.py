from __future__ import annotations
from movementsuitekit import *  # noqa: F401,F403
from gameright.signal.envelope import make_event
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
from movementsuitekit import CLAIM, PACKET_DEFAULT, PACKET_RESERVED, issue


class MovementSuite_part2:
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
