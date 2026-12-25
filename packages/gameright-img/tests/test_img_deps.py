from __future__ import annotations
from imgkit import *  # noqa: F401,F403
import io
import tempfile
import unittest
from pathlib import Path
from unittest import mock
from gameright.core import cli
from gameright.img import img
from gameright.img.img import loader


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
                loader,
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
