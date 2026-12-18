"""Platform facts (issue #946): the platform as data.

The pins: detection denominates the running platform
(win32 → windows, darwin → macos, a linux prefix → linux,
anything else verbatim); the sibling resolution names
``gameright.exe`` on Windows and ``gameright`` elsewhere,
from the one helper every call site reads; the record
block round-trips through SETUP_NOTES.md (render, parse,
write beside existing prose, replace between the markers,
create the file when none stands); a tree with no block
records no platform; a fresh starter lay-down's notes
carry the block with the detected platform; and the
command split follows the platform's grammar — POSIX
shlex off Windows (backslashes are escapes, the #925
denomination), the Windows argv grammar on it (backslash
paths survive intact, quotes group, an unclosed quote
raises under either grammar).
"""
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "src"))

from gameright.core import platformfact
from gameright.core.registry import GROUP_NAMES, load_registry
from gameright.core.starter import build_starter


def _full_surface() -> bool:
    groups = {c.group for c in load_registry().commands()}
    return set(GROUP_NAMES) <= groups


requires_full_surface = unittest.skipUnless(
    _full_surface(), "needs every toolset installed (full-install job)"
)


def make_tree(files: dict[str, str]) -> tuple[tempfile.TemporaryDirectory, Path]:
    tmp = tempfile.TemporaryDirectory()
    root = Path(tmp.name)
    for rel, text in files.items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    return tmp, root


class DetectionTests(unittest.TestCase):
    def test_stated_names(self):
        cases = {
            "win32": "windows",
            "darwin": "macos",
            "linux": "linux",
            "linux2": "linux",
            "freebsd13": "freebsd13",
        }
        for raw, expected in cases.items():
            with mock.patch.object(sys, "platform", raw):
                self.assertEqual(platformfact.detect_platform(), expected)

    def test_is_windows(self):
        self.assertTrue(platformfact.is_windows("windows"))
        self.assertFalse(platformfact.is_windows("linux"))
        self.assertFalse(platformfact.is_windows("macos"))


class SiblingProgramTests(unittest.TestCase):
    def test_windows_names_the_exe(self):
        path = platformfact.sibling_program("gameright", platform="windows")
        self.assertEqual(path.name, "gameright.exe")
        self.assertEqual(path.parent, Path(sys.executable).parent)

    def test_posix_names_the_bare_script(self):
        for platform in ("linux", "macos"):
            path = platformfact.sibling_program("gameright", platform=platform)
            self.assertEqual(path.name, "gameright")


class RecordBlockTests(unittest.TestCase):
    def test_render_parse_round_trip(self):
        block = platformfact.render_block("windows", "2026-12-17")
        self.assertEqual(platformfact.parse_platform(block), "windows")

    def test_no_block_no_platform(self):
        self.assertIsNone(platformfact.parse_platform("# Notes\n\nProse.\n"))

    def test_recorded_platform_reads_the_tree(self):
        tmp, root = make_tree({
            "SETUP_NOTES.md": "# Setup notes\n\n"
            + platformfact.render_block("linux", "2026-12-17") + "\n",
        })
        with tmp:
            self.assertEqual(platformfact.recorded_platform(root), "linux")

    def test_recorded_platform_absent(self):
        tmp, root = make_tree({"SETUP_NOTES.md": "# Setup notes\n"})
        with tmp:
            self.assertIsNone(platformfact.recorded_platform(root))
        tmp2, root2 = make_tree({})
        with tmp2:
            self.assertIsNone(platformfact.recorded_platform(root2))

    def test_write_block_creates_the_file(self):
        tmp, root = make_tree({})
        with tmp:
            notes = root / "SETUP_NOTES.md"
            platformfact.write_block(notes, "windows", "2026-12-17")
            text = notes.read_text(encoding="utf-8")
            self.assertEqual(platformfact.parse_platform(text), "windows")
            self.assertEqual(text.count("gameright-platform:start"), 1)

    def test_write_block_appends_beside_prose_and_replaces(self):
        tmp, root = make_tree({
            "SETUP_NOTES.md": "# Setup notes\n\nThe project's own prose.\n",
        })
        with tmp:
            notes = root / "SETUP_NOTES.md"
            platformfact.write_block(notes, "windows", "2026-12-17")
            platformfact.write_block(notes, "linux", "2026-12-18")
            text = notes.read_text(encoding="utf-8")
            self.assertIn("The project's own prose.", text)
            self.assertEqual(platformfact.parse_platform(text), "linux")
            self.assertEqual(text.count("gameright-platform:start"), 1)


class RunnerFormTests(unittest.TestCase):
    def test_linux_and_no_platform_take_the_linux_form(self):
        for platform in (None, "linux"):
            form = platformfact.runner_form(platform)
            self.assertEqual(form.runs_on, "ubuntu-latest")
            self.assertIsNone(form.shell)

    def test_windows_takes_the_windows_form_with_bash(self):
        form = platformfact.runner_form("windows")
        self.assertEqual(form.runs_on, "windows-latest")
        self.assertEqual(form.shell, "bash")

    def test_an_unnamed_platform_refuses_in_plain_words(self):
        with self.assertRaises(ValueError) as caught:
            platformfact.runner_form("macos")
        self.assertIn("macos", str(caught.exception))
        self.assertIn("linux", str(caught.exception))
        self.assertIn("windows", str(caught.exception))


class VenvProgramDirTests(unittest.TestCase):
    """Issue #1092: the venv layout is stated from the same
    recorded platform as the runner form — Scripts on
    Windows, bin on Linux and for a tree recording no
    platform, and a plain-words refusal for a platform
    with no denominated form."""

    def test_linux_and_no_platform_take_bin(self):
        for platform in (None, "linux"):
            self.assertEqual(
                platformfact.venv_program_dir(platform), "bin"
            )

    def test_windows_takes_scripts(self):
        self.assertEqual(
            platformfact.venv_program_dir("windows"), "Scripts"
        )

    def test_an_unnamed_platform_refuses_in_plain_words(self):
        with self.assertRaises(ValueError) as caught:
            platformfact.venv_program_dir("macos")
        self.assertIn("macos", str(caught.exception))
        self.assertIn("linux", str(caught.exception))
        self.assertIn("windows", str(caught.exception))


@requires_full_surface
class StarterRecordTests(unittest.TestCase):
    def test_fresh_laydown_records_the_detected_platform(self):
        tmp, root = make_tree({})
        with tmp:
            found = build_starter(root)
            self.assertEqual(found.status, "PASS", found.lines)
            notes = (root / "SETUP_NOTES.md").read_text(encoding="utf-8")
            self.assertEqual(
                platformfact.parse_platform(notes),
                platformfact.detect_platform(),
            )
            # A fresh frame carries the block; no first-recording line.
            self.assertFalse(any(
                line.startswith("platform: the ")
                for line in found.lines
            ))

    def test_existing_tree_gains_the_block_in_a_block_keeping_run(self):
        tmp, root = make_tree({
            "SETUP_NOTES.md": "# Setup notes\n\nAn older tree's record.\n",
        })
        with tmp:
            # A plain re-run writes nothing in the create-once
            # file — the block arrives with the starter's
            # block-keeping act, a run naming a scenario.
            found = build_starter(root)
            self.assertEqual(found.status, "PASS", found.lines)
            notes = (root / "SETUP_NOTES.md").read_text(encoding="utf-8")
            self.assertIsNone(platformfact.parse_platform(notes))
            found = build_starter(root, scenario="solo")
            self.assertEqual(found.status, "PASS", found.lines)
            notes = (root / "SETUP_NOTES.md").read_text(encoding="utf-8")
            self.assertIn("An older tree's record.", notes)
            self.assertEqual(
                platformfact.parse_platform(notes),
                platformfact.detect_platform(),
            )
            self.assertTrue(any(
                line.startswith("platform: the ")
                and "is recorded" in line
                for line in found.lines
            ))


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
