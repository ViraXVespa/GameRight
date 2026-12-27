from changeloggatherwitnesseskit import *  # noqa: F401,F403
import tempfile
import unittest
from pathlib import Path
from gameright.core import changelog as cl
from changeloggatherwitnesseskit import KINDLESS_MINOR, KINDLESS_PATCH, MINOR, PATCH, RELEASE_CHANGELOG, branch_change, git, make_git_repo, stamp_release, write_entry


class JurisdictionSplitTests(unittest.TestCase):
    """The gather's two jurisdictions (issue #872): a change's
    own entries are judged strict; the standing corpus is read
    under the standing-record tolerance and its problems are
    findings on the gather, never the change's verdict — so a
    strictness change binds only the entries written after it
    lands. Driven through the real gather, per this module's
    charter."""

    def _gather(self, root: Path):
        diff = git(root, "diff", "--name-status", "main...HEAD")
        cs = cl.gather_changeset(root, diff, "main")
        return cs, cl.check_changeset(cs)

    def test_the_changes_own_entry_is_judged_strict(self):
        # The split does not soften the change's own entries: an
        # entry the change itself writes without a kind: header
        # fails its verdict exactly as before the split.
        with tempfile.TemporaryDirectory() as tmp:
            root = make_git_repo(Path(tmp))
            branch_change(
                root, lambda r: write_entry(r, "0.1.1-a.md", KINDLESS_PATCH)
            )
            cs, verdict = self._gather(root)
            self.assertFalse(verdict.ok)
            self.assertTrue(
                any(
                    "0.1.1-a.md" in p and "kind:" in p
                    for p in verdict.problems
                ),
                verdict.problems,
            )
            self.assertEqual(cs.standing_problems, [])

    def test_the_split_holds_without_a_base_ref(self):
        # The gather's other branch — the working tree stands in
        # for the base on a plain checkout — splits the same way:
        # the kind-less standing entry is a finding, the change's
        # own entry is the verdict's whole business.
        with tempfile.TemporaryDirectory() as tmp:
            root = make_git_repo(Path(tmp), {"0.1.1-a.md": KINDLESS_PATCH})
            branch_change(root, lambda r: write_entry(r, "0.1.2-b.md", PATCH))
            diff = git(root, "diff", "--name-status", "main...HEAD")
            cs = cl.gather_changeset(root, diff, None)
            verdict = cl.check_changeset(cs)
            self.assertTrue(verdict.ok, verdict.problems)
            self.assertTrue(
                any("0.1.1-a.md" in p for p in cs.standing_problems),
                cs.standing_problems,
            )

    def test_pooled_jurisdictions(self):
        # In a pooled repo a versionless working name is an
        # entry in both jurisdictions now (issue #2128: the
        # loader admits the working name under pooled, as
        # under every other mode) — what splits by jurisdiction
        # is the judgment each copy receives: a standing working
        # name is read into the pool the verdict derives over,
        # no finding on the gather; the change's own working
        # name is judged by its derived position, recorded on
        # the verdict.
        with tempfile.TemporaryDirectory() as tmp:
            root = make_git_repo(
                Path(tmp), {"next-standing-work.md": PATCH}, mode="mode: pooled\n"
            )
            branch_change(root, lambda r: write_entry(r, "0.2.0-new.md", MINOR))
            cs, verdict = self._gather(root)
            self.assertTrue(verdict.ok, verdict.problems)
            self.assertFalse(
                any(
                    "next-standing-work.md" in p
                    for p in cs.standing_problems
                ),
                cs.standing_problems,
            )
            standing = [e for e in cs.pending if e.name == "next-standing-work.md"]
            self.assertEqual(len(standing), 1)
        with tempfile.TemporaryDirectory() as tmp:
            root = make_git_repo(Path(tmp), mode="mode: pooled\n")
            branch_change(root, lambda r: write_entry(r, "next-my-work.md", PATCH))
            cs, verdict = self._gather(root)
            self.assertTrue(verdict.ok, verdict.problems)
            self.assertEqual(
                verdict.positions.get("next-my-work.md"), cl.Version(0, 1, 1)
            )

    def test_a_kindless_standing_entry_stands_in_derivation(self):
        # Under the tolerance the standing entry is IN the pool
        # the verdict derives over — not dropped from the parsed
        # projection with only its problem surviving (#861's
        # lesson): in a pooled repo its minor bump, not the
        # change's patch, raises the derived version.
        with tempfile.TemporaryDirectory() as tmp:
            root = make_git_repo(
                Path(tmp), {"0.2.0-a.md": KINDLESS_MINOR}, mode="mode: pooled\n"
            )
            branch_change(root, lambda r: write_entry(r, "0.2.0-b.md", PATCH))
            cs, verdict = self._gather(root)
            self.assertTrue(verdict.ok, verdict.problems)
            self.assertEqual(verdict.version, cl.Version(0, 2, 0))
            standing = [e for e in cs.pending if e.name == "0.2.0-a.md"]
            self.assertEqual(len(standing), 1)
            self.assertIsNone(standing[0].kind)

    def test_a_release_is_not_failed_by_a_standing_leftovers_problem(self):
        # A release consumes its own entries; a leftover labelled
        # for a later version is judged by the release scope on
        # its label — its missing kind: header is a standing
        # finding, not a failure of the release that leaves it.
        with tempfile.TemporaryDirectory() as tmp:
            root = make_git_repo(
                Path(tmp),
                {
                    "0.1.1-a.md": PATCH,
                    "0.1.2-b.md": PATCH,
                    "0.9.0-later.md": KINDLESS_MINOR,
                },
            )

            def change(r: Path) -> None:
                (r / "changelog" / "unreleased" / "0.1.1-a.md").unlink()
                (r / "changelog" / "unreleased" / "0.1.2-b.md").unlink()
                stamp_release(r, "0.1.2", RELEASE_CHANGELOG)

            branch_change(root, change)
            cs, verdict = self._gather(root)
            self.assertTrue(verdict.ok, verdict.problems)
            self.assertEqual(verdict.mode, "release")
            self.assertEqual(verdict.tolerated, 1)
            self.assertTrue(
                any("0.9.0-later.md" in p for p in cs.standing_problems),
                cs.standing_problems,
            )


if __name__ == "__main__":
    unittest.main()
