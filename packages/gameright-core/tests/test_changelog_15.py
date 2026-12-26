from changelogkit import *  # noqa: F401,F403
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock
from gameright.core import changelog as cl
from changelogkit import CHANGELOG_TEXT, ENTRY_MINOR_SHIP, ENTRY_PATCH_QUIET


class GitBatchReadTests(unittest.TestCase):
    """The base side of a change set is read in one batched git call
    (issue #565), under the per-file read's contract — content
    decoded as UTF-8 with CRLF normalized, a missing or
    undecodable path read as None, a tree path answered by the
    per-file read's own rendering."""

    def _write(self, root: Path, files: dict[str, bytes]) -> None:
        for rel, data in files.items():
            path = root / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)

    def _git(self, root: Path, *args: str) -> None:
        subprocess.run(
            ["git", "-C", str(root), *args], check=True, capture_output=True
        )

    def _commit(self, root: Path, message: str) -> None:
        self._git(root, "add", "-A")
        self._git(
            root,
            "-c", "user.email=test@example.com", "-c", "user.name=Test",
            "commit", "-qm", message,
        )

    def _base_files(self, entries: dict[str, bytes]) -> dict[str, bytes]:
        files = {
            "CHANGELOG.md": CHANGELOG_TEXT.encode(),
            "pyproject.toml": (
                b'[project]\nname = "wdbtools"\nversion = "0.1.0"\n'
            ),
        }
        for name, data in entries.items():
            files[f"changelog/unreleased/{name}"] = data
        return files

    def test_base_entries_come_through_the_batch_verbatim(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._write(root, self._base_files({
                "0.2.0-plain.md": ENTRY_PATCH_QUIET.encode(),
                "0.2.0-crlf.md": (
                    b"bump: patch\r\nship: no\r\n\r\n"
                    b"Windows line endings.\r\n"
                ),
                "0.2.0-unicode.md": (
                    "bump: patch\nship: yes\nkind: fixed\n\n"
                    "Ünïcode — «quoted» summary.\n"
                ).encode(),
                "0.2.0-notrail.md": (
                    b"bump: minor\nship: yes\nkind: added\n\nNo trailing newline."
                ),
                "0.2.0-broken.md": (
                    b"bump: enormous\nship: maybe\n\nBroken on purpose.\n"
                ),
            }))
            self._git(root, "init", "-q")
            self._commit(root, "base")
            self._write(root, {
                "changelog/unreleased/0.2.0-new.md": ENTRY_MINOR_SHIP.encode(),
            })
            cs = cl.gather_changeset(
                root, "A\tchangelog/unreleased/0.2.0-new.md\n", "HEAD"
            )
            self.assertEqual(
                [e.name for e in cs.base_pending],
                [
                    "0.2.0-crlf.md",
                    "0.2.0-notrail.md",
                    "0.2.0-plain.md",
                    "0.2.0-unicode.md",
                ],
            )
            by_name = {e.name: e for e in cs.base_pending}
            # The CRLF entry parses exactly as the text-mode per-file
            # read presented it: endings normalized, summary clean.
            self.assertEqual(
                by_name["0.2.0-crlf.md"].summary, "Windows line endings."
            )
            self.assertEqual(
                by_name["0.2.0-unicode.md"].summary,
                "Ünïcode — «quoted» summary.",
            )
            self.assertIn(
                "(at base) 0.2.0-broken.md: header needs "
                "'bump: major|minor|patch'",
                cs.problems,
            )
            self.assertEqual(cs.base_versions, [cl.Version(0, 1, 0)])
            self.assertEqual(cs.base, cl.Version(0, 1, 0))

    def test_base_read_is_one_batch_not_a_process_per_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            entries = {
                f"0.2.0-e{i:02d}.md": ENTRY_PATCH_QUIET.encode()
                for i in range(40)
            }
            self._write(root, self._base_files(entries))
            self._git(root, "init", "-q")
            self._commit(root, "base")
            calls: list[list[str]] = []
            real_run = subprocess.run

            def counting(*args, **kwargs):
                calls.append(list(args[0]))
                return real_run(*args, **kwargs)

            with mock.patch.object(subprocess, "run", counting):
                cs = cl.gather_changeset(root, "", "HEAD")
            self.assertEqual(len(cs.base_pending), 40)
            git_calls = [c for c in calls if c and c[0] == "git"]
            self.assertEqual(
                len([c for c in git_calls if "cat-file" in c]), 1
            )
            self.assertEqual([c for c in git_calls if "show" in c], [])
            self.assertLessEqual(len(git_calls), 6)

    def test_base_without_changelog_reads_as_empty(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            files = self._base_files(
                {"0.2.0-plain.md": ENTRY_PATCH_QUIET.encode()}
            )
            del files["CHANGELOG.md"]
            self._write(root, files)
            self._git(root, "init", "-q")
            self._commit(root, "base")
            self._git(root, "tag", "v0.1.0")
            cs = cl.gather_changeset(root, "", "HEAD")
            self.assertEqual(cs.base_versions, [])
            self.assertEqual(cs.base, cl.Version(0, 1, 0))
            self.assertEqual(
                [e.name for e in cs.base_pending], ["0.2.0-plain.md"]
            )

    def test_batch_missing_and_tree_paths(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._write(root, self._base_files(
                {"0.2.0-plain.md": ENTRY_PATCH_QUIET.encode()}
            ))
            self._git(root, "init", "-q")
            self._commit(root, "base")
            texts = cl._git_show_batch(
                root,
                "HEAD",
                ["CHANGELOG.md", "changelog/unreleased", "nope.md"],
            )
            self.assertEqual(texts["CHANGELOG.md"], CHANGELOG_TEXT)
            self.assertIsNone(texts["nope.md"])
            # A tree path is answered by the per-file read, whose
            # rendering of a tree is git's own — not raw object bytes.
            self.assertEqual(
                texts["changelog/unreleased"],
                cl._git_show(root, "HEAD", "changelog/unreleased"),
            )
            self.assertIsNotNone(texts["changelog/unreleased"])

    def test_base_entry_that_is_not_utf8_reads_as_unproducible(self):
        # File content is UTF-8 by the module's stated form; a
        # base blob that does not decode is a text git cannot
        # produce — None on the batch's contract, so the entry
        # stands out of the pool and the gather completes:
        # never a traceback, and never a locale-mangled reading
        # (the #946 witness loop's fifth class).
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._write(root, self._base_files({
                "0.2.0-plain.md": ENTRY_PATCH_QUIET.encode(),
                "0.2.0-binary.md": (
                    b"bump: patch\nship: yes\nkind: fixed\n\n"
                    b"\xff\xfe not utf-8.\n"
                ),
            }))
            self._git(root, "init", "-q")
            self._commit(root, "base")
            texts = cl._git_show_batch(
                root, "HEAD", ["changelog/unreleased/0.2.0-binary.md"]
            )
            self.assertIsNone(
                texts["changelog/unreleased/0.2.0-binary.md"]
            )
            cs = cl.gather_changeset(root, "", "HEAD")
            self.assertEqual(
                [e.name for e in cs.base_pending], ["0.2.0-plain.md"]
            )
