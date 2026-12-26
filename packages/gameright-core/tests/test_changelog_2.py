from changelogkit import *  # noqa: F401,F403
import unittest
from gameright.core import changelog as cl
from changelogkit import CHANGELOG_TEXT, ENTRY_MINOR_SHIP, ENTRY_PATCH_QUIET, ENTRY_RESET, changeset, entry, named_release_changeset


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
