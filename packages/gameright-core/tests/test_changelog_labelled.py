"""Changelog numbers for version-labelled repos (issue #761):
the landing step extended to the second changelog shape — a
repo whose standing convention names every entry for a version
label, where the label is the machinery's assignment, never
the author's claim. In flight an entry carries the working
name or a provisional label and the check judges it by its
position-to-be; at landing the step assigns the next label in
the repo's own line; on a landed tree the standing labels are
judged against the chain they form."""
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

PATCH = "bump: patch\nship: yes\nkind: fixed\n\nA change.\n"
PATCH_INTERNAL = "bump: patch\nship: no\nkind: fixed\n\nAn internal change.\n"
MINOR = "bump: minor\nship: yes\nkind: added\n\nA bigger change.\n"
CHANGELOG_TEXT = "# Changelog\n\n## 0.2.0 — 2026-12-08\n\nFoundation.\n"

# The standing pool of the fixture's landed tree, DepthDriver's
# shape in miniature: chain labels running far ahead of the
# changelog's one heading, with a duplicate pair — two landings
# authored against one head, standing as landed history.
STANDING = [
    ("0.2.1-a.md", PATCH),
    ("0.2.2-b.md", PATCH),
    ("0.2.2-c.md", PATCH),
    ("0.3.0-d.md", MINOR),
]


def entry(name: str, text: str) -> cl.Entry:
    return cl.parse_entry(name, text)


def changeset(**overrides) -> cl.ChangeSet:
    cs = cl.ChangeSet(
        base=cl.Version(0, 2, 0),
        base_versions=[cl.Version(0, 2, 0)],
        derivation="labelled",
    )
    for key, value in overrides.items():
        setattr(cs, key, value)
    return cs


def git(root: Path, *args: str) -> str:
    proc = subprocess.run(
        ["git", "-C", str(root), *args], check=True, capture_output=True, text=True
    )
    return proc.stdout


def make_labelled_repo(root: Path) -> Path:
    """A committed version-labelled repo: the mode declared, the
    changelog standing at 0.2.0, the standing pool above on main,
    a git identity configured (the landing step commits)."""
    unreleased = root / "changelog" / "unreleased"
    unreleased.mkdir(parents=True)
    (unreleased / ".gitkeep").write_text("", encoding="utf-8")
    (root / "changelog" / "mode").write_text(
        "mode: labelled\n", encoding="utf-8"
    )
    (root / "CHANGELOG.md").write_text(CHANGELOG_TEXT, encoding="utf-8")
    package = root / "src" / "ddtools"
    package.mkdir(parents=True)
    (package / "__init__.py").write_text('__version__ = "0.2.0"\n', encoding="utf-8")
    (root / "pyproject.toml").write_text(
        '[project]\nname = "ddtools"\nversion = "0.2.0"\n', encoding="utf-8"
    )
    for name, text in STANDING:
        (unreleased / name).write_text(text, encoding="utf-8", newline="\n")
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


def local_check(root: Path) -> tuple[int, str]:
    stream = io.StringIO()
    code = cli.main(
        ["doc", "changelog", "check", "--root", str(root)], stream=stream
    )
    return code, stream.getvalue()


class ModeTests(unittest.TestCase):
    def test_labelled_declaration_reads(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_labelled_repo(Path(tmp))
            self.assertEqual(
                cl.read_mode(root / "changelog"), ("labelled", None)
            )

    def test_a_bad_mode_problem_names_all_three_shapes(self):
        with tempfile.TemporaryDirectory() as tmp:
            changelog_dir = Path(tmp) / "changelog"
            changelog_dir.mkdir(parents=True)
            (changelog_dir / "mode").write_text(
                "mode: sideways\n", encoding="utf-8"
            )
            mode, problem = cl.read_mode(changelog_dir)
            self.assertEqual(mode, "sequential")  # the refusal's stand-in
            self.assertIsNotNone(problem)
            for shape in ("sequential", "pooled", "labelled"):
                self.assertIn(shape, problem)

    def test_working_name_is_an_entry_under_labelled(self):
        with tempfile.TemporaryDirectory() as tmp:
            unreleased = Path(tmp)
            (unreleased / "next-a.md").write_text(PATCH, encoding="utf-8")
            entries, problems = cl.load_entries(unreleased, "labelled")
            self.assertEqual(len(entries), 1)
            self.assertEqual(problems, [])

    def test_labelled_derivation_is_the_chain_end(self):
        pool = [entry("0.2.1-a.md", PATCH), entry("0.3.0-b.md", MINOR)]
        self.assertEqual(
            cl.derive_version(cl.Version(0, 2, 0), pool, "labelled"),
            cl.Version(0, 3, 0),
        )


class InFlightCheckTests(unittest.TestCase):
    def standing(self) -> list[cl.Entry]:
        return [entry(name, text) for name, text in STANDING]

    def test_working_entry_is_judged_by_its_position_to_be(self):
        new = entry("next-new-thing.md", PATCH)
        verdict = cl.check_changeset(
            changeset(
                touched=[new],
                added_names={new.name},
                pending=[*self.standing(), new],
                base_pending=self.standing(),
            )
        )
        self.assertTrue(verdict.ok, verdict.problems)
        self.assertEqual(
            verdict.positions, {"next-new-thing.md": cl.Version(0, 3, 1)}
        )

    def test_a_provisional_label_at_its_step_is_judged_by_position(self):
        new = entry("0.3.1-new-thing.md", PATCH)
        verdict = cl.check_changeset(
            changeset(
                touched=[new],
                added_names={new.name},
                pending=[*self.standing(), new],
                base_pending=self.standing(),
            )
        )
        self.assertTrue(verdict.ok, verdict.problems)
        self.assertEqual(
            verdict.positions, {"0.3.1-new-thing.md": cl.Version(0, 3, 1)}
        )

    def test_a_provisional_label_the_chain_moved_past_still_passes(self):
        # The renumbering chain's own case: the entry was authored
        # as 0.3.1, a landing ahead of it took that step, and the
        # chain now makes 0.3.2 its position. Under the labelled
        # mode there is nothing to refuse — the label was never a
        # claim — where the sequential mode refuses the same
        # change set and names the rename the author must make.
        moved = [*self.standing(), entry("0.3.1-theirs.md", PATCH)]
        new = entry("0.3.1-new-thing.md", PATCH)
        verdict = cl.check_changeset(
            changeset(
                touched=[new],
                added_names={new.name},
                pending=[*moved, new],
                base_pending=moved,
            )
        )
        self.assertTrue(verdict.ok, verdict.problems)
        self.assertEqual(
            verdict.positions, {"0.3.1-new-thing.md": cl.Version(0, 3, 2)}
        )
        sequential = cl.check_changeset(
            changeset(
                derivation="sequential",
                touched=[new],
                added_names={new.name},
                pending=[*moved, new],
                base_pending=moved,
            )
        )
        self.assertFalse(sequential.ok)
        self.assertTrue(
            any("0.3.2-new-thing.md" in p for p in sequential.problems),
            sequential.problems,
        )

    def test_a_provisional_label_ahead_of_its_step_still_passes(self):
        new = entry("0.9.9-new-thing.md", PATCH)
        verdict = cl.check_changeset(
            changeset(
                touched=[new],
                added_names={new.name},
                pending=[*self.standing(), new],
                base_pending=self.standing(),
            )
        )
        self.assertTrue(verdict.ok, verdict.problems)
        self.assertEqual(
            verdict.positions, {"0.9.9-new-thing.md": cl.Version(0, 3, 1)}
        )

    def test_a_standing_entry_modified_draws_no_position(self):
        standing = self.standing()
        verdict = cl.check_changeset(
            changeset(
                touched=[standing[0]],
                added_names=set(),
                pending=standing,
                base_pending=standing,
            )
        )
        self.assertTrue(verdict.ok, verdict.problems)
        self.assertEqual(verdict.positions, {})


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


class StandingLabelTests(unittest.TestCase):
    def test_the_fixture_pool_stands_lawful(self):
        pool = [entry(name, text) for name, text in STANDING]
        self.assertEqual(cl.standing_label_problems(pool), [])

    def test_the_first_standing_label_stands_free(self):
        pool = [entry("0.9.7-a.md", PATCH), entry("0.9.8-b.md", PATCH)]
        self.assertEqual(cl.standing_label_problems(pool), [])

    def test_a_hand_mislabelled_landed_entry_fails(self):
        pool = [
            entry("0.2.1-a.md", PATCH),
            entry("0.2.2-b.md", PATCH),
            entry("0.2.9-c.md", PATCH),  # no landing assigns a skip
            entry("0.2.3-d.md", PATCH),  # the true next step stands
        ]
        problems = cl.standing_label_problems(pool)
        self.assertEqual(len(problems), 1)
        self.assertIn("0.2.9-c.md", problems[0])
        # The walk reads in label order: 0.2.3 takes its step
        # first, so the head standing before the mislabel is
        # 0.2.3 and the step it makes is 0.2.4 — and the lawful
        # 0.2.3 entry itself is named nowhere.
        self.assertIn("0.2.4-c.md", problems[0])
        self.assertNotIn("0.2.3-d.md", problems[0])

    def test_a_label_its_bump_cannot_take_fails(self):
        pool = [
            entry("0.2.1-a.md", PATCH),
            entry("0.3.0-b.md", PATCH),  # a minor's step, a patch's bump
        ]
        problems = cl.standing_label_problems(pool)
        self.assertEqual(len(problems), 1)
        self.assertIn("0.3.0-b.md", problems[0])
        self.assertIn("0.2.2-b.md", problems[0])

    def test_a_working_entry_standing_in_the_pool_fails(self):
        pool = [entry("0.2.1-a.md", PATCH), entry("next-b.md", PATCH)]
        problems = cl.standing_label_problems(pool)
        self.assertEqual(len(problems), 1)
        self.assertIn("next-b.md", problems[0])
        self.assertIn("merged without it", problems[0])

    def test_a_reset_entry_restarts_the_walk_at_its_target(self):
        restart = "bump: patch\nship: no\nkind: changed\nreset: 0.5.0\n\nA new line.\n"
        pool = [
            entry("0.2.1-a.md", PATCH),
            entry("0.5.0-r.md", restart),
            entry("0.5.1-b.md", PATCH),
        ]
        self.assertEqual(cl.standing_label_problems(pool), [])
        mismatched = [
            entry("0.2.1-a.md", PATCH),
            entry(
                "0.5.0-r.md",
                "bump: patch\nship: no\nkind: changed\nreset: 0.6.0\n\nA new line.\n",
            ),
        ]
        problems = cl.standing_label_problems(mismatched)
        self.assertEqual(len(problems), 1)
        self.assertIn("reset: 0.6.0", problems[0])

    def test_the_local_check_judges_a_landed_tree(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_labelled_repo(Path(tmp))
            code, out = local_check(root)
            self.assertEqual(code, 0, out)
            (root / "changelog" / "unreleased" / "0.2.9-hand.md").write_text(
                PATCH, encoding="utf-8"
            )
            code, out = local_check(root)
            self.assertEqual(code, 1, out)
            self.assertIn("0.2.9-hand.md", out)
            self.assertIn("RESULT FAIL", out)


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
