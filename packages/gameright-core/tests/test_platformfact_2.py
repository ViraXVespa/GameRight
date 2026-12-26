from platformfactkit import *  # noqa: F401,F403
import unittest
from pathlib import Path
from unittest import mock
from gameright.core import platformfact
from platformfactkit import make_tree


class SplitCommandTests(unittest.TestCase):
    def test_posix_grammar_off_windows(self):
        self.assertEqual(
            platformfact.split_command(
                'python3 -c "import x" plain', platform="linux"),
            ["python3", "-c", "import x", "plain"],
        )

    def test_posix_backslash_is_an_escape(self):
        # The mangling the Windows grammar exists to cure:
        # under POSIX rules a Windows path's backslashes eat.
        self.assertEqual(
            platformfact.split_command(r"run C:\tools\x.py", platform="linux"),
            ["run", "C:toolsx.py"],
        )

    def test_windows_path_survives(self):
        self.assertEqual(
            platformfact.split_command(r"run C:\tools\x.py", platform="windows"),
            ["run", r"C:\tools\x.py"],
        )

    def test_windows_quoted_path_with_spaces(self):
        self.assertEqual(
            platformfact.split_command(
                r'"C:\Program Files\tool.exe" "a b"', platform="windows"),
            [r"C:\Program Files\tool.exe", "a b"],
        )

    def test_windows_escaped_quote(self):
        self.assertEqual(
            platformfact.split_command(r'say \"hi\" there', platform="windows"),
            ["say", '"hi"', "there"],
        )

    def test_windows_trailing_backslash_before_closing_quote(self):
        # 2n backslashes before a quote: n literal, quote delimits.
        self.assertEqual(
            platformfact.split_command(r'"C:\dir\\" next', platform="windows"),
            ["C:\\dir\\", "next"],
        )

    def test_unclosed_quote_raises_under_either_grammar(self):
        for platform in ("linux", "windows"):
            with self.assertRaises(ValueError):
                platformfact.split_command('"abc', platform=platform)

    def test_empty_command_splits_empty(self):
        for platform in ("linux", "windows"):
            self.assertEqual(platformfact.split_command("", platform=platform), [])
            self.assertEqual(
                platformfact.split_command("   ", platform=platform), [])


class WriteFormTests(unittest.TestCase):
    """Issue #1093: the block writer carries the stated
    write form (docs/setup.md: the files the setup writes
    carry \\n endings on every platform; the write form
    names them). The byte read is the pin the issue names;
    the recorded kwargs follow the house's standing
    write-form pin — a byte read alone
    cannot see the platform text mode's translation on a
    platform whose text mode does not translate, so the
    form itself is pinned beside the bytes."""

    def _writes(self, notes):
        raise NotImplementedError

    def test_block_writes_carry_lf_bytes(self):
        tmp, root = make_tree({})
        self.addCleanup(tmp.cleanup)
        notes = root / "SETUP_NOTES.md"
        seen: list[dict] = []
        real_write_text = Path.write_text

        def recording(self, data, *args, **kwargs):
            seen.append(kwargs)
            return real_write_text(self, data, *args, **kwargs)

        with mock.patch.object(Path, "write_text", recording):
            self._writes(notes)
        self.assertTrue(seen)
        for kwargs in seen:
            self.assertEqual(kwargs.get("newline"), "\n")
            self.assertEqual(kwargs.get("encoding"), "utf-8")
        data = notes.read_bytes()
        self.assertNotIn(b"\r\n", data)
        self.assertIn(b"\n", data)

    def _writes(self, notes):
        # create, append beside prose, replace between the
        # markers: all three of the writer's paths.
        platformfact.write_block(notes, "windows", "2026-12-17")
        notes.write_text(
            notes.read_text(encoding="utf-8") + "\nProse.\n",
            encoding="utf-8", newline="\n",
        )
        platformfact.write_block(notes, "linux", "2026-12-18")


if __name__ == "__main__":
    unittest.main()
