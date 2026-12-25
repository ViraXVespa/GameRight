from shotkit import *  # noqa: F401,F403
import tempfile
import unittest
from pathlib import Path
from gameright.godot_shot import pngimg
from gameright.godot_shot.images import build_crop, build_diff, build_inspect
from shotkit import solid, two_tone


class InspectTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def test_describe_two_tone(self):
        png = self.dir / "t.png"
        pngimg.write(png, two_tone(16, 16))
        found = build_inspect(png)
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["blank"], 0)
        body = "\n".join(found.lines)
        # Content = pixels differing from the top-left (background) pixel,
        # so the box is the blue half, not the whole frame.
        self.assertIn("content-box=[8, 0, 8, 16]", body)
        self.assertIn("contrast:", body)

    def test_blank_fails(self):
        png = self.dir / "blank.png"
        pngimg.write(png, solid(16, 16, (10, 10, 10, 255)))
        found = build_inspect(png)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["blank"], 1)
        # Asking only for describe does not fail on blankness.
        self.assertEqual(build_inspect(png, "describe").status, "PASS")

    def test_missing_is_fail(self):
        # Round-15 audit F1: this used to pin INFO — a missing named
        # input is a refusal (FAIL), matching `shot show` and the
        # img group.
        found = build_inspect(self.dir / "nope.png")
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["found"], 0)

    def test_directory_and_truncated_are_fail(self):
        # Round-15 audit F1: a directory where a file is required,
        # and a truncated (unreadable) PNG, refuse the same way.
        self.assertEqual(build_inspect(self.dir).status, "FAIL")
        trunc = self.dir / "trunc.png"
        trunc.write_bytes(b"\x89PNG\r\n\x1a\nshort")
        found = build_inspect(trunc)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["found"], 0)
        self.assertIn("is not readable", "\n".join(found.lines))
