"""Changelog command tests: entries, derivation, change sets, assembly."""
import io
import os
import subprocess
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "src"))

from gameright.core import changelog as cl
from gameright.core import cli
from gameright.core.found import RootRefusal

ENTRY_MINOR_SHIP = "bump: minor\nship: yes\nkind: added\n\nA new thing landed.\n"
ENTRY_PATCH_QUIET = "bump: patch\nship: no\nkind: fixed\n\nA small internal fix.\n"
ENTRY_RESET = "bump: patch\nship: no\nkind: changed\nreset: 0.1.0\n\nThe version line restarts.\n"

CHANGELOG_TEXT = (
    "# Changelog\n"
    "\n"
    "Plain semver, this repo's own cadence.\n"
    "\n"
    "## 0.1.0 — 2026-12-07\n"
    "\n"
    "Foundation scaffold.\n"
)

# A Keep-a-Changelog-shaped file: bracketed version headings under an
# Unreleased section (issue #65's subject shape).
BRACKETED_CHANGELOG = (
    "# Changelog\n"
    "\n"
    "All notable changes to this project are documented here.\n"
    "\n"
    "## [Unreleased]\n"
    "\n"
    "## [0.3.0] - 2026-11-20\n"
    "\n"
    "The cockpit update.\n"
    "\n"
    "## [0.2.0] - 2026-10-01\n"
    "\n"
    "Earlier.\n"
)


def entry(name: str, text: str) -> cl.Entry:
    return cl.parse_entry(name, text)


def make_repo(root: Path, entries: dict[str, str] | None = None) -> Path:
    """A minimal tools-shaped tree: changelog, unreleased pool, versions."""
    unreleased = root / "changelog" / "unreleased"
    unreleased.mkdir(parents=True)
    (unreleased / ".gitkeep").write_text("", encoding="utf-8")
    (root / "CHANGELOG.md").write_text(CHANGELOG_TEXT, encoding="utf-8")
    package = root / "src" / "wdbtools"
    package.mkdir(parents=True)
    (package / "__init__.py").write_text(
        '"""Tools."""\n\n__version__ = "0.1.0"\n', encoding="utf-8"
    )
    (root / "pyproject.toml").write_text(
        '[project]\nname = "wdbtools"\nversion = "0.1.0"\n', encoding="utf-8"
    )
    for name, text in (entries or {}).items():
        (unreleased / name).write_text(text, encoding="utf-8")
    return root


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


class VersionTests(unittest.TestCase):
    def test_apply_bump(self):
        base = cl.Version(0, 1, 0)
        self.assertEqual(cl.apply_bump(base, "patch"), cl.Version(0, 1, 1))
        self.assertEqual(cl.apply_bump(base, "minor"), cl.Version(0, 2, 0))
        # Below 1.0 a breaking declaration steps the minor position
        # too (SemVer §4's reading, issue #851 — the full table
        # stands in CompatibilityBumpTests).
        self.assertEqual(cl.apply_bump(base, "major"), cl.Version(0, 2, 0))

    def test_largest_bump_wins(self):
        self.assertEqual(cl.largest_bump(["patch", "minor", "patch"]), "minor")
        self.assertIsNone(cl.largest_bump([]))

    def test_base_prefers_changelog_over_tags(self):
        # The changelog is the ordered record of releases; the tag set
        # can carry a superseded lineage's tags after a restart, so the
        # largest tag no longer wins. (Pinned the other way before the
        # GameRight restart, 2026-12-07.)
        base, source = cl.base_from(["v0.1.0", "v0.10.0", "v0.2.0"], CHANGELOG_TEXT)
        self.assertEqual(base, cl.Version(0, 1, 0))
        self.assertIn("CHANGELOG", source)
        # And with no tags at all, the changelog is still the base.
        base, source = cl.base_from([], CHANGELOG_TEXT)
        self.assertEqual(base, cl.Version(0, 1, 0))
        self.assertIn("CHANGELOG", source)

    def test_base_uses_latest_tag_when_changelog_has_no_version(self):
        base, source = cl.base_from(["v0.1.0", "v0.10.0"], "# Changelog\n\nNo releases yet.\n")
        self.assertEqual(base, cl.Version(0, 10, 0))
        self.assertIn("tag", source)

    def test_base_recognizes_v_prefixed_heading(self):
        text = "# Changelog\n\n## v0.3.4 — 2026-11-20\n\nNotes.\n"
        base, source = cl.base_from([], text)
        self.assertEqual(base, cl.Version(0, 3, 4))
        self.assertIn("CHANGELOG", source)

    def test_base_recognizes_bracketed_headings(self):
        for heading in (
            "## [0.3.4] - 2026-11-20",
            "## [v0.3.4] - 2026-11-20",
            "## [0.3.4]",
        ):
            base, source = cl.base_from([], f"# Changelog\n\n{heading}\n\nNotes.\n")
            self.assertEqual(base, cl.Version(0, 3, 4), heading)
            self.assertIn("CHANGELOG", source, heading)

    def test_base_mixed_shapes_newest_by_position_wins(self):
        # Position decides, not shape: a foreign heading above
        # GameRight's own shape is the newest record, and the other
        # way around derives from the plain heading on top.
        foreign_first = (
            "# Changelog\n\n"
            "## [0.5.0] - 2026-11-20\n\nNewer.\n\n"
            "## 0.3.0 — 2026-10-01\n\nOlder.\n"
        )
        base, _source = cl.base_from([], foreign_first)
        self.assertEqual(base, cl.Version(0, 5, 0))
        plain_first = (
            "# Changelog\n\n"
            "## 0.5.0 — 2026-11-20\n\nNewer.\n\n"
            "## [0.3.0] - 2026-10-01\n\nOlder.\n"
        )
        base, _source = cl.base_from([], plain_first)
        self.assertEqual(base, cl.Version(0, 5, 0))

    def test_base_refuses_unparseable_version_headings(self):
        # Headings that announce a version but parse under no
        # recognized shape: derivation refuses, naming the heading,
        # instead of silently adopting the git tag as the base.
        # (Issue #65 — the silent fallback bit the benchmark setup,
        # which needed a hand-made local tag as the remedy.)
        for heading in ("## 1.2", "## v2", "## [1.2]", "## [1.2.3"):
            text = f"# Changelog\n\n{heading}\n\nNotes.\n"
            with self.assertRaises(cl.EntryError, msg=heading) as caught:
                cl.base_from(["v0.1.0"], text)
            self.assertIn(heading, str(caught.exception))
            self.assertIn("does not parse as one", str(caught.exception))

    def test_base_unparseable_heading_below_a_parseable_one_does_not_refuse(self):
        # The refusal fires only when NO heading parses; a broken old
        # heading under a readable newest one does not block it.
        text = (
            "# Changelog\n\n"
            "## 0.3.0 — 2026-11-20\n\nNewer.\n\n"
            "## 0.2\n\nA broken old heading.\n"
        )
        base, _source = cl.base_from([], text)
        self.assertEqual(base, cl.Version(0, 3, 0))

    def test_base_non_version_headings_still_fall_back_to_tag(self):
        # No version-looking headings at all — an Unreleased section
        # is not one — keeps the fresh-repo tag fallback.
        text = "# Changelog\n\n## [Unreleased]\n\nNothing released yet.\n"
        base, source = cl.base_from(["v0.2.0"], text)
        self.assertEqual(base, cl.Version(0, 2, 0))
        self.assertIn("tag", source)

    def test_next_version(self):
        entries = [
            entry("0.1.1-a.md", ENTRY_PATCH_QUIET),
            entry("0.2.0-b.md", ENTRY_MINOR_SHIP),
        ]
        self.assertEqual(cl.next_version(cl.Version(0, 1, 0), entries), cl.Version(0, 2, 0))
        self.assertIsNone(cl.next_version(cl.Version(0, 1, 0), []))

    def test_next_version_honors_declared_reset(self):
        entries = [
            entry("0.2.1-a.md", ENTRY_PATCH_QUIET),
            entry("0.1.0-gameright-rename.md", ENTRY_RESET),
        ]
        self.assertEqual(
            cl.next_version(cl.Version(0, 2, 0), entries), cl.Version(0, 1, 0)
        )

    def test_conflicting_resets_raise(self):
        entries = [
            entry("0.1.0-a.md", ENTRY_RESET),
            entry("0.3.0-b.md", "bump: patch\nship: no\nkind: changed\nreset: 0.3.0\n\nAnother.\n"),
        ]
        with self.assertRaises(cl.EntryError):
            cl.declared_reset(entries)

    def test_declared_version_prefers_the_reset_declaration(self):
        labelled = entry("0.2.1-a.md", ENTRY_PATCH_QUIET)
        self.assertEqual(cl.declared_version(labelled), cl.Version(0, 2, 1))
        declaring = entry(
            "0.3.0-b.md",
            "bump: patch\nship: no\nkind: changed\nreset: 0.2.0\n\nA declared restart.\n",
        )
        self.assertEqual(cl.declared_version(declaring), cl.Version(0, 2, 0))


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


def changeset(**overrides) -> cl.ChangeSet:
    cs = cl.ChangeSet(base=cl.Version(0, 1, 0), base_versions=[cl.Version(0, 1, 0)])
    for key, value in overrides.items():
        setattr(cs, key, value)
    return cs


class CheckChangesetTests(unittest.TestCase):
    def test_normal_change_ok(self):
        new = entry("0.2.0-context-command.md", ENTRY_MINOR_SHIP)
        verdict = cl.check_changeset(
            changeset(touched=[new], added_names={new.name}, pending=[new])
        )
        self.assertTrue(verdict.ok, verdict.problems)
        self.assertEqual(verdict.mode, "entry")
        self.assertEqual(verdict.version, cl.Version(0, 2, 0))
        self.assertTrue(verdict.ships)

    def test_no_entry_fails(self):
        verdict = cl.check_changeset(changeset())
        self.assertFalse(verdict.ok)
        self.assertTrue(any("no changelog entry" in p for p in verdict.problems))

    def test_two_entries_fail(self):
        a = entry("0.2.0-a.md", ENTRY_MINOR_SHIP)
        b = entry("0.1.1-b.md", ENTRY_PATCH_QUIET)
        verdict = cl.check_changeset(
            changeset(touched=[a, b], added_names={a.name, b.name}, pending=[a, b])
        )
        self.assertFalse(verdict.ok)

    def test_filename_collision_fails(self):
        new = entry("0.2.0-context-command.md", ENTRY_MINOR_SHIP)
        verdict = cl.check_changeset(
            changeset(
                touched=[new],
                added_names={new.name},
                pending=[new],
                base_entry_names={new.name},
            )
        )
        self.assertFalse(verdict.ok)
        self.assertTrue(any("collides" in p for p in verdict.problems))

    def test_format_only_corrections_ride_beside_the_changes_entry(self):
        # The kind: migration's shape (issue #850): the base pool's
        # entries carry no category; the change classifies them —
        # a header line added, every declaration and the summary
        # byte-identical — and adds its own one entry. The
        # classifications are not the change's entries.
        base_a = cl.parse_entry(
            "0.3.3-a.md", "bump: patch\nship: no\n\nA standing fix.\n",
            require_kind=False,
        )
        base_b = cl.parse_entry(
            "0.3.3-b.md", "bump: minor\nship: yes\n\nA standing feature.\n",
            require_kind=False,
        )
        fixed_a = entry(
            "0.3.3-a.md", "bump: patch\nship: no\nkind: fixed\n\nA standing fix.\n"
        )
        fixed_b = entry(
            "0.3.3-b.md",
            "bump: minor\nship: yes\nkind: added\n\nA standing feature.\n",
        )
        new = entry("0.5.0-new.md", ENTRY_MINOR_SHIP)
        verdict = cl.check_changeset(
            changeset(
                touched=[fixed_a, fixed_b, new],
                added_names={new.name},
                pending=[fixed_a, fixed_b, new],
                base_pending=[base_a, base_b],
                base_entry_names={base_a.name, base_b.name},
                derivation="pooled",
            )
        )
        self.assertTrue(verdict.ok, verdict.problems)

    def test_a_correction_that_changes_the_summary_counts(self):
        base_a = cl.parse_entry(
            "0.3.3-a.md", "bump: patch\nship: no\n\nA standing fix.\n",
            require_kind=False,
        )
        rewritten = entry(
            "0.3.3-a.md",
            "bump: patch\nship: no\nkind: fixed\n\nA rewritten summary.\n",
        )
        new = entry("0.5.0-new.md", ENTRY_MINOR_SHIP)
        verdict = cl.check_changeset(
            changeset(
                touched=[rewritten, new],
                added_names={new.name},
                pending=[rewritten, new],
                base_pending=[base_a],
                base_entry_names={base_a.name},
                derivation="pooled",
            )
        )
        self.assertFalse(verdict.ok)
        self.assertTrue(
            any("more than one" in p for p in verdict.problems),
            verdict.problems,
        )

    def test_census_corrections_ride_beside_the_changes_entry(self):
        # The banned-word census's shape (issue #1900): standing
        # entries whose summaries carry the tree's declared banned
        # family's words are corrected to the family's declared
        # plain forms — every declaration identical, the summary's
        # remaining tokens identical — beside the change's own
        # entry. The corrections are not the change's entries.
        classes = ((("denominat",), ("name", "names", "named", "naming")),)
        base_a = entry(
            "0.3.3-a.md",
            "bump: patch\nship: no\nkind: fixed\n\n"
            "The store stands denominated as the flagship.\n",
        )
        fixed_a = entry(
            "0.3.3-a.md",
            "bump: patch\nship: no\nkind: fixed\n\n"
            "The store stands named as the flagship.\n",
        )
        base_b = entry(
            "0.3.3-b.md",
            "bump: minor\nship: yes\nkind: added\n\n"
            "The denomination is the cure, as weighed.\n",
        )
        fixed_b = entry(
            "0.3.3-b.md",
            "bump: minor\nship: yes\nkind: added\n\n"
            "The naming is the cure, as weighed.\n",
        )
        new = entry("0.5.0-new.md", ENTRY_MINOR_SHIP)
        verdict = cl.check_changeset(
            changeset(
                touched=[fixed_a, fixed_b, new],
                added_names={new.name},
                pending=[fixed_a, fixed_b, new],
                base_pending=[base_a, base_b],
                base_entry_names={base_a.name, base_b.name},
                derivation="pooled",
                banned_classes=classes,
            )
        )
        self.assertTrue(verdict.ok, verdict.problems)

    def test_a_census_shaped_correction_moving_more_counts(self):
        # The same shape with one substantive word moved beside
        # the substitution: the carve-out is verified, and this
        # correction is not it — it counts, and beside the
        # change's own entry the change carries two.
        classes = ((("denominat",), ("name", "names", "named", "naming")),)
        base_a = entry(
            "0.3.3-a.md",
            "bump: patch\nship: no\nkind: fixed\n\n"
            "The store stands denominated as the flagship.\n",
        )
        moved = entry(
            "0.3.3-a.md",
            "bump: patch\nship: no\nkind: fixed\n\n"
            "The archive stands named as the flagship.\n",
        )
        new = entry("0.5.0-new.md", ENTRY_MINOR_SHIP)
        verdict = cl.check_changeset(
            changeset(
                touched=[moved, new],
                added_names={new.name},
                pending=[moved, new],
                base_pending=[base_a],
                base_entry_names={base_a.name},
                derivation="pooled",
                banned_classes=classes,
            )
        )
        self.assertFalse(verdict.ok)
        self.assertTrue(
            any("more than one" in p for p in verdict.problems),
            verdict.problems,
        )

    def test_a_correction_that_redeclares_the_category_counts(self):
        base_a = entry(
            "0.3.3-a.md", "bump: patch\nship: no\nkind: fixed\n\nA standing fix.\n"
        )
        regrouped = entry(
            "0.3.3-a.md", "bump: patch\nship: no\nkind: added\n\nA standing fix.\n"
        )
        new = entry("0.5.0-new.md", ENTRY_MINOR_SHIP)
        verdict = cl.check_changeset(
            changeset(
                touched=[regrouped, new],
                added_names={new.name},
                pending=[regrouped, new],
                base_pending=[base_a],
                base_entry_names={base_a.name},
                derivation="pooled",
            )
        )
        self.assertFalse(verdict.ok)

    def test_format_corrections_alone_need_no_entry_of_their_own(self):
        base_a = cl.parse_entry(
            "0.3.3-a.md", "bump: patch\nship: no\n\nA standing fix.\n",
            require_kind=False,
        )
        fixed_a = entry(
            "0.3.3-a.md", "bump: patch\nship: no\nkind: fixed\n\nA standing fix.\n"
        )
        verdict = cl.check_changeset(
            changeset(
                touched=[fixed_a],
                pending=[fixed_a],
                base_pending=[base_a],
                base_entry_names={base_a.name},
                derivation="pooled",
            )
        )
        self.assertTrue(verdict.ok, verdict.problems)

    def test_correcting_a_pending_entry_is_not_a_collision(self):
        fixed = entry("0.2.0-context-command.md", ENTRY_MINOR_SHIP)
        verdict = cl.check_changeset(
            changeset(
                touched=[fixed],  # modified, not added
                pending=[fixed],
                base_entry_names={fixed.name},
            )
        )
        self.assertTrue(verdict.ok, verdict.problems)

    def test_release_ok(self):
        consumed = entry("0.2.0-context-command.md", ENTRY_MINOR_SHIP)
        verdict = cl.check_changeset(
            changeset(
                removed=[consumed],
                changelog_changed=True,
                new_versions=[cl.Version(0, 2, 0), cl.Version(0, 1, 0)],
                version_file=cl.Version(0, 2, 0),
            )
        )
        self.assertTrue(verdict.ok, verdict.problems)
        self.assertEqual(verdict.mode, "release")
        self.assertEqual(verdict.version, cl.Version(0, 2, 0))
        self.assertTrue(verdict.ships)

    def test_release_with_declared_reset_ok(self):
        # A restart release: the target already heads a section of the
        # superseded lineage's record (base_versions), and no bump of
        # the base derives it — the consumed entry's reset declares it.
        consumed = entry("0.1.0-gameright-rename.md", ENTRY_RESET)
        other = entry("0.2.1-godot-qa-kit.md", ENTRY_PATCH_QUIET)
        verdict = cl.check_changeset(
            changeset(
                base=cl.Version(0, 2, 0),
                base_versions=[cl.Version(0, 2, 0), cl.Version(0, 1, 0)],
                removed=[consumed, other],
                changelog_changed=True,
                new_versions=[
                    cl.Version(0, 1, 0),
                    cl.Version(0, 2, 0),
                    cl.Version(0, 1, 0),
                ],
                version_file=cl.Version(0, 1, 0),
            )
        )
        self.assertTrue(verdict.ok, verdict.problems)
        self.assertEqual(verdict.mode, "release")
        self.assertEqual(verdict.version, cl.Version(0, 1, 0))

    def test_release_restart_created_and_consumed_in_one_change_ok(self):
        # The restart's declaring entry never exists at the base — it
        # was written for this release and consumed by it — so no
        # consumed entry declares a reset. The check recognizes the
        # restart by its shape: a new top version below the base, which
        # no bump can produce, with the version file matching it.
        consumed = entry("0.2.1-godot-qa-kit.md", ENTRY_PATCH_QUIET)
        verdict = cl.check_changeset(
            changeset(
                base=cl.Version(0, 2, 0),
                base_versions=[cl.Version(0, 2, 0), cl.Version(0, 1, 0)],
                removed=[consumed],
                changelog_changed=True,
                new_versions=[
                    cl.Version(0, 1, 0),
                    cl.Version(0, 2, 0),
                    cl.Version(0, 1, 0),
                ],
                version_file=cl.Version(0, 1, 0),
            )
        )
        self.assertTrue(verdict.ok, verdict.problems)
        self.assertEqual(verdict.mode, "release")
        self.assertEqual(verdict.version, cl.Version(0, 1, 0))

    def test_release_restart_with_mismatched_version_file_fails(self):
        consumed = entry("0.2.1-godot-qa-kit.md", ENTRY_PATCH_QUIET)
        verdict = cl.check_changeset(
            changeset(
                base=cl.Version(0, 2, 0),
                base_versions=[cl.Version(0, 2, 0), cl.Version(0, 1, 0)],
                removed=[consumed],
                changelog_changed=True,
                new_versions=[
                    cl.Version(0, 1, 0),
                    cl.Version(0, 2, 0),
                    cl.Version(0, 1, 0),
                ],
                version_file=cl.Version(0, 2, 0),
            )
        )
        self.assertFalse(verdict.ok)

    def test_release_named_above_what_the_pool_derives_ok(self):
        # Issue #1192: the releaser names the version. The consumed
        # entry's pool derives 0.2.0, but the release is named 0.3.0 —
        # heading and package stamp agree on the name, the name is
        # new, and no derivation is consulted: the release passes.
        # The suggestion stands as advice (doc changelog next); it
        # names nothing and gates nothing.
        consumed = entry("0.2.0-context-command.md", ENTRY_MINOR_SHIP)
        verdict = cl.check_changeset(
            changeset(
                removed=[consumed],
                changelog_changed=True,
                new_versions=[cl.Version(0, 3, 0), cl.Version(0, 1, 0)],
                version_file=cl.Version(0, 3, 0),
            )
        )
        self.assertTrue(verdict.ok, verdict.problems)
        self.assertEqual(verdict.mode, "release")
        self.assertEqual(verdict.version, cl.Version(0, 3, 0))

    def test_release_with_a_stamp_off_the_name_fails(self):
        # The name's internal consistency is still judged: a package
        # stamp that disagrees with the release's stated name refuses.
        consumed = entry("0.2.0-context-command.md", ENTRY_MINOR_SHIP)
        verdict = cl.check_changeset(
            changeset(
                removed=[consumed],
                changelog_changed=True,
                new_versions=[cl.Version(0, 3, 0), cl.Version(0, 1, 0)],
                version_file=cl.Version(0, 2, 0),
            )
        )
        self.assertFalse(verdict.ok)
        self.assertTrue(
            any("the release is named 0.3.0" in p for p in verdict.problems),
            verdict.problems,
        )

    def test_release_reset_disagreeing_with_the_name_fails(self):
        # A consumed entry's reset declaration is the pool-carried
        # form of the release's name; a heading that names a
        # different version contradicts it, and the contradiction
        # refuses — the name is stated once, or not at all.
        consumed = entry("0.1.0-gameright-rename.md", ENTRY_RESET)
        verdict = cl.check_changeset(
            changeset(
                base=cl.Version(0, 2, 0),
                base_versions=[cl.Version(0, 2, 0), cl.Version(0, 1, 0)],
                removed=[consumed],
                changelog_changed=True,
                new_versions=[cl.Version(0, 2, 0), cl.Version(0, 1, 0)],
                version_file=cl.Version(0, 2, 0),
            )
        )
        self.assertFalse(verdict.ok)
        self.assertTrue(
            any("declares a restart to 0.1.0" in p for p in verdict.problems),
            verdict.problems,
        )

    def test_release_leaving_entries_pending_fails(self):
        consumed = entry("0.2.0-a.md", ENTRY_MINOR_SHIP)
        leftover = entry("0.2.0-b.md", ENTRY_PATCH_QUIET)
        verdict = cl.check_changeset(
            changeset(
                removed=[consumed],
                pending=[leftover],
                changelog_changed=True,
                new_versions=[cl.Version(0, 2, 0), cl.Version(0, 1, 0)],
                version_file=cl.Version(0, 2, 0),
            )
        )
        self.assertFalse(verdict.ok)

    def test_release_tolerates_a_labelled_next_pool(self):
        # Issue #152: entries labelled for a later version are the
        # labelled next pool; a release requires only its own
        # version's entries be clear.
        consumed = entry("0.2.0-a.md", ENTRY_MINOR_SHIP)
        next_pool = entry("0.2.1-b.md", ENTRY_PATCH_QUIET)
        verdict = cl.check_changeset(
            changeset(
                derivation="pooled",
                removed=[consumed],
                pending=[next_pool],
                changelog_changed=True,
                new_versions=[cl.Version(0, 2, 0), cl.Version(0, 1, 0)],
                version_file=cl.Version(0, 2, 0),
            )
        )
        self.assertTrue(verdict.ok, verdict.problems)
        self.assertEqual(verdict.mode, "release")
        self.assertEqual(verdict.tolerated, 1)

    def test_release_with_only_a_next_pool_pending_passes(self):
        # The limiting case of the same ruling: every leftover entry
        # is labelled later than the release's version.
        consumed = entry("0.2.0-a.md", ENTRY_MINOR_SHIP)
        later = [
            entry("0.2.1-b.md", ENTRY_PATCH_QUIET),
            entry("0.3.0-c.md", ENTRY_MINOR_SHIP),
        ]
        verdict = cl.check_changeset(
            changeset(
                derivation="pooled",
                removed=[consumed],
                pending=later,
                changelog_changed=True,
                new_versions=[cl.Version(0, 2, 0), cl.Version(0, 1, 0)],
                version_file=cl.Version(0, 2, 0),
            )
        )
        self.assertTrue(verdict.ok, verdict.problems)
        self.assertEqual(verdict.tolerated, 2)

    def test_release_leaving_an_earlier_labelled_entry_pending_fails(self):
        # A leftover labelled for an earlier version is not a next
        # pool: it is a stale label from a pool already gone, and it
        # blocks, named.
        consumed = entry("0.2.0-a.md", ENTRY_MINOR_SHIP)
        stale = entry("0.1.1-b.md", ENTRY_PATCH_QUIET)
        verdict = cl.check_changeset(
            changeset(
                derivation="pooled",
                removed=[consumed],
                pending=[stale],
                changelog_changed=True,
                new_versions=[cl.Version(0, 2, 0), cl.Version(0, 1, 0)],
                version_file=cl.Version(0, 2, 0),
            )
        )
        self.assertFalse(verdict.ok)
        self.assertTrue(any("0.1.1-b.md" in p for p in verdict.problems))
        self.assertEqual(verdict.tolerated, 0)

    def test_release_pending_reset_naming_the_release_version_fails(self):
        # A leftover whose reset declares the release's own version
        # belongs to this release whatever its label says: the
        # declaration pulls it into scope.
        consumed = entry("0.2.0-a.md", ENTRY_MINOR_SHIP)
        leftover = entry(
            "0.3.0-b.md",
            "bump: patch\nship: no\nkind: changed\nreset: 0.2.0\n\nA restart at 0.2.0.\n",
        )
        verdict = cl.check_changeset(
            changeset(
                removed=[consumed],
                pending=[leftover],
                changelog_changed=True,
                new_versions=[cl.Version(0, 2, 0), cl.Version(0, 1, 0)],
                version_file=cl.Version(0, 2, 0),
            )
        )
        self.assertFalse(verdict.ok)
        self.assertTrue(any("0.3.0-b.md" in p for p in verdict.problems))

    def test_release_sequential_tolerates_later_chain_steps(self):
        # Sequential mode, stated rather than assumed: chain steps
        # beyond the release's end are the chain's next steps — the
        # ruling's "later version" in chain terms — and may sit.
        consumed = [
            entry("0.1.1-a.md", ENTRY_PATCH_QUIET),
            entry("0.2.0-b.md", ENTRY_MINOR_SHIP),
        ]
        later_step = entry("0.2.1-c.md", ENTRY_PATCH_QUIET)
        verdict = cl.check_changeset(
            changeset(
                removed=consumed,
                pending=[later_step],
                changelog_changed=True,
                new_versions=[cl.Version(0, 2, 0), cl.Version(0, 1, 0)],
                version_file=cl.Version(0, 2, 0),
            )
        )
        self.assertTrue(verdict.ok, verdict.problems)
        self.assertEqual(verdict.tolerated, 1)

    def test_release_sequential_leaving_an_earlier_chain_step_pending_fails(self):
        # A chain step below the release's end is a step on the way
        # to it: left pending, the release's chain has a hole.
        consumed = entry("0.2.0-b.md", ENTRY_MINOR_SHIP)
        skipped = entry("0.1.1-a.md", ENTRY_PATCH_QUIET)
        verdict = cl.check_changeset(
            changeset(
                removed=[consumed],
                pending=[skipped],
                changelog_changed=True,
                new_versions=[cl.Version(0, 2, 0), cl.Version(0, 1, 0)],
                version_file=cl.Version(0, 2, 0),
            )
        )
        self.assertFalse(verdict.ok)
        self.assertTrue(any("0.1.1-a.md" in p for p in verdict.problems))

    def test_release_with_conflicting_pending_resets_fails(self):
        # Leftover entries whose reset declarations conflict declare
        # no derivable version at all: the release fails plainly
        # rather than tolerating them as a next pool.
        consumed = entry("0.2.0-a.md", ENTRY_MINOR_SHIP)
        leftovers = [
            entry(
                "0.3.0-b.md",
                "bump: patch\nship: no\nkind: changed\nreset: 0.3.0\n\nOne restart.\n",
            ),
            entry(
                "0.5.0-c.md",
                "bump: patch\nship: no\nkind: changed\nreset: 0.5.0\n\nAnother.\n",
            ),
        ]
        verdict = cl.check_changeset(
            changeset(
                removed=[consumed],
                pending=leftovers,
                changelog_changed=True,
                new_versions=[cl.Version(0, 2, 0), cl.Version(0, 1, 0)],
                version_file=cl.Version(0, 2, 0),
            )
        )
        self.assertFalse(verdict.ok)
        self.assertTrue(
            any("restart declarations conflict" in p for p in verdict.problems)
        )

    def test_restart_release_still_consumes_the_whole_pool(self):
        # A restart redraws the version line, so no label reads as
        # "later" across it: the whole-pool rule stands for restarts.
        consumed = entry("0.1.0-gameright-rename.md", ENTRY_RESET)
        other = entry("0.2.1-godot-qa-kit.md", ENTRY_PATCH_QUIET)
        leftover = entry("0.2.2-next.md", ENTRY_PATCH_QUIET)
        verdict = cl.check_changeset(
            changeset(
                base=cl.Version(0, 2, 0),
                base_versions=[cl.Version(0, 2, 0), cl.Version(0, 1, 0)],
                removed=[consumed, other],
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
        self.assertTrue(
            any("leaves no entries pending" in p for p in verdict.problems)
        )

    def test_deleted_entries_without_changelog_change_fail(self):
        consumed = entry("0.2.0-a.md", ENTRY_MINOR_SHIP)
        verdict = cl.check_changeset(changeset(removed=[consumed]))
        self.assertFalse(verdict.ok)
        self.assertEqual(verdict.mode, "invalid")


ENTRY_NAMED_RESET = (
    "bump: minor\nship: yes\nkind: changed\nreset: 0.3.5\n\n"
    "The releaser names 0.3.5.\n"
)


def named_release_changeset(**overrides) -> cl.ChangeSet:
    """The named-release shape (issue #1212): a release whose
    consumed entries carry a ``reset:`` declaration naming a
    version above the base — the standing mechanism by which a
    releaser-named version (issue #1192) reaches the check."""
    cs = changeset(
        base=cl.Version(0, 3, 4),
        base_versions=[cl.Version(0, 3, 4), cl.Version(0, 3, 3)],
        derivation="pooled",
        removed=[entry("0.3.5-named-release.md", ENTRY_NAMED_RESET)],
        changelog_changed=True,
        new_versions=[cl.Version(0, 3, 5), cl.Version(0, 3, 4)],
        version_file=cl.Version(0, 3, 5),
    )
    for key, value in overrides.items():
        setattr(cs, key, value)
    return cs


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


class EntriesToggleCheckTests(unittest.TestCase):
    """Issue #1216: the tree's recorded entries requirement,
    judged at the check. On (the default) the standing refusal
    stands; off, entry mode raises none of its own problems —
    while a deliberate changelog act still judges as itself."""

    def test_no_entry_is_refused_while_the_requirement_stands_on(self):
        verdict = cl.check_changeset(changeset())
        self.assertFalse(verdict.ok)
        self.assertTrue(
            any("no changelog entry" in p for p in verdict.problems),
            verdict.problems,
        )

    def test_no_entry_passes_when_the_tree_stands_off(self):
        verdict = cl.check_changeset(changeset(entries_required=False))
        self.assertTrue(verdict.ok, verdict.problems)
        self.assertEqual(verdict.mode, "entry")

    def test_two_entries_pass_when_the_tree_stands_off(self):
        # The counting idles with the requirement: a change
        # carrying entries in an off tree is not refused for
        # carrying them.
        first = entry("0.1.1-a.md", ENTRY_PATCH_QUIET)
        second = entry("0.1.2-b.md", ENTRY_PATCH_QUIET)
        verdict = cl.check_changeset(
            changeset(
                entries_required=False,
                touched=[first, second],
                added_names={first.name, second.name},
                pending=[first, second],
            )
        )
        self.assertTrue(verdict.ok, verdict.problems)

    def test_a_release_still_judges_as_itself_when_the_tree_stands_off(self):
        leftover = entry("0.3.5-other.md", ENTRY_MINOR_SHIP)
        verdict = cl.check_changeset(
            named_release_changeset(
                entries_required=False, pending=[leftover]
            )
        )
        self.assertFalse(verdict.ok)
        self.assertEqual(verdict.mode, "release")


class AssembleTests(unittest.TestCase):
    def test_assemble_writes_section_deletes_entries_stamps_versions(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_repo(
                Path(tmp),
                {
                    "0.2.0-context-command.md": ENTRY_MINOR_SHIP,
                    "0.1.1-small-fix.md": ENTRY_PATCH_QUIET,
                },
            )
            version, ships, count, _section = cl.assemble(
                root, "2026-12-07", version=cl.Version(0, 2, 0)
            )
            self.assertEqual(version, cl.Version(0, 2, 0))
            self.assertTrue(ships)
            self.assertEqual(count, 2)
            text = (root / "CHANGELOG.md").read_text(encoding="utf-8")
            self.assertLess(
                text.index("## [0.2.0] - 2026-12-07"), text.index("## 0.1.0")
            )
            self.assertLess(
                text.index("## [Unreleased]"), text.index("## [0.2.0]")
            )
            self.assertIn("### Added", text)
            self.assertIn("- A new thing landed.", text)
            self.assertIn("### Fixed", text)
            self.assertIn("- A small internal fix.", text)
            unreleased = root / "changelog" / "unreleased"
            self.assertEqual(
                [p.name for p in unreleased.iterdir()], [".gitkeep"]
            )
            init_text = (root / "src" / "wdbtools" / "__init__.py").read_text("utf-8")
            self.assertIn('__version__ = "0.2.0"', init_text)
            self.assertIn(
                'version = "0.2.0"', (root / "pyproject.toml").read_text("utf-8")
            )

    def test_assemble_with_declared_reset_restarts_the_line(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_repo(
                Path(tmp),
                {
                    "0.2.1-pending-work.md": ENTRY_PATCH_QUIET,
                    "0.1.0-gameright-rename.md": ENTRY_RESET,
                },
            )
            # The fixture changelog already heads a 0.1.0 section (the
            # old lineage); a fresh name would refuse the version as
            # taken, but the declared reset restarts the line there —
            # and the releaser's name agrees with the declaration.
            version, _ships, count, _section = cl.assemble(
                root, "2026-12-07", version=cl.Version(0, 1, 0)
            )
            self.assertEqual(version, cl.Version(0, 1, 0))
            self.assertEqual(count, 2)
            text = (root / "CHANGELOG.md").read_text(encoding="utf-8")
            # The restart's new section stands in the assembled
            # Keep-a-Changelog form; the superseded lineage's own
            # 0.1.0 section keeps its historical heading, unrewritten.
            self.assertEqual(text.count("## [0.1.0] - 2026-12-07"), 1)
            self.assertEqual(text.count("## 0.1.0 — 2026-12-07"), 1)
            self.assertIn("- The version line restarts.", text)
            init_text = (root / "src" / "wdbtools" / "__init__.py").read_text("utf-8")
            self.assertIn('__version__ = "0.1.0"', init_text)

    def test_assemble_takes_the_releasers_name_over_the_pool(self):
        # Issue #1192, the assemble half of the specimen pair: the
        # pool's entries derive 0.2.0, the releaser names 0.3.0, and
        # the release assembles under the name — section, stamps and
        # all — with no derivation consulted.
        with tempfile.TemporaryDirectory() as tmp:
            root = make_repo(
                Path(tmp),
                {
                    "0.2.0-context-command.md": ENTRY_MINOR_SHIP,
                    "0.1.1-small-fix.md": ENTRY_PATCH_QUIET,
                },
            )
            version, _ships, count, section = cl.assemble(
                root, "2026-12-07", version=cl.Version(0, 3, 0)
            )
            self.assertEqual(version, cl.Version(0, 3, 0))
            self.assertEqual(count, 2)
            self.assertIn("## [0.3.0] - 2026-12-07", section)
            text = (root / "CHANGELOG.md").read_text(encoding="utf-8")
            self.assertIn("## [0.3.0] - 2026-12-07", text)
            self.assertIn(
                'version = "0.3.0"', (root / "pyproject.toml").read_text("utf-8")
            )

    def test_assemble_refuses_a_name_the_pool_declares_otherwise(self):
        # The pool-carried form of the name — a reset declaration —
        # must agree with the releaser's stated name; a disagreement
        # refuses before anything is written or deleted.
        with tempfile.TemporaryDirectory() as tmp:
            root = make_repo(
                Path(tmp),
                {
                    "0.2.1-pending-work.md": ENTRY_PATCH_QUIET,
                    "0.1.0-gameright-rename.md": ENTRY_RESET,
                },
            )
            before = (root / "CHANGELOG.md").read_text(encoding="utf-8")
            with self.assertRaises(cl.EntryError) as caught:
                cl.assemble(root, "2026-12-07", version=cl.Version(0, 2, 0))
            self.assertIn("declares a restart to 0.1.0", str(caught.exception))
            self.assertIn("named 0.2.0", str(caught.exception))
            self.assertEqual(
                (root / "CHANGELOG.md").read_text(encoding="utf-8"), before
            )
            self.assertTrue(
                (root / "changelog" / "unreleased" / "0.1.0-gameright-rename.md").exists()
            )

    def test_assemble_dry_run_writes_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_repo(Path(tmp), {"0.1.1-small-fix.md": ENTRY_PATCH_QUIET})
            version, ships, _count, section = cl.assemble(
                root, "2026-12-07", version=cl.Version(0, 1, 1), dry_run=True
            )
            self.assertEqual(version, cl.Version(0, 1, 1))
            self.assertFalse(ships)
            self.assertIn("## [0.1.1] - 2026-12-07", section)
            self.assertTrue((root / "changelog" / "unreleased" / "0.1.1-small-fix.md").exists())
            self.assertNotIn("0.1.1", (root / "CHANGELOG.md").read_text("utf-8"))

    def test_assemble_with_nothing_pending_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_repo(Path(tmp))
            with self.assertRaises(cl.EntryError):
                cl.assemble(root, "2026-12-07", version=cl.Version(0, 1, 1))

    def test_assemble_with_a_garbage_date_fails_and_writes_nothing(self):
        # The date is written verbatim into the permanent release
        # heading in the same pass that deletes the entry files, so
        # an unvalidated --date ("bogus", "2026-13-45", "2026-1-1")
        # was baked into the record with no undo. Each bad shape
        # refuses before anything is written or deleted.
        for bad in ("bogus", "2026-13-45", "2026-1-1", "2026-02-30", "20261207"):
            with tempfile.TemporaryDirectory() as tmp:
                root = make_repo(
                    Path(tmp), {"0.1.1-small-fix.md": ENTRY_PATCH_QUIET}
                )
                before = (root / "CHANGELOG.md").read_text(encoding="utf-8")
                with self.assertRaises(cl.EntryError, msg=bad) as caught:
                    cl.assemble(root, bad, version=cl.Version(0, 1, 1))
                self.assertIn("not a YYYY-MM-DD calendar date", str(caught.exception))
                self.assertEqual(
                    (root / "CHANGELOG.md").read_text(encoding="utf-8"), before
                )
                self.assertTrue(
                    (root / "changelog" / "unreleased" / "0.1.1-small-fix.md").exists(),
                    bad,
                )
        # Control: a real calendar date assembles the same repo fine.
        with tempfile.TemporaryDirectory() as tmp:
            root = make_repo(Path(tmp), {"0.1.1-small-fix.md": ENTRY_PATCH_QUIET})
            version, _ships, _count, section = cl.assemble(
                root, "2026-02-28", version=cl.Version(0, 1, 1)
            )
            self.assertEqual(version, cl.Version(0, 1, 1))
            self.assertIn("## [0.1.1] - 2026-02-28", section)

    def test_assemble_on_bracketed_changelog_inserts_at_the_top(self):
        # Issue #65's placement symptom: on a Keep-a-Changelog file
        # the first assemble used to append the new section at the
        # end of the file, below the old record, because no heading
        # was recognized. Bracketed headings are recognized now, so
        # the section lands before the newest one — and the foreign
        # headings stay exactly as written (recognition is read-only).
        with tempfile.TemporaryDirectory() as tmp:
            root = make_repo(Path(tmp), {"0.3.1-small-fix.md": ENTRY_PATCH_QUIET})
            (root / "CHANGELOG.md").write_text(
                BRACKETED_CHANGELOG, encoding="utf-8"
            )
            version, _ships, _count, _section = cl.assemble(
                root, "2026-12-08", version=cl.Version(0, 3, 1)
            )
            self.assertEqual(version, cl.Version(0, 3, 1))
            text = (root / "CHANGELOG.md").read_text(encoding="utf-8")
            self.assertLess(
                text.index("## [0.3.1] - 2026-12-08"), text.index("## [0.3.0]")
            )
            self.assertIn("## [0.3.0] - 2026-11-20", text)
            self.assertIn("## [Unreleased]", text)

    def test_assemble_refuses_unparseable_headings_and_writes_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_repo(Path(tmp), {"0.1.1-small-fix.md": ENTRY_PATCH_QUIET})
            broken = "# Changelog\n\n## 1.2\n\nNotes.\n"
            (root / "CHANGELOG.md").write_text(broken, encoding="utf-8")
            with self.assertRaises(cl.EntryError) as caught:
                cl.assemble(root, "2026-12-08", version=cl.Version(0, 1, 1))
            self.assertIn("## 1.2", str(caught.exception))
            self.assertEqual(
                (root / "CHANGELOG.md").read_text(encoding="utf-8"), broken
            )
            self.assertTrue(
                (root / "changelog" / "unreleased" / "0.1.1-small-fix.md").exists()
            )


def make_full_repo(root: Path, entries: dict[str, str] | None = None) -> Path:
    """make_repo plus subpackages: the shape the unified line must cover.

    alpha carries a pyproject and a ``__version__``; beta a pyproject
    only; gamma is a decoy — a dynamic-version pyproject and an
    ``__init__`` with no ``__version__`` — and must not be discovered.
    """
    make_repo(root, entries)
    alpha = root / "packages" / "alpha"
    (alpha / "src" / "alpha").mkdir(parents=True)
    (alpha / "pyproject.toml").write_text(
        '[project]\nname = "alpha"\nversion = "0.1.0"\n', encoding="utf-8"
    )
    (alpha / "src" / "alpha" / "__init__.py").write_text(
        '__version__ = "0.1.0"\n', encoding="utf-8"
    )
    beta = root / "packages" / "beta"
    beta.mkdir(parents=True)
    (beta / "pyproject.toml").write_text(
        '[project]\nname = "beta"\nversion = "0.1.0"\n', encoding="utf-8"
    )
    gamma = root / "packages" / "gamma"
    (gamma / "src" / "gamma").mkdir(parents=True)
    (gamma / "pyproject.toml").write_text(
        '[project]\nname = "gamma"\ndynamic = ["version"]\n', encoding="utf-8"
    )
    (gamma / "src" / "gamma" / "__init__.py").write_text(
        '"""No version here."""\n', encoding="utf-8"
    )
    return root


class StampDiscoveryTests(unittest.TestCase):
    def test_discovery_finds_every_version_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_full_repo(Path(tmp))
            found = {
                p.relative_to(root).as_posix()
                for p in cl.discover_version_files(root)
            }
            self.assertEqual(
                found,
                {
                    "pyproject.toml",
                    "src/wdbtools/__init__.py",
                    "packages/alpha/pyproject.toml",
                    "packages/alpha/src/alpha/__init__.py",
                    "packages/beta/pyproject.toml",
                },
            )

    def test_assemble_stamps_every_discovered_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_full_repo(
                Path(tmp), {"0.1.1-small-fix.md": ENTRY_PATCH_QUIET}
            )
            version, _ships, _count, _section = cl.assemble(
                root, "2026-12-07", version=cl.Version(0, 1, 1)
            )
            self.assertEqual(version, cl.Version(0, 1, 1))
            lockstep = cl.version_lockstep(root)
            self.assertEqual(set(lockstep.values()), {cl.Version(0, 1, 1)})

    def test_lockstep_reports_a_desync(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_full_repo(Path(tmp))
            stray = root / "packages" / "beta" / "pyproject.toml"
            stray.write_text(
                '[project]\nname = "beta"\nversion = "0.9.9"\n', encoding="utf-8"
            )
            lockstep = cl.version_lockstep(root)
            self.assertGreater(len(set(lockstep.values())), 1)

    def test_assemble_stamps_the_metapackage_pins(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_full_repo(
                Path(tmp), {"0.1.1-small-fix.md": ENTRY_PATCH_QUIET}
            )
            pyproject = root / "pyproject.toml"
            text = pyproject.read_text(encoding="utf-8")
            text = text.replace(
                'version = "0.1.0"',
                'version = "0.1.0"\n'
                'dependencies = ["gameright-alpha==0.1.0", "gameright-beta==0.1.0"]',
            )
            pyproject.write_text(text, encoding="utf-8")
            version, _ships, _count, _section = cl.assemble(
                root, "2026-12-07", version=cl.Version(0, 1, 1)
            )
            self.assertEqual(version, cl.Version(0, 1, 1))
            pins = cl.metapackage_pins(root)
            self.assertEqual(
                pins,
                {
                    "gameright-alpha": cl.Version(0, 1, 1),
                    "gameright-beta": cl.Version(0, 1, 1),
                },
            )
            lockstep = cl.version_lockstep(root)
            self.assertEqual(set(lockstep.values()), {cl.Version(0, 1, 1)})

    def test_lockstep_reports_a_stale_pin(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_full_repo(Path(tmp))
            pyproject = root / "pyproject.toml"
            text = pyproject.read_text(encoding="utf-8")
            text = text.replace(
                'version = "0.1.0"',
                'version = "0.1.0"\ndependencies = ["gameright-alpha==0.0.9"]',
            )
            pyproject.write_text(text, encoding="utf-8")
            lockstep = cl.version_lockstep(root)
            self.assertEqual(
                lockstep["pyproject.toml#gameright-alpha"], cl.Version(0, 0, 9)
            )
            self.assertGreater(len(set(lockstep.values())), 1)


class RealTreeLockstepTests(unittest.TestCase):
    def test_checkout_versions_agree(self):
        root = Path(__file__).resolve().parents[3]
        lockstep = cl.version_lockstep(root)
        # The version files the old hard-coded stamp list missed —
        # gameright-core's own pyproject among them (step-7 audit).
        for rel in (
            "packages/gameright-core/pyproject.toml",
            # godot-qa folded into gameright-godot in step 5: its
            # pyproject is gone; the import package's __init__ is
            # discovered at its folded home.
            "packages/gameright-godot/pyproject.toml",
            "packages/gameright-godot/src/godot_qa/__init__.py",
            "packages/gameright-img/pyproject.toml",
        ):
            self.assertIn(rel, lockstep)
        self.assertNotIn(None, lockstep.values())
        self.assertEqual(len(set(lockstep.values())), 1, lockstep)

    def test_checkout_metapackage_pins_agree(self):
        root = Path(__file__).resolve().parents[3]
        pins = cl.metapackage_pins(root)
        # Every toolset the metapackage depends on is pinned, and
        # every pin sits on the unified version.
        self.assertEqual(
            set(pins),
            {
                "gameright-core", "gameright-doc", "gameright-media",
                "gameright-look", "gameright-prove", "gameright-img",
                "gameright-godot", "gameright-godot-shot", "gameright-signal",
            },
        )
        lockstep = cl.version_lockstep(root)
        for name, pinned in pins.items():
            self.assertEqual(lockstep[f"pyproject.toml#{name}"], pinned)
        self.assertEqual(len(set(lockstep.values())), 1, lockstep)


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


class HandlerTests(unittest.TestCase):
    def test_assemble_via_cli_requires_the_releasers_name(self):
        # Issue #1192: no name, no assembly — the command refuses in
        # plain words and writes nothing, rather than deriving one.
        with tempfile.TemporaryDirectory() as tmp:
            root = make_repo(Path(tmp), {"0.2.0-context-command.md": ENTRY_MINOR_SHIP})
            stream = io.StringIO()
            code = cli.main(
                ["doc", "changelog", "assemble", "--root", str(root)], stream=stream
            )
            out = stream.getvalue()
            self.assertEqual(code, 1)
            self.assertIn("assemble names its version: --version M.m.p", out)
            self.assertIn("RESULT FAIL", out)
            self.assertTrue(
                (root / "changelog" / "unreleased" / "0.2.0-context-command.md").exists()
            )
            self.assertNotIn(
                "## [0.2.0]", (root / "CHANGELOG.md").read_text(encoding="utf-8")
            )

    def test_assemble_via_cli_named_above_the_suggestion(self):
        # The handler half of the specimen pair: the pool derives
        # 0.2.0, the releaser names 0.3.0, the release assembles as
        # named — and the suggestion stands on the act's face as
        # advice, not a stop.
        with tempfile.TemporaryDirectory() as tmp:
            root = make_repo(Path(tmp), {"0.2.0-context-command.md": ENTRY_MINOR_SHIP})
            stream = io.StringIO()
            code = cli.main(
                [
                    "doc", "changelog", "assemble", "--root", str(root),
                    "--version", "0.3.0",
                ],
                stream=stream,
            )
            out = stream.getvalue()
            self.assertEqual(code, 0, out)
            self.assertIn("assembled 1 entry into CHANGELOG.md as 0.3.0", out)
            self.assertIn("version: 0.3.0 (named by the releaser)", out)
            self.assertIn("suggestion: the pending pool's arithmetic proposes 0.2.0", out)
            self.assertIn("advice only; the release stands as named", out)
            self.assertIn("RESULT PASS", out)
            self.assertIn("version=0.3.0", out)

    def test_next_via_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_repo(Path(tmp), {"0.2.0-context-command.md": ENTRY_MINOR_SHIP})
            stream = io.StringIO()
            code = cli.main(
                ["doc", "changelog", "next", "--root", str(root)], stream=stream
            )
            out = stream.getvalue()
            self.assertEqual(code, 0)
            self.assertIn("suggested next version: 0.2.0", out)
            self.assertIn(
                "advice only: the releaser names the version a release takes",
                out,
            )
            self.assertIn("RESULT INFO", out)
            self.assertIn("version=0.2.0", out)
            self.assertIn("base_from=changelog", out)
            self.assertIn("ships=yes", out)

    def test_next_via_cli_on_bracketed_changelog(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_repo(Path(tmp), {"0.3.1-small-fix.md": ENTRY_PATCH_QUIET})
            (root / "CHANGELOG.md").write_text(
                BRACKETED_CHANGELOG, encoding="utf-8"
            )
            stream = io.StringIO()
            code = cli.main(
                ["doc", "changelog", "next", "--root", str(root)], stream=stream
            )
            out = stream.getvalue()
            self.assertEqual(code, 0, out)
            self.assertIn("base: 0.3.0 (from CHANGELOG.md)", out)
            self.assertIn("base_from=changelog", out)
            self.assertIn("suggested next version: 0.3.1", out)

    def test_next_via_cli_tag_fallback_names_the_tag_in_result(self):
        # A headingless changelog on a tagged repo: the base comes
        # from the tag, and the RESULT line says so (base_from=tag) —
        # the fallback used to be visible only in a body line.
        with tempfile.TemporaryDirectory() as tmp:
            root = make_repo(Path(tmp), {"0.2.1-small-fix.md": ENTRY_PATCH_QUIET})
            (root / "CHANGELOG.md").write_text(
                "# Changelog\n\nNo releases yet.\n", encoding="utf-8"
            )

            def git(*args: str) -> None:
                subprocess.run(
                    ["git", "-C", str(root), *args], check=True, capture_output=True
                )

            git("init", "-q")
            git("add", "-A")
            git(
                "-c", "user.email=test@example.com", "-c", "user.name=Test",
                "commit", "-qm", "fixture",
            )
            git("tag", "v0.2.0")
            stream = io.StringIO()
            code = cli.main(
                ["doc", "changelog", "next", "--root", str(root)], stream=stream
            )
            out = stream.getvalue()
            self.assertEqual(code, 0, out)
            self.assertIn("base_from=tag", out)
            self.assertIn("suggested next version: 0.2.1", out)

    def test_next_via_cli_refuses_unparseable_headings(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_repo(Path(tmp), {"0.1.1-small-fix.md": ENTRY_PATCH_QUIET})
            (root / "CHANGELOG.md").write_text(
                "# Changelog\n\n## 1.2\n\nNotes.\n", encoding="utf-8"
            )
            stream = io.StringIO()
            code = cli.main(
                ["doc", "changelog", "next", "--root", str(root)], stream=stream
            )
            out = stream.getvalue()
            self.assertEqual(code, 1)
            self.assertNotIn("Traceback", out)
            self.assertIn("RESULT FAIL", out)
            self.assertIn("## 1.2", out)

    def test_check_diff_with_unparseable_changelog_headings_fails_plainly(self):
        # The refusal is inherited by check: the change-set gather
        # derives its base from the tree's changelog, so a tree whose
        # headings announce versions none of them parse FAILs plainly
        # instead of checking against a silently tag-derived base.
        with tempfile.TemporaryDirectory() as tmp:
            root = make_repo(Path(tmp), {"0.2.0-context-command.md": ENTRY_MINOR_SHIP})
            (root / "CHANGELOG.md").write_text(
                "# Changelog\n\n## 1.2\n\nNotes.\n", encoding="utf-8"
            )
            diff = Path(tmp) / "change.diff"
            diff.write_text(
                "A\tchangelog/unreleased/0.2.0-context-command.md\n",
                encoding="utf-8",
            )
            code, out = self._check_with_diff(root, diff)
            self.assertEqual(code, 1)
            self.assertNotIn("Traceback", out)
            self.assertIn("RESULT FAIL", out)
            self.assertIn("does not parse as one", out)

    def test_check_via_cli_with_diff(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_repo(
                Path(tmp),
                {
                    "0.2.0-context-command.md": ENTRY_MINOR_SHIP,
                    "0.3.0-changelog-mechanics.md": "bump: minor\nship: no\nkind: added\n\nMechanics.\n",
                },
            )
            diff = Path(tmp) / "change.diff"
            diff.write_text(
                "A\tchangelog/unreleased/0.3.0-changelog-mechanics.md\n"
                "A\tsrc/wdbtools/changelog.py\n",
                encoding="utf-8",
            )
            stream = io.StringIO()
            code = cli.main(
                [
                    "doc", "changelog", "check",
                    "--root", str(root), "--diff", str(diff),
                ],
                stream=stream,
            )
            out = stream.getvalue()
            self.assertEqual(code, 0, out)
            self.assertIn("mode=entry", out)

    def _check_with_diff(self, root: Path, diff: Path):
        stream = io.StringIO()
        code = cli.main(
            ["doc", "changelog", "check", "--root", str(root), "--diff", str(diff)],
            stream=stream,
        )
        return code, stream.getvalue()

    def test_check_diff_missing_file_refused_plainly(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_repo(Path(tmp), {"0.2.0-context-command.md": ENTRY_MINOR_SHIP})
            code, out = self._check_with_diff(root, Path(tmp) / "nope.diff")
            self.assertEqual(code, 1)
            self.assertNotIn("Traceback", out)
            self.assertIn("is not readable", out)
            self.assertIn("RESULT FAIL", out)

    def test_check_diff_directory_refused_plainly(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_repo(Path(tmp), {"0.2.0-context-command.md": ENTRY_MINOR_SHIP})
            code, out = self._check_with_diff(root, Path(tmp))
            self.assertEqual(code, 1)
            self.assertNotIn("Traceback", out)
            self.assertIn("is not readable", out)

    def test_check_diff_non_utf8_refused_plainly(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_repo(Path(tmp), {"0.2.0-context-command.md": ENTRY_MINOR_SHIP})
            diff = Path(tmp) / "bad.diff"
            diff.write_bytes(b"\xff\xfe not utf-8")
            code, out = self._check_with_diff(root, diff)
            self.assertEqual(code, 1)
            self.assertNotIn("Traceback", out)
            self.assertIn("is not readable", out)

    def test_check_local_mode(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_repo(Path(tmp), {"0.2.0-context-command.md": ENTRY_MINOR_SHIP})
            stream = io.StringIO()
            code = cli.main(
                ["doc", "changelog", "check", "--root", str(root)], stream=stream
            )
            self.assertEqual(code, 0)
            self.assertIn("mode=local", stream.getvalue())


class ResolveRootTests(unittest.TestCase):
    """_resolve_root is found._root's resolution now (issue #137):
    the private walk from this file to the changelog layout, with
    its counted-parent fallback, invented a pip install's
    site-packages as the tree. What remains is the shared rule —
    the tree the working directory stands in, or a plain refusal."""

    def ctx(self):
        return types.SimpleNamespace(args=types.SimpleNamespace(root=None))

    def setUp(self):
        self._cwd = os.getcwd()
        self._tmp = tempfile.TemporaryDirectory()
        # Registered in this order, the cleanups run reversed
        # (addCleanup is LIFO): the working directory is
        # restored before the temp tree is removed. The
        # with-block form removed the tree from inside the
        # test, while the process still stood in it — a
        # removal Windows refuses (WinError 32), where the
        # restore registered in setUp came too late.
        self.addCleanup(self._tmp.cleanup)
        self.addCleanup(os.chdir, self._cwd)

    def test_resolves_the_tree_the_working_directory_stands_in(self):
        # make_repo's shape carries no .git and no design/ —
        # the changelog layout itself is the marker.
        root = make_repo(Path(self._tmp.name) / "repo")
        nested = root / "changelog" / "unreleased"
        os.chdir(nested)
        self.assertEqual(cl._resolve_root(self.ctx()), root.resolve())

    def test_refuses_outside_any_tree(self):
        os.chdir(self._tmp.name)
        with self.assertRaises(RootRefusal):
            cl._resolve_root(self.ctx())


class NonUtf8Tests(unittest.TestCase):
    """Non-UTF-8 changelog files are hand-authoring accidents: every
    action refuses plainly (a problem line / RESULT FAIL), never a
    UnicodeDecodeError traceback."""

    def _run(self, root: Path, *argv: str):
        stream = io.StringIO()
        code = cli.main(
            ["doc", "changelog", *argv, "--root", str(root)], stream=stream
        )
        return code, stream.getvalue()

    def _repo_with_binary_entry(self, tmp: str) -> Path:
        root = make_repo(Path(tmp), {"0.2.0-context-command.md": ENTRY_MINOR_SHIP})
        (root / "changelog" / "unreleased" / "0.2.0-bin.md").write_bytes(
            b"\xff\xfe binary entry"
        )
        return root

    def test_load_entries_reports_binary_entry_as_problem(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self._repo_with_binary_entry(tmp)
            entries, problems = cl.load_entries(root / "changelog" / "unreleased")
            self.assertEqual([e.name for e in entries], ["0.2.0-context-command.md"])
            self.assertEqual(len(problems), 1)
            self.assertIn("0.2.0-bin.md", problems[0])
            self.assertIn("not readable as UTF-8", problems[0])

    def test_check_with_binary_entry_fails_plainly(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self._repo_with_binary_entry(tmp)
            code, out = self._run(root, "check")
            self.assertEqual(code, 1)
            self.assertNotIn("Traceback", out)
            self.assertIn("problem: 0.2.0-bin.md", out)
            self.assertIn("RESULT FAIL", out)

    def test_next_with_binary_entry_fails_plainly(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self._repo_with_binary_entry(tmp)
            code, out = self._run(root, "next")
            self.assertEqual(code, 1)
            self.assertNotIn("Traceback", out)
            self.assertIn("problem: 0.2.0-bin.md", out)
            self.assertIn("RESULT FAIL", out)

    def test_assemble_with_binary_entry_fails_plainly(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self._repo_with_binary_entry(tmp)
            code, out = self._run(root, "assemble", "--version", "0.2.0")
            self.assertEqual(code, 1)
            self.assertNotIn("Traceback", out)
            self.assertIn("0.2.0-bin.md", out)
            self.assertIn("RESULT FAIL", out)

    def test_next_with_binary_changelog_fails_plainly(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_repo(Path(tmp), {"0.2.0-context-command.md": ENTRY_MINOR_SHIP})
            (root / "CHANGELOG.md").write_bytes(b"\xff\xfe")
            code, out = self._run(root, "next")
            self.assertEqual(code, 1)
            self.assertNotIn("Traceback", out)
            self.assertIn("CHANGELOG.md is not readable", out)
            self.assertIn("RESULT FAIL", out)

    def test_assemble_with_binary_changelog_fails_plainly(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_repo(Path(tmp), {"0.2.0-context-command.md": ENTRY_MINOR_SHIP})
            (root / "CHANGELOG.md").write_bytes(b"\xff\xfe")
            code, out = self._run(root, "assemble", "--version", "0.2.0")
            self.assertEqual(code, 1)
            self.assertNotIn("Traceback", out)
            self.assertIn("CHANGELOG.md is not readable", out)
            self.assertIn("RESULT FAIL", out)

    def test_check_diff_with_binary_changelog_fails_plainly(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_repo(Path(tmp), {"0.2.0-context-command.md": ENTRY_MINOR_SHIP})
            (root / "CHANGELOG.md").write_bytes(b"\xff\xfe")
            diff = Path(tmp) / "change.diff"
            diff.write_text(
                "A\tchangelog/unreleased/0.2.0-context-command.md\n",
                encoding="utf-8",
            )
            stream = io.StringIO()
            code = cli.main(
                ["doc", "changelog", "check", "--root", str(root), "--diff", str(diff)],
                stream=stream,
            )
            out = stream.getvalue()
            self.assertEqual(code, 1)
            self.assertNotIn("Traceback", out)
            self.assertIn("CHANGELOG.md is not readable", out)
            self.assertIn("RESULT FAIL", out)

    def test_binary_version_files_are_not_version_carriers(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_repo(Path(tmp), {"0.2.0-context-command.md": ENTRY_MINOR_SHIP})
            (root / "pyproject.toml").write_bytes(b"\xff\xfe")
            init = root / "src" / "wdbtools" / "__init__.py"
            init.write_bytes(b"\xff\xfe")
            found = cl.discover_version_files(root)
            self.assertEqual(found, [])
            self.assertIsNone(cl.read_version_file(root / "pyproject.toml"))
            self.assertEqual(cl.metapackage_pins(root), {})
            self.assertEqual(cl.version_lockstep(root), {})

    def test_assemble_with_binary_init_stamps_the_rest(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_repo(Path(tmp), {"0.2.0-context-command.md": ENTRY_MINOR_SHIP})
            init = root / "src" / "wdbtools" / "__init__.py"
            init.write_bytes(b"\xff\xfe")
            version, _ships, count, _section = cl.assemble(
                root, "2026-12-08", version=cl.Version(0, 2, 0)
            )
            self.assertEqual(str(version), "0.2.0")
            self.assertEqual(count, 1)
            # The unreadable file is passed by, byte for byte.
            self.assertEqual(init.read_bytes(), b"\xff\xfe")
            # The readable carrier was stamped.
            self.assertIn(
                'version = "0.2.0"',
                (root / "pyproject.toml").read_text(encoding="utf-8"),
            )

LEGACY_CHANGELOG = (
    "# Changelog\n"
    "\n"
    "## Unreleased\n"
    "\n"
    "- A new thing landed.\n"
    "  It spans two lines.\n"
    "\n"
    "## 0.1.0 — 2026-12-07\n"
    "\n"
    "Foundation scaffold.\n"
)


class UnreleasedBulletsTests(unittest.TestCase):
    def test_bullets_are_collected_and_normalized(self):
        self.assertEqual(
            cl.unreleased_bullets(LEGACY_CHANGELOG),
            ["A new thing landed. It spans two lines."],
        )

    def test_no_section_no_bullets(self):
        self.assertEqual(cl.unreleased_bullets(CHANGELOG_TEXT), [])


class MigrationTests(unittest.TestCase):
    def test_migrated_record_is_not_counted_as_a_new_entry(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_repo(
                Path(tmp),
                {
                    # Summary matches the legacy bullet (normalized).
                    "0.2.0-context-command.md": (
                        "bump: minor\nship: yes\nkind: added\n\n"
                        "A new thing landed.\nIt spans two lines.\n"
                    ),
                    "0.2.0-changelog-mechanics.md": (
                        "bump: minor\nship: no\nkind: added\n\nMechanics.\n"
                    ),
                },
            )
            (root / "CHANGELOG.md").write_text(LEGACY_CHANGELOG, encoding="utf-8")
            diff = (
                "A\tchangelog/unreleased/0.2.0-context-command.md\n"
                "A\tchangelog/unreleased/0.2.0-changelog-mechanics.md\n"
                "M\tCHANGELOG.md\n"
            )
            cs = cl.gather_changeset(root, diff, None)
            self.assertEqual(
                [e.name for e in cs.migrated], ["0.2.0-context-command.md"]
            )
            verdict = cl.check_changeset(cs)
            self.assertTrue(verdict.ok, verdict.problems)
            self.assertEqual(verdict.migrated, 1)


class GitRefusalTests(unittest.TestCase):
    """An explicitly given --range / --base-ref that git cannot read
    refuses plainly. Git failure must not fold into "no change set
    given" (which runs the weaker local check and can PASS) or into
    an empty base side (which silently changes the verdict's inputs).
    """

    def _git_repo(self, root: Path) -> None:
        def git(*args: str) -> None:
            subprocess.run(
                ["git", "-C", str(root), *args], check=True, capture_output=True
            )

        git("init", "-q")
        git("add", "-A")
        git(
            "-c", "user.email=test@example.com", "-c", "user.name=Test",
            "commit", "-qm", "fixture",
        )

    def _check(self, root: Path, *extra: str):
        stream = io.StringIO()
        code = cli.main(
            ["doc", "changelog", "check", "--root", str(root), *extra],
            stream=stream,
        )
        return code, stream.getvalue()

    def test_check_range_unreadable_refused_plainly(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_repo(Path(tmp), {"0.2.0-context-command.md": ENTRY_MINOR_SHIP})
            self._git_repo(root)
            code, out = self._check(root, "--range", "deadbeef...HEAD")
            self.assertEqual(code, 1)
            self.assertNotIn("Traceback", out)
            self.assertIn("git could not read the range 'deadbeef...HEAD'", out)
            self.assertIn("RESULT FAIL", out)
            self.assertNotIn("mode=local", out)

    def test_check_range_on_non_git_tree_refused_plainly(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_repo(Path(tmp), {"0.2.0-context-command.md": ENTRY_MINOR_SHIP})
            code, out = self._check(root, "--range", "HEAD...HEAD")
            self.assertEqual(code, 1)
            self.assertNotIn("Traceback", out)
            self.assertIn("git could not read the range", out)
            self.assertNotIn("mode=local", out)

    def test_check_range_readable_still_runs(self):
        # Control: a readable range runs the change-set check (the
        # empty HEAD...HEAD set FAILs for want of an entry, in entry
        # mode — the requested check ran, it did not fall back).
        with tempfile.TemporaryDirectory() as tmp:
            root = make_repo(Path(tmp), {"0.2.0-context-command.md": ENTRY_MINOR_SHIP})
            self._git_repo(root)
            code, out = self._check(root, "--range", "HEAD...HEAD")
            self.assertEqual(code, 1)
            self.assertNotIn("could not read the range", out)
            self.assertIn("mode=entry", out)

    def test_check_base_ref_unreadable_refused_plainly(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_repo(Path(tmp), {"0.2.0-context-command.md": ENTRY_MINOR_SHIP})
            self._git_repo(root)
            code, out = self._check(
                root, "--range", "HEAD...HEAD", "--base-ref", "deadbeef"
            )
            self.assertEqual(code, 1)
            self.assertNotIn("Traceback", out)
            self.assertIn("git could not read the base ref 'deadbeef'", out)
            self.assertIn("RESULT FAIL", out)

    def test_check_base_ref_unreadable_refused_in_local_mode(self):
        # Round-19 audit F2: without --diff/--range the check runs
        # in local mode, where the base ref was never consulted at
        # all — a garbage ref PASSed silently, mode=local, the ref
        # unmentioned. An explicitly given ref must resolve in
        # every mode, before the check runs.
        with tempfile.TemporaryDirectory() as tmp:
            root = make_repo(Path(tmp), {"0.2.0-context-command.md": ENTRY_MINOR_SHIP})
            self._git_repo(root)
            code, out = self._check(root, "--base-ref", "deadbeef")
            self.assertEqual(code, 1)
            self.assertNotIn("Traceback", out)
            self.assertIn("git could not read the base ref 'deadbeef'", out)
            self.assertIn("RESULT FAIL", out)
            self.assertNotIn("mode=local", out)

    def test_check_base_ref_readable_local_mode_still_passes(self):
        # Control: a resolvable base ref in local mode changes
        # nothing — the local check runs and PASSes as before.
        with tempfile.TemporaryDirectory() as tmp:
            root = make_repo(Path(tmp), {"0.2.0-context-command.md": ENTRY_MINOR_SHIP})
            self._git_repo(root)
            code, out = self._check(root, "--base-ref", "HEAD")
            self.assertEqual(code, 0)
            self.assertIn("mode=local", out)

    def test_gather_changeset_unreadable_base_ref_raises(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_repo(Path(tmp), {"0.2.0-context-command.md": ENTRY_MINOR_SHIP})
            self._git_repo(root)
            with self.assertRaises(cl.EntryError):
                cl.gather_changeset(root, "", "deadbeef")
            # Control: a readable base ref gathers without raising.
            cs = cl.gather_changeset(root, "", "HEAD")
            self.assertEqual(cs.base, cl.Version(0, 1, 0))


class AnchoredNextTests(unittest.TestCase):
    """Issue #564: ``next --base-ref`` derives against the ref's
    pool — the same base the change check judges against — instead
    of this tree's pool alone, and every ``next`` names the pool
    it read, in its lines and its RESULT fields."""

    def _git(self, root: Path, *args: str) -> None:
        subprocess.run(
            ["git", "-C", str(root), *args], check=True, capture_output=True
        )

    def _commit(self, root: Path, message: str) -> None:
        self._git(root, "add", "-A")
        self._git(
            root, "-c", "user.email=test@example.com", "-c", "user.name=Test",
            "commit", "-qm", message,
        )

    def _next(self, root: Path, *extra: str):
        stream = io.StringIO()
        code = cli.main(
            ["doc", "changelog", "next", "--root", str(root), *extra],
            stream=stream,
        )
        return code, stream.getvalue()

    def _repo_with_invisible_base_entry(self, tmp: str) -> Path:
        """A sequential repo whose base ref carries a pending entry
        the working tree cannot see: the entry landed in a commit
        after the working tree's checkout point, so its file stands
        in the ref's tree only."""
        root = make_repo(Path(tmp), {"0.1.1-first.md": ENTRY_PATCH_QUIET})
        self._git(root, "init", "-q")
        self._commit(root, "the author's checkout point")
        (root / "changelog" / "unreleased" / "0.1.2-second.md").write_text(
            ENTRY_PATCH_QUIET, encoding="utf-8"
        )
        self._commit(root, "an entry lands on the base")
        self._git(root, "branch", "base")
        self._git(root, "checkout", "-q", "HEAD~1")
        return root

    def test_next_standalone_names_its_scope(self):
        # A tree with no remote stands alone (#783): no base pool
        # exists anywhere else, so its own pool is the whole chain
        # and the local read is not a partial one — the scope line
        # states that, and the RESULT carries base_ref=none.
        with tempfile.TemporaryDirectory() as tmp:
            root = make_repo(Path(tmp), {"0.1.1-first.md": ENTRY_PATCH_QUIET})
            code, out = self._next(root)
            self.assertEqual(code, 0, out)
            self.assertIn("suggested next version: 0.1.1", out)
            self.assertIn("scope: no base ref stands for this tree", out)
            self.assertIn("the only pool there is to read", out)
            self.assertIn("renumber the chain", out)
            self.assertIn("--base-ref <ref>", out)
            self.assertIn("base_ref=none", out)

    def test_next_anchored_reads_the_base_refs_pool(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self._repo_with_invisible_base_entry(tmp)
            # The premise: the base's second entry is not in this tree.
            self.assertFalse(
                (root / "changelog" / "unreleased" / "0.1.2-second.md").exists()
            )
            code, out = self._next(root)
            self.assertEqual(code, 0, out)
            self.assertIn("suggested next version: 0.1.1", out)  # the tree alone
            code, out = self._next(root, "--base-ref", "base")
            self.assertEqual(code, 0, out)
            self.assertIn("base: 0.1.0 (from CHANGELOG.md at base)", out)
            self.assertIn("pending entries: 2 (2 at base, 0 in this tree only)", out)
            self.assertIn("suggested next version: 0.1.2", out)
            self.assertIn("scope: derived from the pool at base", out)
            self.assertIn("base_ref=base", out)

    def test_next_anchored_joins_the_trees_own_entry(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self._repo_with_invisible_base_entry(tmp)
            (root / "changelog" / "unreleased" / "0.1.3-third.md").write_text(
                ENTRY_PATCH_QUIET, encoding="utf-8"
            )
            code, out = self._next(root, "--base-ref", "base")
            self.assertEqual(code, 0, out)
            self.assertIn("pending entries: 3 (2 at base, 1 in this tree only)", out)
            self.assertIn("suggested next version: 0.1.3", out)

    def test_next_anchored_pooled_derives_from_the_base_pool(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_repo(Path(tmp), {"0.1.1-local.md": ENTRY_PATCH_QUIET})
            (root / "changelog" / "mode").write_text(
                "mode: pooled\n", encoding="utf-8"
            )
            self._git(root, "init", "-q")
            self._commit(root, "the author's checkout point")
            (root / "changelog" / "unreleased" / "0.2.0-landed.md").write_text(
                ENTRY_MINOR_SHIP, encoding="utf-8"
            )
            self._commit(root, "a minor entry lands on the base")
            self._git(root, "branch", "base")
            self._git(root, "checkout", "-q", "HEAD~1")
            code, out = self._next(root)
            self.assertEqual(code, 0, out)
            self.assertIn("suggested next version: 0.1.1", out)  # this tree's patch only
            code, out = self._next(root, "--base-ref", "base")
            self.assertEqual(code, 0, out)
            self.assertIn("suggested next version: 0.2.0", out)  # the base's minor governs

    def test_next_base_ref_unreadable_refused_plainly(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_repo(Path(tmp), {"0.1.1-first.md": ENTRY_PATCH_QUIET})
            self._git(root, "init", "-q")
            self._commit(root, "fixture")
            code, out = self._next(root, "--base-ref", "deadbeef")
            self.assertEqual(code, 1)
            self.assertNotIn("Traceback", out)
            self.assertIn("git could not read the base ref 'deadbeef'", out)
            self.assertIn("RESULT FAIL", out)

    def test_gather_records_the_ref_and_its_invisible_entries(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self._repo_with_invisible_base_entry(tmp)
            cs = cl.gather_changeset(root, "", "base")
            self.assertEqual(cs.base_ref, "base")
            self.assertEqual(
                [e.name for e in cs.base_pending],
                ["0.1.1-first.md", "0.1.2-second.md"],
            )
            # Control: no ref, no anchor recorded.
            cs = cl.gather_changeset(root, "", None)
            self.assertIsNone(cs.base_ref)


class DefaultAnchorNextTests(unittest.TestCase):
    """Issue #783: an unanchored ``next`` anchors to the base the
    change check judges against — discovered from the tree's
    remote (``origin/HEAD``, else ``origin/main``) and read
    through the same batched base read — instead of stating
    a version from this tree's pool alone. The witness: Grok's
    session read 0.3.0 off a stale local pool while the pending
    chain at the base stood at 0.17.50, and the check was
    authoritative. A remote with no discoverable base refuses
    plainly; the fixtures below pin all three shapes."""

    def _git(self, root: Path, *args: str) -> None:
        subprocess.run(
            ["git", "-C", str(root), *args], check=True, capture_output=True
        )

    def _commit(self, root: Path, message: str) -> None:
        self._git(root, "add", "-A")
        self._git(
            root, "-c", "user.email=test@example.com", "-c", "user.name=Test",
            "commit", "-qm", message,
        )

    def _run(self, root: Path, *args: str):
        stream = io.StringIO()
        code = cli.main(
            ["doc", "changelog", *args, "--root", str(root)], stream=stream
        )
        return code, stream.getvalue()

    def _witness_repo(self, tmp: str, symref: bool = True) -> Path:
        """The witness's shape: the chain at the base stands at
        0.17.50 — fifty steps over the 0.17.0 line — while the
        working tree is a stale checkout whose own pool ends at
        0.3.0. The base is discoverable as origin/main (with
        origin/HEAD pointing at it, unless symref is False)."""
        root = Path(tmp)
        unreleased = root / "changelog" / "unreleased"
        unreleased.mkdir(parents=True)
        (root / "CHANGELOG.md").write_text(
            "# Changelog\n\n## 0.2.0 — 2026-11-01\n\nThe old line.\n",
            encoding="utf-8",
        )
        (unreleased / "0.2.1-old.md").write_text(
            ENTRY_PATCH_QUIET, encoding="utf-8"
        )
        (unreleased / "0.3.0-older.md").write_text(
            ENTRY_PATCH_QUIET, encoding="utf-8"
        )
        self._git(root, "init", "-q")
        self._commit(root, "the stale checkout point")
        (unreleased / "0.2.1-old.md").unlink()
        (unreleased / "0.3.0-older.md").unlink()
        (root / "CHANGELOG.md").write_text(
            "# Changelog\n\n## 0.17.0 — 2026-12-01\n\nThe current line.\n",
            encoding="utf-8",
        )
        for step in range(1, 51):
            (unreleased / f"0.17.{step}-step-{step}.md").write_text(
                ENTRY_PATCH_QUIET, encoding="utf-8"
            )
        self._commit(root, "the base chain stands at 0.17.50")
        self._git(root, "update-ref", "refs/remotes/origin/main", "HEAD")
        if symref:
            self._git(
                root, "symbolic-ref", "refs/remotes/origin/HEAD",
                "refs/remotes/origin/main",
            )
        self._git(root, "checkout", "-q", "HEAD~1")
        return root

    def test_next_anchors_to_the_discovered_base(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self._witness_repo(tmp)
            # The premise: this tree's own pool ends at 0.3.0.
            code, out = self._run(root, "next")
            self.assertEqual(code, 0, out)
            self.assertIn("base: 0.17.0 (from CHANGELOG.md at origin/main)", out)
            self.assertIn("suggested next version: 0.17.50", out)
            self.assertNotIn("suggested next version: 0.3.0", out)
            self.assertIn("base_ref=origin/main", out)

    def test_next_anchors_to_origin_main_without_the_symref(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self._witness_repo(tmp, symref=False)
            code, out = self._run(root, "next")
            self.assertEqual(code, 0, out)
            self.assertIn("suggested next version: 0.17.50", out)
            self.assertIn("base_ref=origin/main", out)

    def test_next_and_check_state_the_same_pending_version(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self._witness_repo(tmp)
            (root / "changelog" / "unreleased" / "0.17.51-new.md").write_text(
                ENTRY_PATCH_QUIET, encoding="utf-8"
            )
            diff = Path(tmp) / "change.diff"
            diff.write_text(
                "A\tchangelog/unreleased/0.17.51-new.md\n", encoding="utf-8"
            )
            code, out = self._run(
                root, "check", "--diff", str(diff),
                "--base-ref", "origin/main",
            )
            self.assertEqual(code, 0, out)
            self.assertIn("version=0.17.51", out)
            code, out = self._run(root, "next")
            self.assertEqual(code, 0, out)
            self.assertIn("suggested next version: 0.17.51", out)

    def test_next_refuses_when_no_base_can_be_discovered(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_repo(Path(tmp), {"0.1.1-first.md": ENTRY_PATCH_QUIET})
            self._git(root, "init", "-q")
            self._commit(root, "fixture")
            # A remote stands, but nothing was ever fetched from
            # it: no origin/HEAD, no origin/main — the chain at
            # the base is unreadable from here.
            self._git(
                root, "remote", "add", "origin",
                "https://example.invalid/witness.git",
            )
            code, out = self._run(root, "next")
            self.assertEqual(code, 1)
            self.assertNotIn("Traceback", out)
            self.assertNotIn("next version:", out)
            self.assertNotIn("suggested next version:", out)
            self.assertIn("no base ref could be discovered", out)
            self.assertIn("Refusing to state a version", out)
            self.assertIn("--base-ref <ref>", out)
            self.assertIn("RESULT FAIL", out)


class GitBaseTests(unittest.TestCase):
    def test_changelog_record_governs_base_over_tags(self):
        # A tag larger than the changelog's newest heading does not pull
        # the base up: after a version-line restart the tag set still
        # carries the superseded lineage's tags. (Before the GameRight
        # restart this pinned the largest tag as the base.)
        with tempfile.TemporaryDirectory() as tmp:
            root = make_repo(Path(tmp))

            def git(*args: str) -> None:
                subprocess.run(
                    ["git", "-C", str(root), *args], check=True, capture_output=True
                )

            git("init", "-q")
            git("add", "-A")
            git(
                "-c", "user.email=test@example.com", "-c", "user.name=Test",
                "commit", "-qm", "fixture",
            )
            git("tag", "v0.1.0")
            git("tag", "v0.3.0")
            tags = cl.git_tags(root)
            base, _source = cl.base_from(tags, CHANGELOG_TEXT)
            self.assertEqual(base, cl.Version(0, 1, 0))


class GitBatchReadTests(unittest.TestCase):
    """The base side of a change set is read in one batched git call
    (issue #565), under the per-file read's contract — content
    decoded as UTF-8 with CRLF normalized, a missing or
    undecodable path read as None, a tree path answered by the
    per-file read's own rendering."""

    def _write(self, root: Path, files: dict[str, bytes]) -> None:
        for rel, data in files.items():
            path = root / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)

    def _git(self, root: Path, *args: str) -> None:
        subprocess.run(
            ["git", "-C", str(root), *args], check=True, capture_output=True
        )

    def _commit(self, root: Path, message: str) -> None:
        self._git(root, "add", "-A")
        self._git(
            root,
            "-c", "user.email=test@example.com", "-c", "user.name=Test",
            "commit", "-qm", message,
        )

    def _base_files(self, entries: dict[str, bytes]) -> dict[str, bytes]:
        files = {
            "CHANGELOG.md": CHANGELOG_TEXT.encode(),
            "pyproject.toml": (
                b'[project]\nname = "wdbtools"\nversion = "0.1.0"\n'
            ),
        }
        for name, data in entries.items():
            files[f"changelog/unreleased/{name}"] = data
        return files

    def test_base_entries_come_through_the_batch_verbatim(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._write(root, self._base_files({
                "0.2.0-plain.md": ENTRY_PATCH_QUIET.encode(),
                "0.2.0-crlf.md": (
                    b"bump: patch\r\nship: no\r\n\r\n"
                    b"Windows line endings.\r\n"
                ),
                "0.2.0-unicode.md": (
                    "bump: patch\nship: yes\nkind: fixed\n\n"
                    "Ünïcode — «quoted» summary.\n"
                ).encode(),
                "0.2.0-notrail.md": (
                    b"bump: minor\nship: yes\nkind: added\n\nNo trailing newline."
                ),
                "0.2.0-broken.md": (
                    b"bump: enormous\nship: maybe\n\nBroken on purpose.\n"
                ),
            }))
            self._git(root, "init", "-q")
            self._commit(root, "base")
            self._write(root, {
                "changelog/unreleased/0.2.0-new.md": ENTRY_MINOR_SHIP.encode(),
            })
            cs = cl.gather_changeset(
                root, "A\tchangelog/unreleased/0.2.0-new.md\n", "HEAD"
            )
            self.assertEqual(
                [e.name for e in cs.base_pending],
                [
                    "0.2.0-crlf.md",
                    "0.2.0-notrail.md",
                    "0.2.0-plain.md",
                    "0.2.0-unicode.md",
                ],
            )
            by_name = {e.name: e for e in cs.base_pending}
            # The CRLF entry parses exactly as the text-mode per-file
            # read presented it: endings normalized, summary clean.
            self.assertEqual(
                by_name["0.2.0-crlf.md"].summary, "Windows line endings."
            )
            self.assertEqual(
                by_name["0.2.0-unicode.md"].summary,
                "Ünïcode — «quoted» summary.",
            )
            self.assertIn(
                "(at base) 0.2.0-broken.md: header needs "
                "'bump: major|minor|patch'",
                cs.problems,
            )
            self.assertEqual(cs.base_versions, [cl.Version(0, 1, 0)])
            self.assertEqual(cs.base, cl.Version(0, 1, 0))

    def test_base_read_is_one_batch_not_a_process_per_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            entries = {
                f"0.2.0-e{i:02d}.md": ENTRY_PATCH_QUIET.encode()
                for i in range(40)
            }
            self._write(root, self._base_files(entries))
            self._git(root, "init", "-q")
            self._commit(root, "base")
            calls: list[list[str]] = []
            real_run = subprocess.run

            def counting(*args, **kwargs):
                calls.append(list(args[0]))
                return real_run(*args, **kwargs)

            with mock.patch.object(subprocess, "run", counting):
                cs = cl.gather_changeset(root, "", "HEAD")
            self.assertEqual(len(cs.base_pending), 40)
            git_calls = [c for c in calls if c and c[0] == "git"]
            self.assertEqual(
                len([c for c in git_calls if "cat-file" in c]), 1
            )
            self.assertEqual([c for c in git_calls if "show" in c], [])
            self.assertLessEqual(len(git_calls), 6)

    def test_base_without_changelog_reads_as_empty(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            files = self._base_files(
                {"0.2.0-plain.md": ENTRY_PATCH_QUIET.encode()}
            )
            del files["CHANGELOG.md"]
            self._write(root, files)
            self._git(root, "init", "-q")
            self._commit(root, "base")
            self._git(root, "tag", "v0.1.0")
            cs = cl.gather_changeset(root, "", "HEAD")
            self.assertEqual(cs.base_versions, [])
            self.assertEqual(cs.base, cl.Version(0, 1, 0))
            self.assertEqual(
                [e.name for e in cs.base_pending], ["0.2.0-plain.md"]
            )

    def test_batch_missing_and_tree_paths(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._write(root, self._base_files(
                {"0.2.0-plain.md": ENTRY_PATCH_QUIET.encode()}
            ))
            self._git(root, "init", "-q")
            self._commit(root, "base")
            texts = cl._git_show_batch(
                root,
                "HEAD",
                ["CHANGELOG.md", "changelog/unreleased", "nope.md"],
            )
            self.assertEqual(texts["CHANGELOG.md"], CHANGELOG_TEXT)
            self.assertIsNone(texts["nope.md"])
            # A tree path is answered by the per-file read, whose
            # rendering of a tree is git's own — not raw object bytes.
            self.assertEqual(
                texts["changelog/unreleased"],
                cl._git_show(root, "HEAD", "changelog/unreleased"),
            )
            self.assertIsNotNone(texts["changelog/unreleased"])

    def test_base_entry_that_is_not_utf8_reads_as_unproducible(self):
        # File content is UTF-8 by the module's stated form; a
        # base blob that does not decode is a text git cannot
        # produce — None on the batch's contract, so the entry
        # stands out of the pool and the gather completes:
        # never a traceback, and never a locale-mangled reading
        # (the #946 witness loop's fifth class).
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._write(root, self._base_files({
                "0.2.0-plain.md": ENTRY_PATCH_QUIET.encode(),
                "0.2.0-binary.md": (
                    b"bump: patch\nship: yes\nkind: fixed\n\n"
                    b"\xff\xfe not utf-8.\n"
                ),
            }))
            self._git(root, "init", "-q")
            self._commit(root, "base")
            texts = cl._git_show_batch(
                root, "HEAD", ["changelog/unreleased/0.2.0-binary.md"]
            )
            self.assertIsNone(
                texts["changelog/unreleased/0.2.0-binary.md"]
            )
            cs = cl.gather_changeset(root, "", "HEAD")
            self.assertEqual(
                [e.name for e in cs.base_pending], ["0.2.0-plain.md"]
            )


class KindHeaderTests(unittest.TestCase):
    """The kind: category (issue #850): required of a judged entry,
    tolerated — and named — in a standing record."""

    def test_kind_parses(self):
        parsed = entry(
            "0.2.0-x.md", "bump: patch\nship: no\nkind: security\n\nA hole closed.\n"
        )
        self.assertEqual(parsed.kind, "security")

    def test_missing_kind_refuses_and_names_the_migration(self):
        with self.assertRaises(cl.EntryError) as caught:
            entry("0.2.0-x.md", "bump: patch\nship: no\n\nNo category.\n")
        self.assertIn("kind:", str(caught.exception))
        self.assertIn("classification", str(caught.exception))

    def test_unknown_kind_refuses(self):
        with self.assertRaises(cl.EntryError):
            entry(
                "0.2.0-x.md",
                "bump: patch\nship: no\nkind: miscellaneous\n\nWrong shelf.\n",
            )

    def test_tolerant_read_yields_kind_none(self):
        parsed = cl.parse_entry(
            "0.2.0-x.md",
            "bump: patch\nship: no\n\nWritten before the category.\n",
            require_kind=False,
        )
        self.assertIsNone(parsed.kind)

    def test_tolerant_read_still_refuses_an_unknown_kind(self):
        with self.assertRaises(cl.EntryError):
            cl.parse_entry(
                "0.2.0-x.md",
                "bump: patch\nship: no\nkind: miscellaneous\n\nWrong shelf.\n",
                require_kind=False,
            )

    def test_standing_label_problems_name_an_unclassified_entry(self):
        standing = [
            cl.parse_entry(
                "0.2.0-x.md",
                "bump: patch\nship: no\n\nWritten before the category.\n",
                require_kind=False,
            )
        ]
        problems = cl.standing_label_problems(standing)
        self.assertTrue(
            any("kind:" in problem for problem in problems), problems
        )


class CompatibilityBumpTests(unittest.TestCase):
    """The deriver's compatibility reading (issue #851): a bump
    declares breaking / additive / fix; SemVer's arithmetic at
    1.0+, SemVer §4's reading below it."""

    def test_at_1_0_and_beyond_the_declared_bump_steps_its_position(self):
        base = cl.Version(1, 2, 3)
        self.assertEqual(cl.apply_bump(base, "major"), cl.Version(2, 0, 0))
        self.assertEqual(cl.apply_bump(base, "minor"), cl.Version(1, 3, 0))
        self.assertEqual(cl.apply_bump(base, "patch"), cl.Version(1, 2, 4))

    def test_below_1_0_the_minor_position_carries_the_significance(self):
        base = cl.Version(0, 7, 2)
        # A breaking declaration cannot step a major position the
        # 0.x line does not carry; it steps the minor, as an
        # additive declaration does. A fix steps the patch.
        self.assertEqual(cl.apply_bump(base, "major"), cl.Version(0, 8, 0))
        self.assertEqual(cl.apply_bump(base, "minor"), cl.Version(0, 8, 0))
        self.assertEqual(cl.apply_bump(base, "patch"), cl.Version(0, 7, 3))

    def test_on_a_0_0_line_every_declaration_steps_the_patch(self):
        base = cl.Version(0, 0, 3)
        for bump in ("major", "minor", "patch"):
            self.assertEqual(cl.apply_bump(base, bump), cl.Version(0, 0, 4))

    def test_the_pool_derives_its_declared_line(self):
        # A declared restart wins over the bump arithmetic:
        # the pool derives the version its naming entry declares.
        entries = [
            entry("0.3.3-a.md", ENTRY_PATCH_QUIET),
            entry("0.3.3-b.md", ENTRY_MINOR_SHIP),
            entry("0.3.3-name.md",
                  "bump: patch\nship: yes\nkind: changed\n"
                  "reset: 0.3.3\n\nSet.\n"),
        ]
        self.assertEqual(
            cl.next_version(cl.Version(0, 3, 2), entries), cl.Version(0, 3, 3)
        )


class KeepAChangelogRenderTests(unittest.TestCase):
    """The assembled form (issue #850): bracketed dated headings,
    entries grouped under the six categories, compare links."""

    def test_render_section_groups_under_the_categories_in_order(self):
        entries = [
            entry(
                "0.5.0-z-fix.md",
                "bump: patch\nship: yes\nkind: fixed\n\nA repair.\n",
            ),
            entry(
                "0.5.0-a-feature.md",
                "bump: minor\nship: yes\nkind: added\n\nA new surface.\n",
            ),
            entry(
                "0.5.0-m-change.md",
                "bump: patch\nship: yes\nkind: changed\n\nA behaviour moves.\n",
            ),
        ]
        section = cl.render_section(cl.Version(0, 5, 0), entries, "2026-12-16")
        self.assertTrue(section.startswith("## [0.5.0] - 2026-12-16\n"))
        self.assertLess(section.index("### Added"), section.index("### Changed"))
        self.assertLess(section.index("### Changed"), section.index("### Fixed"))
        self.assertLess(
            section.index("### Added"), section.index("- A new surface.")
        )
        self.assertLess(section.index("### Fixed"), section.index("- A repair."))
        self.assertNotIn("### Removed", section)

    def test_render_section_refuses_an_unclassified_entry(self):
        standing = cl.parse_entry(
            "0.5.0-x.md",
            "bump: patch\nship: no\n\nWritten before the category.\n",
            require_kind=False,
        )
        with self.assertRaises(cl.EntryError):
            cl.render_section(cl.Version(0, 5, 0), [standing], "2026-12-16")

    def test_ensure_unreleased_inserts_above_the_newest_heading(self):
        text = "# Changelog\n\n## 0.1.0 — 2026-12-07\n\nFoundation.\n"
        out = cl.ensure_unreleased(text)
        self.assertLess(
            out.index("## [Unreleased]"), out.index("## 0.1.0")
        )
        self.assertEqual(cl.ensure_unreleased(out), out)

    def test_ensure_unreleased_appends_to_a_headingless_changelog(self):
        out = cl.ensure_unreleased("# Changelog\n")
        self.assertIn("## [Unreleased]", out)

    def test_link_block_compares_each_version_to_its_predecessor(self):
        block = cl.render_link_block(
            [cl.Version(0, 3, 2), cl.Version(0, 3, 1), cl.Version(0, 3, 0)],
            "ViraXVespa/GameRight",
            unreleased=True,
        )
        lines = block.splitlines()
        self.assertEqual(
            lines[0],
            "[Unreleased]: https://github.com/ViraXVespa/GameRight"
            "/compare/v0.3.2...HEAD",
        )
        self.assertIn(
            "[0.3.2]: https://github.com/ViraXVespa/GameRight"
            "/compare/v0.3.1...v0.3.2",
            lines,
        )
        # The oldest recorded release links to its own tag page:
        # there is no earlier tag to compare against.
        self.assertIn(
            "[0.3.0]: https://github.com/ViraXVespa/GameRight"
            "/releases/tag/v0.3.0",
            lines,
        )

    def test_link_block_defines_a_restarted_version_once(self):
        block = cl.render_link_block(
            [cl.Version(0, 2, 0), cl.Version(0, 1, 0), cl.Version(0, 1, 0)],
            "ViraXVespa/GameRight",
        )
        self.assertEqual(block.count("[0.1.0]:"), 1)


RESERVATIONS_TEXT = (
    "version: 0.4.0\n"
    "reason: Reserved for the handover\n"
    "condition: issue-closed 820\n"
    "condition: board-clear-except 820\n"
    "lift-issue: 1327\n"
)


def _git(root: Path, *args: str) -> None:
    subprocess.run(
        ["git", "-C", str(root), *args],
        check=True, capture_output=True, text=True,
    )


def make_reserved_repo(root: Path) -> Path:
    """A tools-shaped tree that reserves 0.4.0, on a git origin the
    guard can read a board from."""
    make_repo(root, {"0.2.0-guard.md": ENTRY_PATCH_QUIET})
    (root / "changelog" / "reservations").write_text(
        RESERVATIONS_TEXT, encoding="utf-8"
    )
    _git(root, "init", "-q")
    _git(root, "remote", "add", "origin",
         "https://github.com/ViraXVespa/GameRight.git")
    return root


def fake_board(*, state820="OPEN", open_numbers=(820, 1327), comments=()):
    """A stand-in for the gh seam: the board's evidence, keyed by
    the call's own shape."""
    def _fake(*args):
        if args[:2] == ("issue", "view") and args[-1] == "state":
            return {"state": state820 if args[2] == "820" else "OPEN"}
        if args[:2] == ("issue", "list"):
            return [{"number": n} for n in open_numbers]
        if args[:2] == ("issue", "view") and args[-1] == "comments":
            return {"comments": list(comments)}
        return None
    return _fake


class ReservedVersionGuardTests(unittest.TestCase):
    """Issue #1327: the releaser's reserved-version guard, judged at
    the assemble handler — the cutting act itself."""

    def _assemble(self, root: Path, version: str) -> tuple[int, str]:
        stream = io.StringIO()
        code = cli.main(
            ["doc", "changelog", "assemble", "--version", version,
             "--root", str(root)],
            stream=stream,
        )
        return code, stream.getvalue()

    def test_reserved_version_refused_while_conditions_unmet(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_reserved_repo(Path(tmp))
            before = (root / "CHANGELOG.md").read_text(encoding="utf-8")
            with mock.patch.object(cl, "_gh_json", fake_board()):
                code, out = self._assemble(root, "0.4.0")
            self.assertNotEqual(code, 0, out)
            self.assertIn("assemble --version 0.4.0 is refused", out)
            self.assertIn("0.4.0 stands reserved", out)
            self.assertIn("Reserved for the handover", out)
            self.assertIn("unmet condition: issue #820 stands open", out)
            self.assertIn("open issues beyond #820", out)
            self.assertIn("nothing was assembled", out)
            # The refusal leaves the tree exactly as it stood.
            self.assertEqual(
                (root / "CHANGELOG.md").read_text(encoding="utf-8"), before
            )
            self.assertTrue(
                (root / "changelog" / "unreleased" / "0.2.0-guard.md").is_file()
            )

    def test_reserved_version_proceeds_when_conditions_read_met(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_reserved_repo(Path(tmp))
            board = fake_board(state820="CLOSED", open_numbers=())
            with mock.patch.object(cl, "_gh_json", board):
                code, out = self._assemble(root, "0.4.0")
            self.assertEqual(code, 0, out)
            self.assertIn("its conditions read met on the board", out)
            self.assertIn("## [0.4.0]", (root / "CHANGELOG.md").read_text(encoding="utf-8"))

    def test_reserved_version_proceeds_on_the_authors_word(self):
        lift = [{
            "author": {"login": "ViraXVespa"},
            "body": "On my word.\n\nReservation-Lift: 0.4.0\n",
        }]
        with tempfile.TemporaryDirectory() as tmp:
            root = make_reserved_repo(Path(tmp))
            with mock.patch.object(cl, "_gh_json", fake_board(comments=lift)):
                code, out = self._assemble(root, "0.4.0")
            self.assertEqual(code, 0, out)
            self.assertIn("lifted by the Author's word on the record", out)

    def test_a_lift_line_from_another_hand_does_not_lift(self):
        lift = [{
            "author": {"login": "someone-else"},
            "body": "Reservation-Lift: 0.4.0\n",
        }]
        with tempfile.TemporaryDirectory() as tmp:
            root = make_reserved_repo(Path(tmp))
            with mock.patch.object(cl, "_gh_json", fake_board(comments=lift)):
                code, out = self._assemble(root, "0.4.0")
            self.assertNotEqual(code, 0, out)
            self.assertIn("is refused", out)

    def test_reserved_version_refused_when_the_board_cannot_be_read(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_reserved_repo(Path(tmp))
            with mock.patch.object(cl, "_gh_json", lambda *args: None):
                code, out = self._assemble(root, "0.4.0")
            self.assertNotEqual(code, 0, out)
            self.assertIn("could not read its conditions", out)
            self.assertIn("Nothing was assembled", out)

    def test_unreserved_version_proceeds_with_no_board_read(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_reserved_repo(Path(tmp))
            calls = []

            def counting(*args):
                calls.append(args)
                return None

            with mock.patch.object(cl, "_gh_json", counting):
                code, out = self._assemble(root, "0.3.9")
            self.assertEqual(code, 0, out)
            self.assertEqual(calls, [])

    def test_an_unreadable_record_refuses_every_assembly(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_reserved_repo(Path(tmp))
            (root / "changelog" / "reservations").write_text(
                "version: soon\n", encoding="utf-8"
            )
            code, out = self._assemble(root, "0.3.9")
            self.assertNotEqual(code, 0, out)
            self.assertIn("no version can be shown unreserved", out)

    def test_next_names_a_reserved_suggestion(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_repo(Path(tmp), {"0.4.0-guard.md": ENTRY_MINOR_SHIP})
            (root / "CHANGELOG.md").write_text(
                "# Changelog\n\n## [0.3.8] - 2026-12-18\n\nEarlier.\n",
                encoding="utf-8",
            )
            (root / "changelog" / "mode").write_text(
                "mode: pooled\n", encoding="utf-8"
            )
            (root / "changelog" / "reservations").write_text(
                RESERVATIONS_TEXT, encoding="utf-8"
            )
            stream = io.StringIO()
            code = cli.main(
                ["doc", "changelog", "next", "--root", str(root)],
                stream=stream,
            )
            out = stream.getvalue()
            self.assertEqual(code, 0, out)
            self.assertIn("suggested next version: 0.4.0", out)
            self.assertIn("note: 0.4.0 stands reserved", out)


if __name__ == "__main__":
    unittest.main()
