from changelogweeklykit import *  # noqa: F401,F403
import tempfile
import unittest
from pathlib import Path
from gameright.core import changelog as cl
from gameright.core import changelogland as land_mod
from changelogweeklykit import CHANGELOG_TEXT, EPOCH, PATCH, PATCH_INTERNAL, STANDING, WEEK3, add_entry, check_against, changeset, dated, entry, git, local_check, make_weekly_repo


class CarriedLabelFormTests(unittest.TestCase):
    """GR #2027: a weekly entry rides in its change unnumbered —
    the diff-scoped check judges its form only, and a carried
    number is refused as a form problem, taken or not. The
    collision naming this replaces (issue #2067) policed the
    doubled count the branch-side assignment made possible;
    under assignment at the merge the state cannot form."""

    def standing(self) -> list[cl.Entry]:
        return [entry(name, text) for name, text in STANDING]

    def test_a_carried_label_taken_in_the_base_is_named_as_form(self):
        new = entry("0.1.1-mine.md", PATCH)
        cs = changeset(
            touched=[new], added_names={"0.1.1-mine.md"},
            base_pending=self.standing(), pending=[*self.standing(), new],
        )
        verdict = cl.check_changeset(cs)
        self.assertFalse(verdict.ok)
        named = [p for p in verdict.problems if "0.1.1-mine.md" in p]
        self.assertTrue(named, verdict.problems)
        self.assertIn("next-mine.md", named[0])
        self.assertIn("assigned at the merge", named[0])

    def test_a_carried_label_the_base_does_not_hold_is_form_too(self):
        new = entry("0.3.7-mine.md", PATCH)
        cs = changeset(
            touched=[new], added_names={"0.3.7-mine.md"},
            base_pending=self.standing(), pending=[*self.standing(), new],
        )
        verdict = cl.check_changeset(cs)
        self.assertFalse(verdict.ok)
        self.assertTrue(
            any("next-mine.md" in p for p in verdict.problems),
            verdict.problems,
        )
        self.assertEqual(verdict.positions, {})


class TwoLandingsSpecimenTests(unittest.TestCase):
    """The settled form's specimen (GR #2027): two entries in
    flight at once, landing in sequence against a moving base.
    Each rides unnumbered; each is numbered at its own merge,
    in landing order; no count is taken twice and no renumber
    act stands between the landings — where the branch-side
    form derived one count off one chain head for both."""

    def test_two_entries_land_in_sequence_against_a_moving_base(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_weekly_repo(Path(tmp))
            git(root, "checkout", "-q", "-b", "first")
            add_entry(root, "next-alpha.md", PATCH, "the first change")
            git(root, "checkout", "-q", "main")
            git(root, "checkout", "-q", "-b", "second")
            add_entry(root, "next-beta.md", PATCH, "the second change")
            # In flight, the check judges form only: green, and
            # no position stands on the verdict.
            verdict = check_against(root, "main")
            self.assertTrue(verdict.ok, verdict.problems)
            self.assertEqual(verdict.positions, {})
            # The first lands; the merge act numbers it from the
            # merged chain.
            git(root, "checkout", "-q", "main")
            git(root, "merge", "-q", "--no-ff", "first",
                "-m", "merge first")
            outcome = land_mod.land_merged(root, today=WEEK3)
            self.assertTrue(outcome.committed)
            self.assertEqual(
                [step.new_name for step in outcome.plan.steps],
                ["0.3.1-alpha.md"],
            )
            # The base has moved under the second — its check
            # still reads green, because it judges no number.
            git(root, "checkout", "-q", "second")
            verdict = check_against(root, "main")
            self.assertTrue(verdict.ok, verdict.problems)
            # It merges carrying no number, and the merge act
            # numbers it next in landing order.
            git(root, "checkout", "-q", "main")
            git(root, "merge", "-q", "--no-ff", "second",
                "-m", "merge second")
            outcome = land_mod.land_merged(root, today=WEEK3)
            self.assertTrue(outcome.committed)
            self.assertEqual(
                [step.new_name for step in outcome.plan.steps],
                ["0.3.2-beta.md"],
            )
            # The standing pool is lawful whole: contiguous
            # counts, none taken twice, both entries' bytes
            # untouched by their renames.
            code, out = local_check(root)
            self.assertEqual(code, 0, out)
            unreleased = root / "changelog" / "unreleased"
            self.assertEqual(
                (unreleased / "0.3.1-alpha.md").read_text(
                    encoding="utf-8"
                ),
                PATCH,
            )
            self.assertEqual(
                (unreleased / "0.3.2-beta.md").read_text(
                    encoding="utf-8"
                ),
                PATCH,
            )


CORRECTION = (
    "bump: patch\nship: no\nkind: fixed\n\n"
    "Correction: the count 0.3.1 stood taken twice. "
    "`0.3.1-second.md` stands as `0.3.3-second.md`, its prose, "
    "bump and kind byte-identical; the earlier landing keeps "
    "its count.\n"
)


class TargetedRenumberTests(unittest.TestCase):
    """Issue #2069: the later landing of a doubled count renamed
    to the week's next free count, judged on its own claim."""

    def make_doubled_repo(self, root: Path) -> Path:
        """A weekly repo whose week 3 carries a doubled count:
        first and second both stand under 0.3.1 (second landed
        later), third under 0.3.2 — each in its own dated commit,
        so the base ref's history orders the landings."""
        unreleased = root / "changelog" / "unreleased"
        unreleased.mkdir(parents=True)
        (unreleased / ".gitkeep").write_text("", encoding="utf-8")
        (root / "changelog" / "mode").write_text(
            "mode: weekly\n", encoding="utf-8"
        )
        (root / "changelog" / "epoch").write_text(
            "epoch: 2026-12-08\n", encoding="utf-8"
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
        git(root, "commit", "-qm", "scaffolding", env=dated("2026-12-22"))
        for name, day in (
            ("0.3.1-first.md", "2026-12-23"),
            ("0.3.1-second.md", "2026-12-24"),
            ("0.3.2-third.md", "2026-12-25"),
        ):
            (unreleased / name).write_text(PATCH, encoding="utf-8", newline="\n")
            git(root, "add", "-A")
            git(root, "commit", "-qm", f"{name} lands", env=dated(day))
        return root

    def cure_branch(self, root: Path, renames: dict[str, str],
                    corrections: str | None = CORRECTION,
                    edit: str | None = None) -> None:
        git(root, "checkout", "-q", "-b", "cure")
        unreleased = root / "changelog" / "unreleased"
        for old, new in renames.items():
            if edit == old:
                text = (unreleased / old).read_text(encoding="utf-8")
                (unreleased / old).write_text(
                    text + "Altered.\n", encoding="utf-8", newline="\n"
                )
            git(root, "mv", f"changelog/unreleased/{old}",
                f"changelog/unreleased/{new}")
        if corrections is not None:
            (unreleased / "next-count-corrections.md").write_text(
                corrections, encoding="utf-8", newline="\n"
            )
        git(root, "add", "-A")
        git(root, "commit", "-qm", "the targeted renumber")

    def test_the_later_landing_renumbered_passes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self.make_doubled_repo(Path(tmp))
            self.cure_branch(root, {"0.3.1-second.md": "0.3.3-second.md"})
            verdict = check_against(root, "main")
            self.assertTrue(verdict.ok, verdict.problems)
            self.assertEqual(verdict.mode, "assignment")
            self.assertEqual(verdict.assigned, 1)

    def test_a_rename_of_a_count_held_once_is_named(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self.make_doubled_repo(Path(tmp))
            text = (
                "bump: patch\nship: no\nkind: fixed\n\n"
                "Correction: `0.3.2-third.md` stands as "
                "`0.3.3-third.md`, its prose, bump and kind "
                "byte-identical.\n"
            )
            self.cure_branch(
                root, {"0.3.2-third.md": "0.3.3-third.md"}, corrections=text
            )
            verdict = check_against(root, "main")
            self.assertFalse(verdict.ok)
            self.assertTrue(
                any("taken twice" in p for p in verdict.problems),
                verdict.problems,
            )

    def test_the_earlier_landing_is_not_the_rename_subject(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self.make_doubled_repo(Path(tmp))
            text = CORRECTION.replace(
                "0.3.1-second.md", "0.3.1-first.md"
            ).replace("0.3.3-second.md", "0.3.3-first.md")
            self.cure_branch(
                root, {"0.3.1-first.md": "0.3.3-first.md"}, corrections=text
            )
            verdict = check_against(root, "main")
            self.assertFalse(verdict.ok)
            self.assertTrue(
                any("later landing" in p for p in verdict.problems),
                verdict.problems,
            )

    def test_a_taken_target_is_named_with_the_derived_count(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self.make_doubled_repo(Path(tmp))
            self.cure_branch(root, {"0.3.1-second.md": "0.3.2-second.md"})
            verdict = check_against(root, "main")
            self.assertFalse(verdict.ok)
            self.assertTrue(
                any("0.3.3-second.md" in p for p in verdict.problems),
                verdict.problems,
            )

    def test_an_edit_under_the_rename_is_named(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self.make_doubled_repo(Path(tmp))
            self.cure_branch(
                root, {"0.3.1-second.md": "0.3.3-second.md"},
                edit="0.3.1-second.md",
            )
            verdict = check_against(root, "main")
            self.assertFalse(verdict.ok)
            self.assertTrue(
                any("byte-identical" in p for p in verdict.problems),
                verdict.problems,
            )

    def test_a_corrections_entry_that_names_nothing_is_named(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self.make_doubled_repo(Path(tmp))
            silent = (
                "bump: patch\nship: no\nkind: fixed\n\n"
                "Correction: a count stood taken twice and is "
                "renumbered.\n"
            )
            self.cure_branch(
                root, {"0.3.1-second.md": "0.3.3-second.md"},
                corrections=silent,
            )
            verdict = check_against(root, "main")
            self.assertFalse(verdict.ok)
            self.assertTrue(
                any(
                    "does not name 0.3.1-second.md" in p
                    for p in verdict.problems
                ),
                verdict.problems,
            )

    def test_a_rename_without_a_corrections_entry_falls_to_the_reform(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self.make_doubled_repo(Path(tmp))
            self.cure_branch(
                root, {"0.3.1-second.md": "0.3.3-second.md"},
                corrections=None,
            )
            verdict = check_against(root, "main")
            self.assertFalse(verdict.ok)
            self.assertTrue(
                any("re-form" in p for p in verdict.problems),
                verdict.problems,
            )


class TargetedRenumberOrderTests(unittest.TestCase):
    """Two doubled counts cured in one change set: the targets
    are the week's next counts in the renames' landing order —
    DD #2903's shape (three renames, at this fixture's scale)."""

    def make_two_doubles_repo(self, root: Path) -> Path:
        unreleased = root / "changelog" / "unreleased"
        unreleased.mkdir(parents=True)
        (unreleased / ".gitkeep").write_text("", encoding="utf-8")
        (root / "changelog" / "mode").write_text(
            "mode: weekly\n", encoding="utf-8"
        )
        (root / "changelog" / "epoch").write_text(
            "epoch: 2026-12-08\n", encoding="utf-8"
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
        git(root, "commit", "-qm", "scaffolding", env=dated("2026-12-22"))
        for name, day in (
            ("0.3.1-a-first.md", "2026-12-23"),
            ("0.3.1-a-second.md", "2026-12-24"),
            ("0.3.2-b-first.md", "2026-12-25"),
            ("0.3.2-b-second.md", "2026-12-26"),
            ("0.3.3-c.md", "2026-12-27"),
        ):
            (unreleased / name).write_text(PATCH, encoding="utf-8", newline="\n")
            git(root, "add", "-A")
            git(root, "commit", "-qm", f"{name} lands", env=dated(day))
        return root

    def test_two_doubles_take_the_next_counts_in_landing_order(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self.make_two_doubles_repo(Path(tmp))
            git(root, "checkout", "-q", "-b", "cure")
            unreleased = root / "changelog" / "unreleased"
            git(root, "mv", "changelog/unreleased/0.3.1-a-second.md",
                "changelog/unreleased/0.3.4-a-second.md")
            git(root, "mv", "changelog/unreleased/0.3.2-b-second.md",
                "changelog/unreleased/0.3.5-b-second.md")
            (unreleased / "next-count-corrections.md").write_text(
                "bump: patch\nship: no\nkind: fixed\n\n"
                "Correction: two counts in week 3 stood taken "
                "twice. `0.3.1-a-second.md` stands as "
                "`0.3.4-a-second.md` and `0.3.2-b-second.md` as "
                "`0.3.5-b-second.md`, prose, bump and kind "
                "byte-identical.\n",
                encoding="utf-8", newline="\n",
            )
            git(root, "add", "-A")
            git(root, "commit", "-qm", "the targeted renumber")
            verdict = check_against(root, "main")
            self.assertTrue(verdict.ok, verdict.problems)
            self.assertEqual(verdict.assigned, 2)

    def test_swapped_targets_are_named(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self.make_two_doubles_repo(Path(tmp))
            git(root, "checkout", "-q", "-b", "cure")
            unreleased = root / "changelog" / "unreleased"
            git(root, "mv", "changelog/unreleased/0.3.1-a-second.md",
                "changelog/unreleased/0.3.5-a-second.md")
            git(root, "mv", "changelog/unreleased/0.3.2-b-second.md",
                "changelog/unreleased/0.3.4-b-second.md")
            (unreleased / "next-count-corrections.md").write_text(
                "bump: patch\nship: no\nkind: fixed\n\n"
                "Correction: two counts in week 3 stood taken "
                "twice. `0.3.1-a-second.md` stands as "
                "`0.3.5-a-second.md` and `0.3.2-b-second.md` as "
                "`0.3.4-b-second.md`, prose, bump and kind "
                "byte-identical.\n",
                encoding="utf-8", newline="\n",
            )
            git(root, "add", "-A")
            git(root, "commit", "-qm", "the targeted renumber")
            verdict = check_against(root, "main")
            self.assertFalse(verdict.ok)
            self.assertTrue(
                any("0.3.4-a-second.md" in p for p in verdict.problems),
                verdict.problems,
            )


if __name__ == "__main__":
    unittest.main()
