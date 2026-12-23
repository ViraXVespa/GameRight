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
    FLAG_BLOCKED_UNNAMED, FLAG_DEPENDENTS_UNWIRED, FLAG_FILING_NO_ACCEPTANCE,
    FLAG_FINDING_NO_DISPOSITION, FLAG_GROUPING_NO_DOOR,
    FLAG_GROUPING_NO_MILESTONE, FLAG_GROUPING_UNDECLARED_DOOR,
    FLAG_SPENT_LINK, FLAG_UNTRIAGED_FILING, FILING_FLAG_FORMS,
    GROUPING_FLAG_FORMS, JOURNAL_FLAG_FORMS, BlockerRef, BoardIssue,
    DoorReading, acceptance_head, apply_plan, declared_dependents,
    declared_disposition, flag_key, flag_record, named_bars, read_board,
    reconcile_board,
)
from gameright.signal.sources import CommentRecord, FixtureGitHub, IssueRecord  # noqa: E402

R = "ViraXVespa/GameRight"
NOW = 1_800_000_000.0
DAY = 86400.0


#: The standing Acceptance head the fixtures carry unless a
#: specimen states its own face: the filing axis (issue
#: #1413) judges every open filing past grace, so a fixture
#: judging another axis carries the head and the filing axis
#: stands silent on it — the filing axis's own specimens
#: state their faces whole, below.
HEADED = "\n\n## Acceptance\n\nThe fixture's stated act stands read back."


def issue(number: int, **kw) -> BoardIssue:
    kw.setdefault("repo", R)
    kw.setdefault("number", number)
    kw.setdefault("created_at", NOW - 10 * DAY)
    kw.setdefault("body", HEADED.lstrip())
    return BoardIssue(**kw)


def audit_board() -> list[BoardIssue]:
    """Tonight's audit board in miniature (see the docstring).
    Its faces carry the standing Acceptance head (HEADED):
    the fixture judges the label/link axis, and the filing
    axis — which reads every face — carries its own
    specimens in AcceptanceBirthCheckTests."""
    return [
        # The #1052 form: blocked, its only blocker (#1051)
        # closed, a face full of references and no wait declared.
        issue(1052, labels=("blocked", "priority:medium"),
              body=("## The census\n\nMeasured at origin/main. The stored formats are "
                    "named below with their readers; the signal journal stands on "
                    "GR #951's record, and the corpus keeps a single owner.") + HEADED,
              blocked_by=(BlockerRef(1051, "closed"),)),
        # The #941 form: blocker (#946) closed, but the face's
        # disposition states the bar has moved on.
        issue(941, labels=("blocked", "priority:high"),
              body="## The commission\n\nThe efficiency benchmark tuning loop." + HEADED,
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
                    "against it.") + HEADED,
              blocked_by=()),
        # The #1135 form cured: the link set, its blocker live.
        issue(1136, labels=("blocked", "priority:high"),
              body="Blocked on the release carrying its cure." + HEADED,
              blocked_by=(BlockerRef(1139, "open"),)),
        # The #941 form cured: no link, the face names its bar.
        issue(1141, labels=("blocked", "priority:high"),
              body="## The commission\n\nA halted loop." + HEADED,
              comments=("Triage cure: the spent link is removed. **The operative "
                        "bar, stated plainly: the Author's word, after the release "
                        "publishes.** The `blocked` label stands for that bar.",),
              blocked_by=()),
        # A live bar, plainly standing.
        issue(1053, labels=("blocked", "priority:medium"),
              body="The stored-format rename; staged behind its predecessor." + HEADED,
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
                       body="Held for the Author's word until the release publishes." + HEADED,
                       blocked_by=(BlockerRef(299, "closed"),))]
        plan = reconcile_board(board, NOW)
        self.assertEqual(plan.reconcile, [])
        self.assertEqual([f.form for f in plan.flags], [FLAG_SPENT_LINK])

    def test_a_calendar_bar_flags_spent_link(self):
        board = [issue(301, labels=("blocked",),
                       body="Waiting for the 2026-12-24 window to close." + HEADED,
                       blocked_by=(BlockerRef(299, "closed"),))]
        plan = reconcile_board(board, NOW)
        self.assertEqual([f.form for f in plan.flags], [FLAG_SPENT_LINK])

    def test_another_wait_label_flags_spent_link(self):
        board = [issue(302, labels=("blocked", "awaiting-verdict"),
                       body="A rename, fully stated." + HEADED,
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
                       body="A rename, fully stated." + HEADED,
                       blocked_by=(BlockerRef(399, "open"),))]
        first = reconcile_board(board, NOW)
        self.assertEqual(first.reconcile, [])
        board[0].blocked_by = (BlockerRef(399, "closed"),)
        second = reconcile_board(board, NOW + 60)
        self.assertEqual([a.issue.number for a in second.reconcile], [400])

    def test_a_wait_declared_about_another_issue_is_not_a_bar(self):
        board = [
            issue(500, labels=("blocked",), body="A rename, fully stated." + HEADED,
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


class JournalCarryTests(unittest.TestCase):
    """The grouping axis's flags are journal-carried (issue
    #1368): the apply act posts them nowhere — the journal
    episode is their standing state. The named human
    exception posts once and stands; a run that journals
    nothing states so, and the faces carry them as before."""

    def family_board(self):
        # An umbrella and its member, both bare of milestone,
        # both carrying a label/link flag beside the grouping
        # flag — the axes part cleanly on the same faces.
        return [
            issue(970, labels=("blocked",), blocked_by=(), parent=()),
            issue(971, labels=("blocked", "priority:low"),
                  blocked_by=(), parent=(970,)),
        ]

    def test_the_grouping_forms_are_the_carried_set(self):
        self.assertEqual(GROUPING_FLAG_FORMS, {
            FLAG_GROUPING_NO_MILESTONE, FLAG_GROUPING_NO_DOOR,
            FLAG_GROUPING_UNDECLARED_DOOR})

    def test_the_journal_set_carries_the_grouping_and_filing_forms(self):
        # Issue #1413: the filing form rides the #1368
        # carriage beside the grouping forms; the label/link
        # forms stand outside it — their posts stand. The
        # declarations forms (issues #1517, #1564) ride the
        # same carriage on the filing axis.
        self.assertEqual(FILING_FLAG_FORMS, {
            FLAG_FILING_NO_ACCEPTANCE, FLAG_DEPENDENTS_UNWIRED,
            FLAG_FINDING_NO_DISPOSITION})
        self.assertEqual(JOURNAL_FLAG_FORMS,
                         GROUPING_FLAG_FORMS | FILING_FLAG_FORMS)
        self.assertNotIn(FLAG_BLOCKED_UNNAMED, JOURNAL_FLAG_FORMS)

    def test_grouping_flags_are_carried_not_posted(self):
        hand = FixtureHand()
        plan = reconcile_board(self.family_board(), NOW)
        lines = apply_plan(plan, hand)
        # The two blocked-unnamed flags post; neither grouping
        # flag does — the journal carries those.
        self.assertEqual(len(hand.comments), 2)
        self.assertTrue(all("blocked-unnamed" in body
                            for _r, _n, body in hand.comments))
        self.assertEqual(
            sum("carried by the journal" in ln for ln in lines), 2)

    def test_a_run_that_journals_nothing_posts_grouping_flags(self):
        hand = FixtureHand()
        plan = reconcile_board(self.family_board(), NOW)
        apply_plan(plan, hand, journal_forms=frozenset())
        self.assertEqual(len(hand.comments), 4)
        self.assertTrue(any("grouping-no-milestone" in body
                            for _r, _n, body in hand.comments))

    def test_the_human_exception_posts_once_and_stands(self):
        board = self.family_board()
        plan = reconcile_board(board, NOW)
        member_flag = next(f for f in plan.flags
                           if f.issue.number == 971
                           and f.form == FLAG_GROUPING_NO_MILESTONE)
        key = flag_key(member_flag)
        hand = FixtureHand()
        lines = apply_plan(plan, hand, face_exceptions=frozenset({key}))
        posted = [n for _r, n, body in hand.comments
                  if "grouping-no-milestone" in body]
        self.assertEqual(posted, [971])
        self.assertTrue(any("human exception" in ln for ln in lines))
        # The board as the act leaves it: every posted record
        # standing on its face. A re-run naming the same
        # exception posts nothing again — the exception stood
        # once, and the journal episode carries the rest.
        by_number = {i.number: i for i in board}
        for _repo, number, body in hand.comments:
            by_number[number].comments = by_number[number].comments + (body,)
        hand2 = FixtureHand()
        plan2 = reconcile_board(board, NOW + 60)
        apply_plan(plan2, hand2, face_exceptions=frozenset({key}))
        self.assertEqual(hand2.comments, [])


def door_reading(**kw) -> DoorReading:
    kw.setdefault("record", None)
    return DoorReading(**kw)


class GroupingTests(unittest.TestCase):
    """The grouping axis (issue #1181), narrowed (issue
    #1230): family standing is parentage alone, and the
    grouping rule's second half is judged against the
    board's carried map — the signal family's occasion in
    miniature, and the map forms that bound the judgment."""

    def forms(self, board):
        plan = reconcile_board(board, NOW)
        return {f.issue.number: f.form for f in plan.flags}, plan

    def test_family_member_and_its_umbrella_without_milestone_flag(self):
        board = [
            issue(900, labels=("priority:high",), parent=()),
            issue(901, labels=("priority:low",), parent=(900,)),
        ]
        flags, plan = self.forms(board)
        self.assertEqual(flags, {900: FLAG_GROUPING_NO_MILESTONE,
                                 901: FLAG_GROUPING_NO_MILESTONE})
        self.assertEqual(plan.standing, [])

    def test_a_label_alone_is_no_longer_family_evidence(self):
        # The retired vocabulary: a `task:` label (and
        # DepthDriver's `row:` form) once made an issue stand
        # in a family on its own. Under the narrowing it is
        # evidence of nothing — no parentage, no flag.
        board = [
            issue(902, labels=("task:page",), parent=()),
            issue(903, repo="ViraXVespa/DepthDriver",
                  labels=("row:mesh",), parent=()),
        ]
        flags, plan = self.forms(board)
        self.assertEqual(flags, {})
        self.assertEqual(sorted(i.number for i in plan.standing), [902, 903])

    def test_the_retired_task_form_judges_nothing(self):
        # The #1181 specimen under the retired form: a member
        # carrying its milestone but no grouping label, where
        # a sibling carries one. grouping-no-task is retired;
        # with no door read standing, nothing judges here.
        board = [
            issue(910, labels=("priority:high",), milestone="M6", parent=()),
            issue(911, labels=("task:page",), milestone="M6", parent=(910,)),
            issue(912, labels=("priority:low",), milestone="M6", parent=(910,)),
        ]
        flags, plan = self.forms(board)
        self.assertEqual(flags, {})
        self.assertEqual(sorted(i.number for i in plan.standing), [910, 911, 912])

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
            issue(931, labels=("priority:low",), created_at=NOW - 3600.0, parent=(930,)),
        ]
        flags, _plan = self.forms(board)
        self.assertEqual(flags, {})

    def test_a_closed_umbrella_lends_no_membership(self):
        board = [
            # #940 stands closed — it is not in the read.
            issue(941, labels=("priority:low",), milestone="M8", parent=(940,)),
            issue(942, labels=("priority:low",), parent=(940,)),
        ]
        flags, plan = self.forms(board)
        # Both are judged on their own records alone: no
        # parent stands open, so no family stands, and a
        # milestone-carrying record with no door read draws
        # no door judgment.
        self.assertEqual(flags, {})
        self.assertEqual(sorted(i.number for i in plan.standing), [941, 942])

    def test_an_unread_parent_claims_no_parentage(self):
        board = [
            issue(960, labels=("priority:low",), parent=None),
            issue(961, labels=("priority:low",), parent=None),
        ]
        flags, plan = self.forms(board)
        # Neither record shows a family — no flag on a guess.
        self.assertEqual(flags, {})
        self.assertEqual(sorted(i.number for i in plan.standing), [960, 961])

    def test_a_grouping_flag_stands_beside_a_blocked_flag(self):
        board = [
            issue(970, labels=("blocked",), blocked_by=(), parent=()),
            issue(971, labels=("blocked", "priority:low"),
                  blocked_by=(), parent=(970,)),
        ]
        plan = reconcile_board(board, NOW)
        by_issue: dict[int, list[str]] = {}
        for f in plan.flags:
            by_issue.setdefault(f.issue.number, []).append(f.form)
        # Each axis its own episode: the blocked member
        # carries its label/link flag and its grouping flag
        # beside it.
        self.assertEqual(sorted(by_issue[971]),
                         [FLAG_BLOCKED_UNNAMED, FLAG_GROUPING_NO_MILESTONE])
        self.assertEqual(sorted(by_issue[970]),
                         [FLAG_BLOCKED_UNNAMED, FLAG_GROUPING_NO_MILESTONE])

    def test_the_cure_clears_and_the_fingerprint_follows_the_state(self):
        board = [
            issue(980, labels=("priority:high",), parent=()),
            issue(981, labels=("priority:low",), parent=(980,)),
        ]
        first = reconcile_board(board, NOW)
        member = [f for f in first.flags if f.issue.number == 981]
        self.assertEqual([f.form for f in member], [FLAG_GROUPING_NO_MILESTONE])
        board[1].milestone = "M6"
        cured = reconcile_board(board, NOW + 60)
        self.assertEqual([f for f in cured.flags if f.issue.number == 981], [])
        # A changed grouping state under the same form is a
        # new fingerprint: the face's standing flag does not
        # suppress the new state's flag. The door read is
        # part of the grouping state now.
        board[1].milestone = ""
        board[1].door_read = door_reading(record=("none", "door:page"), door="page")
        recurred = reconcile_board(board, NOW + 120)
        member = [f for f in recurred.flags if f.issue.number == 981]
        self.assertEqual([f.form for f in member], [FLAG_GROUPING_NO_MILESTONE])
        self.assertNotEqual(member[0].fingerprint,
                            [f for f in first.flags
                             if f.issue.number == 981][0].fingerprint)

    # -- The door forms (issue #1230) --

    def test_a_recordless_member_of_a_door_carrying_family_flags_no_door(self):
        board = [
            issue(900, labels=("priority:high",), milestone="M6", parent=()),
            issue(901, labels=("priority:low",), milestone="M6", parent=(900,),
                  door_read=door_reading(record=("none", "door:page"), door="page")),
            issue(902, labels=("priority:low",), milestone="M6", parent=(900,),
                  door_read=door_reading()),
        ]
        flags, plan = self.forms(board)
        self.assertEqual(flags, {902: FLAG_GROUPING_NO_DOOR})
        self.assertEqual(sorted(i.number for i in plan.standing), [900, 901])

    def test_no_door_is_not_imposed_where_no_member_resolves_one(self):
        board = [
            issue(900, labels=("priority:high",), milestone="M6", parent=()),
            issue(901, labels=("priority:low",), milestone="M6", parent=(900,),
                  door_read=door_reading()),
            issue(902, labels=("priority:low",), milestone="M6", parent=(900,),
                  door_read=door_reading()),
        ]
        flags, plan = self.forms(board)
        self.assertEqual(flags, {})
        self.assertEqual(sorted(i.number for i in plan.standing), [900, 901, 902])

    def test_the_umbrella_stands_exempt_from_no_door(self):
        board = [
            issue(900, labels=("priority:high",), milestone="M6", parent=(),
                  door_read=door_reading()),
            issue(901, labels=("priority:low",), milestone="M6", parent=(900,),
                  door_read=door_reading(record=("row", "signal-state"),
                                         door="page")),
        ]
        flags, _plan = self.forms(board)
        self.assertEqual(flags, {})

    def test_an_exception_record_names_its_area_and_is_not_judged(self):
        board = [
            issue(900, labels=("priority:high",), milestone="M6", parent=()),
            issue(901, labels=("priority:low",), milestone="M6", parent=(900,),
                  door_read=door_reading(record=("none", "door:page"), door="page")),
            issue(902, labels=("priority:low",), milestone="M6", parent=(900,),
                  door_read=door_reading(record=("none", "programme"),
                                         exception="programme")),
            # A declared doorless row stands as its class.
            issue(903, labels=("priority:low",), milestone="M6", parent=(900,),
                  door_read=door_reading(record=("row", "shared-store"),
                                         exception="doorless")),
        ]
        flags, _plan = self.forms(board)
        self.assertEqual(flags, {})

    def test_an_undecided_row_is_the_map_checks_finding_not_this_axis(self):
        board = [
            issue(900, labels=("priority:high",), milestone="M6", parent=()),
            issue(901, labels=("priority:low",), milestone="M6", parent=(900,),
                  door_read=door_reading(record=("none", "door:page"), door="page")),
            issue(902, labels=("priority:low",), milestone="M6", parent=(900,),
                  door_read=door_reading(record=("row", "core-status"),
                                         undecided=True)),
        ]
        flags, _plan = self.forms(board)
        self.assertEqual(flags, {})

    def test_a_record_naming_an_undeclared_door_flags_without_a_family(self):
        board = [
            issue(950, labels=("priority:low",), milestone="M6", parent=(),
                  door_read=door_reading(record=("none", "door:router"),
                                         miss=("door", "router"))),
            issue(951, labels=("priority:low",), parent=(),
                  door_read=door_reading(record=("row", "core-status"),
                                         miss=("row", "core-status"))),
        ]
        flags, _plan = self.forms(board)
        # No family evidence is needed — the record itself
        # is the claim — and the miss outranks the bare
        # family on #951 (it also carries no milestone).
        self.assertEqual(flags, {950: FLAG_GROUPING_UNDECLARED_DOOR,
                                 951: FLAG_GROUPING_UNDECLARED_DOOR})

    def test_an_unread_map_judges_no_door_fact(self):
        # door_read None across the board: the family's
        # milestone half still judges; the door half is
        # silent, never on a guess.
        board = [
            issue(900, labels=("priority:high",), parent=()),
            issue(901, labels=("priority:low",), milestone="M6", parent=(900,)),
        ]
        flags, _plan = self.forms(board)
        self.assertEqual(flags, {900: FLAG_GROUPING_NO_MILESTONE})

    def test_a_row_record_on_a_map_without_a_codemap_flags_no_door(self):
        # The game tree's shape: routes stand, no code-map —
        # a row record cannot resolve there, and where its
        # family resolves doors outright, it flags.
        board = [
            issue(900, repo="ViraXVespa/WhatDwellsBelow",
                  labels=("priority:high",), milestone="M6", parent=()),
            issue(901, repo="ViraXVespa/WhatDwellsBelow",
                  labels=("priority:low",), milestone="M6", parent=(900,),
                  door_read=door_reading(record=("none", "door:page"), door="page")),
            issue(902, repo="ViraXVespa/WhatDwellsBelow",
                  labels=("priority:low",), milestone="M6", parent=(900,),
                  door_read=door_reading(record=("row", "hub-state"))),
        ]
        flags, _plan = self.forms(board)
        self.assertEqual(flags, {902: FLAG_GROUPING_NO_DOOR})


class AcceptanceBirthCheckTests(unittest.TestCase):
    """The filing axis — the Acceptance birth check (issue
    #1413): a filing past the grace window whose body
    carries no `## Acceptance` head, or an empty one, draws
    `filing-no-acceptance`; the head standing clears it;
    the flag rides the journal in the #1368 form and posts
    nowhere."""

    def test_a_filing_with_no_head_flags_past_grace(self):
        board = [issue(800, labels=("priority:low",), blocked_by=(),
                       body="## The ask\n\nA filing with no done-when.")]
        plan = reconcile_board(board, NOW)
        self.assertEqual([f.form for f in plan.flags],
                         [FLAG_FILING_NO_ACCEPTANCE])
        self.assertIn("no `## Acceptance` head", plan.flags[0].detail)
        self.assertEqual(plan.standing, [])

    def test_a_filing_inside_grace_is_in_flight_not_unfinished(self):
        board = [issue(801, labels=("priority:low",), blocked_by=(),
                       created_at=NOW - 3600.0,
                       body="## The ask\n\nFiled an hour ago, head to come.")]
        plan = reconcile_board(board, NOW)
        self.assertEqual(plan.flags, [])
        self.assertEqual([i.number for i in plan.standing], [801])

    def test_an_empty_head_flags_and_differs_from_an_absent_one(self):
        absent = reconcile_board(
            [issue(802, labels=("priority:low",), blocked_by=(),
                   body="## The ask\n\nNo head at all.")], NOW)
        empty = reconcile_board(
            [issue(802, labels=("priority:low",), blocked_by=(),
                   body=("## The ask\n\nStated.\n\n## Acceptance\n\n"
                         "## Provenance\n\nFiled by the desk."))], NOW)
        self.assertEqual([f.form for f in empty.flags],
                         [FLAG_FILING_NO_ACCEPTANCE])
        self.assertIn("stands in its body but carries no statement",
                      empty.flags[0].detail)
        # The failure's shape is the fingerprint's basis: an
        # absent head and an empty one are different states.
        self.assertNotEqual(absent.flags[0].fingerprint,
                            empty.flags[0].fingerprint)

    def test_the_head_reading_itself(self):
        self.assertIsNone(acceptance_head("## The ask\n\nNo head."))
        self.assertEqual(acceptance_head("## Acceptance\n\n"), "")
        self.assertEqual(
            acceptance_head("## Acceptance\n\nDone when the read "
                            "stands.\n\n## Next\n\nMore."),
            "Done when the read stands.")
        # A sub-heading is part of the head's own section.
        self.assertEqual(
            acceptance_head("## Acceptance\n\n### The bar\n\n"
                            "0.5s, read back."),
            "### The bar\n\n0.5s, read back.")

    def test_the_head_standing_clears_the_flag(self):
        board = [issue(803, labels=("priority:low",), blocked_by=(),
                       body="## The ask\n\nNo head yet.")]
        first = reconcile_board(board, NOW)
        self.assertEqual([f.form for f in first.flags],
                         [FLAG_FILING_NO_ACCEPTANCE])
        board[0].body += HEADED
        cured = reconcile_board(board, NOW + 60)
        self.assertEqual(cured.flags, [])
        self.assertEqual([i.number for i in cured.standing], [803])

    def test_a_head_in_a_comment_is_not_the_filing_standing_whole(self):
        # The head is read in the body alone: the filing act
        # is the body's act, and a comment-supplied head is a
        # cure recorded, not the filing itself.
        board = [issue(804, labels=("priority:low",), blocked_by=(),
                       body="## The ask\n\nNo head in the body.",
                       comments=("## Acceptance\n\nSupplied later.",))]
        plan = reconcile_board(board, NOW)
        self.assertEqual([f.form for f in plan.flags],
                         [FLAG_FILING_NO_ACCEPTANCE])

    def test_the_flag_stands_beside_a_label_link_flag(self):
        board = [issue(805, labels=("blocked",), blocked_by=(),
                       body="## The ask\n\nBlocked, unnamed, headless.")]
        plan = reconcile_board(board, NOW)
        self.assertEqual([f.form for f in plan.flags],
                         [FLAG_BLOCKED_UNNAMED, FLAG_FILING_NO_ACCEPTANCE])

    def test_the_reconcile_set_is_exempt_this_run(self):
        # The #1052 form with no head: the run's business is
        # the discharge; the filing axis judges on the next
        # read, once the label stands removed.
        board = [issue(806, labels=("blocked",), body="No head here.",
                       blocked_by=(BlockerRef(805, "closed"),))]
        first = reconcile_board(board, NOW)
        self.assertEqual([a.issue.number for a in first.reconcile], [806])
        self.assertEqual(first.flags, [])
        board[0].labels = ()
        second = reconcile_board(board, NOW + 60)
        self.assertEqual([f.form for f in second.flags],
                         [FLAG_FILING_NO_ACCEPTANCE])

    def test_the_flag_is_journal_carried_and_posts_nowhere(self):
        board = [issue(807, labels=("priority:low",), blocked_by=(),
                       body="## The ask\n\nNo head.")]
        hand = FixtureHand()
        plan = reconcile_board(board, NOW)
        lines = apply_plan(plan, hand)
        # The specimen face's comment count is unchanged:
        # the journal carries the flag, in the #1368 form.
        self.assertEqual(hand.comments, [])
        self.assertEqual(
            sum("carried by the journal" in ln for ln in lines), 1)
        self.assertTrue(any(FLAG_FILING_NO_ACCEPTANCE in ln for ln in lines))

    def test_a_run_that_journals_nothing_posts_the_filing_flag(self):
        board = [issue(808, labels=("priority:low",), blocked_by=(),
                       body="## The ask\n\nNo head.")]
        hand = FixtureHand()
        plan = reconcile_board(board, NOW)
        apply_plan(plan, hand, journal_forms=frozenset())
        self.assertEqual(len(hand.comments), 1)
        self.assertIn(FLAG_FILING_NO_ACCEPTANCE, hand.comments[0][2])


class DeclarationsTests(unittest.TestCase):
    """The declarations read (issues #1517, #1564): the
    filing axis reads the two declared records a face can
    carry — a filing's `Dependents:` declaration and an
    audit finding's `Disposition:` record — and flags the
    unwired block and the missing disposition. Both forms
    ride the journal in the #1368 form."""

    def test_the_declared_records_read_in_the_field_grammar(self):
        gap = issue(900, body="A gap.\n\nDependents: #901, #902" + HEADED,
                    blocked_by=())
        self.assertEqual(declared_dependents(gap), (901, 902))
        self.assertIsNone(declared_dependents(
            issue(903, body="No declaration." + HEADED, blocked_by=())))
        self.assertEqual(declared_dependents(
            issue(904, body="Dependents: none" + HEADED, blocked_by=())), ())
        finding = issue(905, labels=("audit",),
                        body="A finding.\n\nDisposition: acted — GR #999's "
                             "landing cured it." + HEADED,
                        blocked_by=())
        self.assertEqual(declared_disposition(finding), "acted")
        self.assertEqual(declared_disposition(
            issue(906, body="Disposition: filed as #907." + HEADED,
                  blocked_by=())), "")
        self.assertIsNone(declared_disposition(
            issue(907, body="No record." + HEADED, blocked_by=())))

    def test_an_unwired_declared_dependent_flags(self):
        board = [
            issue(900, labels=("priority:high",),
                  body="A gap found alongside staged work.\n\n"
                       "Dependents: #901" + HEADED,
                  blocked_by=()),
            issue(901, labels=("priority:low",), blocked_by=()),
        ]
        plan = reconcile_board(board, NOW)
        self.assertEqual([f.form for f in plan.flags],
                         [FLAG_DEPENDENTS_UNWIRED])
        self.assertEqual(plan.flags[0].issue.number, 900)
        self.assertIn("#901", plan.flags[0].detail)
        self.assertEqual([i.number for i in plan.standing], [901])

    def test_a_wired_declared_dependent_stands(self):
        board = [
            issue(900, labels=("priority:high",),
                  body="A gap.\n\nDependents: #901" + HEADED,
                  blocked_by=()),
            issue(901, labels=("blocked",),
                  blocked_by=(BlockerRef(900, "open"),)),
        ]
        plan = reconcile_board(board, NOW)
        self.assertEqual(plan.flags, [])
        self.assertEqual(sorted(i.number for i in plan.standing), [900, 901])

    def test_a_dependent_not_open_in_the_read_is_not_judged(self):
        board = [issue(900, labels=("priority:high",),
                       body="A gap.\n\nDependents: #901" + HEADED,
                       blocked_by=())]
        plan = reconcile_board(board, NOW)
        self.assertEqual(plan.flags, [])
        self.assertEqual([i.number for i in plan.standing], [900])

    def test_a_dependent_whose_links_were_not_read_is_skipped(self):
        board = [
            issue(900, labels=("priority:high",),
                  body="A gap.\n\nDependents: #901" + HEADED,
                  blocked_by=()),
            issue(901, labels=("priority:low",), blocked_by=None),
        ]
        plan = reconcile_board(board, NOW)
        self.assertEqual(plan.flags, [])

    def test_only_the_unwired_declared_dependents_flag(self):
        board = [
            issue(900, labels=("priority:high",),
                  body="A gap.\n\nDependents: #901, #902" + HEADED,
                  blocked_by=()),
            issue(901, labels=("blocked",),
                  blocked_by=(BlockerRef(900, "open"),)),
            issue(902, labels=("priority:low",), blocked_by=()),
        ]
        plan = reconcile_board(board, NOW)
        self.assertEqual([f.form for f in plan.flags],
                         [FLAG_DEPENDENTS_UNWIRED])
        self.assertIn("#902", plan.flags[0].detail)
        self.assertNotIn("#901", plan.flags[0].detail)

    def test_a_finding_with_no_disposition_flags_past_grace(self):
        board = [issue(910, labels=("audit", "priority:medium"),
                       body="## The finding\n\nA drift stands." + HEADED,
                       blocked_by=())]
        plan = reconcile_board(board, NOW)
        self.assertEqual([f.form for f in plan.flags],
                         [FLAG_FINDING_NO_DISPOSITION])
        self.assertIn("filed is not a disposition", plan.flags[0].detail)
        self.assertEqual(plan.standing, [])

    def test_a_finding_inside_grace_is_in_flight(self):
        board = [issue(911, labels=("audit",),
                       body="## The finding\n\nJust filed." + HEADED,
                       created_at=NOW - 3600.0, blocked_by=())]
        plan = reconcile_board(board, NOW)
        self.assertEqual(plan.flags, [])
        self.assertEqual([i.number for i in plan.standing], [911])

    def test_a_dispositioned_finding_stands_in_each_kind(self):
        for kind in ("acted", "deferred", "dead"):
            board = [issue(912, labels=("audit",),
                           body=(f"## The finding\n\nA drift.\n\n"
                                 f"Disposition: {kind} — its ground stated."
                                 + HEADED),
                           blocked_by=())]
            plan = reconcile_board(board, NOW)
            self.assertEqual(plan.flags, [], kind)
            self.assertEqual([i.number for i in plan.standing], [912], kind)

    def test_an_unkinded_disposition_flags_and_differs(self):
        absent = reconcile_board(
            [issue(913, labels=("audit",), body="## The finding\n\nA drift."
                   + HEADED, blocked_by=())], NOW)
        unkinded = reconcile_board(
            [issue(913, labels=("audit",),
                   body=("## The finding\n\nA drift.\n\n"
                         "Disposition: filed as #914, routing complete."
                         + HEADED),
                   blocked_by=())], NOW)
        self.assertEqual([f.form for f in unkinded.flags],
                         [FLAG_FINDING_NO_DISPOSITION])
        self.assertIn("names none of the disposition kinds",
                      unkinded.flags[0].detail)
        # The failure's shape is the fingerprint's basis.
        self.assertNotEqual(absent.flags[0].fingerprint,
                            unkinded.flags[0].fingerprint)

    def test_a_disposition_is_judged_only_on_audit_findings(self):
        board = [issue(915, labels=("priority:low",),
                       body="Ordinary work, no disposition owed." + HEADED,
                       blocked_by=())]
        plan = reconcile_board(board, NOW)
        self.assertEqual(plan.flags, [])
        self.assertEqual([i.number for i in plan.standing], [915])

    def test_the_declarations_forms_are_journal_carried(self):
        board = [
            issue(920, labels=("audit",),
                  body="## The finding\n\nA drift.\n\nDependents: #921"
                       + HEADED,
                  blocked_by=()),
            issue(921, labels=("priority:low",), blocked_by=()),
        ]
        hand = FixtureHand()
        plan = reconcile_board(board, NOW)
        self.assertEqual(sorted(f.form for f in plan.flags),
                         [FLAG_DEPENDENTS_UNWIRED,
                          FLAG_FINDING_NO_DISPOSITION])
        lines = apply_plan(plan, hand)
        self.assertEqual(hand.comments, [])
        self.assertEqual(
            sum("carried by the journal" in ln for ln in lines), 2)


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

    def test_assembly_carries_the_door_facts(self):
        gh = FixtureGitHub(now=NOW)
        gh.add_issue(IssueRecord(repo=R, number=720, title="member", state="open",
                                 created_at=NOW - DAY, milestone="M6",
                                 body="Row: none — door:page"))
        gh.add_issue(IssueRecord(repo=R, number=721, title="lone", state="open",
                                 created_at=NOW - DAY))
        readings = {(R, 720): door_reading(record=("none", "door:page"),
                                           door="page")}
        board = read_board(gh, lambda repo, n: (), [R],
                           door_of=lambda repo, rec: readings.get((repo, rec.number)))
        by_number = {i.number: i for i in board}
        self.assertEqual(by_number[720].door_read.door, "page")
        # A door read the callable does not make stands
        # unread for that issue — never a guessed empty.
        self.assertIsNone(by_number[721].door_read)
        # Without a door read at all, every door fact stands
        # unread and the door axis judges nowhere.
        board2 = read_board(gh, lambda repo, n: (), [R])
        self.assertTrue(all(i.door_read is None for i in board2))


if __name__ == "__main__":
    unittest.main()
