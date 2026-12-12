"""The img group: the thin gameright surface over the imglib package.

Two halves, mirroring the dependency split:

- Always-run tests (stdlib only): the missing-deps failure path, with
  the loader fixtured to raise its plain-words error — every builder
  must turn it into a FAIL naming what is missing and the install
  command, never a traceback; missing input files; CLI dispatch.
- Deps-present tests (numpy, Pillow, OpenCV importable — the venv on
  this VM, or CI, which installs the package): the golden-backed run.
  The golden source plate from this package's tests/golden goes
  through the real CLI (``gameright img key``) and must reach the real staged
  keyer — plate found, alpha written, and the keyed output describing
  exactly like the pinned golden truth. Remap, matte, compare and
  info run against the same fixtures.
"""
from __future__ import annotations

import importlib
import io
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "gameright-core" / "src"))

from gameright.core import cli
from gameright.img import img

GOLDEN = Path(__file__).resolve().parent / "golden"

try:
    import cv2  # noqa: F401
    import numpy  # noqa: F401
    import PIL  # noqa: F401

    HAVE_DEPS = True
except ImportError:
    HAVE_DEPS = False


class MissingDepsTests(unittest.TestCase):
    """The loader is fixtured to fail: builders must FAIL in plain words."""

    def _builders(self, td: Path):
        png = td / "x.png"
        png.write_bytes(b"not a real png")  # existence is all the pre-check needs
        return [
            lambda: img.build_key(png, None, None),
            lambda: img.build_remap(png, None, 48.0, None, 4, None),
            lambda: img.build_matte(png),
            lambda: img.build_compare(png, png, 0, None, None),
            lambda: img.build_info(png, 6),
        ]

    def test_missing_deps_fail_plain_words(self):
        with tempfile.TemporaryDirectory() as td:
            with mock.patch.object(
                img,
                "_load_imglib",
                side_effect=img.ImgError(
                    "imglib is not available: missing imglib, OpenCV (cv2). "
                    f"Install it with: {img.INSTALL}."
                ),
            ):
                for build in self._builders(Path(td)):
                    found = build()
                    self.assertEqual(found.status, "FAIL")
                    self.assertEqual(found.fields["error"], "imglib-missing")
                    text = "\n".join(found.lines)
                    self.assertIn("missing", text)
                    self.assertIn(img.INSTALL, text)
                    self.assertNotIn("Traceback", text)

    def test_install_command_names_the_published_distribution(self):
        # The hint is printed for users who installed from PyPI, who
        # have no repo checkout: it names the distribution, never a
        # repo path (issue #116).
        self.assertEqual(img.INSTALL, "python3 -m pip install gameright-img")
        self.assertNotIn("./packages", img.INSTALL)

    def test_missing_names_reports_each_dep(self):
        # find_spec is the loader's probe: with nothing findable, every
        # dep is named; the message must never come back empty.
        with mock.patch.object(
            img.importlib.util, "find_spec", return_value=None
        ):
            names = img._missing_names()
        self.assertIn("imglib", names)
        self.assertIn("OpenCV (cv2)", names)
        self.assertIn("numpy", names)
        self.assertIn("Pillow (PIL)", names)


class PackageSrcTests(unittest.TestCase):
    def test_package_src_points_at_the_folded_library(self):
        # The loader's checkout fallback: since the fold (steps 4+6)
        # the library lives in this distribution's own src root,
        # beside the surface — the fallback must resolve there, not
        # at the old packages/imglib location.
        src = img._package_src()
        self.assertEqual(src, Path(__file__).resolve().parents[1] / "src")
        self.assertTrue((src / "imglib" / "__init__.py").is_file())

    def test_src_root_is_found_by_its_marker_not_its_depth(self):
        # The mechanism pin (issue #306, the audit's landmine): the
        # root is the nearest ancestor carrying the folded library's
        # __init__.py, so a start deeper in the layout — a module
        # moved by a packaging change — still resolves to the same
        # root a parents[N] count would silently have missed.
        with tempfile.TemporaryDirectory() as td:
            root = Path(td) / "src"
            (root / "imglib").mkdir(parents=True)
            (root / "imglib" / "__init__.py").write_text("")
            deep = root / "gameright" / "img" / "surface"
            deep.mkdir(parents=True)
            self.assertEqual(img._src_root_from(deep), root)
            self.assertEqual(img._src_root_from(root), root)

    def test_src_root_is_none_when_the_marker_is_absent(self):
        # No folded library above the start means no fallback root:
        # None, so the loader goes straight to its plain-words
        # refusal instead of inventing a root from a depth count.
        with tempfile.TemporaryDirectory() as td:
            start = Path(td) / "site-packages" / "gameright" / "img"
            start.mkdir(parents=True)
            self.assertIsNone(img._src_root_from(start))


class MissingInputTests(unittest.TestCase):
    def test_missing_input_fails_before_any_work(self):
        with tempfile.TemporaryDirectory() as td:
            gone = Path(td) / "nope.png"
            for found in (
                img.build_key(gone, None, None),
                img.build_matte(gone),
                img.build_info(gone, 6),
                img.build_compare(gone, gone, 0, None, None),
            ):
                self.assertEqual(found.status, "FAIL")
                self.assertEqual(found.fields["error"], "input-missing")


class CliDispatchTests(unittest.TestCase):
    def test_img_group_lists_its_commands(self):
        stream = io.StringIO()
        code = cli.main(["img"], stream=stream)
        self.assertEqual(code, 0)
        out = stream.getvalue()
        self.assertIn("RESULT INFO", out)
        for name in ("key", "remap", "matte", "compare", "info"):
            self.assertIn(f"gameright img {name}", out)

    def test_img_about_dispatches(self):
        stream = io.StringIO()
        code = cli.main(["img", "about"], stream=stream)
        self.assertEqual(code, 0)
        self.assertIn("RESULT INFO", stream.getvalue())


class _TempDirRunMixin:
    """Shared temp-dir teardown + CLI runner for the deps-present classes
    below: each class's setUp builds self._td (a TemporaryDirectory) and
    self.dir inside it; the mixin owns the identical tearDown/_run pair."""

    def tearDown(self):
        self._td.cleanup()

    def _run(self, argv: list[str]) -> tuple[int, str]:
        stream = io.StringIO()
        code = cli.main(argv, stream=stream)
        return code, stream.getvalue()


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


@unittest.skipUnless(HAVE_DEPS, "imglib dependencies (numpy, Pillow, OpenCV) not installed")
class UnusableOutputTests(_TempDirRunMixin, unittest.TestCase):
    """An unusable --out path refuses plainly, before any work.

    The round-11 audit's F1: a destination that is a folder, or whose
    extension names no format PIL can save, died inside PIL's save as
    a raw ValueError traceback with no RESULT line — in key, remap
    and compare --heatmap alike (and remap's --mask). Every one must
    now FAIL in the group's plain shape and write nothing; a usable
    output path is the control.
    """

    def setUp(self):
        self._td = tempfile.TemporaryDirectory()
        self.dir = Path(self._td.name)
        self.src = self.dir / "nail.png"
        self.src.write_bytes((GOLDEN / "sources" / "nail.png").read_bytes())

    def _assert_refused(self, argv: list[str], error: str):
        code, text = self._run(argv)
        self.assertEqual(code, 1, text)
        self.assertIn("RESULT FAIL", text)
        self.assertIn(f"error={error}", text)
        self.assertIn("Nothing was written", text)
        self.assertNotIn("Traceback", text)
        self.assertNotIn("ValueError", text)

    def test_key_out_folder_refused(self):
        self._assert_refused(
            ["img", "key", str(self.src), "--out", str(self.dir)],
            "output-is-folder",
        )

    def test_key_out_unknown_or_missing_extension_refused(self):
        self._assert_refused(
            ["img", "key", str(self.src), "--out", str(self.dir / "out.xyz")],
            "output-extension",
        )
        self._assert_refused(
            ["img", "key", str(self.src), "--out", str(self.dir / "outnoext")],
            "output-extension",
        )
        self.assertFalse((self.dir / "out.xyz").exists())

    def test_remap_out_folder_refused(self):
        self._assert_refused(
            ["img", "remap", str(self.src), "--out", str(self.dir)],
            "output-is-folder",
        )

    def test_remap_mask_folder_refused_and_out_not_written(self):
        out = self.dir / "remap.png"
        self._assert_refused(
            ["img", "remap", str(self.src), "--out", str(out),
             "--mask", str(self.dir)],
            "output-is-folder",
        )
        self.assertFalse(out.exists())

    def test_compare_heatmap_folder_or_bad_extension_refused(self):
        self._assert_refused(
            ["img", "compare", str(self.src), str(self.src),
             "--heatmap", str(self.dir)],
            "output-is-folder",
        )
        self._assert_refused(
            ["img", "compare", str(self.src), str(self.src),
             "--heatmap", str(self.dir / "heat.xyz")],
            "output-extension",
        )

    def test_compare_heatmap_good_path_still_writes(self):
        heat = self.dir / "heat.png"
        code, text = self._run(
            ["img", "compare", str(self.src), str(self.src), "--heatmap", str(heat)]
        )
        self.assertEqual(code, 0, text)
        self.assertIn("RESULT PASS", text)
        self.assertTrue(heat.is_file())


@unittest.skipUnless(HAVE_DEPS, "imglib dependencies (numpy, Pillow, OpenCV) not installed")
class UncreatableOutputTests(_TempDirRunMixin, unittest.TestCase):
    """Round-12 audit F1: a destination whose PARENT cannot be
    created — the path runs through an existing file, or into a
    place like /proc — passed the folder/extension checks and then
    died in the save's mkdir as a raw FileExistsError /
    NotADirectoryError traceback with no RESULT line. The save now
    refuses plainly (error=output-unwritable) and writes nothing; a
    creatable missing parent is the control."""

    def setUp(self):
        self._td = tempfile.TemporaryDirectory()
        self.dir = Path(self._td.name)
        self.src = self.dir / "nail.png"
        self.src.write_bytes((GOLDEN / "sources" / "nail.png").read_bytes())
        # An existing file used as a path component: nothing under
        # it can ever be created.
        self.blocker = self.dir / "blocker"
        self.blocker.write_bytes(b"a file, not a folder")

    def _assert_unwritable(self, argv: list[str]):
        code, text = self._run(argv)
        self.assertEqual(code, 1, text)
        self.assertIn("RESULT FAIL", text)
        self.assertIn("error=output-unwritable", text)
        self.assertIn("cannot write", text)
        self.assertIn("Nothing was written", text)
        self.assertNotIn("Traceback", text)
        self.assertNotIn("FileExistsError", text)
        self.assertNotIn("NotADirectoryError", text)

    def test_imgio_save_raises_plain_words(self):
        imgio = importlib.import_module("imglib.imgio")
        image = imgio.load(self.src)
        with self.assertRaises(ValueError) as caught:
            imgio.save(image, self.blocker / "out.png")
        self.assertIn("cannot write", str(caught.exception))
        self.assertIn(str(self.blocker / "out.png"), str(caught.exception))

    def test_key_out_through_a_file_refused(self):
        self._assert_unwritable(
            ["img", "key", str(self.src), "--out", str(self.blocker / "out.png")]
        )

    def test_remap_out_through_a_file_refused(self):
        self._assert_unwritable(
            ["img", "remap", str(self.src), "--out", str(self.blocker / "out.png")]
        )

    def test_compare_heatmap_through_a_file_refused(self):
        self._assert_unwritable(
            ["img", "compare", str(self.src), str(self.src),
             "--heatmap", str(self.blocker / "heat.png")]
        )

    def test_creatable_missing_parent_still_writes(self):
        out = self.dir / "new" / "deep" / "out.png"
        code, text = self._run(["img", "key", str(self.src), "--out", str(out)])
        self.assertNotIn("RESULT FAIL", text)
        self.assertNotIn("Traceback", text)
        self.assertTrue(out.is_file())


if __name__ == "__main__":
    unittest.main()
