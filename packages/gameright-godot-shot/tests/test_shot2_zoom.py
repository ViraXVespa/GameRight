from __future__ import annotations
from shot2kit import *  # noqa: F401,F403
import os
import tempfile
import unittest
from pathlib import Path
from gameright.godot_shot import images, imgops, parse, pngimg, protocol, record
from shot2kit import solid, write_png


class ZoomTests(unittest.TestCase):
    def test_to_full_exact_double(self):
        box, clamped = images.zoom_to_full((1, 1, 3, 3), (4, 4), (8, 8))
        self.assertEqual(box, (2, 2, 6, 6))
        self.assertFalse(clamped)

    def test_to_full_rounds_outward_on_odd_sizes(self):
        box, _ = images.zoom_to_full((4, 4, 5, 5), (5, 5), (8, 8))
        self.assertEqual(box, (6, 6, 8, 8))

    def test_to_full_clamps_and_says_so(self):
        box, clamped = images.zoom_to_full((-1, -1, 2, 2), (8, 8), (8, 8))
        self.assertEqual(box, (0, 0, 2, 2))
        self.assertTrue(clamped)

    def test_regions_box_center_norm(self):
        regs, err = images.zoom_regions(
            ["10,10,20,20"], ["50,50"], "10,10", ["0,0,0.5,0.5"],
            "down", (100, 100), (100, 100))
        self.assertEqual(err, "")
        boxes = [b for _label, b in regs]
        self.assertEqual(boxes, [(10, 10, 30, 30), (45, 45, 55, 55), (0, 0, 50, 50)])

    def test_regions_reject_bad_numbers(self):
        _regs, err = images.zoom_regions(["1,2,3"], [], "64,64", [], "down", (10, 10), (10, 10))
        self.assertIn("needs 4", err)

    def test_resolve_original_rules(self):
        with tempfile.TemporaryDirectory() as td:
            src = write_png(Path(td) / "shot.png", solid(4, 4))
            self.assertIsNone(images.zoom_resolve(src)[0])
            full = write_png(Path(td) / "full" / "shot.png", solid(8, 8))
            got, _note = images.zoom_resolve(src)
            self.assertEqual(got, full)
            stale = os.stat(src).st_mtime - 200
            os.utime(full, (stale, stale))
            got, note = images.zoom_resolve(src)
            self.assertIsNone(got)
            self.assertIn("stale", note)
            write_png(full, solid(8, 4))
            now = os.stat(src).st_mtime
            os.utime(full, (now, now))
            got, note = images.zoom_resolve(src)
            self.assertIsNone(got)
            self.assertIn("does not match", note)

    def test_build_zoom_without_original(self):
        with tempfile.TemporaryDirectory() as td:
            src = write_png(Path(td) / "s.png", solid(16, 16))
            found = images.build_zoom(
                src, boxes=["0,0,8,8"], centers=[], size_text="64,64", norms=[],
                space="down", scale=2, grid=False, out=None)
            self.assertEqual(found.status, "PASS")
            self.assertEqual(found.fields["original"], 0)
            out = Path(td) / "s-zoom.png"
            self.assertTrue(out.is_file())
            self.assertEqual(pngimg.png_size(out), (16, 16))

    def test_build_zoom_montage_for_several_regions(self):
        with tempfile.TemporaryDirectory() as td:
            src = write_png(Path(td) / "s.png", solid(32, 32))
            out = Path(td) / "z.png"
            found = images.build_zoom(
                src, boxes=["0,0,8,8", "16,16,8,8"], centers=[], size_text="64,64",
                norms=[], space="down", scale=1, grid=False, out=out)
            self.assertEqual(found.status, "PASS")
            self.assertEqual(found.fields["regions"], 2)
            self.assertGreater(pngimg.png_size(out)[0], 8)

    def test_build_zoom_out_folder_refused_not_traceback(self):
        # Round-11 audit F2, the zoom half: --out naming a folder
        # died as a raw IsADirectoryError, no RESULT line.
        # Round-16 audit F1: the refusal's verdict is FAIL now, not
        # INFO — the rounds-11-15 deliberate leave is overruled.
        with tempfile.TemporaryDirectory() as td:
            src = write_png(Path(td) / "s.png", solid(16, 16))
            found = images.build_zoom(
                src, boxes=["0,0,8,8"], centers=[], size_text="64,64", norms=[],
                space="down", scale=2, grid=False, out=Path(td))
            self.assertEqual(found.status, "FAIL")
            self.assertEqual(found.fields["error"], "output-is-folder")
            self.assertIn("Output is a folder, not a PNG file",
                          "\n".join(found.lines))

    def test_build_zoom_out_through_a_file_refused_not_traceback(self):
        # Round-12 audit F1, the zoom half: --out under an existing
        # file passed the folder check and died in the writer's
        # mkdir as a raw FileExistsError traceback.
        # Round-16 audit F1: the write refusal's verdict is FAIL
        # now, not INFO — the deliberate leave is overruled.
        with tempfile.TemporaryDirectory() as td:
            src = write_png(Path(td) / "s.png", solid(16, 16))
            blocker = Path(td) / "blocker"
            blocker.write_bytes(b"a file, not a folder")
            found = images.build_zoom(
                src, boxes=["0,0,8,8"], centers=[], size_text="64,64", norms=[],
                space="down", scale=2, grid=False, out=blocker / "z.png")
            self.assertEqual(found.status, "FAIL")
            self.assertEqual(found.fields["found"], 0)
            self.assertIn("cannot write", "\n".join(found.lines))
            self.assertNotIn("Traceback", "\n".join(found.lines))

    def test_build_zoom_out_non_png_extension_refused(self):
        # Round-16 audit F2, the zoom half: --out z.jpg (or no
        # extension) was silently filled with PNG bytes under a
        # PASS. Refused up front as FAIL, nothing written.
        with tempfile.TemporaryDirectory() as td:
            src = write_png(Path(td) / "s.png", solid(16, 16))
            for name in ("z.jpg", "noext"):
                target = Path(td) / name
                found = images.build_zoom(
                    src, boxes=["0,0,8,8"], centers=[], size_text="64,64",
                    norms=[], space="down", scale=2, grid=False, out=target)
                self.assertEqual(found.status, "FAIL", name)
                self.assertEqual(found.fields["found"], 0)
                self.assertEqual(found.fields["error"], "output-extension")
                self.assertIn("not .png", "\n".join(found.lines))
                self.assertFalse(target.exists(), name)
            # Control: a .png name still zooms.
            out = Path(td) / "z.png"
            found = images.build_zoom(
                src, boxes=["0,0,8,8"], centers=[], size_text="64,64",
                norms=[], space="down", scale=2, grid=False, out=out)
            self.assertEqual(found.status, "PASS")
            self.assertTrue(out.is_file())

    def test_build_zoom_missing_and_unreadable_are_fail(self):
        # Round-15 audit F1: a missing or unreadable named input is
        # a refusal (FAIL), not INFO — matching `shot show` and the
        # img group; a driver could not tell "input missing" from
        # success by exit code.
        with tempfile.TemporaryDirectory() as td:
            missing = images.build_zoom(
                Path(td) / "nope.png", boxes=["0,0,8,8"], centers=[],
                size_text="64,64", norms=[], space="down", scale=2,
                grid=False, out=None)
            self.assertEqual(missing.status, "FAIL")
            self.assertEqual(missing.fields["found"], 0)
            bad = Path(td) / "bad.png"
            bad.write_bytes(b"this is not a png\n")
            unreadable = images.build_zoom(
                bad, boxes=["0,0,8,8"], centers=[], size_text="64,64",
                norms=[], space="down", scale=2, grid=False, out=None)
            self.assertEqual(unreadable.status, "FAIL")
            self.assertEqual(unreadable.fields["found"], 0)
            self.assertIn("is not readable", "\n".join(unreadable.lines))

    def test_build_zoom_nonpositive_scale_refused(self):
        # Round-12 audit F4: --scale 0 was silently defaulted by the
        # handler and --scale -2 silently clamped to 1 by the tile
        # renderer; both rendered a different command under PASS.
        with tempfile.TemporaryDirectory() as td:
            src = write_png(Path(td) / "s.png", solid(16, 16))
            for scale in (0, -2):
                found = images.build_zoom(
                    src, boxes=["0,0,8,8"], centers=[], size_text="64,64",
                    norms=[], space="down", scale=scale, grid=False,
                    out=Path(td) / "z.png")
                # Round-13 audit F3: the refusal is FAIL, not INFO.
                self.assertEqual(found.status, "FAIL", scale)
                self.assertEqual(found.fields["found"], 0)
                self.assertIn("not a positive whole number",
                              "\n".join(found.lines))
                self.assertFalse((Path(td) / "z.png").exists())


class MontageTests(unittest.TestCase):
    def test_montage_geometry(self):
        sheet = imgops.montage([solid(10, 10), solid(10, 10)], ["a", "b"])
        self.assertEqual((sheet.width, sheet.height), (44, 40))

    def test_grid_shape(self):
        self.assertEqual(imgops.grid_shape(2, 10, 20), (2, 1))
        self.assertEqual(imgops.grid_shape(2, 20, 10), (1, 2))
        self.assertEqual(imgops.grid_shape(9, 10, 10), (3, 3))
        self.assertEqual(imgops.grid_shape(1, 10, 10), (1, 1))

    def test_compose_group_fits_smallest(self):
        sheet = imgops.compose_group([solid(20, 10), solid(20, 10)], ["x", "y"])
        self.assertEqual((sheet.width, sheet.height), (36, 72))
