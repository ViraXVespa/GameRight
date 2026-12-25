"""Changelog numbers for weekly repos (issue #1994): the fourth
derivation mode — an entry's label reads the calendar, not the
bump chain: ``0.<week>.<count>``, the week incrementing weekly
from the repo's declared epoch (``changelog/epoch``), the count
the landing's order within its week. In flight an entry claims
no number and the check judges it by its position-to-be; at
landing the step assigns the week's next count from the live
chain; on a landed tree the standing labels are judged against
the scheme. A repo adopting the mode renames its standing pool
in one re-form act, judged as a recomputation over the base
ref's own history."""
import io
import os
import subprocess
import tempfile
import unittest
from datetime import date
from pathlib import Path

import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "src"))

from gameright.core import changelog as cl
from gameright.core import changelogland as land_mod
from gameright.core import changelogpool as cp
from gameright.core import cli

PATCH = "bump: patch\nship: yes\nkind: fixed\n\nA change.\n"
PATCH_INTERNAL = "bump: patch\nship: no\nkind: fixed\n\nAn internal change.\n"
MINOR = "bump: minor\nship: yes\nkind: added\n\nA bigger change.\n"
CHANGELOG_TEXT = "# Changelog\n\n## 0.2.0 — 2026-12-08\n\nFoundation.\n"
EPOCH = date(2026, 12, 8)  # a Monday; week 1 runs Dec 8–14
WEEK3 = date(2026, 12, 25)  # week 3 runs Dec 22–28

# A standing weekly pool: two landings in week 1, one in week 2.
STANDING = [
    ("0.1.1-a.md", PATCH),
    ("0.1.2-b.md", PATCH),
    ("0.2.1-c.md", MINOR),
]


def entry(name: str, text: str) -> cl.Entry:
    return cl.parse_entry(name, text)


def changeset(**overrides) -> cl.ChangeSet:
    cs = cl.ChangeSet(
        base=cl.Version(0, 2, 0),
        base_versions=[cl.Version(0, 2, 0)],
        derivation="weekly",
        epoch=EPOCH,
        today=WEEK3,
    )
    for key, value in overrides.items():
        setattr(cs, key, value)
    return cs


def git(root: Path, *args: str, env: dict | None = None) -> str:
    full_env = dict(os.environ)
    if env:
        full_env.update(env)
    proc = subprocess.run(
        ["git", "-C", str(root), *args],
        check=True, capture_output=True, text=True, env=full_env,
    )
    return proc.stdout


def dated(day: str) -> dict:
    stamp = f"{day}T10:00:00-06:00"
    return {"GIT_AUTHOR_DATE": stamp, "GIT_COMMITTER_DATE": stamp}


def make_weekly_repo(root: Path, standing=STANDING) -> Path:
    """A committed weekly repo: the mode and epoch declared, the
    changelog standing at 0.2.0, the standing pool on main, a git
    identity configured (the landing step commits)."""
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
    for name, text in standing:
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


class DeclarationTests(unittest.TestCase):
    def test_weekly_declaration_reads(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_weekly_repo(Path(tmp))
            self.assertEqual(
                cl.read_mode(root / "changelog"), ("weekly", None)
            )
            self.assertEqual(
                cp.read_epoch(root / "changelog"), (EPOCH, None)
            )

    def test_a_bad_mode_problem_names_weekly_among_the_shapes(self):
        with tempfile.TemporaryDirectory() as tmp:
            changelog_dir = Path(tmp) / "changelog"
            changelog_dir.mkdir(parents=True)
            (changelog_dir / "mode").write_text(
                "mode: sideways\n", encoding="utf-8"
            )
            _mode, problem = cl.read_mode(changelog_dir)
            self.assertIsNotNone(problem)
            self.assertIn("weekly", problem)

    def test_epoch_declaration_tolerates_comments(self):
        self.assertEqual(
            cp.parse_epoch_declaration(
                "# the adoption week\nepoch: 2026-12-08\n"
            ),
            EPOCH,
        )

    def test_a_missing_epoch_is_a_problem_not_a_default(self):
        with tempfile.TemporaryDirectory() as tmp:
            epoch, problem = cp.read_epoch(Path(tmp))
            self.assertIsNone(epoch)
            self.assertIsNotNone(problem)

    def test_a_malformed_epoch_is_a_problem(self):
        with tempfile.TemporaryDirectory() as tmp:
            changelog_dir = Path(tmp) / "changelog"
            changelog_dir.mkdir(parents=True)
            (changelog_dir / "epoch").write_text(
                "epoch: next Tuesday\n", encoding="utf-8"
            )
            epoch, problem = cp.read_epoch(changelog_dir)
            self.assertIsNone(epoch)
            self.assertIsNotNone(problem)

    def test_working_name_is_an_entry_under_weekly(self):
        with tempfile.TemporaryDirectory() as tmp:
            unreleased = Path(tmp)
            (unreleased / "next-a.md").write_text(PATCH, encoding="utf-8")
            entries, problems = cl.load_entries(unreleased, "weekly")
            self.assertEqual(len(entries), 1)
            self.assertEqual(problems, [])


class WeekArithmeticTests(unittest.TestCase):
    def test_week_one_is_the_epochs_own_span(self):
        self.assertEqual(cp.week_number(EPOCH, date(2026, 12, 8)), 1)
        self.assertEqual(cp.week_number(EPOCH, date(2026, 12, 14)), 1)
        self.assertEqual(cp.week_number(EPOCH, date(2026, 12, 15)), 2)
        self.assertEqual(cp.week_number(EPOCH, WEEK3), 3)

    def test_a_day_before_the_epoch_raises(self):
        with self.assertRaises(cp.EntryError):
            cp.week_number(EPOCH, date(2026, 12, 7))

    def test_the_first_landing_of_a_week_takes_count_one(self):
        self.assertEqual(cp.weekly_label(EPOCH, WEEK3, []), cl.Version(0, 3, 1))

    def test_the_count_reads_the_weeks_standing_counts_only(self):
        pending = [
            entry("0.3.1-a.md", PATCH),
            entry("0.3.2-b.md", PATCH),
            entry("0.2.9-c.md", PATCH),  # another week's count
            entry("1.3.9-d.md", PATCH),  # outside the scheme's line
        ]
        self.assertEqual(
            cp.weekly_label(EPOCH, WEEK3, pending), cl.Version(0, 3, 3)
        )

    def test_weekly_derivation_is_the_chain_end(self):
        pool = [entry(name, text) for name, text in STANDING]
        self.assertEqual(
            cl.derive_version(cl.Version(0, 2, 0), pool, "weekly"),
            cl.Version(0, 2, 1),
        )


class InFlightCheckTests(unittest.TestCase):
    def standing(self) -> list[cl.Entry]:
        return [entry(name, text) for name, text in STANDING]

    def test_working_entry_is_judged_by_its_position_to_be(self):
        new = entry("next-new-thing.md", PATCH)
        cs = changeset(
            touched=[new], added_names={"next-new-thing.md"},
            base_pending=self.standing(), pending=[*self.standing(), new],
        )
        verdict = cl.check_changeset(cs)
        self.assertTrue(verdict.ok, verdict.problems)
        # Week 3 stands empty in the base pool, so the position
        # is its first count.
        self.assertEqual(
            verdict.positions["next-new-thing.md"], cl.Version(0, 3, 1)
        )

    def test_a_carried_label_is_provisional_too(self):
        new = entry("0.3.7-mine.md", PATCH)
        cs = changeset(
            touched=[new], added_names={"0.3.7-mine.md"},
            base_pending=self.standing(), pending=[*self.standing(), new],
        )
        verdict = cl.check_changeset(cs)
        self.assertTrue(verdict.ok, verdict.problems)
        self.assertEqual(
            verdict.positions["0.3.7-mine.md"], cl.Version(0, 3, 1)
        )

    def test_a_reset_declaration_is_named(self):
        text = "bump: patch\nship: yes\nkind: fixed\nreset: 0.9.0\n\nA change.\n"
        new = entry("next-restart.md", text)
        cs = changeset(
            touched=[new], added_names={"next-restart.md"},
            base_pending=self.standing(), pending=[*self.standing(), new],
        )
        verdict = cl.check_changeset(cs)
        self.assertFalse(verdict.ok)
        self.assertTrue(
            any("no reset" in p for p in verdict.problems),
            verdict.problems,
        )


class LandingTests(unittest.TestCase):
    def test_working_entry_is_assigned_the_weeks_next_count(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_weekly_repo(Path(tmp))
            git(root, "checkout", "-q", "-b", "feature")
            add_entry(root, "next-new-thing.md", PATCH, "change")
            outcome = land_mod.land(root, "main", today=WEEK3)
            self.assertTrue(outcome.committed)
            step = outcome.plan.steps[0]
            self.assertEqual(step.kind, "assign")
            self.assertEqual(step.new_name, "0.3.1-new-thing.md")
            verdict = check_against(root, "main")
            self.assertTrue(verdict.ok, verdict.problems)

    def test_a_taken_count_is_assigned_the_next_not_corrected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_weekly_repo(Path(tmp))
            git(root, "checkout", "-q", "-b", "feature")
            add_entry(root, "0.3.1-mine.md", PATCH, "feature change")
            git(root, "checkout", "-q", "main")
            add_entry(root, "0.3.1-theirs.md", PATCH, "the landing ahead")
            git(root, "checkout", "-q", "feature")
            outcome = land_mod.land(root, "main", today=WEEK3)
            step = outcome.plan.steps[0]
            self.assertEqual(step.kind, "assign")
            self.assertEqual(step.new_name, "0.3.2-mine.md")
            verdict = check_against(root, "main")
            self.assertTrue(verdict.ok, verdict.problems)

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
