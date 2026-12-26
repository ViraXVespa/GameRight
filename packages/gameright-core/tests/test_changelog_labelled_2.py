from changeloglabelledkit import *  # noqa: F401,F403
import io
import tempfile
import unittest
from pathlib import Path
from gameright.core import changelogland as land_mod
from gameright.core import cli
from changeloglabelledkit import PATCH, PATCH_INTERNAL, add_entry, check_against, git, local_check, make_labelled_repo


class LandTests(unittest.TestCase):
    def test_working_entry_is_assigned_and_renamed(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_labelled_repo(Path(tmp))
            git(root, "checkout", "-q", "-b", "feature")
            add_entry(root, "next-new-thing.md", PATCH, "change")
            before = (
                root / "changelog" / "unreleased" / "next-new-thing.md"
            ).read_bytes()
            outcome = land_mod.land(root, "main")
            self.assertTrue(outcome.committed)
            self.assertEqual(len(outcome.plan.steps), 1)
            step = outcome.plan.steps[0]
            self.assertEqual(step.kind, "assign")
            self.assertEqual(step.new_name, "0.3.1-new-thing.md")
            after = (
                root / "changelog" / "unreleased" / "0.3.1-new-thing.md"
            ).read_bytes()
            self.assertEqual(before, after)
            verdict = check_against(root, "main")
            self.assertTrue(verdict.ok, verdict.problems)

    def test_a_provisional_label_is_assigned_not_corrected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_labelled_repo(Path(tmp))
            git(root, "checkout", "-q", "-b", "feature")
            add_entry(root, "0.3.1-mine.md", PATCH, "feature change")
            before = (
                root / "changelog" / "unreleased" / "0.3.1-mine.md"
            ).read_bytes()
            git(root, "checkout", "-q", "main")
            add_entry(root, "0.3.1-theirs.md", PATCH, "the landing ahead")
            git(root, "checkout", "-q", "feature")
            outcome = land_mod.land(root, "main")
            self.assertEqual(len(outcome.plan.steps), 1)
            step = outcome.plan.steps[0]
            # The label was provisional — treated as unassigned —
            # so the rename is the assignment itself, never a
            # correction of a claim the author never made.
            self.assertEqual(step.kind, "assign")
            self.assertEqual(step.new_name, "0.3.2-mine.md")
            after = (
                root / "changelog" / "unreleased" / "0.3.2-mine.md"
            ).read_bytes()
            self.assertEqual(before, after)
            verdict = check_against(root, "main")
            self.assertTrue(verdict.ok, verdict.problems)

    def test_an_entry_already_at_its_assigned_label_stands(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_labelled_repo(Path(tmp))
            git(root, "checkout", "-q", "-b", "feature")
            add_entry(root, "0.3.1-mine.md", PATCH, "change")
            outcome = land_mod.land(root, "main")
            self.assertEqual(outcome.plan.steps, [])
            self.assertEqual(outcome.plan.standing, 1)
            self.assertFalse(outcome.committed)

    def test_concurrent_provisional_labels_land_in_either_order(self):
        # The acceptance fixture in the labelled form: two entries
        # authored concurrently under the same provisional label;
        # both land, in either order; the chain comes out strictly
        # sequential with no rename cycle and no hand-carried
        # renumber — the second landing's step assigns the next
        # label mechanically.
        for first, second in (("alpha", "beta"), ("beta", "alpha")):
            with tempfile.TemporaryDirectory() as tmp:
                root = make_labelled_repo(Path(tmp))
                git(root, "branch", "one")
                git(root, "branch", "two")
                git(root, "checkout", "-q", "one")
                add_entry(root, "0.3.1-alpha.md", PATCH, "alpha change")
                git(root, "checkout", "-q", "two")
                add_entry(root, "0.3.1-beta.md", PATCH_INTERNAL, "beta change")
                git(root, "checkout", "-q", "main")
                order = ["one", "two"] if first == "alpha" else ["two", "one"]
                for branch in order:
                    git(root, "checkout", "-q", branch)
                    land_mod.land(root, "main")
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
                    names[-2:],
                    [f"0.3.1-{first}.md", f"0.3.2-{second}.md"],
                    (first, names),
                )
                code, out = local_check(root)
                self.assertEqual(code, 0, out)


class HandlerTests(unittest.TestCase):
    def test_land_via_cli_assigns_and_reports(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_labelled_repo(Path(tmp))
            git(root, "checkout", "-q", "-b", "feature")
            add_entry(root, "0.3.1-mine.md", PATCH, "change")
            git(root, "checkout", "-q", "main")
            add_entry(root, "0.3.1-theirs.md", PATCH, "the landing ahead")
            git(root, "checkout", "-q", "feature")
            stream = io.StringIO()
            code = cli.main(
                [
                    "doc", "changelog", "land",
                    "--root", str(root), "--base-ref", "main",
                ],
                stream=stream,
            )
            out = stream.getvalue()
            self.assertEqual(code, 0, out)
            self.assertIn("assign: 0.3.1-mine.md -> 0.3.2-mine.md", out)
            self.assertIn("assigned=1", out)
            self.assertTrue(
                (root / "changelog" / "unreleased" / "0.3.2-mine.md").exists()
            )

    def test_check_via_cli_prints_the_provisional_position(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_labelled_repo(Path(tmp))
            git(root, "checkout", "-q", "-b", "feature")
            add_entry(root, "0.3.1-mine.md", PATCH, "change")
            stream = io.StringIO()
            code = cli.main(
                [
                    "doc", "changelog", "check",
                    "--root", str(root),
                    "--range", "main...HEAD", "--base-ref", "main",
                ],
                stream=stream,
            )
            out = stream.getvalue()
            self.assertEqual(code, 0, out)
            self.assertIn("provisional label", out)
            self.assertIn("position-to-be, 0.3.1", out)


if __name__ == "__main__":
    unittest.main()
