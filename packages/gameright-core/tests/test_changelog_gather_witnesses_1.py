from changeloggatherwitnesseskit import *  # noqa: F401,F403
import tempfile
import unittest
from pathlib import Path
from gameright.core import changelog as cl
from changeloggatherwitnesseskit import KINDLESS_MINOR, KINDLESS_PATCH, MINOR, NAMED_RESET, PATCH, RELEASE_020_CHANGELOG, RELEASE_CHANGELOG, branch_change, check_against, make_git_repo, stamp_release, write_entry


class EntryShapeTests(unittest.TestCase):
    """The entry shape through the real gather: one new entry on
    a branch, judged against the base ref's pool."""

    def test_a_single_entry_change_passes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_git_repo(Path(tmp))
            branch_change(root, lambda r: write_entry(r, "0.1.1-a.md", PATCH))
            verdict = check_against(root)
            self.assertTrue(verdict.ok, verdict.problems)
            self.assertEqual(verdict.mode, "entry")
            self.assertEqual(verdict.version, cl.Version(0, 1, 1))

    def test_a_single_entry_change_passes_in_a_pooled_repo(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_git_repo(Path(tmp), mode="mode: pooled\n")
            branch_change(root, lambda r: write_entry(r, "0.2.0-new.md", MINOR))
            verdict = check_against(root)
            self.assertTrue(verdict.ok, verdict.problems)
            self.assertEqual(verdict.mode, "entry")
            self.assertEqual(verdict.version, cl.Version(0, 2, 0))

    def test_two_entries_in_one_change_are_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_git_repo(Path(tmp))

            def change(r: Path) -> None:
                write_entry(r, "0.1.1-a.md", PATCH)
                write_entry(r, "0.1.2-b.md", PATCH)

            branch_change(root, change)
            verdict = check_against(root)
            self.assertFalse(verdict.ok)
            self.assertTrue(
                any("more than one changelog entry" in p for p in verdict.problems),
                verdict.problems,
            )


class ReleaseShapeTests(unittest.TestCase):
    """The release shape through the real gather: the branch
    deletes the pending entries, writes the assembled section,
    and stamps the version files — the diff a release PR carries."""

    def _release(self, root: Path, names: list[str]) -> None:
        for name in names:
            (root / "changelog" / "unreleased" / name).unlink()
        stamp_release(root, "0.1.2", RELEASE_CHANGELOG)

    def test_a_release_passes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_git_repo(
                Path(tmp), {"0.1.1-a.md": PATCH, "0.1.2-b.md": PATCH}
            )
            branch_change(
                root, lambda r: self._release(r, ["0.1.1-a.md", "0.1.2-b.md"])
            )
            verdict = check_against(root)
            self.assertTrue(verdict.ok, verdict.problems)
            self.assertEqual(verdict.mode, "release")
            self.assertEqual(verdict.version, cl.Version(0, 1, 2))

    def test_a_release_leaving_an_earlier_entry_pending_is_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_git_repo(
                Path(tmp), {"0.1.1-a.md": PATCH, "0.1.2-b.md": PATCH}
            )
            branch_change(root, lambda r: self._release(r, ["0.1.2-b.md"]))
            verdict = check_against(root)
            self.assertFalse(verdict.ok)
            self.assertEqual(verdict.mode, "release")
            self.assertTrue(
                any(
                    "leaves no entries pending" in p and "0.1.1-a.md" in p
                    for p in verdict.problems
                ),
                verdict.problems,
            )


class CorrectionShapeTests(unittest.TestCase):
    """The correction shape through the real gather — the #850
    classification's shape, whose interaction with the assignment
    judge shipped unseen as #861: the base pool stands written
    under the previous rules (no kind: header), the change
    completes the standing entries' headers without moving a
    declaration or a summary, and adds its own one entry. Only
    the composed system can witness it: the carve-out is verified
    against the base side's own tolerant parse, which a
    hand-built ChangeSet supplies by construction."""

    POOL = {"0.3.3-a.md": KINDLESS_PATCH, "0.3.3-b.md": KINDLESS_MINOR}

    def _classify(self, root: Path, a_text: str) -> None:
        write_entry(root, "0.3.3-a.md", a_text)
        write_entry(
            root, "0.3.3-b.md",
            "bump: minor\nship: yes\nkind: added\n\nA new thing.\n",
        )

    def test_a_classification_rides_beside_the_changes_entry(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_git_repo(Path(tmp), self.POOL, mode="mode: pooled\n")

            def change(r: Path) -> None:
                self._classify(
                    r, "bump: patch\nship: no\nkind: fixed\n\nA small fix.\n"
                )
                write_entry(r, "0.7.0-new.md", MINOR)

            branch_change(root, change)
            verdict = check_against(root)
            self.assertTrue(verdict.ok, verdict.problems)
            self.assertEqual(verdict.mode, "entry")

    def test_a_classification_alone_needs_no_entry_of_its_own(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_git_repo(Path(tmp), self.POOL, mode="mode: pooled\n")
            branch_change(
                root,
                lambda r: self._classify(
                    r, "bump: patch\nship: no\nkind: fixed\n\nA small fix.\n"
                ),
            )
            verdict = check_against(root)
            self.assertTrue(verdict.ok, verdict.problems)

    def test_a_correction_that_rewrites_a_summary_counts_as_an_entry(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_git_repo(Path(tmp), self.POOL, mode="mode: pooled\n")

            def change(r: Path) -> None:
                self._classify(
                    r,
                    "bump: patch\nship: no\nkind: fixed\n\nA rewritten summary.\n",
                )
                write_entry(r, "0.7.0-new.md", MINOR)

            branch_change(root, change)
            verdict = check_against(root)
            self.assertFalse(verdict.ok)
            self.assertTrue(
                any(
                    "more than one changelog entry" in p
                    and "0.3.3-a.md" in p
                    for p in verdict.problems
                ),
                verdict.problems,
            )


class NamedReleaseHeldWitnessTests(unittest.TestCase):
    """The named-release shape through the real gather (issue
    #1212): a pooled repo whose release is declared by a consumed
    entry's ``reset:`` naming a version above the base — the
    shape the 0.3.5 release took, whose push audit failed on the
    held entry this shape leaves standing. The branch deletes
    the consumed entries and stamps the release; an entry
    carrying ``ship: no`` stands untouched in the pool, read by
    the gather from the new tree, and the composed verdict names
    it held rather than pending."""

    POOL = {
        "0.1.1-a.md": PATCH,
        "0.2.0-named.md": NAMED_RESET,
        "0.2.0-held.md": PATCH,
    }

    def _named_release(self, root: Path) -> None:
        for name in ("0.1.1-a.md", "0.2.0-named.md"):
            (root / "changelog" / "unreleased" / name).unlink()
        stamp_release(root, "0.2.0", RELEASE_020_CHANGELOG)

    def test_a_named_release_leaves_a_ship_no_entry_held(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_git_repo(Path(tmp), self.POOL, mode="mode: pooled\n")
            branch_change(root, self._named_release)
            verdict = check_against(root)
            self.assertTrue(verdict.ok, verdict.problems)
            self.assertEqual(verdict.mode, "release")
            self.assertEqual(verdict.version, cl.Version(0, 2, 0))
            self.assertEqual(verdict.held, 1)
            self.assertEqual(verdict.held_names, ["0.2.0-held.md"])

    def test_a_named_release_still_refuses_an_unshipped_ship_yes_entry(self):
        pool = {**self.POOL, "0.2.0-other.md": MINOR}
        with tempfile.TemporaryDirectory() as tmp:
            root = make_git_repo(Path(tmp), pool, mode="mode: pooled\n")
            branch_change(root, self._named_release)
            verdict = check_against(root)
            self.assertFalse(verdict.ok)
            self.assertEqual(verdict.held_names, ["0.2.0-held.md"])
            self.assertTrue(
                any(
                    "leaves no entries pending" in p
                    and "0.2.0-other.md" in p
                    and "0.2.0-held.md" not in p
                    for p in verdict.problems
                ),
                verdict.problems,
            )
