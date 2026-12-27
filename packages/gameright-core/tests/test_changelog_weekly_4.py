"""Weekly derivation, part 4: the landing step's two homes.

The branch step refuses under the weekly derivation, and the
merge act (``land_merged``) assigns the standing working
entries their counts on the merged tree (GR #2027). Split
from test_changelog_weekly_1 so each file stands under the
file cap.
"""
from changelogweeklykit import *  # noqa: F401,F403
import tempfile
import unittest
from pathlib import Path
from gameright.core import changelog as cl
from gameright.core import changelogland as land_mod
from changelogweeklykit import EPOCH, PATCH, STANDING, WEEK3, add_entry, changeset, check_against, entry, git, local_check, make_weekly_repo


class LandingTests(unittest.TestCase):
    def test_the_branch_step_refuses_under_weekly(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_weekly_repo(Path(tmp))
            git(root, "checkout", "-q", "-b", "feature")
            add_entry(root, "next-new-thing.md", PATCH, "change")
            with self.assertRaises(cl.EntryError) as caught:
                land_mod.land(root, "main", today=WEEK3)
            self.assertIn("--merged", str(caught.exception))

    def test_a_merged_working_entry_takes_the_weeks_next_count(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_weekly_repo(Path(tmp))
            git(root, "checkout", "-q", "-b", "feature")
            add_entry(root, "next-new-thing.md", PATCH, "change")
            git(root, "checkout", "-q", "main")
            git(root, "merge", "-q", "--no-ff", "feature",
                "-m", "merge feature")
            outcome = land_mod.land_merged(root, today=WEEK3)
            self.assertTrue(outcome.committed)
            step = outcome.plan.steps[0]
            self.assertEqual(step.kind, "assign")
            self.assertEqual(step.new_name, "0.3.1-new-thing.md")
            code, out = local_check(root)
            self.assertEqual(code, 0, out)

    def test_a_count_taken_by_an_earlier_landing_is_not_taken_twice(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_weekly_repo(Path(tmp))
            git(root, "checkout", "-q", "-b", "feature")
            add_entry(root, "next-mine.md", PATCH, "feature change")
            git(root, "checkout", "-q", "main")
            add_entry(root, "0.3.1-theirs.md", PATCH, "the landing ahead")
            git(root, "merge", "-q", "--no-ff", "feature",
                "-m", "merge feature")
            outcome = land_mod.land_merged(root, today=WEEK3)
            step = outcome.plan.steps[0]
            self.assertEqual(step.kind, "assign")
            self.assertEqual(step.new_name, "0.3.2-mine.md")
            code, out = local_check(root)
            self.assertEqual(code, 0, out)

    def test_two_merged_entries_take_counts_in_pool_order(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_weekly_repo(Path(tmp))
            git(root, "checkout", "-q", "-b", "one")
            add_entry(root, "next-one.md", PATCH, "the first change")
            git(root, "checkout", "-q", "main")
            git(root, "checkout", "-q", "-b", "two")
            add_entry(root, "next-two.md", PATCH, "the second change")
            git(root, "checkout", "-q", "main")
            git(root, "merge", "-q", "--no-ff", "one", "-m", "merge one")
            git(root, "merge", "-q", "--no-ff", "two", "-m", "merge two")
            outcome = land_mod.land_merged(root, today=WEEK3)
            self.assertTrue(outcome.committed)
            self.assertEqual(
                [step.new_name for step in outcome.plan.steps],
                ["0.3.1-one.md", "0.3.2-two.md"],
            )
            code, out = local_check(root)
            self.assertEqual(code, 0, out)

    def test_the_merge_act_with_nothing_standing_is_a_no_op(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_weekly_repo(Path(tmp))
            outcome = land_mod.land_merged(root, today=WEEK3)
            self.assertFalse(outcome.committed)
            self.assertEqual(outcome.plan.steps, [])

    def test_the_merge_act_dry_run_writes_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_weekly_repo(Path(tmp))
            git(root, "checkout", "-q", "-b", "feature")
            add_entry(root, "next-new-thing.md", PATCH, "change")
            git(root, "checkout", "-q", "main")
            git(root, "merge", "-q", "--no-ff", "feature",
                "-m", "merge feature")
            outcome = land_mod.land_merged(
                root, today=WEEK3, dry_run=True
            )
            self.assertFalse(outcome.committed)
            self.assertEqual(
                [step.new_name for step in outcome.plan.steps],
                ["0.3.1-new-thing.md"],
            )
            standing = root / "changelog" / "unreleased"
            self.assertTrue((standing / "next-new-thing.md").is_file())
            self.assertFalse((standing / "0.3.1-new-thing.md").exists())

    def test_two_entries_landing_together_chain_their_counts(self):
        plan = land_mod.plan_landing(
            cl.Version(0, 2, 0),
            [entry(name, text) for name, text in STANDING],
            [entry("next-one.md", PATCH), entry("next-two.md", PATCH)],
            mode="weekly", epoch=EPOCH, today=WEEK3,
        )
        self.assertEqual(plan.problems, [])
        self.assertEqual(
            [step.new_name for step in plan.steps],
            ["0.3.1-one.md", "0.3.2-two.md"],
        )

    def test_a_reset_entry_is_a_named_problem_in_the_plan(self):
        text = "bump: patch\nship: yes\nkind: fixed\nreset: 0.9.0\n\nA change.\n"
        plan = land_mod.plan_landing(
            cl.Version(0, 2, 0), [], [entry("next-restart.md", text)],
            mode="weekly", epoch=EPOCH, today=WEEK3,
        )
        self.assertEqual(plan.steps, [])
        self.assertTrue(any("no reset" in p for p in plan.problems))
