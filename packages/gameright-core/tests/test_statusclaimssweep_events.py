from statusclaimssweepkit import *  # noqa: F401,F403
import unittest
from datetime import datetime, timedelta, timezone
from gameright.core import statusclaimssweep as sweep_mod
from statusclaimssweepkit import BOT, FakeGh, HUMAN, NOW, claim_block, issue, release_block


class EventTests(unittest.TestCase):
    def handler(self, gh):
        return sweep_mod.ClaimsSweep(gh, dict(sweep_mod.DEFAULTS), NOW)

    def event(self, body, user=HUMAN, issue_extra=None, name="issue_comment"):
        iss = {"number": 7}
        if issue_extra:
            iss.update(issue_extra)
        return name, {
            "action": "created",
            "issue": iss,
            "comment": {"user": user, "body": body},
        }

    def test_a_posted_claim_gets_its_label_pair(self):
        block = claim_block("hq", NOW)
        gh = FakeGh([issue(7, [block])])
        name, event = self.event(block["body"])
        self.assertEqual(
            self.handler(gh).handle_event(name, event),
            (7, "labelled+active-labelled"),
        )

    def test_a_posted_release_reconciles_the_label(self):
        rel = release_block("hq", NOW)
        gh = FakeGh([
            issue(7, [claim_block("hq", NOW - timedelta(hours=2)), rel],
                  labels=["claimed"])
        ])
        name, event = self.event(rel["body"])
        self.assertEqual(
            self.handler(gh).handle_event(name, event),
            (7, "label-removed (released)"),
        )

    def test_a_claim_posted_into_a_collision_names_it(self):
        block = claim_block("cutter", NOW, row="core — batch: b2")
        gh = FakeGh([
            issue(7, [
                claim_block("hq", NOW - timedelta(hours=2)), block,
            ], labels=["claimed", "active"])
        ])
        name, event = self.event(block["body"])
        self.assertEqual(
            self.handler(gh).handle_event(name, event),
            (7, "collision-named"),
        )

    def test_a_bot_comment_is_ignored(self):
        gh = FakeGh([issue(7, [])])
        name, event = self.event("/claim\nAgent: x\n", user=BOT)
        self.assertEqual(
            self.handler(gh).handle_event(name, event),
            (7, "ignored (bot)"),
        )

    def test_a_plain_comment_is_ignored_and_acts_nothing(self):
        gh = FakeGh([issue(7, [claim_block("hq", NOW)], labels=[])])
        name, event = self.event("just a progress note")
        self.assertEqual(
            self.handler(gh).handle_event(name, event), (7, "ignored")
        )
        self.assertEqual((gh.posted, gh.added, gh.removed), ([], [], []))

    def test_a_malformed_claim_is_ignored_with_its_reason(self):
        gh = FakeGh([issue(7, [])])
        name, event = self.event("/claim\nRow: core — batch: b\n")
        self.assertEqual(
            self.handler(gh).handle_event(name, event),
            (7, "ignored (malformed)"),
        )

    def test_a_comment_on_a_pull_request_is_ignored(self):
        gh = FakeGh([issue(7, [])])
        name, event = self.event(
            "/claim\nAgent: hq\nRow: core — batch: b\nDate: 2026-12-16\n",
            issue_extra={"pull_request": {"url": "x"}},
        )
        self.assertEqual(
            self.handler(gh).handle_event(name, event),
            (7, "ignored (pull request)"),
        )

    def test_an_issue_closing_removes_the_label(self):
        gh = FakeGh([
            issue(7, [claim_block("hq", NOW - timedelta(hours=2))],
                  labels=["claimed"], state="closed")
        ])
        event = {"action": "closed", "issue": {"number": 7}}
        self.assertEqual(
            self.handler(gh).handle_event("issues", event),
            (7, "closed-label-removed"),
        )

    def test_an_issue_closing_without_the_label_is_nothing(self):
        gh = FakeGh([issue(7, [], state="closed")])
        event = {"action": "closed", "issue": {"number": 7}}
        self.assertEqual(
            self.handler(gh).handle_event("issues", event), (7, "nothing")
        )
