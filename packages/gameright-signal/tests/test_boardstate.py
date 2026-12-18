"""The board-state reconciler (issue #1140): the deterministic
core, proven against tonight's audit board in miniature and a
staged discharge specimen.

The audit board (2026-12-18, the Author's catch and main's
audit that followed) is the acceptance fixture: the #1052 form
(blocked label, its only blocker closed, no other bar on its
face) reconciles; the #941 form (blocker closed, the face's
stated bar moved on to the Author's word) flags spent-link;
the #1135-at-filing form (blocked, no link, no bar named)
flags blocked-unnamed — and their cured forms stand. Nothing
else on the fixture board is acted on or flagged.
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from gameright.signal.boardstate import (  # noqa: E402
    FLAG_BLOCKED_UNNAMED, FLAG_GROUPING_NO_MILESTONE, FLAG_GROUPING_NO_TASK,
    FLAG_SPENT_LINK, FLAG_UNTRIAGED_FILING,
    BlockerRef, BoardIssue, apply_plan, flag_record, named_bars,
    read_board, reconcile_board,
)
from gameright.signal.sources import CommentRecord, FixtureGitHub, IssueRecord  # noqa: E402

R = "ViraXVespa/GameRight"
NOW = 1_800_000_000.0
DAY = 86400.0


def issue(number: int, **kw) -> BoardIssue:
    kw.setdefault("repo", R)
    kw.setdefault("number", number)
    kw.setdefault("created_at", NOW - 10 * DAY)
    return BoardIssue(**kw)


def audit_board() -> list[BoardIssue]:
    """Tonight's audit board in miniature (see the docstring)."""
    return [
        # The #1052 form: blocked, its only blocker (#1051)
        # closed, a face full of references and no wait declared.
        issue(1052, labels=("blocked", "priority:medium"),
              body=("## The census\n\nMeasured at origin/main. The stored formats are "
                    "named below with their readers; the signal journal stands on "
                    "GR #951's record, and the corpus keeps a single owner."),
              blocked_by=(BlockerRef(1051, "closed"),)),
        # The #941 form: blocker (#946) closed, but the face's
        # disposition states the bar has moved on.
        issue(941, labels=("blocked", "priority:high"),
              body="## The commission\n\nThe efficiency benchmark tuning loop.",
              comments=("## Disposition — staged: blocked\n\nThis loop stands halted "
                        "under the Author's benchmarking stop. Its bar, in order: the "
                        "set-up programme runs clean; a release publishes; the Author's "
                        "word lifts the stop. A native blocked-by #946 stands as the "
                        "programme's current gate.",),
              blocked_by=(BlockerRef(946, "closed"),)),
        # The #1135 form at filing: blocked, no link, no bar
        # named — prose staging only.
        issue(1135, labels=("blocked",),
              body=("## The fact\n\nA distribution is missing from the index.\n\n"
                    "Staged behind the clearance programme's release step; the "
                    "release does not complete with this issue standing open "
                    "against it."),
              blocked_by=()),
        # The #1135 form cured: the link set, its blocker live.
        issue(1136, labels=("blocked", "priority:high"),
              body="Blocked on the release carrying its cure.",
              blocked_by=(BlockerRef(1139, "open"),)),
        # The #941 form cured: no link, the face names its bar.
        issue(1141, labels=("blocked", "priority:high"),
              body="## The commission\n\nA halted loop.",
              comments=("Triage cure: the spent link is removed. **The operative "
                        "bar, stated plainly: the Author's word, after the release "
                        "publishes.** The `blocked` label stands for that bar.",),
              blocked_by=()),
        # A live bar, plainly standing.
        issue(1053, labels=("blocked", "priority:medium"),
              body="The stored-format rename; staged behind its predecessor.",
              blocked_by=(BlockerRef(1052, "open"),)),
        # A fresh filing inside the grace window, no state yet.
        issue(1200, labels=(), created_at=NOW - 3600.0, blocked_by=()),
        # A triaged filing, long standing.
        issue(1065, labels=("priority:low",), blocked_by=()),
    ]


class AuditBoardTests(unittest.TestCase):
    def test_the_audit_set_exactly(self):
        plan = reconcile_board(audit_board(), NOW)
        self.assertEqual([a.issue.number for a in plan.reconcile], [1052])
        flags = {f.issue.number: f.form for f in plan.flags}
        self.assertEqual(flags, {941: FLAG_SPENT_LINK, 1135: FLAG_BLOCKED_UNNAMED})
        self.assertEqual(
            sorted(i.number for i in plan.standing), [1053, 1065, 1136, 1141, 1200])
        self.assertEqual(plan.skipped, [])

    def test_the_1052_form_reconciles(self):
        plan = reconcile_board(audit_board(), NOW)
        act = plan.reconcile[0]
        self.assertEqual([b.number for b in act.blockers], [1051])

    def test_a_persons_word_is_a_bar_not_a_discharge(self):
        board = [issue(300, labels=("blocked",),
                       body="Held for the Author's word until the release publishes.",
                       blocked_by=(BlockerRef(299, "closed"),))]
        plan = reconcile_board(board, NOW)
        self.assertEqual(plan.reconcile, [])
        self.assertEqual([f.form for f in plan.flags], [FLAG_SPENT_LINK])

    def test_a_calendar_bar_flags_spent_link(self):
        board = [issue(301, labels=("blocked",),
                       body="Waiting for the 2026-12-24 window to close.",
                       blocked_by=(BlockerRef(299, "closed"),))]
        plan = reconcile_board(board, NOW)
        self.assertEqual([f.form for f in plan.flags], [FLAG_SPENT_LINK])

    def test_another_wait_label_flags_spent_link(self):
        board = [issue(302, labels=("blocked", "awaiting-verdict"),
                       body="A rename, fully stated.",
                       blocked_by=(BlockerRef(299, "closed"),))]
        plan = reconcile_board(board, NOW)
        self.assertEqual([f.form for f in plan.flags], [FLAG_SPENT_LINK])
        self.assertIn("awaiting-verdict", plan.flags[0].detail)

    def test_a_mixed_blocker_set_stands(self):
        board = [issue(303, labels=("blocked",),
                       blocked_by=(BlockerRef(299, "closed"), BlockerRef(298, "open")))]
        plan = reconcile_board(board, NOW)
        self.assertEqual([i.number for i in plan.standing], [303])
        self.assertEqual(plan.flags, [])

    def test_unread_links_are_skipped_never_judged(self):
        board = [issue(304, labels=("blocked",), blocked_by=None),
                 issue(305, labels=(), blocked_by=None)]
        plan = reconcile_board(board, NOW)
        self.assertEqual(sorted(i.number for i in plan.skipped), [304, 305])
        self.assertEqual(plan.reconcile, [])
        self.assertEqual(plan.flags, [])

    def test_untriaged_filing_past_grace_flags(self):
        board = [issue(306, labels=(), created_at=NOW - 3 * DAY, blocked_by=())]
        plan = reconcile_board(board, NOW)
        self.assertEqual([f.form for f in plan.flags], [FLAG_UNTRIAGED_FILING])

    def test_a_filing_with_a_link_is_triaged(self):
        board = [issue(307, labels=(), created_at=NOW - 3 * DAY,
                       blocked_by=(BlockerRef(298, "open"),))]
        plan = reconcile_board(board, NOW)
        self.assertEqual([i.number for i in plan.standing], [307])

    def test_staged_discharge_specimen(self):
        # The staged specimen: close the blocker, and the
        # dependent's stale label reconciles on the next run.
        board = [issue(400, labels=("blocked",),
                       body="A rename, fully stated.",
                       blocked_by=(BlockerRef(399, "open"),))]
        first = reconcile_board(board, NOW)
        self.assertEqual(first.reconcile, [])
        board[0].blocked_by = (BlockerRef(399, "closed"),)
        second = reconcile_board(board, NOW + 60)
        self.assertEqual([a.issue.number for a in second.reconcile], [400])

    def test_a_wait_declared_about_another_issue_is_not_a_bar(self):
        board = [
            issue(500, labels=("blocked",), body="A rename, fully stated.",
                  comments=("#501 is blocked by #499.",),
                  blocked_by=(BlockerRef(499, "closed"),)),
            issue(501, labels=("priority:low",), blocked_by=()),
        ]
        plan = reconcile_board(board, NOW)
        self.assertEqual([a.issue.number for a in plan.reconcile], [500])


class NamedBarsTests(unittest.TestCase):
    def test_the_blockers_own_declaration_is_not_another_bar(self):
        bars, other = named_bars(
            issue(600, body="Blocked by #599, as staged."), {599, 600})
        self.assertEqual(bars, {599})
        self.assertFalse(other)

    def test_a_non_issue_object_is_another_bar(self):
        bars, other = named_bars(
            issue(601, body="Waiting on the vendor's reply."), {601})
        self.assertEqual(bars, set())
        self.assertTrue(other)

    def test_a_bare_reference_is_not_a_bar(self):
        bars, other = named_bars(
            issue(602, body="Stands on the record of #951 and #1018."), {602, 951, 1018})
        self.assertEqual(bars, set())
        self.assertFalse(other)


class FixtureHand:
    def __init__(self):
        self.removed: list = []
        self.comments: list = []

    def remove_label(self, repo, number, label):
        self.removed.append((repo, number, label))

    def comment(self, repo, number, body):
        self.comments.append((repo, number, body))


class ApplyTests(unittest.TestCase):
    def test_apply_acts_and_posts_once(self):
        board = audit_board()
        hand = FixtureHand()
        plan = reconcile_board(board, NOW)
        lines = apply_plan(plan, hand)
        self.assertEqual(hand.removed, [(R, 1052, "blocked")])
        posted = {number: body for _repo, number, body in hand.comments}
        self.assertEqual(sorted(posted), [941, 1052, 1135])
        self.assertIn("label is removed", posted[1052])
        self.assertIn("spent-link", posted[941])
        self.assertTrue(any("applied:" in ln for ln in lines))

        # The board as the acts leave it: the label gone, the
        # records standing on the faces. A re-run reconciles
        # nothing and re-posts no flag.
        by_number = {i.number: i for i in board}
        by_number[1052].labels = ("priority:medium",)
        for _repo, number, body in hand.comments:
            by_number[number].comments = by_number[number].comments + (body,)
        hand2 = FixtureHand()
        plan2 = reconcile_board(board, NOW + 60)
        lines2 = apply_plan(plan2, hand2)
        self.assertEqual(plan2.reconcile, [])
        self.assertEqual(hand2.removed, [])
        self.assertEqual(hand2.comments, [])
        self.assertTrue(any("already standing" in ln for ln in lines2))

    def test_flag_record_carries_its_marker(self):
        plan = reconcile_board(audit_board(), NOW)
        for flag in plan.flags:
            self.assertIn(f"board-state-flag:{flag.form}:{flag.fingerprint}",
                          flag_record(flag))


class GroupingTests(unittest.TestCase):
    """The grouping axis (issue #1181): the signal family's
    occasion in miniature — a family standing bare on the
    milestone axis, the umbrella included — and the board's
    own forms that bound the judgment."""

    def forms(self, board):
        plan = reconcile_board(board, NOW)
        return {f.issue.number: f.form for f in plan.flags}, plan

    def test_grouped_member_and_its_umbrella_without_milestone_flag(self):
        board = [
            issue(900, labels=("priority:high",), parent=()),
            issue(901, labels=("task:page",), parent=(900,)),
        ]
        flags, plan = self.forms(board)
        self.assertEqual(flags, {900: FLAG_GROUPING_NO_MILESTONE,
                                 901: FLAG_GROUPING_NO_MILESTONE})
        self.assertEqual(plan.standing, [])

    def test_member_without_task_where_its_family_carries_one_flags(self):
        board = [
            issue(910, labels=("priority:high",), milestone="M6", parent=()),
            issue(911, labels=("task:page",), milestone="M6", parent=(910,)),
            issue(912, labels=("priority:low",), milestone="M6", parent=(910,)),
        ]
        flags, plan = self.forms(board)
        self.assertEqual(flags, {912: FLAG_GROUPING_NO_TASK})
        # The umbrella stands exempt (it is the family); the
        # grouped member stands whole.
        self.assertEqual(sorted(i.number for i in plan.standing), [910, 911])

    def test_a_family_carrying_no_grouping_anywhere_is_not_imposed_on(self):
        board = [
            issue(920, labels=("priority:low",), milestone="M7", parent=()),
            issue(921, labels=("priority:medium",), milestone="M7", parent=()),
        ]
        flags, plan = self.forms(board)
        self.assertEqual(flags, {})
        self.assertEqual(sorted(i.number for i in plan.standing), [920, 921])

    def test_the_grace_window_covers_an_in_flight_filing(self):
        board = [
            issue(930, labels=("priority:high",), created_at=NOW - 3600.0, parent=()),
            issue(931, labels=("task:page",), created_at=NOW - 3600.0, parent=(930,)),
        ]
        flags, _plan = self.forms(board)
        self.assertEqual(flags, {})

    def test_a_closed_umbrella_lends_no_membership(self):
        board = [
            # #940 stands closed — it is not in the read.
            issue(941, labels=("priority:low",), milestone="M8", parent=(940,)),
            issue(942, labels=("task:ci",), parent=(940,)),
        ]
        flags, plan = self.forms(board)
        # #941 is judged on its own record alone and stands;
        # #942's own grouping label is whole evidence of a
        # family, and it carries no milestone.
        self.assertEqual(flags, {942: FLAG_GROUPING_NO_MILESTONE})
        self.assertEqual([i.number for i in plan.standing], [941])

    def test_the_row_vocabulary_is_a_boards_own_grouping(self):
        board = [issue(950, repo="ViraXVespa/DepthDriver",
                       labels=("row:mesh",), parent=())]
        flags, _plan = self.forms(board)
        self.assertEqual(flags, {950: FLAG_GROUPING_NO_MILESTONE})

    def test_an_unread_parent_claims_no_parentage(self):
        board = [
            issue(960, labels=("priority:low",), parent=None),
            issue(961, labels=("task:page",), parent=None),
        ]
        flags, plan = self.forms(board)
        # #960's own record shows no family — no flag on a
        # guess. #961's grouping label is whole evidence on
        # its own record, and it carries no milestone.
        self.assertEqual(flags, {961: FLAG_GROUPING_NO_MILESTONE})
        self.assertEqual([i.number for i in plan.standing], [960])

    def test_a_grouping_flag_stands_beside_a_blocked_flag(self):
        board = [issue(970, labels=("blocked", "task:page"),
                       blocked_by=(), parent=())]
        plan = reconcile_board(board, NOW)
        self.assertEqual(
            sorted(f.form for f in plan.flags),
            [FLAG_BLOCKED_UNNAMED, FLAG_GROUPING_NO_MILESTONE])

    def test_the_cure_clears_and_the_fingerprint_follows_the_state(self):
        board = [issue(980, labels=("task:page",), parent=())]
        first = reconcile_board(board, NOW)
        self.assertEqual([f.form for f in first.flags], [FLAG_GROUPING_NO_MILESTONE])
        board[0].milestone = "M6"
        cured = reconcile_board(board, NOW + 60)
        self.assertEqual(cured.flags, [])
        self.assertEqual([i.number for i in cured.standing], [980])
        # A changed grouping state under the same form is a
        # new fingerprint: the face's standing flag does not
        # suppress the new state's flag.
        board[0].milestone = ""
        board[0].labels = ("task:page", "priority:low")
        recurred = reconcile_board(board, NOW + 120)
        self.assertEqual([f.form for f in recurred.flags], [FLAG_GROUPING_NO_MILESTONE])
        self.assertNotEqual(recurred.flags[0].fingerprint, first.flags[0].fingerprint)


class ReadBoardTests(unittest.TestCase):
    def test_assembly_from_a_fixture_source(self):
        gh = FixtureGitHub(now=NOW)
        gh.add_issue(IssueRecord(repo=R, number=700, title="open", state="open",
                                 labels=("blocked",), body="A face.",
                                 created_at=NOW - DAY))
        gh.add_issue(IssueRecord(repo=R, number=701, title="closed", state="closed"))
        gh.add_comment(R, 700, "desk", "A comment on the face.")
        links = {(R, 700): (BlockerRef(699, "closed"),)}
        board = read_board(gh, lambda repo, n: links.get((repo, n)), [R])
        self.assertEqual([i.number for i in board], [700])
        self.assertEqual(board[0].comments, ("A comment on the face.",))
        self.assertEqual(board[0].blocked_by, (BlockerRef(699, "closed"),))
        plan = reconcile_board(board, NOW)
        self.assertEqual([a.issue.number for a in plan.reconcile], [700])

    def test_assembly_carries_the_grouping_facts(self):
        gh = FixtureGitHub(now=NOW)
        gh.add_issue(IssueRecord(repo=R, number=710, title="member", state="open",
                                 labels=("task:page",), created_at=NOW - DAY,
                                 milestone="M6"))
        gh.add_issue(IssueRecord(repo=R, number=711, title="lone", state="open",
                                 created_at=NOW - DAY))
        parents = {(R, 710): (709,), (R, 711): ()}
        board = read_board(gh, lambda repo, n: (), [R],
                           parent_of=lambda repo, n: parents.get((repo, n)))
        by_number = {i.number: i for i in board}
        self.assertEqual(by_number[710].milestone, "M6")
        self.assertEqual(by_number[710].parent, (709,))
        self.assertEqual(by_number[711].parent, ())
        # Without a parent read, parentage stands unread.
        board2 = read_board(gh, lambda repo, n: (), [R])
        self.assertTrue(all(i.parent is None for i in board2))


if __name__ == "__main__":
    unittest.main()
