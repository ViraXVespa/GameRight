"""Gather-level witnesses for the changeset judge (issue #874).

The changeset judge's verdict depends on the gather — real git:
the diff, the base ref's pool read through the batched base read,
the working tree's pool read under the current rules — as much as
on the check. The older witness suites construct the check's
inputs by hand, so the seam where the judge regressions lived
(parse projections feeding judges, standing-pool strictness
leaking into change verdicts) was the seam with no end-to-end
witness: #860 and #859 landed without ever meeting, and their
interaction surfaced in production as #861 and #863.

The witnesses in this module are the class property, stated as
tests: every change-set shape the check names — entry, release,
assignment, correction — is driven through ``gather_changeset``
+ ``check_changeset`` over a real git repo and a real branch
diff, and the verdict is read off the composed system, never off
a hand-built ChangeSet. The assignment shape already carries
its gather witnesses (issues #857 and #861, the latter over a
pool written before the kind: header existed); this module
carries the other three shapes and the previous-rules corpus
below.

A change that touches the gather, the parse rules, or the check
carries witnesses at this level for the shapes it moves — that
is the requirement this module establishes (also stated in
changelog/README.md, "Checking a change"). A change that alters
the parse rules additionally runs the previous-rules corpus:
the standing-pool shapes written under the rules the new
strictness replaces, which are the first thing the new rules
meet at a consumer's next read.
"""
import subprocess
import tempfile
import unittest
from pathlib import Path

import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "src"))

from gameright.core import changelog as cl

PATCH = "bump: patch\nship: no\nkind: fixed\n\nA small fix.\n"
MINOR = "bump: minor\nship: yes\nkind: added\n\nA new thing.\n"
# Entries as written before the kind: header existed (issue #850):
# the previous rules' corpus, standing in consumer pools still.
KINDLESS_PATCH = "bump: patch\nship: no\n\nA small fix.\n"
KINDLESS_MINOR = "bump: minor\nship: yes\n\nA new thing.\n"
CHANGELOG_TEXT = "# Changelog\n\n## 0.1.0 — 2026-12-07\n\nFoundation.\n"
RELEASE_CHANGELOG = (
    "# Changelog\n\n## 0.1.2 — 2026-12-16\n\n"
    "- A small fix.\n- Another fix.\n\n"
    "## 0.1.0 — 2026-12-07\n\nFoundation.\n"
)


def git(root: Path, *args: str) -> str:
    proc = subprocess.run(
        ["git", "-C", str(root), *args], check=True, capture_output=True, text=True
    )
    return proc.stdout


def make_git_repo(
    root: Path,
    entries=None,
    mode: str | None = None,
    entries_decl: str | None = None,
) -> Path:
    """A committed repo at base 0.1.0 on branch main, with the
    given standing pool and derivation mode."""
    unreleased = root / "changelog" / "unreleased"
    unreleased.mkdir(parents=True)
    (unreleased / ".gitkeep").write_text("", encoding="utf-8")
    (root / "CHANGELOG.md").write_text(CHANGELOG_TEXT, encoding="utf-8")
    package = root / "src" / "wdbtools"
    package.mkdir(parents=True)
    (package / "__init__.py").write_text('__version__ = "0.1.0"\n', encoding="utf-8")
    (root / "pyproject.toml").write_text(
        '[project]\nname = "wdbtools"\nversion = "0.1.0"\n', encoding="utf-8"
    )
    for name, text in (entries or {}).items():
        (unreleased / name).write_text(text, encoding="utf-8")
    if mode is not None:
        (root / "changelog" / "mode").write_text(mode, encoding="utf-8")
    if entries_decl is not None:
        (root / "changelog" / "entries").write_text(
            entries_decl, encoding="utf-8"
        )
    git(root, "init", "-q", "-b", "main")
    git(root, "config", "user.email", "test@example.com")
    git(root, "config", "user.name", "Test")
    git(root, "add", "-A")
    git(root, "commit", "-qm", "fixture base")
    return root


def branch_change(root: Path, change) -> None:
    """Run ``change(root)`` on a branch off main and commit it —
    the shape a PR's diff takes when the gather reads it."""
    git(root, "checkout", "-q", "-b", "change")
    change(root)
    git(root, "add", "-A")
    git(root, "commit", "-qm", "the change")


def check_against(root: Path, base_ref: str = "main") -> cl.Verdict:
    diff = git(root, "diff", "--name-status", f"{base_ref}...HEAD")
    return cl.check_changeset(cl.gather_changeset(root, diff, base_ref))


def write_entry(root: Path, name: str, text: str) -> None:
    (root / "changelog" / "unreleased" / name).write_text(text, encoding="utf-8")


def stamp_release(root: Path, version: str, changelog_text: str) -> None:
    (root / "CHANGELOG.md").write_text(changelog_text, encoding="utf-8")
    (root / "pyproject.toml").write_text(
        f'[project]\nname = "wdbtools"\nversion = "{version}"\n',
        encoding="utf-8",
    )
    (root / "src" / "wdbtools" / "__init__.py").write_text(
        f'__version__ = "{version}"\n', encoding="utf-8"
    )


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
        # In a pooled repo the directory load's own per-entry
        # rule (a versionless working name is no entry there)
        # splits by the same jurisdiction: a standing working
        # name is a finding; the change's own working name fails
        # its verdict.
        with tempfile.TemporaryDirectory() as tmp:
            root = make_git_repo(
                Path(tmp), {"next-standing-work.md": PATCH}, mode="mode: pooled\n"
            )
            branch_change(root, lambda r: write_entry(r, "0.2.0-new.md", MINOR))
            cs, verdict = self._gather(root)
            self.assertTrue(verdict.ok, verdict.problems)
            self.assertTrue(
                any(
                    "next-standing-work.md" in p and "versionless" in p
                    for p in cs.standing_problems
                ),
                cs.standing_problems,
            )
        with tempfile.TemporaryDirectory() as tmp:
            root = make_git_repo(Path(tmp), mode="mode: pooled\n")
            branch_change(root, lambda r: write_entry(r, "next-my-work.md", PATCH))
            cs, verdict = self._gather(root)
            self.assertFalse(verdict.ok)
            self.assertTrue(
                any(
                    "next-my-work.md" in p and "versionless" in p
                    for p in verdict.problems
                ),
                verdict.problems,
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


NAMED_RESET = (
    "bump: minor\nship: yes\nkind: changed\nreset: 0.2.0\n\n"
    "The releaser names 0.2.0.\n"
)
RELEASE_020_CHANGELOG = (
    "# Changelog\n\n## 0.2.0 — 2026-12-18\n\n"
    "- A new thing.\n\n"
    "## 0.1.0 — 2026-12-07\n\nFoundation.\n"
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


if __name__ == "__main__":
    unittest.main()
