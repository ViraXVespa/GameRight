from __future__ import annotations
import json
from domainwritekit import REPO  # noqa: E402
from gameright.signal.domainwrite import (  # noqa: E402
    verification_assignment, verification_assignments)


class _Platform:
    """The platform standing in for the standing
    tool: each issue's standing held by number, every
    invocation recorded, a named verb refused on
    request. The crank judges the platform from this
    — never from the layer's mirror."""

    def __init__(self, states):
        self.states = dict(states)
        self.calls = []
        self.refuse = set()
        self.view_refused = False

    def __call__(self, argv):
        self.calls.append(list(argv))
        verb, number = argv[2], int(argv[3])
        if verb == "view":
            if self.view_refused:
                return 1, "no such issue"
            return 0, json.dumps(
                {"state": self.states[number]})
        if verb in self.refuse:
            return 1, "the platform refuses"
        if verb == "close":
            self.states[number] = "CLOSED"
        if verb == "reopen":
            self.states[number] = "OPEN"
        return 0, (f"https://github.com/{REPO}"
                   f"/issues/{number}")

    def verbs(self):
        return [call[2] for call in self.calls
                if call[2] != "view"]

    def face_text(self):
        for call in self.calls:
            if "--comment" in call:
                return call[call.index("--comment") + 1]
            if "--body" in call:
                return call[call.index("--body") + 1]
        return ""


class VerificationAssignmentCrank:
    """GR #1579 slice 4's crank specimens, standing
    as a part of the suite in test_domainverify_6.py
    (the consume suites' part form): each candidate
    taking the platform act its outcome determines,
    judged against the platform's standing read fresh
    in the act — a full pass closes an open issue
    with the result on its face and comments alone
    on a closed one, a partial pass comments and
    closes nothing, a failure reopens a closed issue
    and comments, a refusal writes no row and stands
    named, and a second crank acts on nothing. The
    part's methods run on the main class's standing
    fixtures and seeds."""

    def _crank(self, platform):
        return verification_assignment.assign_standing(
            self.db, run=platform)

    def _rows(self):
        return self._one(
            "SELECT count(*) FROM"
            " verification_assignments")[0]

    # -- the acts, by outcome and platform standing --

    def test_full_pass_closes_an_open_issue(self):
        self._land()
        self._record_outcome(by="verification-sweep")
        platform = _Platform({1579: "OPEN"})
        assigned, refused = self._crank(platform)
        self.assertEqual(refused, [])
        self.assertEqual(
            assigned,
            [(f"{REPO}#1579", "closed",
              f"https://github.com/{REPO}/issues/1579")])
        self.assertEqual(platform.verbs(), ["close"])
        self.assertEqual(platform.states[1579], "CLOSED")
        text = platform.face_text()
        self.assertIn("Verification: passed", text)
        self.assertIn("PR #2400", text)
        self.assertIn("verification-sweep", text)
        self.assertEqual(self._rows(), 1)
        # A second crank acts on nothing.
        assigned, refused = self._crank(platform)
        self.assertEqual((assigned, refused), ([], []))
        self.assertEqual(self._rows(), 1)

    def test_full_pass_on_a_closed_issue_comments(self):
        self._land()
        self._record_outcome()
        platform = _Platform({1579: "CLOSED"})
        assigned, refused = self._crank(platform)
        self.assertEqual(refused, [])
        self.assertEqual(assigned[0][1], "closed")
        self.assertEqual(platform.verbs(), ["comment"])

    def test_partial_pass_comments_and_closes_nothing(self):
        self._land(
            body="Partial: #1579 — the rest stands staged")
        self._record_outcome()
        platform = _Platform({1579: "OPEN"})
        assigned, refused = self._crank(platform)
        self.assertEqual(refused, [])
        self.assertEqual(assigned[0][1], "remainder")
        self.assertEqual(platform.verbs(), ["comment"])
        self.assertEqual(platform.states[1579], "OPEN")
        self.assertIn(
            "the rest stands staged", platform.face_text())

    def test_failure_reopens_a_closed_issue(self):
        self._land()
        self._record_outcome(
            outcome="failed", by="verification-sweep",
            note="the unsorted sweep: door signal's"
                 " regression record #3 stands regressed"
                 " since the entry")
        platform = _Platform({1579: "CLOSED"})
        assigned, refused = self._crank(platform)
        self.assertEqual(refused, [])
        self.assertEqual(assigned[0][1], "returned")
        self.assertEqual(
            platform.verbs(), ["reopen", "comment"])
        self.assertEqual(platform.states[1579], "OPEN")
        self.assertIn(
            "regression record #3", platform.face_text())

    def test_failure_on_an_open_issue_comments(self):
        self._land()
        self._record_outcome(outcome="failed")
        platform = _Platform({1579: "OPEN"})
        assigned, refused = self._crank(platform)
        self.assertEqual(refused, [])
        self.assertEqual(assigned[0][1], "returned")
        self.assertEqual(platform.verbs(), ["comment"])

    # -- refusals write nothing and stand named --

    def test_refused_act_writes_no_row(self):
        self._land()
        self._record_outcome(outcome="failed")
        platform = _Platform({1579: "OPEN"})
        platform.refuse = {"comment"}
        assigned, refused = self._crank(platform)
        self.assertEqual(assigned, [])
        self.assertEqual(len(refused), 1)
        self.assertIn(f"{REPO}#1579", refused[0])
        self.assertEqual(self._rows(), 0)
        self.assertEqual(
            len(verification_assignments.unassigned(
                self.db)), 1)

    def test_unanswered_platform_refuses_the_candidate(self):
        self._land()
        self._record_outcome()
        platform = _Platform({1579: "OPEN"})
        platform.view_refused = True
        assigned, refused = self._crank(platform)
        self.assertEqual(assigned, [])
        self.assertEqual(len(refused), 1)
        self.assertIn("does not answer", refused[0])
        self.assertEqual(self._rows(), 0)

    def test_no_candidate_no_act(self):
        self._land()
        platform = _Platform({1579: "OPEN"})
        assigned, refused = self._crank(platform)
        self.assertEqual((assigned, refused), ([], []))
        self.assertEqual(platform.calls, [])
        self.assertEqual(self._rows(), 0)
