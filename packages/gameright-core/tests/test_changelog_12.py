from changelogkit import *  # noqa: F401,F403
import io
import subprocess
import tempfile
import unittest
from pathlib import Path
from gameright.core import changelog as cl
from gameright.core import cli
from changelogkit import ENTRY_MINOR_SHIP, entry, make_repo


class GitRefusalTests(unittest.TestCase):
    """An explicitly given --range / --base-ref that git cannot read
    refuses plainly. Git failure must not fold into "no change set
    given" (which runs the weaker local check and can PASS) or into
    an empty base side (which silently changes the verdict's inputs).
    """

    def _git_repo(self, root: Path) -> None:
        def git(*args: str) -> None:
            subprocess.run(
                ["git", "-C", str(root), *args], check=True, capture_output=True
            )

        git("init", "-q")
        git("add", "-A")
        git(
            "-c", "user.email=test@example.com", "-c", "user.name=Test",
            "commit", "-qm", "fixture",
        )

    def _check(self, root: Path, *extra: str):
        stream = io.StringIO()
        code = cli.main(
            ["doc", "changelog", "check", "--root", str(root), *extra],
            stream=stream,
        )
        return code, stream.getvalue()

    def test_check_range_unreadable_refused_plainly(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_repo(Path(tmp), {"0.2.0-context-command.md": ENTRY_MINOR_SHIP})
            self._git_repo(root)
            code, out = self._check(root, "--range", "deadbeef...HEAD")
            self.assertEqual(code, 1)
            self.assertNotIn("Traceback", out)
            self.assertIn("git could not read the range 'deadbeef...HEAD'", out)
            self.assertIn("RESULT FAIL", out)
            self.assertNotIn("mode=local", out)

    def test_check_range_on_non_git_tree_refused_plainly(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_repo(Path(tmp), {"0.2.0-context-command.md": ENTRY_MINOR_SHIP})
            code, out = self._check(root, "--range", "HEAD...HEAD")
            self.assertEqual(code, 1)
            self.assertNotIn("Traceback", out)
            self.assertIn("git could not read the range", out)
            self.assertNotIn("mode=local", out)

    def test_check_range_readable_still_runs(self):
        # Control: a readable range runs the change-set check (the
        # empty HEAD...HEAD set FAILs for want of an entry, in entry
        # mode — the requested check ran, it did not fall back).
        with tempfile.TemporaryDirectory() as tmp:
            root = make_repo(Path(tmp), {"0.2.0-context-command.md": ENTRY_MINOR_SHIP})
            self._git_repo(root)
            code, out = self._check(root, "--range", "HEAD...HEAD")
            self.assertEqual(code, 1)
            self.assertNotIn("could not read the range", out)
            self.assertIn("mode=entry", out)

    def test_check_base_ref_unreadable_refused_plainly(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_repo(Path(tmp), {"0.2.0-context-command.md": ENTRY_MINOR_SHIP})
            self._git_repo(root)
            code, out = self._check(
                root, "--range", "HEAD...HEAD", "--base-ref", "deadbeef"
            )
            self.assertEqual(code, 1)
            self.assertNotIn("Traceback", out)
            self.assertIn("git could not read the base ref 'deadbeef'", out)
            self.assertIn("RESULT FAIL", out)

    def test_check_base_ref_unreadable_refused_in_local_mode(self):
        # Round-19 audit F2: without --diff/--range the check runs
        # in local mode, where the base ref was never consulted at
        # all — a garbage ref PASSed silently, mode=local, the ref
        # unmentioned. An explicitly given ref must resolve in
        # every mode, before the check runs.
        with tempfile.TemporaryDirectory() as tmp:
            root = make_repo(Path(tmp), {"0.2.0-context-command.md": ENTRY_MINOR_SHIP})
            self._git_repo(root)
            code, out = self._check(root, "--base-ref", "deadbeef")
            self.assertEqual(code, 1)
            self.assertNotIn("Traceback", out)
            self.assertIn("git could not read the base ref 'deadbeef'", out)
            self.assertIn("RESULT FAIL", out)
            self.assertNotIn("mode=local", out)

    def test_check_base_ref_readable_local_mode_still_passes(self):
        # Control: a resolvable base ref in local mode changes
        # nothing — the local check runs and PASSes as before.
        with tempfile.TemporaryDirectory() as tmp:
            root = make_repo(Path(tmp), {"0.2.0-context-command.md": ENTRY_MINOR_SHIP})
            self._git_repo(root)
            code, out = self._check(root, "--base-ref", "HEAD")
            self.assertEqual(code, 0)
            self.assertIn("mode=local", out)

    def test_gather_changeset_unreadable_base_ref_raises(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_repo(Path(tmp), {"0.2.0-context-command.md": ENTRY_MINOR_SHIP})
            self._git_repo(root)
            with self.assertRaises(cl.EntryError):
                cl.gather_changeset(root, "", "deadbeef")
            # Control: a readable base ref gathers without raising.
            cs = cl.gather_changeset(root, "", "HEAD")
            self.assertEqual(cs.base, cl.Version(0, 1, 0))


class KindHeaderTests(unittest.TestCase):
    """The kind: category (issue #850): required of a judged entry,
    tolerated — and named — in a standing record."""

    def test_kind_parses(self):
        parsed = entry(
            "0.2.0-x.md", "bump: patch\nship: no\nkind: security\n\nA hole closed.\n"
        )
        self.assertEqual(parsed.kind, "security")

    def test_missing_kind_refuses_and_names_the_migration(self):
        with self.assertRaises(cl.EntryError) as caught:
            entry("0.2.0-x.md", "bump: patch\nship: no\n\nNo category.\n")
        self.assertIn("kind:", str(caught.exception))
        self.assertIn("classification", str(caught.exception))

    def test_unknown_kind_refuses(self):
        with self.assertRaises(cl.EntryError):
            entry(
                "0.2.0-x.md",
                "bump: patch\nship: no\nkind: miscellaneous\n\nWrong shelf.\n",
            )

    def test_tolerant_read_yields_kind_none(self):
        parsed = cl.parse_entry(
            "0.2.0-x.md",
            "bump: patch\nship: no\n\nWritten before the category.\n",
            require_kind=False,
        )
        self.assertIsNone(parsed.kind)

    def test_tolerant_read_still_refuses_an_unknown_kind(self):
        with self.assertRaises(cl.EntryError):
            cl.parse_entry(
                "0.2.0-x.md",
                "bump: patch\nship: no\nkind: miscellaneous\n\nWrong shelf.\n",
                require_kind=False,
            )

    def test_standing_label_problems_name_an_unclassified_entry(self):
        standing = [
            cl.parse_entry(
                "0.2.0-x.md",
                "bump: patch\nship: no\n\nWritten before the category.\n",
                require_kind=False,
            )
        ]
        problems = cl.standing_label_problems(standing)
        self.assertTrue(
            any("kind:" in problem for problem in problems), problems
        )
