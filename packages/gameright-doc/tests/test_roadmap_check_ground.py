"""`gameright doc roadmap check` on its own ground (issue
#2843): the check is a verdict on a PR, and under the settled
law (design/decoupling-the-division.md) no verdict on a PR
reads main's generated state — so the check derives wholly
from the checkout's own record and the `gh` board read
stands removed from it, not cushioned. The two forms the
card names become impossible in the check, not handled by
it: the unreadable board read (PR #2834's Classify shape —
the state shown UNMEASURED, the head failed on that ground)
and the board answering against the stored record (PR
#2833's shape — a derivation contradicting the change set's
own record). What the tree carries, the check judges; its
ground is named in its output (design/prove.md). Fixtures
stand on the diagnosekit tree and the roadmapkit recording
fixture — no network."""

from unittest import mock

import gameright.core.found as found_mod
from gameright.doc.roadmap import board_read as board_read_mod

from diagnosekit import DiagnoseCase, gh_issue
from roadmapkit import FakeGh


def contradicting_gh():
    """DERIVE_SOURCE's board, answering against the stored
    record on three of its four items (the diagnosekit
    board): #11 closed, #12 closed + #13 open, #14 open."""
    return FakeGh(
        labelled={"milestone:M1": []},
        views={
            11: gh_issue(11, "CLOSED", [], "Landed"),
            12: gh_issue(12, "CLOSED", [], "Half A"),
            13: gh_issue(13, "OPEN", [], "Half B"),
            14: gh_issue(14, "OPEN", [], "Open"),
        },
    )


class CheckGroundTests(DiagnoseCase):
    def run_check(self, gh):
        with mock.patch.object(
            found_mod, "_gh", gh
        ), mock.patch.object(board_read_mod, "_gh_on_path", lambda: True):
            return self.roadmap("check", repo="Owner/Repo")

    def test_the_check_reads_no_board_when_the_read_would_fail(self):
        # PR #2834's shape: the board read is refused from
        # the runner. There is no read left to fail — the
        # check stands on the tree, its verdict whole, its
        # ground named, and `gh` is never invoked at all.
        gh = FakeGh(fail_lists=True)
        found = self.run_check(gh)
        self.assertEqual(gh.calls, [])
        self.assertEqual(found.status, "PASS")
        joined = "\n".join(found.lines)
        self.assertIn("ground: the tree", joined)
        self.assertNotIn("UNMEASURED", joined)
        self.assertNotIn("NOT derived", joined)

    def test_the_check_judges_the_stored_record_against_a_board(self):
        # PR #2833's shape: the board answers, and its answer
        # contradicts the stored record. The check judges
        # the stored record — the counts are the stored
        # counts, no stated-state divergence section stands,
        # and the board is never read to build one.
        gh = contradicting_gh()
        found = self.run_check(gh)
        self.assertEqual(gh.calls, [])
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["items"], 4)
        self.assertEqual(found.fields["done"], 1)
        joined = "\n".join(found.lines)
        self.assertIn("ground: the tree", joined)
        self.assertNotIn("differ from the source's stored status", joined)
        self.assertNotIn("derived live", joined)

    def test_the_check_still_fails_on_the_sources_own_problems(self):
        # The healthy path's other half: a problem standing
        # in the tree fails the check on the tree's own
        # ground, board standing or not.
        self.write(
            "design/roadmap.yaml",
            "milestones:\n  M1: Core\n\nitems:\n"
            "  - id: bare\n    title: Bare\n    milestone: M1\n",
        )
        gh = contradicting_gh()
        found = self.run_check(gh)
        self.assertEqual(gh.calls, [])
        self.assertEqual(found.status, "FAIL")
        joined = "\n".join(found.lines)
        self.assertIn(
            "item bare cites no issue and is not marked `manual:`", joined
        )
        self.assertIn("ground: the tree", joined)

    def test_the_ground_is_named_even_when_nothing_is_cited(self):
        # Every check names its ground (design/prove.md) —
        # a manual-only tree cites nothing, and the ground
        # line stands all the same.
        self.write(
            "design/roadmap.yaml",
            "milestones:\n  M1: Core\n\nitems:\n"
            "  - id: hand\n    title: Hand\n    milestone: M1\n"
            "    manual: kept by hand\n    status: done\n",
        )
        gh = contradicting_gh()
        found = self.run_check(gh)
        self.assertEqual(gh.calls, [])
        self.assertEqual(found.status, "PASS")
        self.assertIn("ground: the tree", "\n".join(found.lines))
