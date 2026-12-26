from changelogkit import *  # noqa: F401,F403
import tempfile
import unittest
from pathlib import Path
from gameright.core import changelog as cl
from changelogkit import CHANGELOG_TEXT, ENTRY_MINOR_SHIP, ENTRY_PATCH_QUIET, ENTRY_RESET, LEGACY_CHANGELOG, changeset, entry, named_release_changeset


class ParseEntryTests(unittest.TestCase):
    def test_valid_entry(self):
        parsed = entry("0.2.0-context-command.md", ENTRY_MINOR_SHIP)
        self.assertEqual(parsed.label, cl.Version(0, 2, 0))
        self.assertEqual(parsed.slug, "context-command")
        self.assertEqual(parsed.bump, "minor")
        self.assertTrue(parsed.ship)
        self.assertEqual(parsed.summary, "A new thing landed.")

    def test_bad_filename(self):
        with self.assertRaises(cl.EntryError):
            entry("context-command.md", ENTRY_MINOR_SHIP)

    def test_missing_bump(self):
        with self.assertRaises(cl.EntryError):
            entry("0.2.0-x.md", "ship: yes\n\nSummary.\n")

    def test_missing_ship(self):
        with self.assertRaises(cl.EntryError):
            entry("0.2.0-x.md", "bump: patch\n\nSummary.\n")

    def test_empty_summary(self):
        with self.assertRaises(cl.EntryError):
            entry("0.2.0-x.md", "bump: patch\nship: no\nkind: fixed\n\n")

    def test_reset_header_parses(self):
        parsed = entry("0.1.0-gameright-rename.md", ENTRY_RESET)
        self.assertEqual(parsed.reset, cl.Version(0, 1, 0))
        self.assertIsNone(entry("0.2.0-x.md", ENTRY_PATCH_QUIET).reset)

    def test_reset_header_bad_version(self):
        with self.assertRaises(cl.EntryError):
            entry("0.1.0-x.md", "bump: patch\nship: no\nkind: changed\nreset: soon\n\nRestart.\n")

    def test_load_entries_skips_non_entries_and_reports_bad_ones(self):
        with tempfile.TemporaryDirectory() as tmp:
            unreleased = Path(tmp)
            (unreleased / "0.2.0-good.md").write_text(ENTRY_PATCH_QUIET, encoding="utf-8")
            (unreleased / "0.2.0-bad.md").write_text("no header\n", encoding="utf-8")
            (unreleased / ".gitkeep").write_text("", encoding="utf-8")
            entries, problems = cl.load_entries(unreleased)
            self.assertEqual([e.name for e in entries], ["0.2.0-good.md"])
            self.assertEqual(len(problems), 1)
            self.assertIn("0.2.0-bad.md", problems[0])
        # Control: a tree holding only the good entry loads clean.
        with tempfile.TemporaryDirectory() as tmp:
            unreleased = Path(tmp)
            (unreleased / "0.2.0-good.md").write_text(ENTRY_PATCH_QUIET, encoding="utf-8")
            entries, problems = cl.load_entries(unreleased)
            self.assertEqual([e.name for e in entries], ["0.2.0-good.md"])
            self.assertEqual(problems, [])


class DiffTests(unittest.TestCase):
    def test_parse_diff_and_rename(self):
        pairs = cl.parse_diff(
            "M\tsrc/wdbtools/cli.py\n"
            "A\tchangelog/unreleased/0.2.0-x.md\n"
            "R100\told.md\tchangelog/unreleased/0.2.0-y.md\n"
        )
        self.assertIn(("M", "src/wdbtools/cli.py"), pairs)
        self.assertIn(("A", "changelog/unreleased/0.2.0-x.md"), pairs)
        self.assertIn(("D", "old.md"), pairs)
        self.assertIn(("A", "changelog/unreleased/0.2.0-y.md"), pairs)


class NamedReleaseHeldTests(unittest.TestCase):
    """Issue #1212: under a named release (a reset at or above
    the base), a leftover carrying ``ship: no`` is held — excluded
    from the no-pending rule and named as held — while an
    unshipped ``ship: yes`` leftover still blocks. The exclusion
    is scoped to this branch: the two tests after the pair pin
    the standing rules it does not reach."""

    def test_named_release_leaves_a_ship_no_entry_held(self):
        held = entry("0.3.5-held.md", ENTRY_PATCH_QUIET)
        verdict = cl.check_changeset(named_release_changeset(pending=[held]))
        self.assertTrue(verdict.ok, verdict.problems)
        self.assertEqual(verdict.mode, "release")
        self.assertEqual(verdict.held, 1)
        self.assertEqual(verdict.held_names, ["0.3.5-held.md"])
        self.assertEqual(verdict.tolerated, 0)

    def test_named_release_still_refuses_an_unshipped_ship_yes_entry(self):
        leftover = entry("0.3.5-other.md", ENTRY_MINOR_SHIP)
        verdict = cl.check_changeset(
            named_release_changeset(pending=[leftover])
        )
        self.assertFalse(verdict.ok)
        self.assertTrue(
            any(
                "leaves no entries pending" in p and "0.3.5-other.md" in p
                for p in verdict.problems
            ),
            verdict.problems,
        )
        self.assertEqual(verdict.held, 0)

    def test_named_release_names_both_halves_at_once(self):
        held = entry("0.3.5-held.md", ENTRY_PATCH_QUIET)
        leftover = entry("0.3.5-other.md", ENTRY_MINOR_SHIP)
        verdict = cl.check_changeset(
            named_release_changeset(pending=[held, leftover])
        )
        self.assertFalse(verdict.ok)
        self.assertEqual(verdict.held_names, ["0.3.5-held.md"])
        self.assertTrue(
            any(
                "leaves no entries pending" in p
                and "0.3.5-other.md" in p
                and "0.3.5-held.md" not in p
                for p in verdict.problems
            ),
            verdict.problems,
        )

    def test_a_true_restart_still_consumes_a_ship_no_leftover(self):
        # The scoping's edge, pinned: a reset below the base
        # redraws the line, and the whole-pool rule stands for a
        # ship: no leftover there — it is not held.
        consumed = entry("0.1.0-gameright-rename.md", ENTRY_RESET)
        leftover = entry("0.2.2-next.md", ENTRY_PATCH_QUIET)
        verdict = cl.check_changeset(
            changeset(
                base=cl.Version(0, 2, 0),
                base_versions=[cl.Version(0, 2, 0), cl.Version(0, 1, 0)],
                removed=[consumed],
                pending=[leftover],
                changelog_changed=True,
                new_versions=[
                    cl.Version(0, 1, 0),
                    cl.Version(0, 2, 0),
                    cl.Version(0, 1, 0),
                ],
                version_file=cl.Version(0, 1, 0),
            )
        )
        self.assertFalse(verdict.ok)
        self.assertEqual(verdict.held, 0)
        self.assertTrue(
            any(
                "leaves no entries pending" in p and "0.2.2-next.md" in p
                for p in verdict.problems
            ),
            verdict.problems,
        )

    def test_a_derived_release_still_refuses_a_ship_no_leftover(self):
        # The other edge: no reset declared, so issue #152's
        # scoping judges — a ship: no entry deriving the release's
        # own version blocks as it always has; it is not held.
        consumed = entry("0.2.0-a.md", ENTRY_MINOR_SHIP)
        leftover = entry("0.2.0-b.md", ENTRY_PATCH_QUIET)
        verdict = cl.check_changeset(
            changeset(
                derivation="pooled",
                removed=[consumed],
                pending=[leftover],
                changelog_changed=True,
                new_versions=[cl.Version(0, 2, 0), cl.Version(0, 1, 0)],
                version_file=cl.Version(0, 2, 0),
            )
        )
        self.assertFalse(verdict.ok)
        self.assertEqual(verdict.held, 0)


class RealTreeDerivationTests(unittest.TestCase):
    def test_own_changelog_derives_the_current_line(self):
        # Regression pin (issue #65): GameRight's own CHANGELOG.md
        # derives exactly the base it derived before the heading-shape
        # widening — the 0.3.9 line, from the changelog, not the tags.
        # A release that moves the top heading updates this pin.
        root = Path(__file__).resolve().parents[3]
        text = (root / "CHANGELOG.md").read_text(encoding="utf-8")
        base, source = cl.base_from([], text)
        self.assertEqual(base, cl.Version(0, 3, 9))
        self.assertIn("CHANGELOG", source)


class UnreleasedBulletsTests(unittest.TestCase):
    def test_bullets_are_collected_and_normalized(self):
        self.assertEqual(
            cl.unreleased_bullets(LEGACY_CHANGELOG),
            ["A new thing landed. It spans two lines."],
        )

    def test_no_section_no_bullets(self):
        self.assertEqual(cl.unreleased_bullets(CHANGELOG_TEXT), [])
