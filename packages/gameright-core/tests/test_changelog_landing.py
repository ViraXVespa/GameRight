"""Changelog landing (issue #655): the sequential label as an
auto-increment assignment only — versionless working names in
flight, assignment at landing from the live chain, and the
transitional verify-and-correct for claimed names."""
import io
import subprocess
import tempfile
import unittest
from pathlib import Path

import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "src"))

from gameright.core import changelog as cl
from gameright.core import changelogland as land_mod
from gameright.core import cli

PATCH = "bump: patch\nship: no\nkind: fixed\n\nA small fix.\n"
PATCH_SHIP = "bump: patch\nship: yes\nkind: fixed\n\nA shipped fix.\n"
MINOR = "bump: minor\nship: yes\nkind: added\n\nA new thing.\n"
CHANGELOG_TEXT = "# Changelog\n\n## 0.1.0 — 2026-12-07\n\nFoundation.\n"


def entry(name: str, text: str) -> cl.Entry:
    return cl.parse_entry(name, text)


def changeset(**overrides) -> cl.ChangeSet:
    cs = cl.ChangeSet(base=cl.Version(0, 1, 0), base_versions=[cl.Version(0, 1, 0)])
    for key, value in overrides.items():
        setattr(cs, key, value)
    return cs


def git(root: Path, *args: str) -> str:
    proc = subprocess.run(
        ["git", "-C", str(root), *args], check=True, capture_output=True, text=True
    )
    return proc.stdout


def make_git_repo(root: Path, mode: str | None = None) -> Path:
    """A committed sequential repo at base 0.1.0, on branch main,
    with a git identity configured (the landing step commits)."""
    unreleased = root / "changelog" / "unreleased"
    unreleased.mkdir(parents=True)
    (unreleased / ".gitkeep").write_text("", encoding="utf-8")
    (root / "CHANGELOG.md").write_text(CHANGELOG_TEXT, encoding="utf-8")
    package = root / "src" / "wdbtools"
    package.mkdir(parents=True)
    (package / "__init__.py").write_text('__version__ = "0.1.0"\n', encoding="utf-8")
    (root / "pyproject.toml").write_text(
        '[project]\nname = "wdbtools"\nversion = "0.1.0"\n', encoding="utf-8"
    )
    if mode is not None:
        (root / "changelog" / "mode").write_text(mode, encoding="utf-8")
    git(root, "init", "-q", "-b", "main")
    git(root, "config", "user.email", "test@example.com")
    git(root, "config", "user.name", "Test")
    git(root, "add", "-A")
    git(root, "commit", "-qm", "fixture base")
    return root


def add_entry(root: Path, name: str, text: str, message: str) -> None:
    path = root / "changelog" / "unreleased" / name
    path.write_text(text, encoding="utf-8", newline="\n")
    git(root, "add", "-A")
    git(root, "commit", "-qm", message)


def check_against(root: Path, base_ref: str) -> cl.Verdict:
    diff = git(root, "diff", "--name-status", f"{base_ref}...HEAD")
    return cl.check_changeset(cl.gather_changeset(root, diff, base_ref))


class WorkingNameTests(unittest.TestCase):
    def test_working_name_parses_unlabelled(self):
        parsed = entry("next-my-change.md", PATCH)
        self.assertIsNone(parsed.label)
        self.assertTrue(parsed.unlabelled)
        self.assertEqual(parsed.slug, "my-change")
        self.assertEqual(parsed.bump, "patch")

    def test_bad_name_refusal_names_both_forms(self):
        with self.assertRaises(cl.EntryError) as caught:
            entry("my-change.md", PATCH)
        self.assertIn("next-<slug>.md", str(caught.exception))

    def test_working_name_is_a_problem_in_a_pooled_pool(self):
        with tempfile.TemporaryDirectory() as tmp:
            unreleased = Path(tmp)
            (unreleased / "next-a.md").write_text(PATCH, encoding="utf-8")
            entries, problems = cl.load_entries(unreleased, "pooled")
            self.assertEqual(entries, [])
            self.assertEqual(len(problems), 1)
            self.assertIn("pooled", problems[0])
            entries, problems = cl.load_entries(unreleased, "sequential")
            self.assertEqual(len(entries), 1)
            self.assertEqual(problems, [])

    def test_working_entries_move_no_chain_end(self):
        pool = [entry("0.1.1-a.md", PATCH), entry("next-b.md", PATCH)]
        self.assertEqual(cl.sequential_version(pool), cl.Version(0, 1, 1))
        self.assertIsNone(cl.sequential_version([entry("next-b.md", PATCH)]))
        self.assertEqual(
            cl.derive_version(cl.Version(0, 1, 0), pool, "sequential"),
            cl.Version(0, 1, 1),
        )


class PlanTests(unittest.TestCase):
    def test_assigns_the_chain_next_step(self):
        plan = land_mod.plan_landing(
            cl.Version(0, 1, 0), [], [entry("next-a.md", PATCH)]
        )
        self.assertEqual(plan.problems, [])
        self.assertEqual(len(plan.steps), 1)
        step = plan.steps[0]
        self.assertEqual((step.kind, step.new_name), ("assign", "0.1.1-a.md"))

    def test_corrects_a_taken_claim(self):
        standing = entry("0.1.1-y.md", PATCH)
        claimed = entry("0.1.1-x.md", PATCH)
        plan = land_mod.plan_landing(cl.Version(0, 1, 0), [standing], [claimed])
        self.assertEqual(len(plan.steps), 1)
        self.assertEqual(plan.steps[0].kind, "correct")
        self.assertEqual(plan.steps[0].new_name, "0.1.2-x.md")

    def test_a_standing_claim_is_no_step(self):
        claimed = entry("0.1.1-x.md", PATCH)
        plan = land_mod.plan_landing(cl.Version(0, 1, 0), [], [claimed])
        self.assertEqual(plan.steps, [])
        self.assertEqual(plan.standing, 1)

    def test_two_working_entries_chain_off_each_other(self):
        plan = land_mod.plan_landing(
            cl.Version(0, 1, 0),
            [],
            [entry("next-a.md", PATCH), entry("next-b.md", MINOR)],
        )
        self.assertEqual(
            [step.new_name for step in plan.steps], ["0.1.1-a.md", "0.2.0-b.md"]
        )

    def test_a_landing_name_already_pending_is_a_problem(self):
        standing = entry("0.1.2-foo.md", PATCH)
        reset_entry = entry(
            "next-foo.md", "bump: patch\nship: no\nkind: changed\nreset: 0.1.2\n\nRestart.\n"
        )
        plan = land_mod.plan_landing(cl.Version(0, 1, 0), [standing], [reset_entry])
        self.assertEqual(plan.steps, [])
        self.assertTrue(any("already pending" in p for p in plan.problems))


class CheckTests(unittest.TestCase):
    def test_working_entry_is_judged_by_its_position_to_be(self):
        new = entry("next-a.md", PATCH)
        verdict = cl.check_changeset(
            changeset(touched=[new], added_names={new.name}, pending=[new])
        )
        self.assertTrue(verdict.ok, verdict.problems)
        self.assertEqual(verdict.positions, {"next-a.md": cl.Version(0, 1, 1)})

    def test_position_to_be_chains_from_the_base_pool(self):
        standing = entry("0.2.0-a.md", MINOR)
        new = entry("next-b.md", PATCH)
        verdict = cl.check_changeset(
            changeset(
                touched=[new],
                added_names={new.name},
                pending=[standing, new],
                base_pending=[standing],
            )
        )
        self.assertTrue(verdict.ok, verdict.problems)
        self.assertEqual(verdict.positions, {"next-b.md": cl.Version(0, 2, 1)})

    def test_working_entry_draws_no_sequential_judgment_in_pooled(self):
        new = entry("next-a.md", PATCH)
        verdict = cl.check_changeset(
            changeset(
                derivation="pooled",
                touched=[new],
                added_names={new.name},
                pending=[new],
            )
        )
        self.assertTrue(verdict.ok, verdict.problems)
        self.assertEqual(verdict.positions, {})

    def test_a_release_consuming_a_working_entry_is_refused(self):
        working = entry("next-a.md", PATCH)
        verdict = cl.check_changeset(
            changeset(
                removed=[working],
                changelog_changed=True,
                new_versions=[cl.Version(0, 1, 1), cl.Version(0, 1, 0)],
                version_file=cl.Version(0, 1, 1),
            )
        )
        self.assertFalse(verdict.ok)
        self.assertTrue(
            any("no number to release as" in p for p in verdict.problems),
            verdict.problems,
        )

    def test_a_release_leaving_a_working_entry_pending_is_refused(self):
        consumed = entry("0.1.1-a.md", PATCH)
        working = entry("next-b.md", PATCH)
        verdict = cl.check_changeset(
            changeset(
                removed=[consumed],
                changelog_changed=True,
                pending=[working],
                new_versions=[cl.Version(0, 1, 1), cl.Version(0, 1, 0)],
                version_file=cl.Version(0, 1, 1),
            )
        )
        self.assertFalse(verdict.ok)
        self.assertTrue(
            any("merged without it" in p for p in verdict.problems),
            verdict.problems,
        )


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


class HandlerTests(unittest.TestCase):
    def _land(self, root: Path, *extra: str) -> tuple[int, str]:
        stream = io.StringIO()
        code = cli.main(
            ["doc", "changelog", "land", "--root", str(root), *extra], stream=stream
        )
        return code, stream.getvalue()

    def test_land_requires_a_base_ref(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_git_repo(Path(tmp))
            code, out = self._land(root)
            self.assertEqual(code, 1)
            self.assertIn("RESULT FAIL", out)
            self.assertIn("--base-ref", out)

    def test_land_via_cli_assigns_and_reports(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_git_repo(Path(tmp))
            git(root, "checkout", "-q", "-b", "feature")
            add_entry(root, "next-a.md", PATCH_SHIP, "change")
            code, out = self._land(root, "--base-ref", "main")
            self.assertEqual(code, 0, out)
            self.assertIn("assign: next-a.md -> 0.1.1-a.md", out)
            self.assertIn("assigned=1", out)
            self.assertIn("committed=yes", out)
            self.assertTrue(
                (root / "changelog" / "unreleased" / "0.1.1-a.md").exists()
            )


class PoolAssignmentTests(unittest.TestCase):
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
