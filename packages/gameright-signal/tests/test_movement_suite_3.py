from __future__ import annotations
from movementsuitekit import *  # noqa: F401,F403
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
from movementsuitekit import issue


class MovementSuite_part3:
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
