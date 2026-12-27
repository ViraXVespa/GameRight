from changelogweeklykit import *  # noqa: F401,F403
import tempfile
import unittest
from datetime import date
from pathlib import Path
from gameright.core import changelog as cl
from gameright.core import changelogland as land_mod
from gameright.core import changelogpool as cp
from changelogweeklykit import EPOCH, PATCH, STANDING, WEEK3, add_entry, changeset, check_against, entry, git, local_check, make_weekly_repo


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

    def test_working_entry_is_judged_by_its_form_only(self):
        new = entry("next-new-thing.md", PATCH)
        cs = changeset(
            touched=[new], added_names={"next-new-thing.md"},
            base_pending=self.standing(), pending=[*self.standing(), new],
        )
        verdict = cl.check_changeset(cs)
        self.assertTrue(verdict.ok, verdict.problems)
        # No number is judged in flight (GR #2027): the count is
        # the merge act's to assign, so no position-to-be stands
        # on the verdict for a weekly entry.
        self.assertEqual(verdict.positions, {})

    def test_a_carried_label_is_refused_as_a_form_problem(self):
        new = entry("0.3.7-mine.md", PATCH)
        cs = changeset(
            touched=[new], added_names={"0.3.7-mine.md"},
            base_pending=self.standing(), pending=[*self.standing(), new],
        )
        verdict = cl.check_changeset(cs)
        self.assertFalse(verdict.ok)
        named = [p for p in verdict.problems if "0.3.7-mine.md" in p]
        self.assertTrue(named, verdict.problems)
        self.assertIn("next-mine.md", named[0])
        self.assertIn("assigned at the merge", named[0])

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
