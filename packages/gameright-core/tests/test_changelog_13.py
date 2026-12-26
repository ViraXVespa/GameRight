from changelogkit import *  # noqa: F401,F403
import io
import subprocess
import tempfile
import unittest
from pathlib import Path
from gameright.core import changelog as cl
from gameright.core import cli
from changelogkit import ENTRY_MINOR_SHIP, ENTRY_PATCH_QUIET, entry, make_repo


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
