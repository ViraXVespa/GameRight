"""Tests for the opening act (watchact.open / openact):
the claim read in the board's own form, the composed
body, the creation, the arming, and the registration —
the priced proof for GR #2534 leg 1 (REFUSE / OPEN
directions), every board fact and effect an injected
seam. No live GitHub anywhere."""
from __future__ import annotations
import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from gameright.core.watchact import open as opening
from gameright.core.watchact import openact


REPO = "ViraXVespa/GameRight"
ISSUE = 2534


def _comment(login, body, association=None, kind="User"):
    return {"user": {"login": login, "type": kind},
            "body": body,
            "author_association": association,
            "created_at": "2026-12-28T10:00:00Z"}


class ComposeBodyTests(unittest.TestCase):
    def test_the_pair_stands_at_the_head(self):
        body = opening.compose_body(2534, "The work itself.")
        self.assertTrue(body.startswith(
            "Closes #2534\nRefs #2534\n\nThe work itself."))

    def test_no_prose_carries_the_pair_alone(self):
        self.assertEqual(opening.compose_body(2534, ""),
                         "Closes #2534\nRefs #2534\n")

    def test_a_formed_body_stands_as_supplied(self):
        given = "Closes #2534\nRefs #2534\n\nAlready formed.\n"
        self.assertEqual(opening.compose_body(2534, given), given)

    def test_the_pair_is_never_stood_twice(self):
        body = opening.compose_body(
            2534, "Refs #2534\n\nProse under a lone ref.")
        self.assertEqual(body.count("Refs #2534"), 1)
        self.assertTrue(body.startswith("Closes #2534\n"))


class ClaimCommentTests(unittest.TestCase):
    def test_the_canonical_bot_form(self):
        text = opening.claim_comment(
            "a seat", "The work", "2026-12-28")
        lines = text.splitlines()
        self.assertEqual(lines[0], "/claim")
        self.assertEqual(lines[1], "Agent: a seat")
        self.assertEqual(lines[2], "Address: The work")
        self.assertEqual(lines[3], "Date: 2026-12-28")


class BotLedgerTests(unittest.TestCase):
    def test_a_labelled_claim_holds(self):
        issue = {"labels": [{"name": "claimed"}],
                 "assignees": []}
        comments = [_comment("seat-a", "/claim\nAgent: a")]
        self.assertEqual(
            opening.bot_hold(issue, comments), ("seat-a", "claim"))

    def test_a_claim_without_the_label_does_not_hold(self):
        issue = {"labels": [], "assignees": []}
        comments = [_comment("seat-a", "/claim")]
        self.assertEqual(opening.bot_hold(issue, comments),
                         (None, ""))

    def test_an_assignment_holds_without_a_claim(self):
        issue = {"labels": [],
                 "assignees": [{"login": "seat-b"}]}
        self.assertEqual(opening.bot_hold(issue, []),
                         ("seat-b", "assignment"))

    def test_the_holders_release_ends_the_hold(self):
        issue = {"labels": [{"name": "claimed"}],
                 "assignees": []}
        comments = [_comment("seat-a", "/claim"),
                    _comment("seat-a", "/release")]
        self.assertEqual(opening.bot_hold(issue, comments),
                         (None, ""))

    def test_a_strangers_release_does_not_end_it(self):
        issue = {"labels": [{"name": "claimed"}],
                 "assignees": []}
        comments = [_comment("seat-a", "/claim"),
                    _comment("seat-c", "/release")]
        self.assertEqual(opening.bot_hold(issue, comments),
                         ("seat-a", "claim"))

    def test_a_second_claim_does_not_displace_the_first(self):
        issue = {"labels": [{"name": "claimed"}],
                 "assignees": []}
        comments = [_comment("seat-a", "/claim"),
                    _comment("seat-c", "/claim")]
        self.assertEqual(opening.bot_hold(issue, comments),
                         ("seat-a", "claim"))

    def test_a_marked_lapse_ends_the_hold(self):
        issue = {"labels": [{"name": "claimed"}],
                 "assignees": []}
        comments = [
            _comment("seat-a", "/claim"),
            _comment("the-bot", "swept\n"
                     "<!-- dd-claims-sweep:lapsed "
                     "holder=seat-a -->", kind="Bot")]
        self.assertEqual(opening.bot_hold(issue, comments),
                         (None, ""))

    def test_bot_comments_are_never_acts(self):
        issue = {"labels": [{"name": "claimed"}],
                 "assignees": []}
        comments = [_comment("the-bot", "/claim", kind="Bot")]
        self.assertEqual(opening.bot_hold(issue, comments),
                         (None, ""))


def _seams(form="comment", facts=None, bot=None, derived=None,
           comment=None, create_answer=None, arm_answer=(True, "")):
    calls = {"created": [], "armed": []}
    facts = facts if facts is not None else {
        "state": "open", "labels": [], "assignees": []}

    def issue_facts(repo, issue):
        return facts

    def forms(repo):
        return form

    def bot_claim(repo, issue, f, agent, title):
        return bot or {"standing": "own", "holder": "me",
                       "via": "claim"}

    def derived_claims(repo, issue):
        return derived or []

    def comment_claim(repo, issue, agent, batch):
        return comment or {"ok": True, "error": "", "lines": []}

    def create(repo, branch, base, title, body):
        calls["created"].append(
            {"branch": branch, "base": base,
             "title": title, "body": body})
        if isinstance(create_answer, Exception):
            raise create_answer
        return create_answer or {
            "number": 2600, "node_id": "PR_1", "url": "u"}

    def arm(repo, pr, node_id):
        calls["armed"].append((repo, pr, node_id))
        return arm_answer

    seams = {"forms": forms, "issue_facts": issue_facts,
             "bot_claim": bot_claim,
             "derived_claims": derived_claims,
             "comment_claim": comment_claim,
             "create": create, "arm": arm}
    return calls, seams


def _open(seams, **overrides):
    kwargs = {"repo": REPO, "issue": ISSUE,
              "branch": "seat/work", "agent": "me",
              "title": "The work", "body": "Prose."}
    kwargs.update(seams)
    kwargs.update(overrides)
    return openact.run_open(**kwargs)


class ActRefusalTests(unittest.TestCase):
    def test_anothers_bot_claim_refuses_before_creation(self):
        calls, seams = _seams(
            form="bot",
            bot={"standing": "other", "holder": "seat-a",
                 "via": "claim"})
        events, outcome = _open(seams)
        self.assertEqual(outcome["reason"], "held-by-another")
        self.assertEqual(outcome["holder"], "seat-a")
        self.assertIn("Nothing was created", outcome["ground"])
        self.assertEqual(calls["created"], [])
        self.assertEqual(events, [])

    def test_a_closed_issue_refuses(self):
        calls, seams = _seams(
            facts={"state": "closed", "labels": [],
                   "assignees": []})
        events, outcome = _open(seams)
        self.assertEqual(outcome["reason"], "issue-closed")
        self.assertEqual(calls["created"], [])

    def test_a_blocked_issue_refuses(self):
        calls, seams = _seams(
            facts={"state": "open", "labels": ["blocked"],
                   "assignees": []})
        events, outcome = _open(seams)
        self.assertEqual(outcome["reason"], "issue-blocked")
        self.assertEqual(calls["created"], [])

    def test_an_assignment_board_without_a_hold_refuses(self):
        calls, seams = _seams(form="assignment", derived=[])
        events, outcome = _open(seams)
        self.assertEqual(outcome["reason"], "no-derived-hold")
        self.assertIn("does not manufacture one",
                      outcome["ground"])
        self.assertEqual(calls["created"], [])

    def test_an_assignment_board_held_by_another_refuses(self):
        calls, seams = _seams(
            form="assignment",
            derived=[{"agent": "other-worker",
                      "desk": "a desk", "issue": ISSUE}])
        events, outcome = _open(seams)
        self.assertEqual(outcome["reason"], "held-by-another")
        self.assertEqual(outcome["holder"], "other-worker")
        self.assertEqual(calls["created"], [])

    def test_a_refused_claim_act_refuses_the_opening(self):
        calls, seams = _seams(comment={
            "ok": False, "error": "held-by-another",
            "lines": ["one", "two"]})
        events, outcome = _open(seams)
        self.assertEqual(outcome["reason"], "claim-refused")
        self.assertEqual(calls["created"], [])

    def test_claims_off_refuses(self):
        calls, seams = _seams(form="off")
        events, outcome = _open(seams)
        self.assertEqual(outcome["reason"], "claims-off")
        self.assertEqual(calls["created"], [])


class ActOpenTests(unittest.TestCase):
    def test_the_comment_form_opens_whole(self):
        calls, seams = _seams()
        events, outcome = _open(seams)
        self.assertTrue(outcome["acted"])
        self.assertEqual(outcome["pr"], 2600)
        self.assertEqual(outcome["form"], "comment")
        body = calls["created"][0]["body"]
        self.assertTrue(body.startswith(
            "Closes #2534\nRefs #2534\n\nProse."))
        self.assertEqual(calls["armed"],
                         [(REPO, 2600, "PR_1")])
        self.assertEqual(events, [{
            "transition": "standing-opening", "repo": REPO,
            "pr": 2600, "issue": ISSUE,
            "destination": "watch-open"}])

    def test_the_bot_form_opens_on_an_effected_claim(self):
        calls, seams = _seams(
            form="bot",
            bot={"standing": "effected", "holder": "me",
                 "via": "claim"})
        events, outcome = _open(seams)
        self.assertTrue(outcome["acted"])
        self.assertEqual(outcome["claim"], "effected")

    def test_the_assignment_form_opens_on_its_own_hold(self):
        calls, seams = _seams(
            form="assignment",
            derived=[{"agent": "me", "desk": "a desk",
                      "issue": ISSUE}])
        events, outcome = _open(seams)
        self.assertTrue(outcome["acted"])
        self.assertEqual(outcome["claim"], "standing")

    def test_an_arming_failure_fails_loudly(self):
        calls, seams = _seams(arm_answer=(False, "refused"))
        events, outcome = _open(seams)
        self.assertFalse(outcome["acted"])
        self.assertEqual(outcome["reason"], "arm-failed")
        self.assertEqual(outcome["pr"], 2600)
        self.assertEqual(events, [])

    def test_a_creation_refusal_fails(self):
        calls, seams = _seams(
            create_answer=RuntimeError("gh api refused"))
        events, outcome = _open(seams)
        self.assertEqual(outcome["reason"], "create-refused")
        self.assertEqual(events, [])


class OpenCommandTests(unittest.TestCase):
    """The "watch open" command itself: the registry
    handler — the act run through its seams, the PR
    registered under the act's own destination."""

    def _ctx(self, tmp):
        lines = []

        class Out:
            def line(self, text):
                lines.append(text)

        args = SimpleNamespace(
            repo=REPO, issue=ISSUE, branch="seat/work",
            agent="me", title="The work", body="Prose.",
            base="", batch="", root=str(tmp),
            requester="",
            state=str(Path(tmp) / "watch.json"), sink="")
        return SimpleNamespace(args=args, out=Out()), lines

    def _drive(self, seams):
        original = openact.run_open

        def run(**kwargs):
            kwargs.update(seams)
            return original(**kwargs)

        openact.run_open = run
        self.addCleanup(setattr, openact, "run_open", original)

    def test_the_command_opens_and_registers(self):
        calls, seams = _seams()
        self._drive(seams)
        with tempfile.TemporaryDirectory() as tmp:
            ctx, lines = self._ctx(tmp)
            status, fields = openact.open_command(ctx)
            self.assertEqual(status, "PASS")
            self.assertTrue(fields["acted"])
            self.assertEqual(fields["pr"], 2600)
            self.assertEqual(fields["registered"], "watch-open")
            self.assertIn("opened as PR #2600", lines[0])
            state = json.loads(
                Path(ctx.args.state).read_text())
            self.assertEqual(
                state["registrations"][0]["destination"],
                "watch-open")

    def test_the_command_carries_a_refusal(self):
        calls, seams = _seams(form="assignment", derived=[])
        self._drive(seams)
        with tempfile.TemporaryDirectory() as tmp:
            ctx, lines = self._ctx(tmp)
            status, fields = openact.open_command(ctx)
            self.assertEqual(status, "PASS")
            self.assertFalse(fields["acted"])
            self.assertEqual(fields["reason"],
                             "no-derived-hold")
            self.assertFalse(
                Path(ctx.args.state).exists())

    def test_the_command_fails_on_an_unarmed_opening(self):
        calls, seams = _seams(arm_answer=(False, "refused"))
        self._drive(seams)
        with tempfile.TemporaryDirectory() as tmp:
            ctx, lines = self._ctx(tmp)
            status, fields = openact.open_command(ctx)
            self.assertEqual(status, "FAIL")
            self.assertEqual(fields["pr"], 2600)
            self.assertIn("does not return success standing "
                          "unarmed", lines[0])


if __name__ == "__main__":
    unittest.main()
