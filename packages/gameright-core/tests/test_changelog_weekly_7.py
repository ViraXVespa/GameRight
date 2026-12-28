"""Weekly derivation, part 7: the landing-head pool renames.

GR #2325: the merge act numbers the whole pool on the landing
head's tree, so a work change landing there carries a standing
working entry's rename as a removal — and no standing form
claimed it, so the set fell to the invalid verdict before the
landing-head recomputation was reached (DD #3015's specimen).
``_removed_renames`` gains the landing-head claim, judged by
the same recomputation as GR #2306's entry shape, whose
subject set is the act's own — each working entry once, keyed
by working name, so a renamed standing entry is not counted
twice. The witnesses are gather-level, per the family's
witnessing rule, with the changeset seam carrying the claim's
two directions in miniature. The fixture mirrors part 6's:
the epoch twenty days before the run date, the run date in
week 3, the week's first count 0.3.1.
"""
from changelogweeklykit import *  # noqa: F401,F403
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path
from gameright.core import changelog as cl
from gameright.core import changelogland as land_mod
from changelogweeklykit import PATCH, STANDING, add_entry, changeset, check_against, dated, entry, git, make_weekly_repo


POOL = (
    "bump: patch\nship: yes\nkind: fixed\n\n"
    "The pool entry's own prose, unlike any other.\n"
)
MINE = (
    "bump: patch\nship: yes\nkind: fixed\n\n"
    "The change's own prose, distinct from the pool's.\n"
)


def make_pool_repo(root: Path, pool_name: str) -> Path:
    """Part 6's landing repo with one standing working entry
    in the pool beside the labelled standing chain."""
    epoch = date.today() - timedelta(days=20)
    root = make_weekly_repo(root, standing=[*STANDING, (pool_name, POOL)])
    (root / "changelog" / "epoch").write_text(
        f"epoch: {epoch.isoformat()}\n", encoding="utf-8"
    )
    git(root, "add", "-A")
    git(
        root, "commit", "-q", "--amend", "--no-edit",
        env=dated((epoch + timedelta(days=1)).isoformat()),
    )
    return root


def land_with_pool(root: Path) -> list[tuple[str, str]]:
    """The landing head's construction with a standing pool
    entry: the change rides in under its working name on a
    branch off main, a code path rides beside it, and the
    merge act runs on the branch's own tree, numbering the
    change's entry and the pool's together. Returns the act's
    steps as (old, new) pairs."""
    git(root, "checkout", "-q", "-b", "landing")
    (root / "code.py").write_text("x = 1\n", encoding="utf-8")
    add_entry(root, "next-mine.md", MINE, "the change")
    git(root, "add", "-A")
    git(root, "commit", "-q", "--amend", "--no-edit")
    outcome = land_mod.land_merged(root)
    assert outcome.committed, outcome.plan.problems
    return [(s.old_name, s.new_name) for s in outcome.plan.steps]


class LandingHeadPoolGatherTests(unittest.TestCase):
    def test_the_specimen_is_accepted_pool_slug_after(self):
        # The pool entry's slug sorts after the change's own,
        # and under the one ordering (GR #2129) the counts
        # follow the landings, not the slugs: the pool entry
        # landed before the change's own entry existed, so it
        # takes the week's first count and the change's own
        # entry the second — the act and the recomputation
        # computing the same steps is the acceptance.
        with tempfile.TemporaryDirectory() as tmp:
            root = make_pool_repo(Path(tmp), "next-pool.md")
            steps = land_with_pool(root)
            self.assertEqual(
                steps,
                [("next-pool.md", "0.3.1-pool.md"),
                 ("next-mine.md", "0.3.2-mine.md")],
            )
            verdict = check_against(root, "main")
            self.assertTrue(verdict.ok, verdict.problems)
            self.assertEqual(verdict.mode, "entry")

    def test_the_specimen_is_accepted_pool_slug_before(self):
        # DD #3015's own arrangement: the pool entry's slug
        # (3014) sorts before the change's own (3015), so the
        # recomputation's subject order meets the pool entry
        # first — the arrangement the double-count hid behind.
        with tempfile.TemporaryDirectory() as tmp:
            root = make_pool_repo(Path(tmp), "next-aaa-pool.md")
            steps = land_with_pool(root)
            self.assertEqual(
                steps,
                [("next-aaa-pool.md", "0.3.1-aaa-pool.md"),
                 ("next-mine.md", "0.3.2-mine.md")],
            )
            verdict = check_against(root, "main")
            self.assertTrue(verdict.ok, verdict.problems)
            self.assertEqual(verdict.mode, "entry")

    def test_an_overtaken_pool_rename_is_refused_with_the_expected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_pool_repo(Path(tmp), "next-aaa-pool.md")
            land_with_pool(root)
            # A landing slips in between: main takes the week's
            # first count, and the head is merged up over it —
            # the pool rename it carries is no longer the
            # recomputation's over the moved base.
            git(root, "checkout", "-q", "main")
            add_entry(root, "0.3.1-theirs.md", PATCH, "the landing ahead")
            git(root, "checkout", "-q", "landing")
            git(root, "merge", "-q", "main", "-m", "merge up")
            verdict = check_against(root, "main")
            self.assertFalse(verdict.ok)
            named = [
                p for p in verdict.problems
                if p.startswith("next-aaa-pool.md:")
            ]
            self.assertTrue(named, verdict.problems)
            self.assertIn("0.3.2-aaa-pool.md", named[0])
            self.assertIn("next-aaa-pool.md", named[0])
            self.assertIn("re-run the landing act", named[0])

    def test_a_hand_set_pool_number_at_the_landing_head_is_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_pool_repo(Path(tmp), "next-aaa-pool.md")
            git(root, "checkout", "-q", "-b", "landing")
            git(
                root, "mv",
                "changelog/unreleased/next-aaa-pool.md",
                "changelog/unreleased/0.3.7-aaa-pool.md",
            )
            (root / "code.py").write_text("x = 1\n", encoding="utf-8")
            add_entry(root, "next-mine.md", MINE, "the change")
            git(root, "add", "-A")
            git(root, "commit", "-q", "--amend", "--no-edit")
            verdict = check_against(root, "main")
            self.assertFalse(verdict.ok)
            named = [
                p for p in verdict.problems
                if p.startswith("next-aaa-pool.md:")
            ]
            self.assertTrue(named, verdict.problems)
            self.assertIn("assigns 0.3.1-aaa-pool.md", named[0])
            self.assertIn("0.3.7-aaa-pool.md", named[0])

    def test_a_bare_deletion_at_the_landing_head_is_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_pool_repo(Path(tmp), "next-aaa-pool.md")
            git(root, "checkout", "-q", "-b", "landing")
            git(root, "rm", "-q", "changelog/unreleased/next-aaa-pool.md")
            (root / "code.py").write_text("x = 1\n", encoding="utf-8")
            add_entry(root, "next-mine.md", MINE, "the change")
            git(root, "add", "-A")
            git(root, "commit", "-q", "--amend", "--no-edit")
            verdict = check_against(root, "main")
            self.assertFalse(verdict.ok)
            named = [
                p for p in verdict.problems
                if p.startswith("next-aaa-pool.md:")
            ]
            self.assertTrue(named, verdict.problems)
            self.assertIn("assigns 0.3.1-aaa-pool.md", named[0])
            self.assertIn("never its deletion", named[0])

    def test_a_bare_deletion_off_the_landing_head_keeps_the_invalid(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_pool_repo(Path(tmp), "next-aaa-pool.md")
            git(root, "checkout", "-q", "-b", "landing")
            git(root, "rm", "-q", "changelog/unreleased/next-aaa-pool.md")
            (root / "code.py").write_text("x = 1\n", encoding="utf-8")
            add_entry(root, "next-mine.md", MINE, "the change")
            git(root, "add", "-A")
            git(root, "commit", "-q", "--amend", "--no-edit")
            # The base moves after the branch point: the head no
            # longer contains the base tip, so the landing-head
            # claim stands down and the standing invalid speaks.
            git(root, "checkout", "-q", "main")
            add_entry(root, "0.2.2-d.md", PATCH, "a standing landing")
            git(root, "checkout", "-q", "landing")
            verdict = check_against(root, "main")
            self.assertFalse(verdict.ok)
            self.assertEqual(verdict.mode, "invalid")
            self.assertIn(
                "entries were deleted but CHANGELOG.md did not "
                "change — that is neither a change nor a release",
                verdict.problems,
            )

    def test_a_pool_rename_with_moved_bytes_is_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_pool_repo(Path(tmp), "next-aaa-pool.md")
            git(root, "checkout", "-q", "-b", "landing")
            git(
                root, "mv",
                "changelog/unreleased/next-aaa-pool.md",
                "changelog/unreleased/0.3.1-aaa-pool.md",
            )
            edited = POOL.replace("unlike any other", "edited in flight")
            (root / "changelog" / "unreleased" / "0.3.1-aaa-pool.md").write_text(
                edited, encoding="utf-8", newline="\n"
            )
            (root / "code.py").write_text("x = 1\n", encoding="utf-8")
            add_entry(root, "next-mine.md", MINE, "the change")
            git(root, "add", "-A")
            git(root, "commit", "-q", "--amend", "--no-edit")
            verdict = check_against(root, "main")
            self.assertFalse(verdict.ok)
            named = [
                p for p in verdict.problems
                if p.startswith("next-aaa-pool.md:")
            ]
            self.assertTrue(named, verdict.problems)
            self.assertIn(
                "its contents changed under the rename to "
                "0.3.1-aaa-pool.md",
                named[0],
            )

    def test_an_assignment_only_set_keeps_the_assignment_verdict(self):
        # The claim never pre-empts the pool assignment: a set
        # carrying only the standing pool's rename, at a head
        # containing the base tip, is judged by the assignment
        # verdict whole, as it stood.
        with tempfile.TemporaryDirectory() as tmp:
            root = make_pool_repo(Path(tmp), "next-aaa-pool.md")
            git(root, "checkout", "-q", "-b", "assignment")
            git(
                root, "mv",
                "changelog/unreleased/next-aaa-pool.md",
                "changelog/unreleased/0.3.1-aaa-pool.md",
            )
            git(root, "commit", "-q", "-m", "the pool assignment")
            verdict = check_against(root, "main")
            self.assertTrue(verdict.ok, verdict.problems)
            self.assertEqual(verdict.mode, "assignment")
            self.assertEqual(verdict.assigned, 1)


class LandingHeadPoolUnitTests(unittest.TestCase):
    """The claim at the changeset seam, the kit's fixed epoch
    and week: the seam's hand-built changeset gathers no
    landing indices, so every subject stands undatable and
    the one ordering reads as filename order here — the
    change's own entry takes 0.3.1, the pool's standing
    entry 0.3.2. (GR #2129's next part carries the seam
    with the indices gathered, where the orders diverge.)"""

    def standing(self) -> list[cl.Entry]:
        return [entry(name, text) for name, text in STANDING]

    def specimen(self, target_name: str) -> cl.ChangeSet:
        pool = entry("next-pool.md", POOL)
        mine = entry("0.3.1-mine.md", MINE)
        target = entry(target_name, POOL)
        return changeset(
            touched=[mine, target],
            added_names={"0.3.1-mine.md", target_name},
            removed=[pool],
            base_pending=[*self.standing(), pool],
            pending=[*self.standing(), mine, target],
            base_entry_texts={"next-pool.md": POOL},
            pending_entry_texts={
                target_name: POOL, "0.3.1-mine.md": MINE,
            },
            head_contains_base=True,
        )

    def test_the_claimed_pool_rename_is_accepted(self):
        verdict = cl.check_changeset(self.specimen("0.3.2-pool.md"))
        self.assertTrue(verdict.ok, verdict.problems)
        self.assertEqual(verdict.mode, "entry")

    def test_a_hand_carried_pool_rename_is_refused_with_the_expected(self):
        verdict = cl.check_changeset(self.specimen("0.3.7-pool.md"))
        self.assertFalse(verdict.ok)
        named = [
            p for p in verdict.problems
            if p.startswith("next-pool.md:")
        ]
        self.assertTrue(named, verdict.problems)
        self.assertIn("assigns 0.3.2-pool.md", named[0])
        self.assertIn("0.3.7-pool.md", named[0])


if __name__ == "__main__":
    unittest.main()
