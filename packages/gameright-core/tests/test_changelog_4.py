from changelogkit import *  # noqa: F401,F403
from gameright.core import changelog as cl
from changelogkit import ENTRY_MINOR_SHIP, ENTRY_PATCH_QUIET, ENTRY_RESET, changeset, entry


class CheckChangeset_part2:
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
