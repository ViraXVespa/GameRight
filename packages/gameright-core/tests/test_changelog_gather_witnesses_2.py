from changeloggatherwitnesseskit import *  # noqa: F401,F403
import tempfile
import unittest
from pathlib import Path
from gameright.core import changelog as cl
from changeloggatherwitnesseskit import KINDLESS_PATCH, PATCH, RELEASE_CHANGELOG, branch_change, check_against, git, make_git_repo, stamp_release, write_entry


class PreviousRulesCorpusTests(unittest.TestCase):
    """The standing-pool shapes written under the previous rules
    — the corpus a parse-rule change meets at its first consumer
    read. Each witness pins the verdict the composed system
    gives that corpus today, so a change to the parse rules, the
    gather, or the check that moves any of them turns a witness
    here red and the move is made deliberately, in the open,
    instead of surfacing in a consumer's CI."""

    def test_a_release_consumes_a_kindless_pool(self):
        # The consumed entries are read at the base under the
        # migration tolerance and stand deleted in the new tree,
        # so the release route meets the previous-rules corpus
        # cleanly.
        with tempfile.TemporaryDirectory() as tmp:
            root = make_git_repo(
                Path(tmp),
                {"0.1.1-a.md": KINDLESS_PATCH, "0.1.2-b.md": KINDLESS_PATCH},
            )

            def change(r: Path) -> None:
                (r / "changelog" / "unreleased" / "0.1.1-a.md").unlink()
                (r / "changelog" / "unreleased" / "0.1.2-b.md").unlink()
                stamp_release(r, "0.1.2", RELEASE_CHANGELOG)

            branch_change(root, change)
            verdict = check_against(root)
            self.assertTrue(verdict.ok, verdict.problems)
            self.assertEqual(verdict.mode, "release")

    def test_an_entry_change_over_a_kindless_pool(self):
        # The armed property the CI core audit named (its
        # candidate b, filed as issue #872): the gather loaded
        # the new tree's whole pool under the current rules, so a
        # standing entry written before the kind: header exists
        # was a parse problem the change's verdict inherited, and
        # an unrelated entry change over such a pool failed on
        # the standing entry. This witness pinned that verdict
        # until the jurisdiction split landed (#872); it now pins
        # the split's verdict, moved deliberately as this module's
        # charter anticipates: the change is judged on its own
        # entries, and the standing entry's parse problem rides
        # the gather as a finding for the landed-tree surfaces.
        with tempfile.TemporaryDirectory() as tmp:
            root = make_git_repo(Path(tmp), {"0.1.1-a.md": KINDLESS_PATCH})
            branch_change(root, lambda r: write_entry(r, "0.1.2-b.md", PATCH))
            diff = git(root, "diff", "--name-status", "main...HEAD")
            cs = cl.gather_changeset(root, diff, "main")
            verdict = cl.check_changeset(cs)
            self.assertTrue(verdict.ok, verdict.problems)
            self.assertEqual(verdict.mode, "entry")
            self.assertTrue(
                any(
                    "0.1.1-a.md" in p and "kind:" in p
                    for p in cs.standing_problems
                ),
                cs.standing_problems,
            )
            self.assertFalse(
                any("0.1.1-a.md" in p for p in verdict.problems),
                verdict.problems,
            )

    def test_a_base_entry_malformed_under_any_rules_is_named_at_base(self):
        # An entry that parses under no rules — no bump header —
        # is named on the verdict scoped to the base read that
        # produced it, through the gather's batched base read,
        # not silently dropped from the base pool.
        with tempfile.TemporaryDirectory() as tmp:
            root = make_git_repo(
                Path(tmp),
                {"0.1.1-a.md": "ship: no\nkind: fixed\n\nNo bump header.\n"},
            )
            branch_change(root, lambda r: write_entry(r, "0.1.2-b.md", PATCH))
            verdict = check_against(root)
            self.assertFalse(verdict.ok)
            self.assertTrue(
                any(
                    p.startswith("(at base)") and "0.1.1-a.md" in p
                    for p in verdict.problems
                ),
                verdict.problems,
            )


class EntriesToggleWitnessTests(unittest.TestCase):
    """The entries requirement through the real gather (issue
    #1216): the gather reads the tree's ``changelog/entries``
    declaration and the verdict judges the change under it — a
    change with no entry passes in a tree standing off, is
    refused in a tree standing on, and a release is judged as
    itself in either state."""

    def _touch_a_source_file(self, root: Path) -> None:
        (root / "src" / "wdbtools" / "notes.txt").write_text(
            "A change that is not a changelog act.\n", encoding="utf-8"
        )

    def test_a_change_with_no_entry_passes_in_a_tree_standing_off(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_git_repo(Path(tmp), entries_decl="entries: off\n")
            branch_change(root, self._touch_a_source_file)
            diff = git(root, "diff", "--name-status", "main...HEAD")
            cs = cl.gather_changeset(root, diff, "main")
            self.assertFalse(cs.entries_required)
            verdict = cl.check_changeset(cs)
            self.assertTrue(verdict.ok, verdict.problems)
            self.assertEqual(verdict.mode, "entry")

    def test_the_same_change_is_refused_in_a_tree_standing_on(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_git_repo(Path(tmp))
            branch_change(root, self._touch_a_source_file)
            verdict = check_against(root)
            self.assertFalse(verdict.ok)
            self.assertTrue(
                any("no changelog entry" in p for p in verdict.problems),
                verdict.problems,
            )

    def test_a_release_still_judges_as_itself_in_a_tree_standing_off(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_git_repo(
                Path(tmp),
                {"0.1.1-a.md": PATCH, "0.1.2-b.md": PATCH},
                entries_decl="entries: off\n",
            )

            def change(r: Path) -> None:
                (r / "changelog" / "unreleased" / "0.1.2-b.md").unlink()
                stamp_release(r, "0.1.2", RELEASE_CHANGELOG)

            branch_change(root, change)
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
