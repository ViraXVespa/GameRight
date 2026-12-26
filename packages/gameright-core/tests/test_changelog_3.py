from changelogkit import *  # noqa: F401,F403
import unittest
from gameright.core import changelog as cl
from changelogkit import ENTRY_MINOR_SHIP, ENTRY_PATCH_QUIET, changeset, entry
from test_changelog_4 import CheckChangeset_part2  # noqa: F401
from test_changelog_5 import CheckChangeset_part3  # noqa: F401


class CheckChangesetTests(unittest.TestCase, CheckChangeset_part2, CheckChangeset_part3):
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
