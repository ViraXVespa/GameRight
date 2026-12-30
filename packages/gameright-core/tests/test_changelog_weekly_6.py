"""Weekly derivation, part 6: the landing-head assignment.

GR #2306: at the landing head — a head containing the base
ref's tip, where the merge act performed the assignment on the
head's own tree — a carried weekly label is judged by
recomputation over the base chain. The witnesses are
gather-level, per the family's witnessing rule: a real git
repo, the shape landed on a branch, the verdict read from
``gather_changeset`` + ``check_changeset`` over the branch
diff (the kit's ``check_against``). The fixture's epoch is
declared relative to the run date — twenty days before it, so
the run date always stands in week 3 with no week-3 count
standing — and the expected label is always 0.3.1.
DD #3095 slice 1 added the head's other half — a subject
the act would number that still stands under its working
name at that head — as a refusal naming the recomputation's
assignment; DD #3131 re-points it: the assignment stands at
the merge, so the working entry at that head is the
expected state, judged against the recomputation's
assignment as its position-to-be — the working-entry
witness below, and the changeset-level witnesses in the
family's next file.
"""
from changelogweeklykit import *  # noqa: F401,F403
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path
from gameright.core import changelog as cl
from gameright.core import changelogland as land_mod
from changelogweeklykit import PATCH, STANDING, add_entry, changeset, check_against, dated, entry, git, make_weekly_repo


def make_landing_repo(root: Path) -> Path:
    """A weekly repo whose epoch stands twenty days before the
    run date: the standing pool in weeks 1–2, the run date in
    week 3, the base commit dated inside week 1."""
    epoch = date.today() - timedelta(days=20)
    root = make_weekly_repo(root)
    (root / "changelog" / "epoch").write_text(
        f"epoch: {epoch.isoformat()}\n", encoding="utf-8"
    )
    git(root, "add", "-A")
    git(
        root, "commit", "-q", "--amend", "--no-edit",
        env=dated((epoch + timedelta(days=1)).isoformat()),
    )
    return root


def land_on_branch(root: Path, slug: str = "mine") -> str:
    """The landing head's construction: the change rides in
    under its working name on a branch off main, and the merge
    act runs on the branch's own tree — the head contains the
    base tip and carries the act's assignment. Returns the
    assigned name."""
    git(root, "checkout", "-q", "-b", "landing")
    add_entry(root, f"next-{slug}.md", PATCH, "the change")
    outcome = land_mod.land_merged(root)
    assert outcome.committed, outcome.plan.problems
    return outcome.plan.steps[0].new_name


class LandingHeadGatherTests(unittest.TestCase):
    def test_the_landing_head_assignment_is_accepted(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_landing_repo(Path(tmp))
            assigned = land_on_branch(root)
            self.assertEqual(assigned, "0.3.1-mine.md")
            verdict = check_against(root, "main")
            self.assertTrue(verdict.ok, verdict.problems)
            self.assertEqual(verdict.positions, {})

    def test_the_same_label_is_refused_after_a_landing_slips_in(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_landing_repo(Path(tmp))
            land_on_branch(root)
            # A landing slips in between: main takes the week's
            # first count, and the head is merged up over it —
            # at the serializing point again, but the carried
            # label is no longer the recomputation's.
            git(root, "checkout", "-q", "main")
            add_entry(root, "0.3.1-theirs.md", PATCH, "the landing ahead")
            git(root, "checkout", "-q", "landing")
            git(root, "merge", "-q", "main", "-m", "merge up")
            verdict = check_against(root, "main")
            self.assertFalse(verdict.ok)
            named = [p for p in verdict.problems if "0.3.1-mine.md" in p]
            self.assertTrue(named, verdict.problems)
            # The refusal names the expected assignment and the
            # cure: the working name, the act re-run.
            self.assertIn("0.3.2-mine.md", named[0])
            self.assertIn("next-mine.md", named[0])

    def test_a_hand_set_label_at_the_landing_head_is_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_landing_repo(Path(tmp))
            git(root, "checkout", "-q", "-b", "landing")
            add_entry(root, "0.3.7-mine.md", PATCH, "the change")
            verdict = check_against(root, "main")
            self.assertFalse(verdict.ok)
            named = [p for p in verdict.problems if "0.3.7-mine.md" in p]
            self.assertTrue(named, verdict.problems)
            self.assertIn("0.3.1-mine.md", named[0])

    def test_a_carried_label_off_the_landing_head_keeps_the_form_refusal(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_landing_repo(Path(tmp))
            git(root, "checkout", "-q", "-b", "landing")
            add_entry(root, "0.3.1-mine.md", PATCH, "the change")
            # The base moves after the branch point: the head no
            # longer contains the base tip, so even the number
            # the old base would have assigned is refused as a
            # form problem, in the standing words.
            git(root, "checkout", "-q", "main")
            add_entry(root, "0.2.2-d.md", PATCH, "a standing landing")
            git(root, "checkout", "-q", "landing")
            verdict = check_against(root, "main")
            self.assertFalse(verdict.ok)
            named = [p for p in verdict.problems if "0.3.1-mine.md" in p]
            self.assertTrue(named, verdict.problems)
            self.assertIn("allocation made in-branch", named[0])
            self.assertIn("next-mine.md", named[0])

    def test_a_working_entry_at_the_landing_head_is_the_expected_state(self):
        # DD #3131's form: the assignment stands at the
        # merge, so a subject still standing under its
        # working name at a head containing the tip is
        # the expected state — judged against the number
        # the merge act will assign, recorded as its
        # position-to-be. (DD #3095's refusal of this
        # shape priced the head's own course performing
        # the assignment, and retired with that course.)
        with tempfile.TemporaryDirectory() as tmp:
            root = make_landing_repo(Path(tmp))
            git(root, "checkout", "-q", "-b", "landing")
            add_entry(root, "next-mine.md", PATCH, "the change")
            verdict = check_against(root, "main")
            self.assertTrue(verdict.ok, verdict.problems)
            self.assertEqual(
                verdict.positions.get("next-mine.md"),
                cl.Version(0, 3, 1))


class LandingHeadUnitTests(unittest.TestCase):
    """The same shape at the changeset seam, the kit's fixed
    epoch and week: the recomputation over the standing chain
    assigns 0.3.1."""

    def standing(self) -> list[cl.Entry]:
        return [entry(name, text) for name, text in STANDING]

    def test_the_recomputed_label_is_accepted(self):
        new = entry("0.3.1-mine.md", PATCH)
        cs = changeset(
            touched=[new], added_names={"0.3.1-mine.md"},
            base_pending=self.standing(),
            pending=[*self.standing(), new],
            head_contains_base=True,
        )
        verdict = cl.check_changeset(cs)
        self.assertTrue(verdict.ok, verdict.problems)

    def test_an_overtaken_label_is_refused_with_the_expected_named(self):
        new = entry("0.3.2-mine.md", PATCH)
        cs = changeset(
            touched=[new], added_names={"0.3.2-mine.md"},
            base_pending=self.standing(),
            pending=[*self.standing(), new],
            head_contains_base=True,
        )
        verdict = cl.check_changeset(cs)
        self.assertFalse(verdict.ok)
        named = [p for p in verdict.problems if "0.3.2-mine.md" in p]
        self.assertTrue(named, verdict.problems)
        self.assertIn("0.3.1-mine.md", named[0])


if __name__ == "__main__":
    unittest.main()
