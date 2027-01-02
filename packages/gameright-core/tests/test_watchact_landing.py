from __future__ import annotations
import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from gameright.core.watchact import landing, landingact


def _run(name, conclusion="success", status="completed"):
    return {"name": name, "status": status,
            "conclusion": conclusion, "head_sha": "abc123"}


def _facts(**over):
    facts = {
        "number": 2200,
        "state": "open",
        "draft": False,
        "labels": [],
        "body": "The work.\n\nRefs #2188\n",
        "head_sha": "abc123",
        "runs": [_run("tests"), _run("prove"),
                 _run("changelog-entry"), _run("roadmap")],
        "required": ["tests", "prove", "changelog-entry"],
        "cards": {2188: {"state": "open",
                         "priority": "critical",
                         "labels": ["priority:high"]}},
        "changes_requested": False,
        "sweep_labels": {"block": "ci-suppressed",
                         "cure": "cure-ready"},
        "mergeable": True,
        "mergeable_state": "clean",
    }
    facts.update(over)
    return facts


class NamedCardsTests(unittest.TestCase):
    def test_refs_line_names_its_cards(self):
        self.assertEqual(
            landing.named_cards("Body.\n\nRefs #2188, #2165\n"),
            [2188, 2165])

    def test_prose_numbers_name_nothing(self):
        self.assertEqual(
            landing.named_cards("Fixes the #2188 problem in prose."),
            [])

    def test_closes_line_names_its_card(self):
        self.assertEqual(landing.named_cards("Closes #42\n"), [42])


class ChangesRequestedTests(unittest.TestCase):
    def test_latest_review_per_reviewer_judges(self):
        reviews = [
            {"state": "CHANGES_REQUESTED",
             "user": {"login": "a"}},
            {"state": "APPROVED", "user": {"login": "a"}},
        ]
        self.assertFalse(
            landing.standing_changes_requested(reviews))

    def test_a_standing_request_holds(self):
        reviews = [
            {"state": "APPROVED", "user": {"login": "a"}},
            {"state": "CHANGES_REQUESTED",
             "user": {"login": "b"}},
            {"state": "COMMENTED", "user": {"login": "b"}},
        ]
        self.assertTrue(
            landing.standing_changes_requested(reviews))

    def test_a_dismissal_clears_the_slate(self):
        reviews = [
            {"state": "CHANGES_REQUESTED",
             "user": {"login": "a"}},
            {"state": "DISMISSED", "user": {"login": "a"}},
        ]
        self.assertFalse(
            landing.standing_changes_requested(reviews))


class JudgeTests(unittest.TestCase):
    def test_a_marked_settled_green_pr_lands(self):
        outcome = landing.judge_landing(_facts())
        self.assertTrue(outcome["land"])
        self.assertEqual(outcome["mark_card"], 2188)

    def test_the_pr_carrying_the_mark_itself_lands(self):
        outcome = landing.judge_landing(
            _facts(labels=["priority:critical"], body="No refs."))
        self.assertTrue(outcome["land"])
        self.assertEqual(outcome["mark_card"], 2200)

    def test_an_unmarked_pr_lands_in_the_general_form(self):
        # The widening (the Author, on PR #2197): every
        # settled-green PR resolves as machinery — the
        # mark names the emergency form, it does not
        # gate the landing. And since GR #3187 the card
        # leg reads the Priority field, not the label:
        # this card carries priority:critical as a label
        # with its field standing at high, and stands
        # unmarked.
        outcome = landing.judge_landing(_facts(
            cards={2188: {"state": "open",
                          "priority": "high",
                          "labels": ["priority:critical"]}}))
        self.assertTrue(outcome["land"])
        self.assertIsNone(outcome["mark_card"])

    def test_a_closed_cards_mark_does_not_stand(self):
        # The closed card's mark does not stand as a
        # mark — and the landing proceeds anyway, in
        # the ordinary form.
        outcome = landing.judge_landing(_facts(
            cards={2188: {"state": "closed",
                          "priority": "critical"}}))
        self.assertTrue(outcome["land"])
        self.assertIsNone(outcome["mark_card"])

    def test_unsettled_checks_wait(self):
        outcome = landing.judge_landing(_facts(
            runs=[_run("tests", status="in_progress",
                       conclusion=None)]))
        self.assertEqual(outcome["reason"], "unsettled")

    def test_a_settled_red_refuses(self):
        outcome = landing.judge_landing(_facts(
            runs=[_run("tests", conclusion="failure"),
                  _run("prove"), _run("changelog-entry")]))
        self.assertEqual(outcome["reason"], "red")
        self.assertEqual(outcome["legs"]["failing"], ["tests"])

    def test_a_missing_required_context_refuses(self):
        outcome = landing.judge_landing(
            _facts(runs=[_run("tests"), _run("prove")]))
        self.assertEqual(outcome["reason"], "required-missing")
        self.assertEqual(outcome["legs"]["missing"],
                         ["changelog-entry"])

    def test_a_skipped_required_context_stands_green(self):
        # A skipped required context satisfies the
        # protection as it satisfies the verdict core —
        # the green set is one vocabulary in both legs.
        outcome = landing.judge_landing(_facts(
            runs=[_run("tests"), _run("prove"),
                  _run("changelog-entry", conclusion="skipped")]))
        self.assertTrue(outcome["land"])

    def test_a_conflicting_pr_refuses(self):
        outcome = landing.judge_landing(
            _facts(mergeable=False, mergeable_state="dirty"))
        self.assertEqual(outcome["reason"], "conflicting")

    def test_an_unread_mergeable_waits(self):
        outcome = landing.judge_landing(
            _facts(mergeable=None, mergeable_state=None))
        self.assertEqual(outcome["reason"], "mergeable-unread")

    def test_a_blocked_mergeable_state_refuses(self):
        outcome = landing.judge_landing(
            _facts(mergeable=True, mergeable_state="blocked"))
        self.assertEqual(outcome["reason"], "mergeable-state")

    def test_a_behind_pr_with_the_flag_lands(self):
        outcome = landing.judge_landing(
            _facts(mergeable=True, mergeable_state="behind"))
        self.assertTrue(outcome["land"])

    def test_a_standing_change_request_refuses(self):
        outcome = landing.judge_landing(
            _facts(changes_requested=True))
        self.assertEqual(outcome["reason"], "changes-requested")

    def test_a_standing_composition_refusal_refuses(self):
        # GR #2884: the composition refusal standing
        # for the head is a cure standing the
        # judgment reads beside the reviewer's.
        outcome = landing.judge_landing(
            _facts(composition_refused=True))
        self.assertEqual(outcome["reason"],
                         "composition-refused")
        self.assertIn("composition refusal",
                      outcome["legs"]["composition_refusal"])

    def test_the_sweeps_block_label_refuses(self):
        outcome = landing.judge_landing(
            _facts(labels=["ci-suppressed"]))
        self.assertEqual(outcome["reason"], "blocked-label")

    def test_the_sweeps_cure_label_refuses(self):
        outcome = landing.judge_landing(
            _facts(labels=["cure-ready"]))
        self.assertEqual(outcome["reason"], "cure-label")

    def test_a_draft_waits(self):
        outcome = landing.judge_landing(_facts(draft=True))
        self.assertEqual(outcome["reason"], "draft")

    def test_a_merged_pr_is_not_open(self):
        outcome = landing.judge_landing(_facts(state="closed"))
        self.assertEqual(outcome["reason"], "not-open")


class ActTests(unittest.TestCase):
    def _entry(self):
        return {"repo": "ViraXVespa/GameRight", "pr": 2200,
                "destination": "watch-land", "branch": ""}

    def _seams(self, facts, face_bodies=(), merge_answer=(True, "m1")):
        calls = {"records": [], "merges": []}

        def board(repo, pr):
            return facts

        def record(repo, pr, text):
            calls["records"].append(text)
            return True

        def merge(repo, pr, sha):
            calls["merges"].append((repo, pr, sha))
            return merge_answer

        def face(repo, pr):
            return list(face_bodies)

        return calls, board, record, merge, face

    def test_the_act_lands_and_states(self):
        calls, board, record, merge, face = self._seams(_facts())
        events, outcome = landingact.run_land(
            {}, self._entry(), board=board, record=record,
            merge=merge, face=face)
        self.assertTrue(outcome["acted"])
        self.assertEqual(outcome["merge_sha"], "m1")
        self.assertEqual(len(calls["records"]), 1)
        self.assertIn("Standing landing act", calls["records"][0])
        self.assertIn("GR #2188", calls["records"][0])
        self.assertEqual(calls["merges"],
                         [("ViraXVespa/GameRight", 2200, "abc123")])
        self.assertEqual(events[0]["transition"], "standing-landing")

    def test_a_composition_refusal_on_the_face_holds(self):
        # GR #2884's PR #3171 specimen, the house's
        # hand: the composition refusal stands on the
        # face naming the standing head — the landing
        # act stands down on it and states its own
        # refusal; nothing merges.
        refusal = ("**Composition act (DD #3095) — head "
                   "abc123 at tip cafe1234: the act "
                   "refuses.**")
        calls, board, record, merge, face = self._seams(
            _facts(), face_bodies=(refusal,))
        events, outcome = landingact.run_land(
            {}, self._entry(), board=board, record=record,
            merge=merge, face=face)
        self.assertEqual(outcome["reason"],
                         "composition-refused")
        self.assertEqual(calls["merges"], [])
        self.assertEqual(len(calls["records"]), 1)
        self.assertIn("a composition refusal stands",
                      calls["records"][0])

    def test_a_composition_refusal_for_an_old_head_lands(self):
        # The cure moved the head: the refusal names
        # the head it refused, which no longer
        # stands — the landing proceeds.
        refusal = ("**Composition act (DD #3095) — head "
                   "old999 at tip cafe1234: the act "
                   "refuses.**")
        calls, board, record, merge, face = self._seams(
            _facts(), face_bodies=(refusal,))
        events, outcome = landingact.run_land(
            {}, self._entry(), board=board, record=record,
            merge=merge, face=face)
        self.assertTrue(outcome["acted"])
        self.assertEqual(
            calls["merges"],
            [("ViraXVespa/GameRight", 2200, "abc123")])

    def test_a_stated_head_is_not_acted_twice(self):
        stated = ("**Standing landing act (issue #2188) — "
                  "head abc123.**")
        calls, board, record, merge, face = self._seams(
            _facts(), face_bodies=(stated,))
        events, outcome = landingact.run_land(
            {}, self._entry(), board=board, record=record,
            merge=merge, face=face)
        self.assertEqual(outcome["reason"], "already-stated")
        self.assertEqual(calls["records"], [])
        self.assertEqual(calls["merges"], [])

    def test_a_marked_refusal_stands_on_the_face(self):
        facts = _facts(runs=[_run("tests", conclusion="failure"),
                             _run("prove"), _run("changelog-entry")])
        calls, board, record, merge, face = self._seams(facts)
        events, outcome = landingact.run_land(
            {}, self._entry(), board=board, record=record,
            merge=merge, face=face)
        self.assertEqual(outcome["reason"], "red")
        self.assertEqual(len(calls["records"]), 1)
        self.assertIn("the act refuses", calls["records"][0])
        self.assertEqual(calls["merges"], [])
        self.assertEqual(events[0]["transition"],
                         "standing-landing-refused")

    def test_a_wait_posts_nothing(self):
        facts = _facts(runs=[_run("tests", status="queued",
                                  conclusion=None)])
        calls, board, record, merge, face = self._seams(facts)
        events, outcome = landingact.run_land(
            {}, self._entry(), board=board, record=record,
            merge=merge, face=face)
        self.assertEqual(outcome["reason"], "unsettled")
        self.assertEqual(calls["records"], [])
        self.assertEqual(events, [])

    def test_an_unmarked_pr_lands_with_the_ordinary_statement(self):
        facts = _facts(cards={2188: {"state": "open", "labels": []}})
        calls, board, record, merge, face = self._seams(facts)
        events, outcome = landingact.run_land(
            {}, self._entry(), board=board, record=record,
            merge=merge, face=face)
        self.assertTrue(outcome["acted"])
        self.assertEqual(len(calls["merges"]), 1)
        self.assertEqual(len(calls["records"]), 1)
        self.assertIn("Standing landing act",
                      calls["records"][0])
        self.assertNotIn("the mark:", calls["records"][0])
        self.assertIn("every settled-green PR resolves as "
                      "machinery", calls["records"][0])

    def test_an_unmarked_refusal_stands_on_the_face(self):
        # The refusal is the exception's signal under
        # the general form too: an unmarked red PR's
        # ground is stated once per head.
        facts = _facts(
            cards={2188: {"state": "open", "labels": []}},
            runs=[_run("tests", conclusion="failure"),
                  _run("prove"), _run("changelog-entry")])
        calls, board, record, merge, face = self._seams(facts)
        events, outcome = landingact.run_land(
            {}, self._entry(), board=board, record=record,
            merge=merge, face=face)
        self.assertEqual(outcome["reason"], "red")
        self.assertEqual(len(calls["records"]), 1)
        self.assertIn("the act refuses", calls["records"][0])
        self.assertEqual(events[0]["transition"],
                         "standing-landing-refused")

    def test_a_refused_merge_stands_on_the_face(self):
        calls, board, record, merge, face = self._seams(
            _facts(), merge_answer=(False, "gh api refused: 405"))
        events, outcome = landingact.run_land(
            {}, self._entry(), board=board, record=record,
            merge=merge, face=face)
        self.assertEqual(outcome["reason"], "merge-refused")
        self.assertEqual(len(calls["records"]), 2)
        self.assertIn("the merge refused", calls["records"][1])

    def test_an_unreadable_board_acts_on_nothing(self):
        def board(repo, pr):
            raise RuntimeError("gh api refused")

        events, outcome = landingact.run_land(
            {}, self._entry(), board=board, record=lambda *a: True,
            merge=lambda *a: (True, "m"), face=lambda *a: [])
        self.assertEqual(outcome["reason"], "board-unreadable")
        self.assertEqual(events, [])


class LandCommandTests(unittest.TestCase):
    """The "watch land" command itself: the registry
    handler — an unregistered PR registered under the
    act's own destination in the act, the act run
    through its seams, the verdict and fields the
    registry carries out."""

    def _ctx(self, tmp):
        lines = []

        class Out:
            def line(self, text):
                lines.append(text)

        args = SimpleNamespace(
            repo="ViraXVespa/GameRight", pr=2200,
            state=str(Path(tmp) / "watch.json"), sink="")
        ctx = SimpleNamespace(args=args, out=Out())
        return ctx, lines

    def _drive(self, facts):
        original = landingact.run_land

        def run(state, entry):
            return original(
                state, entry,
                board=lambda repo, pr: facts,
                record=lambda repo, pr, text: True,
                merge=lambda repo, pr, sha: (True, "m1"),
                face=lambda repo, pr: [])

        landingact.run_land = run
        self.addCleanup(
            setattr, landingact, "run_land", original)

    def test_the_command_lands_a_marked_green_pr(self):
        self._drive(_facts())
        with tempfile.TemporaryDirectory() as tmp:
            ctx, lines = self._ctx(tmp)
            status, fields = landingact.land_command(ctx)
            self.assertEqual(status, "PASS")
            self.assertTrue(fields["acted"])
            self.assertEqual(fields["merge_sha"], "m1")
            self.assertEqual(fields["registered"], "watch-land")
            self.assertIn("landed as a standing act", lines[0])
            state = json.loads(
                Path(ctx.args.state).read_text())
            self.assertEqual(
                state["registrations"][0]["destination"],
                "watch-land")

    def test_the_command_stands_down_on_a_wait(self):
        self._drive(_facts(
            runs=[_run("tests", status="queued",
                       conclusion=None)]))
        with tempfile.TemporaryDirectory() as tmp:
            ctx, lines = self._ctx(tmp)
            status, fields = landingact.land_command(ctx)
            self.assertEqual(status, "PASS")
            self.assertFalse(fields["acted"])
            self.assertEqual(fields["reason"], "unsettled")


if __name__ == "__main__":
    unittest.main()
