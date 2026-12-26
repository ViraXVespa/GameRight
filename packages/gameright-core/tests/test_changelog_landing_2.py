from changeloglandingkit import *  # noqa: F401,F403
import tempfile
import unittest
from pathlib import Path
from gameright.core import changelog as cl
from gameright.core import changelogland as land_mod
from changeloglandingkit import PATCH, PATCH_SHIP, add_entry, check_against, git, make_git_repo


class LandTests(unittest.TestCase):
    def test_concurrent_working_entries_land_in_either_order(self):
        # The acceptance fixture: two entries authored concurrently
        # under versionless names; both land, in either order; the
        # chain comes out strictly sequential with no rename cycle,
        # no red check, no manual step.
        for first, second in (("alpha", "beta"), ("beta", "alpha")):
            with tempfile.TemporaryDirectory() as tmp:
                root = make_git_repo(Path(tmp))
                git(root, "branch", "one")
                git(root, "branch", "two")
                git(root, "checkout", "-q", "one")
                add_entry(root, "next-alpha.md", PATCH_SHIP, "alpha change")
                git(root, "checkout", "-q", "two")
                add_entry(root, "next-beta.md", PATCH, "beta change")
                git(root, "checkout", "-q", "main")
                order = ["one", "two"] if first == "alpha" else ["two", "one"]
                for index, branch in enumerate(order):
                    git(root, "checkout", "-q", branch)
                    outcome = land_mod.land(root, "main")
                    self.assertTrue(outcome.committed)
                    self.assertEqual(len(outcome.plan.steps), 1)
                    verdict = check_against(root, "main")
                    self.assertTrue(verdict.ok, verdict.problems)
                    git(root, "checkout", "-q", "main")
                    git(root, "merge", "-q", "--no-ff", "-m", f"land {branch}", branch)
                names = sorted(
                    path.name
                    for path in (root / "changelog" / "unreleased").iterdir()
                    if path.suffix == ".md"
                )
                self.assertEqual(
                    names, [f"0.1.1-{first}.md", f"0.1.2-{second}.md"], (first, names)
                )
                entries, problems = cl.load_entries(root / "changelog" / "unreleased")
                self.assertEqual(problems, [])
                self.assertEqual(
                    cl.derive_version(cl.Version(0, 1, 0), entries, "sequential"),
                    cl.Version(0, 1, 2),
                )

    def test_claimed_name_taken_is_corrected_byte_identically(self):
        # The transitional fixture: an in-flight entry whose label
        # is taken by a landing ahead of it; the landing step
        # renames it mechanically and the entry's bytes do not move.
        with tempfile.TemporaryDirectory() as tmp:
            root = make_git_repo(Path(tmp))
            git(root, "checkout", "-q", "-b", "feature")
            add_entry(root, "0.1.1-x.md", PATCH_SHIP, "feature change")
            before = (root / "changelog" / "unreleased" / "0.1.1-x.md").read_bytes()
            git(root, "checkout", "-q", "main")
            add_entry(root, "0.1.1-y.md", PATCH, "the landing ahead")
            git(root, "checkout", "-q", "feature")
            outcome = land_mod.land(root, "main")
            self.assertEqual(len(outcome.plan.steps), 1)
            step = outcome.plan.steps[0]
            self.assertEqual(step.kind, "correct")
            self.assertEqual(step.new_name, "0.1.2-x.md")
            after = (root / "changelog" / "unreleased" / "0.1.2-x.md").read_bytes()
            self.assertEqual(before, after)
            verdict = check_against(root, "main")
            self.assertTrue(verdict.ok, verdict.problems)

    def test_land_is_idempotent_and_dry_run_writes_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_git_repo(Path(tmp))
            git(root, "checkout", "-q", "-b", "feature")
            add_entry(root, "next-a.md", PATCH, "change")
            head_before = git(root, "rev-parse", "HEAD").strip()
            outcome = land_mod.land(root, "main", dry_run=True)
            self.assertEqual(len(outcome.plan.steps), 1)
            self.assertFalse(outcome.committed)
            self.assertEqual(git(root, "rev-parse", "HEAD").strip(), head_before)
            self.assertTrue((root / "changelog" / "unreleased" / "next-a.md").exists())
            outcome = land_mod.land(root, "main")
            self.assertTrue(outcome.committed)
            head_landed = git(root, "rev-parse", "HEAD").strip()
            self.assertNotEqual(head_landed, head_before)
            outcome = land_mod.land(root, "main")
            self.assertEqual(outcome.plan.steps, [])
            self.assertEqual(git(root, "rev-parse", "HEAD").strip(), head_landed)

    def test_land_refuses_a_pooled_repo(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_git_repo(Path(tmp), mode="mode: pooled\n")
            with self.assertRaises(cl.EntryError) as caught:
                land_mod.land(root, "main")
            self.assertIn("pooled", str(caught.exception))

    def test_land_refuses_a_dirty_tree(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_git_repo(Path(tmp))
            git(root, "checkout", "-q", "-b", "feature")
            add_entry(root, "next-a.md", PATCH, "change")
            (root / "notes.txt").write_text("uncommitted\n", encoding="utf-8")
            with self.assertRaises(cl.EntryError) as caught:
                land_mod.land(root, "main")
            self.assertIn("clean checkout", str(caught.exception))

    def test_land_refuses_an_unreadable_base_ref(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_git_repo(Path(tmp))
            with self.assertRaises(cl.EntryError):
                land_mod.land(root, "origin/nope")
