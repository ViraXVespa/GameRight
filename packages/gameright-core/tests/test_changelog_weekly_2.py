from changelogweeklykit import *  # noqa: F401,F403
import tempfile
import unittest
from pathlib import Path
from gameright.core import changelog as cl
from changelogweeklykit import CHANGELOG_TEXT, EPOCH, MINOR, PATCH, PATCH_INTERNAL, STANDING, add_entry, check_against, dated, entry, git, local_check, make_weekly_repo


class StandingWeeklyTests(unittest.TestCase):
    def test_the_fixture_pool_stands_lawful(self):
        pool = [entry(name, text) for name, text in STANDING]
        self.assertEqual(cl.standing_weekly_problems(pool), [])

    def test_a_gap_in_a_weeks_counts_is_named(self):
        pool = [
            entry("0.1.1-a.md", PATCH),
            entry("0.1.3-b.md", PATCH),
        ]
        problems = cl.standing_weekly_problems(pool)
        self.assertTrue(any("0.1.2" in p for p in problems), problems)

    def test_a_duplicate_count_is_named(self):
        pool = [
            entry("0.1.1-a.md", PATCH),
            entry("0.1.1-b.md", PATCH),
        ]
        problems = cl.standing_weekly_problems(pool)
        self.assertTrue(any("taken" in p for p in problems), problems)

    def test_a_label_outside_the_scheme_is_named(self):
        pool = [entry("1.2.3-a.md", PATCH)]
        problems = cl.standing_weekly_problems(pool)
        self.assertTrue(any("outside" in p for p in problems), problems)

    def test_a_working_entry_standing_in_the_pool_is_named(self):
        pool = [entry("next-a.md", PATCH)]
        problems = cl.standing_weekly_problems(pool)
        self.assertTrue(any("versionless" in p for p in problems), problems)

    def test_the_local_check_judges_a_landed_tree(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_weekly_repo(Path(tmp))
            code, out = local_check(root)
            self.assertEqual(code, 0, out)
            add_entry(root, "0.1.4-gap.md", PATCH, "a hand-carried label")
            code, out = local_check(root)
            self.assertEqual(code, 1, out)
            self.assertIn("0.1.4-gap.md", out)


class ReformTests(unittest.TestCase):
    """The adoption act: a standing pool renamed whole to the
    names its own landing history derives."""

    def make_reform_repo(self, root: Path) -> Path:
        """A labelled repo whose entries landed across two weeks,
        in dated commits: alpha in week 1 under a chain label,
        beta in week 1 under the working name, gamma in week 2."""
        unreleased = root / "changelog" / "unreleased"
        unreleased.mkdir(parents=True)
        (unreleased / ".gitkeep").write_text("", encoding="utf-8")
        (root / "changelog" / "mode").write_text(
            "mode: labelled\n", encoding="utf-8"
        )
        (root / "CHANGELOG.md").write_text(CHANGELOG_TEXT, encoding="utf-8")
        (root / "pyproject.toml").write_text(
            '[project]\nname = "ddtools"\nversion = "0.2.0"\n',
            encoding="utf-8",
        )
        git(root, "init", "-q", "-b", "main")
        git(root, "config", "user.email", "test@example.com")
        git(root, "config", "user.name", "Test")
        git(root, "add", "-A")
        git(root, "commit", "-qm", "scaffolding", env=dated("2026-12-08"))
        (unreleased / "0.3.0-alpha.md").write_text(
            PATCH, encoding="utf-8", newline="\n"
        )
        git(root, "add", "-A")
        git(root, "commit", "-qm", "alpha lands", env=dated("2026-12-09"))
        (unreleased / "next-beta.md").write_text(
            PATCH_INTERNAL, encoding="utf-8", newline="\n"
        )
        git(root, "add", "-A")
        git(root, "commit", "-qm", "beta lands", env=dated("2026-12-10"))
        (unreleased / "0.5.4-gamma.md").write_text(
            MINOR, encoding="utf-8", newline="\n"
        )
        git(root, "add", "-A")
        git(root, "commit", "-qm", "gamma lands", env=dated("2026-12-16"))
        return root

    def reform_branch(self, root: Path, renames: dict[str, str],
                      edit: str | None = None) -> None:
        """The adoption on a branch: the declarations switch, and
        the pool renames as the map states (one entry's prose
        optionally altered under its rename)."""
        git(root, "checkout", "-q", "-b", "reform")
        (root / "changelog" / "mode").write_text(
            "mode: weekly\n", encoding="utf-8"
        )
        (root / "changelog" / "epoch").write_text(
            "epoch: 2026-12-08\n", encoding="utf-8"
        )
        unreleased = root / "changelog" / "unreleased"
        for old, new in renames.items():
            if edit == old:
                text = (unreleased / old).read_text(encoding="utf-8")
                (unreleased / old).write_text(
                    text + "Altered.\n", encoding="utf-8", newline="\n"
                )
            git(root, "mv", f"changelog/unreleased/{old}",
                f"changelog/unreleased/{new}")
        git(root, "add", "-A")
        git(root, "commit", "-qm", "the weekly re-form")

    WHOLE = {
        "0.3.0-alpha.md": "0.1.1-alpha.md",
        "next-beta.md": "0.1.2-beta.md",
        "0.5.4-gamma.md": "0.2.1-gamma.md",
    }

    def test_the_derivation_reads_the_history(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self.make_reform_repo(Path(tmp))
            _names, base_entries, _text, problems = cl._base_pool(root, "main")
            self.assertEqual(problems, [])
            derived = cl._weekly_derived_names(
                root, "main", base_entries, EPOCH
            )
            self.assertEqual(derived, self.WHOLE)

    def test_a_whole_reform_passes_as_an_assignment(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self.make_reform_repo(Path(tmp))
            self.reform_branch(root, self.WHOLE)
            verdict = check_against(root, "main")
            self.assertTrue(verdict.ok, verdict.problems)
            self.assertEqual(verdict.mode, "assignment")
            self.assertEqual(verdict.assigned, 3)

    def test_a_wrong_target_name_is_named(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self.make_reform_repo(Path(tmp))
            wrong = dict(self.WHOLE)
            wrong["0.5.4-gamma.md"] = "0.2.2-gamma.md"
            self.reform_branch(root, wrong)
            verdict = check_against(root, "main")
            self.assertFalse(verdict.ok)
            self.assertTrue(
                any("0.2.1-gamma" in p for p in verdict.problems),
                verdict.problems,
            )

    def test_an_edit_under_a_rename_is_named(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self.make_reform_repo(Path(tmp))
            self.reform_branch(root, self.WHOLE, edit="0.3.0-alpha.md")
            verdict = check_against(root, "main")
            self.assertFalse(verdict.ok)
            self.assertTrue(
                any("byte-identical" in p for p in verdict.problems),
                verdict.problems,
            )

    def test_an_accompanying_change_outside_the_pool_stands(self):
        # Issue #1996: the verdict judges the pool alone — a fix
        # the renames force elsewhere in the tree rides the
        # re-form's own PR and is judged by its own checks.
        with tempfile.TemporaryDirectory() as tmp:
            root = self.make_reform_repo(Path(tmp))
            note = root / "docs" / "note.md"
            note.parent.mkdir(parents=True)
            note.write_text("A note.\n", encoding="utf-8")
            git(root, "add", "-A")
            git(root, "commit", "-qm", "a note stands", env=dated("2026-12-17"))
            self.reform_branch(root, self.WHOLE)
            note.write_text("A note, corrected.\n", encoding="utf-8")
            git(root, "add", "-A")
            git(root, "commit", "-qm", "the fix the renames forced")
            verdict = check_against(root, "main")
            self.assertTrue(verdict.ok, verdict.problems)
            self.assertEqual(verdict.mode, "assignment")

    def test_a_partial_reform_is_named(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self.make_reform_repo(Path(tmp))
            partial = {
                k: v for k, v in self.WHOLE.items() if k != "next-beta.md"
            }
            self.reform_branch(root, partial)
            verdict = check_against(root, "main")
            self.assertFalse(verdict.ok)
            self.assertTrue(
                any("next-beta" in p for p in verdict.problems),
                verdict.problems,
            )


if __name__ == "__main__":
    unittest.main()
