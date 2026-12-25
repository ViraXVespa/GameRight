from shotkit import *  # noqa: F401,F403
import tempfile
import unittest
from pathlib import Path
from gameright.godot_shot import pngimg
from gameright.godot_shot.images import build_crop, build_diff, build_inspect
from shotkit import two_tone


class CropTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self._tmp.name)
        self.png = self.dir / "shot.png"
        pngimg.write(self.png, two_tone(8, 8))

    def tearDown(self):
        self._tmp.cleanup()

    def test_crop_and_zoom(self):
        out = self.dir / "c.png"
        found = build_crop(self.png, "0,0,4,4", zoom=2, out=out)
        self.assertEqual(found.status, "PASS")
        img = pngimg.read(out)
        self.assertEqual(img.size, (8, 8))
        self.assertEqual(img.pixel(7, 7), (200, 30, 30, 255))

    def test_box_clamps_and_bad_box_is_fail(self):
        # Round-13 audit F3: a garbage --box is an argument refusal,
        # and argument refusals are FAIL across the shot group
        # (matching img compare) — the old INFO verdict exited 0.
        # A box that parses but does not overlap stayed INFO then:
        # the input file is fine, there is just nothing to crop.
        # Round-15 audit F1: a missing image no longer stays INFO —
        # a missing named input is a refusal (FAIL).
        # Round-16 audit F1: the non-overlap box no longer stays
        # INFO either — it produces no output because the request
        # cannot be satisfied, so it is a refusal (FAIL) like the
        # rest; the round-13 leave is overruled.
        found = build_crop(self.png, "6,6,10,10", zoom=1, out=self.dir / "c.png")
        self.assertEqual(found.status, "PASS")
        self.assertIn("clamped", "\n".join(found.lines))
        self.assertEqual(build_crop(self.png, "banana").status, "FAIL")
        self.assertEqual(build_crop(self.png, "100,100,4,4").status, "FAIL")
        self.assertEqual(build_crop(self.dir / "nope.png", "0,0,2,2").status, "FAIL")

    def test_unreadable_image_is_fail(self):
        # Round-15 audit F1: a corrupt named input refuses as FAIL,
        # like the missing one.
        bad = self.dir / "bad.png"
        bad.write_bytes(b"this is not a png\n")
        found = build_crop(bad, "0,0,2,2")
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["found"], 0)
        self.assertIn("is not readable", "\n".join(found.lines))

    def test_out_folder_refused_not_traceback(self):
        # Round-11 audit F2: --out naming a folder died inside the
        # PNG writer as a raw IsADirectoryError, no RESULT line.
        # Round-16 audit F1: the refusal's verdict is FAIL now, not
        # INFO — the rounds-11-15 deliberate leave is overruled.
        found = build_crop(self.png, "0,0,4,4", zoom=2, out=self.dir)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["error"], "output-is-folder")
        self.assertIn("Output is a folder, not a PNG file", "\n".join(found.lines))
        # Control: a file path still crops.
        out = self.dir / "ok.png"
        self.assertEqual(build_crop(self.png, "0,0,4,4", zoom=2, out=out).status, "PASS")
        self.assertTrue(out.is_file())

    def test_out_non_png_extension_refused(self):
        # Round-16 audit F2: --out crop.jpg (or no extension at
        # all) was silently filled with PNG bytes under a PASS,
        # contradicting the name the user pointed at — the
        # commands' own folder refusal states the .png contract.
        # Refused up front as FAIL, nothing written; the img
        # group's output-extension refusal is the model.
        for name in ("c.jpg", "noext"):
            target = self.dir / name
            found = build_crop(self.png, "0,0,4,4", zoom=2, out=target)
            self.assertEqual(found.status, "FAIL", name)
            self.assertEqual(found.fields["found"], 0)
            self.assertEqual(found.fields["error"], "output-extension")
            self.assertIn("not .png", "\n".join(found.lines))
            self.assertFalse(target.exists(), name)
        # Control: an upper-case .PNG is still a PNG name.
        out = self.dir / "c.PNG"
        self.assertEqual(build_crop(self.png, "0,0,4,4", zoom=2, out=out).status, "PASS")
        self.assertTrue(out.is_file())

    def test_png_write_through_a_file_raises_plain_words(self):
        # Round-12 audit F1, the shared writer: a destination whose
        # parent cannot be created raises PngError naming the path
        # and the OS reason, not a raw OSError.
        blocker = self.dir / "blocker"
        blocker.write_bytes(b"a file, not a folder")
        with self.assertRaises(pngimg.PngError) as caught:
            pngimg.write(blocker / "out.png", two_tone())
        self.assertIn("cannot write", str(caught.exception))
        self.assertIn(str(blocker / "out.png"), str(caught.exception))

    def test_out_through_a_file_refused_not_traceback(self):
        # Round-12 audit F1: --out under an existing file passed the
        # folder check and died in the writer's mkdir.
        # Round-16 audit F1: the write refusal's verdict is FAIL
        # now, not INFO — the deliberate leave is overruled.
        blocker = self.dir / "blocker"
        blocker.write_bytes(b"a file, not a folder")
        found = build_crop(self.png, "0,0,4,4", zoom=2, out=blocker / "c.png")
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["found"], 0)
        self.assertIn("cannot write", "\n".join(found.lines))
        self.assertNotIn("Traceback", "\n".join(found.lines))
        # Control: a creatable missing parent still crops.
        out = self.dir / "new" / "c.png"
        self.assertEqual(build_crop(self.png, "0,0,4,4", zoom=2, out=out).status, "PASS")
        self.assertTrue(out.is_file())

    def test_zoom_zero_refused_by_the_builder(self):
        # Round-12 audit F4 (builder half): zoom 0 is outside the
        # stated 1-16 range and must refuse, like 100 does — the
        # handler half (an explicit --zoom 0 reaching the builder
        # instead of being defaulted to 2) is covered in test_shot2.
        # Round-13 audit F3: the refusal is FAIL, not INFO.
        found = build_crop(self.png, "0,0,4,4", zoom=0, out=self.dir / "c.png")
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["found"], 0)
        self.assertIn("--zoom 0 is outside 1-16", "\n".join(found.lines))
        self.assertFalse((self.dir / "c.png").exists())
