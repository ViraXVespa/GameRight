"""Weekly derivation, the next part: the unnumbered subject
at the landing head (DD #3131).

An unnumbered entry at a head containing the base ref's
tip is the expected state: the assignment stands at the
merge — the landing course runs the merge act on the
merged tree — so the head needs no number before it
merges, and the refusal that stood here (DD #3095
slice 1, when the landing head's own course performed
the assignment) is retired with the course it priced.
The judgment that stands is the recomputation: each
subject is judged against the number the merge act
will assign, recorded on the verdict as its
position-to-be, and a planner problem naming a subject
— an assignment the merge act itself would refuse —
still refuses at the head, in the planner's words. On
every other head the working name is the entry's lawful
ride and no number is judged.
"""
from changelogweeklykit import *  # noqa: F401,F403
import unittest
from gameright.core import changelog as cl
from gameright.core.changelog.landinghead import (
    _landing_head_unnumbered,
)


ZEBRA = (
    "bump: patch\nship: yes\nkind: fixed\n\n"
    "The zebra entry's own prose.\n"
)

RESET = (
    "bump: patch\nship: yes\nkind: fixed\nreset: 0.9.0\n\n"
    "A change.\n"
)


def _standing():
    return [entry(name, text) for name, text in STANDING]


class UnnumberedAtTheTipTests(unittest.TestCase):
    def test_the_changes_own_unnumbered_entry_is_the_expected_state(self):
        mine = entry("next-mine.md", PATCH)
        cs = changeset(
            touched=[mine],
            added_names={"next-mine.md"},
            base_pending=_standing(),
            pending=[*_standing(), mine],
            head_contains_base=True,
        )
        verdict = cl.check_changeset(cs)
        self.assertTrue(verdict.ok, verdict.problems)
        # Judged against the number the merge act will
        # assign: the position-to-be stands recorded.
        self.assertEqual(
            verdict.positions.get("next-mine.md"),
            cl.Version(0, 3, 1))

    def test_a_standing_pool_subject_left_unnumbered_is_judged(self):
        zebra = entry("next-zebra.md", ZEBRA)
        mine = entry("0.3.1-mine.md", PATCH)
        cs = changeset(
            touched=[mine],
            added_names={"0.3.1-mine.md"},
            base_pending=[*_standing(), zebra],
            pending=[*_standing(), zebra, mine],
            base_entry_texts={"next-zebra.md": ZEBRA},
            head_contains_base=True,
        )
        verdict = cl.check_changeset(cs)
        self.assertTrue(verdict.ok, verdict.problems)
        # The pool subject counts first in filename order,
        # so its position-to-be stands behind the change's
        # own carried number, and no problem names either.
        self.assertEqual(
            verdict.positions.get("next-zebra.md"),
            cl.Version(0, 3, 2))
        self.assertFalse(
            any(
                p.startswith("0.3.1-mine.md:")
                for p in verdict.problems
            ),
            verdict.problems,
        )

    def test_a_planner_problem_naming_a_subject_still_refuses(self):
        rogue = entry("next-rogue.md", RESET)
        mine = entry("next-mine.md", PATCH)
        cs = changeset(
            touched=[mine],
            added_names={"next-mine.md"},
            base_pending=[*_standing(), rogue],
            pending=[*_standing(), rogue, mine],
            base_entry_texts={"next-rogue.md": RESET},
            head_contains_base=True,
        )
        verdict = cl.check_changeset(cs)
        self.assertFalse(verdict.ok)
        # The planner's own words name the rogue subject —
        # an assignment the merge act itself would refuse —
        # while the clean subject takes its position-to-be
        # unrefused beside it.
        self.assertTrue(
            any(
                p.startswith("next-rogue.md:")
                and "reset" in p
                for p in verdict.problems
            ),
            verdict.problems,
        )
        self.assertFalse(
            any(
                p.startswith("next-mine.md:")
                for p in verdict.problems
            ),
            verdict.problems,
        )

    def test_a_composed_head_at_the_tip_is_claimed_whole(self):
        zebra = entry("next-zebra.md", ZEBRA)
        zebra_numbered = entry("0.3.2-zebra.md", ZEBRA)
        mine_numbered = entry("0.3.1-mine.md", PATCH)
        cs = changeset(
            touched=[zebra_numbered, mine_numbered],
            added_names={"0.3.2-zebra.md", "0.3.1-mine.md"},
            removed=[zebra],
            base_pending=[*_standing(), zebra],
            pending=[*_standing(), zebra_numbered, mine_numbered],
            base_entry_texts={"next-zebra.md": ZEBRA},
            pending_entry_texts={
                "0.3.2-zebra.md": ZEBRA,
                "0.3.1-mine.md": PATCH,
            },
            head_contains_base=True,
        )
        verdict = cl.check_changeset(cs)
        self.assertTrue(verdict.ok, verdict.problems)
        self.assertEqual(verdict.mode, "entry")

    def test_an_unnumbered_entry_short_of_the_tip_passes(self):
        mine = entry("next-mine.md", PATCH)
        cs = changeset(
            touched=[mine],
            added_names={"next-mine.md"},
            base_pending=_standing(),
            pending=[*_standing(), mine],
            head_contains_base=False,
        )
        verdict = cl.check_changeset(cs)
        self.assertTrue(verdict.ok, verdict.problems)
        self.assertEqual(verdict.mode, "entry")
        # Short of the tip no landing judgment stands at
        # all: no position-to-be is recorded for it here.
        self.assertNotIn("next-mine.md", verdict.positions)

    def test_the_shape_stands_down_without_an_epoch(self):
        mine = entry("next-mine.md", PATCH)
        cs = changeset(
            touched=[mine],
            added_names={"next-mine.md"},
            base_pending=_standing(),
            pending=[*_standing(), mine],
            head_contains_base=True,
            epoch=None,
        )
        self.assertIsNone(_landing_head_unnumbered(cs))


if __name__ == "__main__":
    unittest.main()
