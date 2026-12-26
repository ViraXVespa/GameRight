from changelogkit import *  # noqa: F401,F403
import io
import subprocess
import tempfile
import unittest
from pathlib import Path
from gameright.core import changelog as cl
from gameright.core import cli
from changelogkit import CHANGELOG_TEXT, ENTRY_MINOR_SHIP, make_repo


class NonUtf8Tests(unittest.TestCase):
    """Non-UTF-8 changelog files are hand-authoring accidents: every
    action refuses plainly (a problem line / RESULT FAIL), never a
    UnicodeDecodeError traceback."""

    def _run(self, root: Path, *argv: str):
        stream = io.StringIO()
        code = cli.main(
            ["doc", "changelog", *argv, "--root", str(root)], stream=stream
        )
        return code, stream.getvalue()

    def _repo_with_binary_entry(self, tmp: str) -> Path:
        root = make_repo(Path(tmp), {"0.2.0-context-command.md": ENTRY_MINOR_SHIP})
        (root / "changelog" / "unreleased" / "0.2.0-bin.md").write_bytes(
            b"\xff\xfe binary entry"
        )
        return root

    def test_load_entries_reports_binary_entry_as_problem(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self._repo_with_binary_entry(tmp)
            entries, problems = cl.load_entries(root / "changelog" / "unreleased")
            self.assertEqual([e.name for e in entries], ["0.2.0-context-command.md"])
            self.assertEqual(len(problems), 1)
            self.assertIn("0.2.0-bin.md", problems[0])
            self.assertIn("not readable as UTF-8", problems[0])

    def test_check_with_binary_entry_fails_plainly(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self._repo_with_binary_entry(tmp)
            code, out = self._run(root, "check")
            self.assertEqual(code, 1)
            self.assertNotIn("Traceback", out)
            self.assertIn("problem: 0.2.0-bin.md", out)
            self.assertIn("RESULT FAIL", out)

    def test_next_with_binary_entry_fails_plainly(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self._repo_with_binary_entry(tmp)
            code, out = self._run(root, "next")
            self.assertEqual(code, 1)
            self.assertNotIn("Traceback", out)
            self.assertIn("problem: 0.2.0-bin.md", out)
            self.assertIn("RESULT FAIL", out)

    def test_assemble_with_binary_entry_fails_plainly(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self._repo_with_binary_entry(tmp)
            code, out = self._run(root, "assemble", "--version", "0.2.0")
            self.assertEqual(code, 1)
            self.assertNotIn("Traceback", out)
            self.assertIn("0.2.0-bin.md", out)
            self.assertIn("RESULT FAIL", out)

    def test_next_with_binary_changelog_fails_plainly(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_repo(Path(tmp), {"0.2.0-context-command.md": ENTRY_MINOR_SHIP})
            (root / "CHANGELOG.md").write_bytes(b"\xff\xfe")
            code, out = self._run(root, "next")
            self.assertEqual(code, 1)
            self.assertNotIn("Traceback", out)
            self.assertIn("CHANGELOG.md is not readable", out)
            self.assertIn("RESULT FAIL", out)

    def test_assemble_with_binary_changelog_fails_plainly(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_repo(Path(tmp), {"0.2.0-context-command.md": ENTRY_MINOR_SHIP})
            (root / "CHANGELOG.md").write_bytes(b"\xff\xfe")
            code, out = self._run(root, "assemble", "--version", "0.2.0")
            self.assertEqual(code, 1)
            self.assertNotIn("Traceback", out)
            self.assertIn("CHANGELOG.md is not readable", out)
            self.assertIn("RESULT FAIL", out)

    def test_check_diff_with_binary_changelog_fails_plainly(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_repo(Path(tmp), {"0.2.0-context-command.md": ENTRY_MINOR_SHIP})
            (root / "CHANGELOG.md").write_bytes(b"\xff\xfe")
            diff = Path(tmp) / "change.diff"
            diff.write_text(
                "A\tchangelog/unreleased/0.2.0-context-command.md\n",
                encoding="utf-8",
            )
            stream = io.StringIO()
            code = cli.main(
                ["doc", "changelog", "check", "--root", str(root), "--diff", str(diff)],
                stream=stream,
            )
            out = stream.getvalue()
            self.assertEqual(code, 1)
            self.assertNotIn("Traceback", out)
            self.assertIn("CHANGELOG.md is not readable", out)
            self.assertIn("RESULT FAIL", out)

    def test_binary_version_files_are_not_version_carriers(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_repo(Path(tmp), {"0.2.0-context-command.md": ENTRY_MINOR_SHIP})
            (root / "pyproject.toml").write_bytes(b"\xff\xfe")
            init = root / "src" / "wdbtools" / "__init__.py"
            init.write_bytes(b"\xff\xfe")
            found = cl.discover_version_files(root)
            self.assertEqual(found, [])
            self.assertIsNone(cl.read_version_file(root / "pyproject.toml"))
            self.assertEqual(cl.metapackage_pins(root), {})
            self.assertEqual(cl.version_lockstep(root), {})

    def test_assemble_with_binary_init_stamps_the_rest(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = make_repo(Path(tmp), {"0.2.0-context-command.md": ENTRY_MINOR_SHIP})
            init = root / "src" / "wdbtools" / "__init__.py"
            init.write_bytes(b"\xff\xfe")
            version, _ships, count, _section = cl.assemble(
                root, "2026-12-08", version=cl.Version(0, 2, 0)
            )
            self.assertEqual(str(version), "0.2.0")
            self.assertEqual(count, 1)
            # The unreadable file is passed by, byte for byte.
            self.assertEqual(init.read_bytes(), b"\xff\xfe")
            # The readable carrier was stamped.
            self.assertIn(
                'version = "0.2.0"',
                (root / "pyproject.toml").read_text(encoding="utf-8"),
            )


class GitBaseTests(unittest.TestCase):
    def test_changelog_record_governs_base_over_tags(self):
        # A tag larger than the changelog's newest heading does not pull
        # the base up: after a version-line restart the tag set still
        # carries the superseded lineage's tags. (Before the GameRight
        # restart this pinned the largest tag as the base.)
        with tempfile.TemporaryDirectory() as tmp:
            root = make_repo(Path(tmp))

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
            git("tag", "v0.1.0")
            git("tag", "v0.3.0")
            tags = cl.git_tags(root)
            base, _source = cl.base_from(tags, CHANGELOG_TEXT)
            self.assertEqual(base, cl.Version(0, 1, 0))
