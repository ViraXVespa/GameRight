from changelogkit import *  # noqa: F401,F403
from gameright.core import changelog as cl
from changelogkit import ENTRY_MINOR_SHIP, ENTRY_PATCH_QUIET, ENTRY_RESET, changeset, entry


class CheckChangeset_part3:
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
