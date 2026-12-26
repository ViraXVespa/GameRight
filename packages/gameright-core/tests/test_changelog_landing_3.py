from changeloglandingkit import *  # noqa: F401,F403
import io
import tempfile
import unittest
from pathlib import Path
from gameright.core import changelog as cl
from gameright.core import cli
from changeloglandingkit import MINOR, PATCH, add_entry, changeset, check_against, entry, git, make_git_repo
from test_changelog_landing_4 import PoolAssignment_part2  # noqa: F401


class PoolAssignmentTests(unittest.TestCase, PoolAssignment_part2):
    """The pool assignment (issue #857): entries merged under their
    working names — their landing steps skipped — are numbered
    afterwards by an assignment-only change set, judged against the
    planner's recomputation over the base chain."""

    PRIOR = "0.24.3-prior.md"
    ALPHA = "next-alpha.md"
    BETA = "next-beta.md"
    ALPHA_NEW = "0.24.4-alpha.md"
    BETA_NEW = "0.25.0-beta.md"

    def _assignment(self, **overrides) -> cl.ChangeSet:
        """The true assignment over a labelled base pool standing at
        0.24.3: a labelled prior entry (untouched), and two working
        entries the planner numbers 0.24.4 (patch) and 0.25.0
        (minor), folding in filename order."""
        prior = entry(self.PRIOR, PATCH)
        alpha = entry(self.ALPHA, PATCH)
        beta = entry(self.BETA, MINOR)
        alpha_new = entry(self.ALPHA_NEW, PATCH)
        beta_new = entry(self.BETA_NEW, MINOR)
        rel = cl.UNRELEASED_REL
        cs = changeset(
            base=cl.Version(0, 24, 3),
            base_versions=[cl.Version(0, 24, 3)],
            derivation="labelled",
            base_ref="origin/main",
            base_pending=[prior, alpha, beta],
            base_entry_names={self.PRIOR, self.ALPHA, self.BETA},
            removed=[alpha, beta],
            touched=[alpha_new, beta_new],
            added_names={self.ALPHA_NEW, self.BETA_NEW},
            pending=[prior, alpha_new, beta_new],
            entry_pairs=[
                ("D", f"{rel}/{self.ALPHA}"),
                ("A", f"{rel}/{self.ALPHA_NEW}"),
                ("D", f"{rel}/{self.BETA}"),
                ("A", f"{rel}/{self.BETA_NEW}"),
            ],
            base_entry_texts={self.ALPHA: PATCH, self.BETA: MINOR},
            pending_entry_texts={self.ALPHA_NEW: PATCH, self.BETA_NEW: MINOR},
        )
        for key, value in overrides.items():
            setattr(cs, key, value)
        return cs

    def test_the_planners_assignment_passes(self):
        verdict = cl.check_changeset(self._assignment())
        self.assertTrue(verdict.ok, verdict.problems)
        self.assertEqual(verdict.mode, "assignment")
        self.assertEqual(verdict.assigned, 2)
        self.assertEqual(verdict.version, cl.Version(0, 25, 0))

    def test_the_assignment_passes_in_sequential_mode_too(self):
        verdict = cl.check_changeset(self._assignment(derivation="sequential"))
        self.assertTrue(verdict.ok, verdict.problems)
        self.assertEqual(verdict.mode, "assignment")

    def test_a_wrong_number_is_refused(self):
        wrong = entry("0.24.9-alpha.md", PATCH)
        rel = cl.UNRELEASED_REL
        verdict = cl.check_changeset(
            self._assignment(
                touched=[wrong, entry(self.BETA_NEW, MINOR)],
                added_names={"0.24.9-alpha.md", self.BETA_NEW},
                entry_pairs=[
                    ("D", f"{rel}/{self.ALPHA}"),
                    ("A", f"{rel}/0.24.9-alpha.md"),
                    ("D", f"{rel}/{self.BETA}"),
                    ("A", f"{rel}/{self.BETA_NEW}"),
                ],
                pending_entry_texts={"0.24.9-alpha.md": PATCH, self.BETA_NEW: MINOR},
            )
        )
        self.assertFalse(verdict.ok)
        self.assertEqual(verdict.mode, "assignment")
        self.assertTrue(
            any(self.ALPHA_NEW in p for p in verdict.problems), verdict.problems
        )

    def test_an_edited_entry_is_refused(self):
        edited = PATCH.replace("A small fix.", "A small fix, retouched.")
        verdict = cl.check_changeset(
            self._assignment(
                pending_entry_texts={self.ALPHA_NEW: edited, self.BETA_NEW: MINOR}
            )
        )
        self.assertFalse(verdict.ok)
        self.assertTrue(
            any("contents changed under the rename" in p for p in verdict.problems),
            verdict.problems,
        )

    def test_an_extra_file_is_not_the_shape(self):
        verdict = cl.check_changeset(
            self._assignment(other_paths=["tools/some_tool.py"])
        )
        self.assertFalse(verdict.ok)
        self.assertEqual(verdict.mode, "invalid")
        self.assertTrue(
            any("neither a change nor a release" in p for p in verdict.problems),
            verdict.problems,
        )

    def test_a_partial_assignment_is_refused(self):
        # Only alpha renamed; beta still stands under its working
        # name. The planner numbers the whole pool, so the verdict
        # names the rename the change omits.
        alpha_new = entry(self.ALPHA_NEW, PATCH)
        beta = entry(self.BETA, MINOR)
        rel = cl.UNRELEASED_REL
        verdict = cl.check_changeset(
            self._assignment(
                removed=[entry(self.ALPHA, PATCH)],
                touched=[alpha_new],
                added_names={self.ALPHA_NEW},
                pending=[entry(self.PRIOR, PATCH), alpha_new, beta],
                entry_pairs=[
                    ("D", f"{rel}/{self.ALPHA}"),
                    ("A", f"{rel}/{self.ALPHA_NEW}"),
                ],
                base_entry_texts={self.ALPHA: PATCH},
                pending_entry_texts={self.ALPHA_NEW: PATCH},
            )
        )
        self.assertFalse(verdict.ok)
        self.assertEqual(verdict.mode, "assignment")
        self.assertTrue(
            any(self.BETA in p for p in verdict.problems), verdict.problems
        )

    def test_a_labelled_removal_is_not_the_shape(self):
        # Deleting a numbered entry is a release's act or a plain
        # refusal — never an assignment, whatever else rides along.
        verdict = cl.check_changeset(
            self._assignment(removed=[entry(self.PRIOR, PATCH)])
        )
        self.assertFalse(verdict.ok)
        self.assertEqual(verdict.mode, "invalid")

    def test_no_base_ref_is_not_the_shape(self):
        verdict = cl.check_changeset(self._assignment(base_ref=None))
        self.assertFalse(verdict.ok)
        self.assertEqual(verdict.mode, "invalid")

    def test_a_stale_base_assignment_is_refused(self):
        # The diff was computed before a third working entry joined
        # the pool: the planner over the standing base numbers all
        # three, and gamma's rename is missing from the change.
        gamma = entry("next-gamma.md", PATCH)
        cs = self._assignment()
        cs.base_pending = [*cs.base_pending, gamma]
        cs.base_entry_names = {*cs.base_entry_names, gamma.name}
        cs.pending = [*cs.pending, gamma]
        verdict = cl.check_changeset(cs)
        self.assertFalse(verdict.ok)
        self.assertTrue(
            any("next-gamma.md" in p for p in verdict.problems), verdict.problems
        )

    def test_assignment_in_a_git_repo_and_the_landed_tree_reads_clean(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_git_repo(Path(tmp), mode="mode: labelled\n")
            add_entry(root, "next-a.md", PATCH, "merged without its step")
            add_entry(root, "next-b.md", PATCH, "merged without its step")
            git(root, "checkout", "-q", "-b", "assign")
            git(root, "mv", "changelog/unreleased/next-a.md",
                "changelog/unreleased/0.1.1-a.md")
            git(root, "mv", "changelog/unreleased/next-b.md",
                "changelog/unreleased/0.1.2-b.md")
            git(root, "commit", "-qm", "pool assignment")
            verdict = check_against(root, "main")
            self.assertTrue(verdict.ok, verdict.problems)
            self.assertEqual(verdict.mode, "assignment")
            self.assertEqual(verdict.assigned, 2)
            entries, problems = cl.load_entries(
                root / "changelog" / "unreleased", "labelled"
            )
            self.assertEqual(problems, [])
            self.assertEqual(cl.standing_label_problems(entries), [])
            stream = io.StringIO()
            code = cli.main(
                [
                    "doc", "changelog", "check", "--root", str(root),
                    "--range", "main...HEAD", "--base-ref", "main",
                ],
                stream=stream,
            )
            out = stream.getvalue()
            self.assertEqual(code, 0, out)
            self.assertIn("change set ok (assignment)", out)
            self.assertIn("assigned=2", out)
