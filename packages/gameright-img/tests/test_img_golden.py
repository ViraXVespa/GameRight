from __future__ import annotations
from imgkit import *  # noqa: F401,F403
import tempfile
import unittest
from pathlib import Path
from imgkit import GOLDEN, HAVE_DEPS, _TempDirRunMixin


@unittest.skipUnless(HAVE_DEPS, "imglib dependencies (numpy, Pillow, OpenCV) not installed")
class GoldenSurfaceTests(_TempDirRunMixin, unittest.TestCase):
    """The golden plate through the real CLI, against the real keyer."""

    def setUp(self):
        self._td = tempfile.TemporaryDirectory()
        self.dir = Path(self._td.name)
        self.src = self.dir / "nail.png"
        self.src.write_bytes((GOLDEN / "sources" / "nail.png").read_bytes())
        self.truth = GOLDEN / "truth" / "nail.png"

    def test_key_reaches_the_real_keyer(self):
        out = self.dir / "keyed.png"
        code, text = self._run(["img", "key", str(self.src), "--out", str(out)])
        self.assertEqual(code, 0, text)
        self.assertIn("RESULT PASS", text)
        self.assertIn("plate=#FF00FF", text)
        self.assertTrue(out.is_file())
        # The surface's key describes exactly like the pinned truth:
        # same size, same content box, same alpha share.
        from PIL import Image

        import numpy as np

        keyed = np.asarray(Image.open(out).convert("RGBA"))
        truth = np.asarray(Image.open(self.truth).convert("RGBA"))
        self.assertEqual(keyed.shape, truth.shape)
        self.assertEqual(int((keyed[..., 3] > 0).sum()), int((truth[..., 3] > 0).sum()))

    def test_remap_makes_the_border_exact_magenta(self):
        out = self.dir / "remap.png"
        code, text = self._run(["img", "remap", str(self.src), "--out", str(out)])
        self.assertEqual(code, 0, text)
        self.assertIn("RESULT PASS", text)
        from PIL import Image

        px = Image.open(out).convert("RGB").load()
        self.assertEqual(px[0, 0], (255, 0, 255))
        self.assertEqual(px[199, 199], (255, 0, 255))

    def test_matte_on_the_keyed_output_is_clean(self):
        out = self.dir / "keyed.png"
        code, _text = self._run(["img", "key", str(self.src), "--out", str(out)])
        self.assertEqual(code, 0)
        code, text = self._run(["img", "matte", str(out)])
        self.assertEqual(code, 0, text)
        self.assertIn("RESULT PASS", text)
        self.assertIn("verdict=clean", text)

    def test_compare_same_and_changed(self):
        out = self.dir / "keyed.png"
        code, _text = self._run(["img", "key", str(self.src), "--out", str(out)])
        self.assertEqual(code, 0)
        code, text = self._run(["img", "compare", str(out), str(out)])
        self.assertEqual(code, 0, text)
        self.assertIn("verdict=same", text)
        code, text = self._run(
            ["img", "compare", str(out), str(self.src), "--max-ratio", "0.5"]
        )
        self.assertEqual(code, 1, text)
        self.assertIn("RESULT FAIL", text)
        self.assertIn("verdict=changed", text)

    def test_compare_negative_tol_refuses_instead_of_inverting(self):
        # --tol -1 used to count every pixel as changed: an image
        # compared with itself reported ratio=1.0.
        code, text = self._run(
            ["img", "compare", str(self.src), str(self.src), "--tol", "-1"]
        )
        self.assertEqual(code, 1, text)
        self.assertIn("RESULT FAIL", text)
        self.assertIn("--tol must be 0 or more", text)
        self.assertNotIn("verdict=", text)

    def test_compare_negative_max_ratio_refuses(self):
        code, text = self._run(
            ["img", "compare", str(self.src), str(self.src), "--max-ratio", "-0.5"]
        )
        self.assertEqual(code, 1, text)
        self.assertIn("RESULT FAIL", text)
        self.assertIn("--max-ratio must be 0 or more", text)

    def test_key_negative_band_refuses(self):
        # Round-19 audit F4: --band -3 was silently read as band 0
        # (no edge band) under a PASS, where compare's negative
        # options already refuse plainly.
        out = self.dir / "keyed.png"
        code, text = self._run(
            ["img", "key", str(self.src), "--band", "-3", "--out", str(out)]
        )
        self.assertEqual(code, 1, text)
        self.assertIn("RESULT FAIL", text)
        self.assertIn("--band must be 0 or more", text)
        self.assertFalse(out.exists())

    def test_remap_negative_options_refuse(self):
        # Round-19 audit F4 + sweep: --edge -1 silently hunted no
        # bleed; --tol/-wand negative silently matched nothing by
        # distance. All refuse in compare's shape, nothing written.
        for opt, value in (("--edge", "-1"), ("--tol", "-2"), ("--wand", "-5")):
            out = self.dir / "remapped.png"
            code, text = self._run(
                ["img", "remap", str(self.src), opt, value, "--out", str(out)]
            )
            self.assertEqual(code, 1, (opt, text))
            self.assertIn("RESULT FAIL", text)
            self.assertIn(f"{opt} must be 0 or more", text)
            self.assertFalse(out.exists(), opt)

    def test_info_negative_colors_refuses(self):
        code, text = self._run(["img", "info", str(self.src), "--colors", "-1"])
        self.assertEqual(code, 1, text)
        self.assertIn("RESULT FAIL", text)
        self.assertIn("--colors must be 0 or more", text)

    def test_zero_and_positive_values_still_run(self):
        # Happy-path controls: 0 is a real value for these options
        # (band 0 = no edge band, edge 0 = no bleed hunt, colors 0
        # = no palette), and positives behave as before.
        out = self.dir / "keyed.png"
        code, text = self._run(
            ["img", "key", str(self.src), "--band", "0", "--out", str(out)]
        )
        self.assertEqual(code, 0, text)
        self.assertIn("RESULT PASS", text)
        code, text = self._run(["img", "info", str(self.src), "--colors", "0"])
        self.assertEqual(code, 0, text)
        self.assertIn("RESULT PASS", text)
        code, text = self._run(
            ["img", "remap", str(self.src), "--edge", "0", "--out", str(out)]
        )
        self.assertEqual(code, 0, text)

    def test_info_describes_the_plate(self):
        code, text = self._run(["img", "info", str(self.src)])
        self.assertEqual(code, 0, text)
        self.assertIn("RESULT PASS", text)
        self.assertIn("#FF00FF", text)

    def test_key_without_a_plate_is_info_not_failure(self):
        out = self.dir / "keyed.png"
        code, _text = self._run(["img", "key", str(self.src), "--out", str(out)])
        self.assertEqual(code, 0)
        again = self.dir / "again.png"
        code, text = self._run(["img", "key", str(out), "--out", str(again)])
        self.assertEqual(code, 0, text)
        self.assertIn("RESULT INFO", text)
        self.assertIn("plate=none", text)
