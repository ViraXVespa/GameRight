from __future__ import annotations
from imgkit import *  # noqa: F401,F403
import tempfile
import unittest
from pathlib import Path
from imgkit import GOLDEN, HAVE_DEPS, _TempDirRunMixin


@unittest.skipUnless(HAVE_DEPS, "imglib dependencies (numpy, Pillow, OpenCV) not installed")
class UnreadableInputTests(_TempDirRunMixin, unittest.TestCase):
    """An existing-but-unreadable image refuses plainly, in every command.

    The round-2 audit's finding: a text file named .png (and a PNG
    truncated after its header) died with an uncaught
    PIL.UnidentifiedImageError traceback in all five img commands,
    while a missing file refused plainly. Each command must now turn
    the bad load into the group's FAIL shape (error=input-unreadable,
    no traceback) — and a valid image must still run as the control.
    """

    def setUp(self):
        self._td = tempfile.TemporaryDirectory()
        self.dir = Path(self._td.name)
        self.bad = self.dir / "bad.png"
        self.bad.write_bytes(b"this is not an image at all\n")
        good_bytes = (GOLDEN / "sources" / "nail.png").read_bytes()
        self.trunc = self.dir / "trunc.png"
        self.trunc.write_bytes(good_bytes[:40])  # signature + partial header
        self.good = self.dir / "nail.png"
        self.good.write_bytes(good_bytes)

    def _assert_refused(self, argv: list[str], named: Path):
        code, text = self._run(argv)
        self.assertEqual(code, 1, text)
        self.assertIn("RESULT FAIL", text)
        self.assertIn("error=input-unreadable", text)
        self.assertIn(f"input={named}", text)
        self.assertIn("not a readable image", text)
        self.assertNotIn("Traceback", text)
        self.assertNotIn("UnidentifiedImageError", text)

    def test_info_refuses_unreadable(self):
        self._assert_refused(["img", "info", str(self.bad)], self.bad)
        self._assert_refused(["img", "info", str(self.trunc)], self.trunc)
        code, text = self._run(["img", "info", str(self.good)])
        self.assertEqual(code, 0, text)
        self.assertIn("RESULT PASS", text)

    def test_matte_refuses_unreadable(self):
        self._assert_refused(["img", "matte", str(self.bad)], self.bad)
        self._assert_refused(["img", "matte", str(self.trunc)], self.trunc)
        keyed = self.dir / "keyed.png"
        code, _text = self._run(["img", "key", str(self.good), "--out", str(keyed)])
        self.assertEqual(code, 0)
        code, text = self._run(["img", "matte", str(keyed)])
        self.assertEqual(code, 0, text)
        self.assertIn("RESULT PASS", text)

    def test_key_refuses_unreadable(self):
        out = self.dir / "out.png"
        self._assert_refused(["img", "key", str(self.bad), "--out", str(out)], self.bad)
        self._assert_refused(["img", "key", str(self.trunc), "--out", str(out)], self.trunc)
        self.assertFalse(out.exists())  # a refused load writes nothing
        code, text = self._run(["img", "key", str(self.good), "--out", str(out)])
        self.assertEqual(code, 0, text)
        self.assertIn("RESULT PASS", text)
        self.assertTrue(out.is_file())

    def test_remap_refuses_unreadable(self):
        out = self.dir / "out.png"
        self._assert_refused(["img", "remap", str(self.bad), "--out", str(out)], self.bad)
        self._assert_refused(["img", "remap", str(self.trunc), "--out", str(out)], self.trunc)
        self.assertFalse(out.exists())
        code, text = self._run(["img", "remap", str(self.good), "--out", str(out)])
        self.assertEqual(code, 0, text)
        self.assertIn("RESULT PASS", text)
        self.assertTrue(out.is_file())

    def test_compare_refuses_unreadable_on_either_side(self):
        self._assert_refused(
            ["img", "compare", str(self.bad), str(self.good)], self.bad
        )
        self._assert_refused(
            ["img", "compare", str(self.good), str(self.bad)], self.bad
        )
        self._assert_refused(
            ["img", "compare", str(self.trunc), str(self.good)], self.trunc
        )
        code, text = self._run(["img", "compare", str(self.good), str(self.good)])
        self.assertEqual(code, 0, text)
        self.assertIn("verdict=same", text)
