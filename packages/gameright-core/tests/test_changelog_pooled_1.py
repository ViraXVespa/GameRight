from changeloglandingkit import *  # noqa: F401,F403
import io
import tempfile
import unittest
from pathlib import Path
from gameright.core import changelog as cl
from gameright.core import cli
from gameright.core.changelogland import plan_landing
from changeloglandingkit import MINOR, PATCH, add_entry, changeset, check_against, entry, git, make_git_repo


class PooledLoadTests(unittest.TestCase):
    """The pool loader under the pooled mode (issue #2128): a
    versionless working name is an entry there, as under every
    other mode — the refusal it used to carry priced the gap
    this issue closes."""

    def test_a_working_name_is_an_entry_in_a_pooled_pool(self):
        with tempfile.TemporaryDirectory() as tmp:
            unreleased = Path(tmp)
            (unreleased / "next-alpha.md").write_text(PATCH, encoding="utf-8")
            (unreleased / "0.4.0-beta.md").write_text(MINOR, encoding="utf-8")
            entries, problems = cl.load_entries(unreleased, "pooled")
            self.assertEqual(problems, [])
            self.assertEqual(
                [e.name for e in entries], ["0.4.0-beta.md", "next-alpha.md"]
            )
            working = next(e for e in entries if e.name == "next-alpha.md")
            self.assertTrue(working.unlabelled)


class PooledEntryModeTests(unittest.TestCase):
    """A pooled change set's versionless entry, judged by its
    derived position (issue #2128): the one version the pool as
    it will stand derives, recorded on the verdict and printed
    by the check — never a number the author copies by hand."""

    def test_a_versionless_entry_is_judged_by_its_derived_position(self):
        # The specimen that priced the card, at its own figures:
        # GameRight's pool stands at base 0.3.9 with a minor
        # standing in it, so the pool derives 0.4.0 — the version
        # PR #2127's entry was renamed to by hand.
        standing = entry("0.3.9-prior.md", MINOR)
        new = entry("next-drift-exemption-2126.md", PATCH)
        verdict = cl.check_changeset(
            changeset(
                base=cl.Version(0, 3, 9),
                base_versions=[cl.Version(0, 3, 9)],
                derivation="pooled",
                touched=[new],
                added_names={new.name},
                pending=[standing, new],
                base_pending=[standing],
            )
        )
        self.assertTrue(verdict.ok, verdict.problems)
        self.assertEqual(verdict.version, cl.Version(0, 4, 0))
        self.assertEqual(
            verdict.positions, {new.name: cl.Version(0, 4, 0)}
        )

    def test_a_versionless_entry_passes_in_a_git_repo_and_prints(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_git_repo(Path(tmp), mode="mode: pooled\n")
            add_entry(root, "0.1.0-standing.md", MINOR, "standing entry")
            git(root, "checkout", "-q", "-b", "change")
            add_entry(root, "next-alpha.md", PATCH, "the change")
            verdict = check_against(root, "main")
            self.assertTrue(verdict.ok, verdict.problems)
            self.assertEqual(
                verdict.positions, {"next-alpha.md": cl.Version(0, 2, 0)}
            )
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
            self.assertIn("position-to-be, 0.2.0", out)
            self.assertIn("version=0.2.0", out)


class PooledPlannerTests(unittest.TestCase):
    """The planner under the pooled derivation (issue #2128):
    one version for the whole pool, computed over the pool as
    it will stand — never the chain's next step."""

    def test_the_planner_names_the_derived_version_not_a_chain_step(self):
        # The discriminating pool: a labelled patch already
        # stands at 0.24.4, so chain arithmetic would step a
        # patch subject to 0.24.5; the pooled derivation over
        # the same pool is 0.24.4, and the subject takes it.
        standing = entry("0.24.4-standing.md", PATCH)
        subject = entry("next-alpha.md", PATCH)
        plan = plan_landing(
            cl.Version(0, 24, 3), [standing], [subject], mode="pooled"
        )
        self.assertEqual(plan.problems, [])
        self.assertEqual(
            [(s.old_name, s.new_name) for s in plan.steps],
            [("next-alpha.md", "0.24.4-alpha.md")],
        )

    def test_every_subject_takes_the_one_derived_version(self):
        alpha = entry("next-alpha.md", PATCH)
        beta = entry("next-beta.md", MINOR)
        plan = plan_landing(
            cl.Version(0, 24, 3), [], [alpha, beta], mode="pooled"
        )
        self.assertEqual(plan.problems, [])
        self.assertEqual(
            [(s.old_name, s.new_name) for s in plan.steps],
            [("next-alpha.md", "0.25.0-alpha.md"),
             ("next-beta.md", "0.25.0-beta.md")],
        )

    def test_a_subject_already_naming_the_derived_version_stands(self):
        subject = entry("0.24.4-alpha.md", PATCH)
        plan = plan_landing(cl.Version(0, 24, 3), [], [subject], mode="pooled")
        self.assertEqual(plan.steps, [])
        self.assertEqual(plan.standing, 1)

    def test_a_subject_naming_a_stale_copy_is_assigned_over_it(self):
        subject = entry("0.24.9-alpha.md", PATCH)
        plan = plan_landing(cl.Version(0, 24, 3), [], [subject], mode="pooled")
        self.assertEqual(
            [(s.old_name, s.new_name, s.kind) for s in plan.steps],
            [("0.24.9-alpha.md", "0.24.4-alpha.md", "assign")],
        )


class PooledAssignmentTests(unittest.TestCase):
    """The pool assignment under the pooled derivation (issue
    #2128): the #857 shape — renames only, byte-exact, the
    whole standing versionless pool or none of it — judged
    against the planner's recomputation, where the planner
    derives the pool's one version."""

    PRIOR = "0.24.3-prior.md"
    ALPHA = "next-alpha.md"
    BETA = "next-beta.md"
    # Both subjects take the one derived version, 0.25.0 — the
    # pooled shape in one picture, against the labelled pool's
    # chain steps (0.24.4, 0.25.0) for the same entries.
    ALPHA_NEW = "0.25.0-alpha.md"
    BETA_NEW = "0.25.0-beta.md"

    def _assignment(self, **overrides) -> cl.ChangeSet:
        prior = entry(self.PRIOR, PATCH)
        alpha = entry(self.ALPHA, PATCH)
        beta = entry(self.BETA, MINOR)
        alpha_new = entry(self.ALPHA_NEW, PATCH)
        beta_new = entry(self.BETA_NEW, MINOR)
        rel = cl.UNRELEASED_REL
        cs = changeset(
            base=cl.Version(0, 24, 3),
            base_versions=[cl.Version(0, 24, 3)],
            derivation="pooled",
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

    def test_a_chain_step_name_is_refused(self):
        # 0.24.4 is the chain's answer for the patch entry; the
        # pooled assignment names it 0.25.0, and the verdict
        # names the rename the change should have carried.
        wrong = entry("0.24.4-alpha.md", PATCH)
        rel = cl.UNRELEASED_REL
        verdict = cl.check_changeset(
            self._assignment(
                touched=[wrong, entry(self.BETA_NEW, MINOR)],
                added_names={"0.24.4-alpha.md", self.BETA_NEW},
                entry_pairs=[
                    ("D", f"{rel}/{self.ALPHA}"),
                    ("A", f"{rel}/0.24.4-alpha.md"),
                    ("D", f"{rel}/{self.BETA}"),
                    ("A", f"{rel}/{self.BETA_NEW}"),
                ],
                pending_entry_texts={"0.24.4-alpha.md": PATCH, self.BETA_NEW: MINOR},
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

    def test_a_partial_assignment_is_refused(self):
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

    def test_an_extra_file_is_not_the_shape(self):
        verdict = cl.check_changeset(
            self._assignment(other_paths=["tools/some_tool.py"])
        )
        self.assertFalse(verdict.ok)
        self.assertEqual(verdict.mode, "invalid")

    def test_assignment_in_a_git_repo_from_the_planners_own_names(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_git_repo(Path(tmp), mode="mode: pooled\n")
            add_entry(root, "next-a.md", PATCH, "merged versionless")
            add_entry(root, "next-b.md", PATCH, "merged versionless")
            unreleased = root / "changelog" / "unreleased"
            base_entries, load_problems = cl.load_entries(unreleased, "pooled")
            self.assertEqual(load_problems, [])
            base, _source = cl.base_from([], (root / "CHANGELOG.md").read_text(encoding="utf-8"))
            plan = plan_landing(base, base_entries, base_entries, mode="pooled")
            self.assertEqual(plan.problems, [])
            self.assertEqual(len(plan.steps), 2)
            git(root, "checkout", "-q", "-b", "assign")
            for step in plan.steps:
                git(root, "mv", f"changelog/unreleased/{step.old_name}",
                    f"changelog/unreleased/{step.new_name}")
            git(root, "commit", "-qm", "pool assignment")
            verdict = check_against(root, "main")
            self.assertTrue(verdict.ok, verdict.problems)
            self.assertEqual(verdict.mode, "assignment")
            self.assertEqual(verdict.assigned, 2)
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


if __name__ == "__main__":
    unittest.main()
