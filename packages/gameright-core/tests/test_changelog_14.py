from changelogkit import *  # noqa: F401,F403
import io
import subprocess
import tempfile
import unittest
from pathlib import Path
from gameright.core import cli
from changelogkit import ENTRY_PATCH_QUIET, make_repo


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
