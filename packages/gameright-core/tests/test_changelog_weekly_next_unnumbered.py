"""Weekly derivation, the next part: the unnumbered subject
at the landing head (issue #2496).

The landing-head judgment claimed a carried number by
recomputation, but a subject the landing act would number
that still stood under its working name drew no judgment:
the form checks read its headers and the head passed
uncomposed, and the renames claim fires only when a removal
stands in the set, so a subject never renamed was silent.
The cure judges the whole subject set at a head containing
the base ref's tip — the base pool's standing working
entries and the change's own added entries, each once, in
the one ordering — and refuses each subject still standing
under its working name, naming the assignment the landing
planner computes for it. On every other head the working
name is the entry's lawful ride and no number is judged.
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


def _standing():
    return [entry(name, text) for name, text in STANDING]


class UnnumberedAtTheTipTests(unittest.TestCase):
    def test_the_changes_own_unnumbered_entry_is_refused(self):
        mine = entry("next-mine.md", PATCH)
        cs = changeset(
            touched=[mine],
            added_names={"next-mine.md"},
            base_pending=_standing(),
            pending=[*_standing(), mine],
            head_contains_base=True,
        )
        verdict = cl.check_changeset(cs)
        self.assertFalse(verdict.ok)
        self.assertTrue(
            any(
                p.startswith("next-mine.md:")
                and "0.3.1-mine.md" in p
                and "unnumbered" in p
                for p in verdict.problems
            ),
            verdict.problems,
        )

    def test_a_standing_pool_subject_left_unnumbered_is_refused(self):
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
        self.assertFalse(verdict.ok)
        # The change's own carried number is the recomputation's
        # (the pool subject counts first in filename order), so
        # the only refusal is the subject left unnumbered,
        # naming its own assignment.
        self.assertTrue(
            any(
                p.startswith("next-zebra.md:")
                and "0.3.2-zebra.md" in p
                and "unnumbered" in p
                for p in verdict.problems
            ),
            verdict.problems,
        )
        self.assertFalse(
            any(
                p.startswith("0.3.1-mine.md:")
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
