from changeloglandingkit import *  # noqa: F401,F403
import tempfile
import unittest
from pathlib import Path
from gameright.core import changelog as cl
from changeloglandingkit import add_entry, check_against, git, make_git_repo


class PoolAssignment_part2:
    def test_assignment_over_a_kindless_pool_through_the_gather(self):
        """Issue #861: a pool written before the kind: header existed
        (issue #850) drops out of the new tree's parsed pool, and with
        it out of the gather's parsed accounting. The assignment judge
        reads the diff's raw pairs and the files' raw bytes, so the
        planner's true assignment over such a pool still certifies —
        driven here through gather_changeset itself, on both the
        --range and --diff inputs, not a hand-built ChangeSet."""
        kindless_patch = "bump: patch\nship: yes\n\nA small fix.\n"
        kindless_minor = "bump: minor\nship: yes\n\nA new thing.\n"
        with tempfile.TemporaryDirectory() as tmp:
            root = make_git_repo(Path(tmp), mode="mode: labelled\n")
            add_entry(root, "next-a.md", kindless_patch, "merged without its step")
            add_entry(root, "next-b.md", kindless_minor, "merged without its step")
            git(root, "checkout", "-q", "-b", "assign")
            git(root, "mv", "changelog/unreleased/next-a.md",
                "changelog/unreleased/0.1.1-a.md")
            git(root, "mv", "changelog/unreleased/next-b.md",
                "changelog/unreleased/0.2.0-b.md")
            git(root, "commit", "-qm", "pool assignment")
            verdict = check_against(root, "main")
            self.assertTrue(verdict.ok, verdict.problems)
            self.assertEqual(verdict.mode, "assignment")
            self.assertEqual(verdict.assigned, 2)
            diff_text = git(
                root, "diff", "--name-status", "main...HEAD"
            )
            cs = cl.gather_changeset(root, diff_text=diff_text, base_ref="main")
            verdict = cl.check_changeset(cs)
            self.assertTrue(verdict.ok, verdict.problems)
            self.assertEqual(verdict.mode, "assignment")
            self.assertEqual(verdict.assigned, 2)


if __name__ == "__main__":
    unittest.main()
