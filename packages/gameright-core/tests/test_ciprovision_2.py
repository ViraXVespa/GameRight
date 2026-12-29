from ciprovisionkit import *  # noqa: F401,F403
import unittest
from gameright.core.ciprovision import (
    EMPTY_PROVISIONING,
    GODOT_VERSION,
    Provisioning,
    provisioning_field,
    provisioning_head,
    provisioning_note,
    provisioning_steps,
    read_provisioning,
)
from ciprovisionkit import SPEC


class WindowsProvisioningTests(unittest.TestCase):
    """Issue #946: the provisioning steps' windows form —
    the Godot fetch names the win64 archive, the apt
    install becomes a verification naming the declared
    programs, and no apt cache head stands."""

    WIN_SPEC = Provisioning(
        ("ffmpeg", "tesseract-ocr"), GODOT_VERSION, (), platform="windows"
    )

    def test_the_steps_take_the_windows_form(self):
        steps = "\n".join(provisioning_steps(self.WIN_SPEC))
        self.assertIn(f"Godot_v{GODOT_VERSION}-stable_win64.exe.zip", steps)
        self.assertIn(f"Godot_v{GODOT_VERSION}-stable_win64.exe", steps)
        self.assertNotIn("apt-get", steps)
        self.assertNotIn("linux.x86_64", steps)
        self.assertIn(
            "Verify the declared external deps stand on the runner",
            steps,
        )
        self.assertIn("ffmpeg ffprobe tesseract", steps)
        self.assertEqual(provisioning_head(self.WIN_SPEC), [])

    def test_the_steps_take_the_macos_form(self):
        spec = Provisioning(
            ("ffmpeg", "tesseract-ocr"), GODOT_VERSION, (), platform="macos"
        )
        steps = "\n".join(provisioning_steps(spec))
        self.assertIn(f"Godot_v{GODOT_VERSION}-stable_macos.universal.zip", steps)
        self.assertIn("Godot.app/Contents/MacOS/Godot", steps)
        self.assertIn("shasum -a 512 -c -", steps)
        self.assertIn("brew install ffmpeg tesseract", steps)
        for absent in ("apt-get", "sha512sum", "linux.x86_64", "Verify the declared"):
            self.assertNotIn(absent, steps)
        self.assertEqual(provisioning_head(spec), [])
        self.assertIn("Homebrew: ffmpeg, tesseract-ocr", provisioning_note(spec))

    def test_the_linux_form_stands_as_before(self):
        steps = "\n".join(provisioning_steps(SPEC))
        self.assertIn(f"Godot_v{GODOT_VERSION}-stable_linux.x86_64.zip", steps)
        self.assertIn("apt-get", steps)
        self.assertNotIn("Verify the declared external deps", steps)
        self.assertNotEqual(provisioning_head(SPEC), [])


    def test_the_field_and_note_name_the_spec(self):
        self.assertEqual(
            provisioning_field(SPEC),
            "apt=ffmpeg,fontconfig,tesseract-ocr,xvfb;"
            f"godot={GODOT_VERSION};unprovisioned=viewer",
        )
        note = provisioning_note(SPEC)
        self.assertIn("ffmpeg, fontconfig, tesseract-ocr, xvfb", note)
        self.assertIn(f"Godot {GODOT_VERSION}", note)
        self.assertIn("viewer", note)
        self.assertIsNone(provisioning_note(EMPTY_PROVISIONING))
        self.assertEqual(provisioning_field(EMPTY_PROVISIONING), "")

    def test_the_field_and_note_name_the_requirements(self):
        # Issue #1435: the requirements install stands
        # in the spec's field in its own part, and the
        # note names it — alone, and beside the programs.
        req_only = Provisioning((), None, (), requirements="requirements.txt")
        self.assertEqual(
            provisioning_field(req_only), "requirements=requirements.txt"
        )
        note = provisioning_note(req_only)
        self.assertIsNotNone(note)
        self.assertIn("requirements.txt", note)
        full = Provisioning(
            ("ffmpeg",), GODOT_VERSION, ("viewer",),
            requirements="requirements.txt",
        )
        self.assertEqual(
            provisioning_field(full),
            f"apt=ffmpeg;godot={GODOT_VERSION};"
            "requirements=requirements.txt;unprovisioned=viewer",
        )
        note = provisioning_note(full)
        self.assertIn("ffmpeg", note)
        self.assertIn("requirements.txt", note)
        self.assertIn("viewer", note)
