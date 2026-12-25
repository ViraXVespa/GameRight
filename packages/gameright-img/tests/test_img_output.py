from __future__ import annotations
from imgkit import *  # noqa: F401,F403
import importlib
import tempfile
import unittest
from pathlib import Path
from imgkit import GOLDEN, HAVE_DEPS, _TempDirRunMixin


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
