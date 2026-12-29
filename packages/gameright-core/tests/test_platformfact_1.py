from platformfactkit import *  # noqa: F401,F403
import sys
import unittest
from pathlib import Path
from unittest import mock
from gameright.core import platformfact
from gameright.core.starter import build_starter
from platformfactkit import make_tree, requires_full_surface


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

    def test_macos_takes_the_macos_runner_with_the_default_shell(self):
        form = platformfact.runner_form("macos")
        self.assertEqual(form.runs_on, "macos-latest")
        self.assertIsNone(form.shell)

    def test_an_unnamed_platform_refuses_in_plain_words(self):
        with self.assertRaises(ValueError) as caught:
            platformfact.runner_form("freebsd13")
        self.assertIn("freebsd13", str(caught.exception))
        self.assertIn("linux", str(caught.exception))
        self.assertIn("windows", str(caught.exception))
        self.assertIn("macos", str(caught.exception))


class VenvProgramDirTests(unittest.TestCase):
    """Issue #1092: the venv layout is stated from the same
    recorded platform as the runner form — Scripts on
    Windows, bin on Linux and for a tree recording no
    platform, and a plain-words refusal for a platform
    with no stated form."""

    def test_linux_and_no_platform_take_bin(self):
        for platform in (None, "linux"):
            self.assertEqual(
                platformfact.venv_program_dir(platform), "bin"
            )

    def test_windows_takes_scripts(self):
        self.assertEqual(
            platformfact.venv_program_dir("windows"), "Scripts"
        )

    def test_macos_takes_bin(self):
        self.assertEqual(platformfact.venv_program_dir("macos"), "bin")

    def test_an_unnamed_platform_refuses_in_plain_words(self):
        with self.assertRaises(ValueError) as caught:
            platformfact.venv_program_dir("freebsd13")
        self.assertIn("freebsd13", str(caught.exception))
        self.assertIn("linux", str(caught.exception))
        self.assertIn("windows", str(caught.exception))
        self.assertIn("macos", str(caught.exception))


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

    def test_a_platform_with_no_runner_form_refuses_before_writing(self):
        tmp, root = make_tree({})
        with tmp:
            with mock.patch.object(
                platformfact, "detect_platform", return_value="freebsd13"
            ):
                found = build_starter(root)
            self.assertEqual(found.status, "FAIL", found.lines)
            self.assertEqual(found.fields.get("error"), "platform-no-runner-form")
            self.assertIn("this machine runs on the freebsd13 platform", "\n".join(found.lines))
            self.assertEqual(list(root.iterdir()), [])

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
