from shotkit import *  # noqa: F401,F403
import tempfile
import unittest
from pathlib import Path
from gameright.godot_shot import pngimg
from gameright.godot_shot.images import build_crop, build_diff, build_inspect
from shotkit import two_tone


class DiffTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def _pair(self, a_img, b_img):
        a, b = self.dir / "a.png", self.dir / "b.png"
        pngimg.write(a, a_img)
        pngimg.write(b, b_img)
        return a, b

    def test_identical_is_pass(self):
        a, b = self._pair(two_tone(), two_tone())
        found = build_diff(a, b)
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["same"], 1)

    def test_changed_within_no_limit_is_info_and_writes_heatmap(self):
        mod = bytearray(two_tone().pixels)
        mod[0] = 0  # one pixel's red channel
        a, b = self._pair(two_tone(), pngimg.Image(8, 8, bytes(mod)))
        out = self.dir / "diffs"
        found = build_diff(a, b, out_dir=out)
        self.assertEqual(found.status, "INFO")
        self.assertEqual(found.fields["changed"], 1)
        heat = pngimg.read(out / "b.diff.png")
        self.assertEqual(heat.pixel(0, 0), (255, 0, 0, 255))

    def test_over_max_ratio_fails_and_tol_forgives(self):
        mod = bytearray(two_tone().pixels)
        for i in range(0, len(mod), 4):
            mod[i] = 90
        a, b = self._pair(two_tone(), pngimg.Image(8, 8, bytes(mod)))
        self.assertEqual(build_diff(a, b, max_ratio=0.5).status, "FAIL")
        self.assertEqual(build_diff(a, b, tol=200).status, "PASS")

    def test_negative_tol_refuses_instead_of_inverting(self):
        a, b = self._pair(two_tone(), two_tone())
        found = build_diff(a, b, tol=-1)
        # Round-13 audit F3: the refusal is FAIL (exit 1), matching
        # img compare — it used to return the default INFO status.
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["found"], 0)
        self.assertIn("--tol must be 0 or more", "\n".join(found.lines))

    def test_negative_max_ratio_refuses_instead_of_passing(self):
        # Before: the handler silently dropped a negative limit to
        # "no limit", so identical frames PASSed under a gate the
        # user believed was set.
        a, b = self._pair(two_tone(), two_tone())
        found = build_diff(a, b, max_ratio=-0.5)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["found"], 0)
        self.assertIn("--max-ratio must be 0 or more", "\n".join(found.lines))

    def test_mask_ignores_its_rectangle(self):
        mod = bytearray(two_tone().pixels)
        mod[0] = 0
        a, b = self._pair(two_tone(), pngimg.Image(8, 8, bytes(mod)))
        # The changed pixel is at 0,0 of an 8x8 frame; a mask in
        # 1920x1080 reference px covering the whole frame hides it.
        found = build_diff(a, b, masks=[(0, 0, 1920, 1080)])
        self.assertEqual(found.status, "PASS")

    def test_size_mismatch_fails_and_dirs_pair_by_name(self):
        a, b = self._pair(two_tone(8, 8), two_tone(4, 4))
        self.assertEqual(build_diff(a, b).status, "FAIL")
        da, db = self.dir / "da", self.dir / "db"
        pngimg.write(da / "x.png", two_tone())
        pngimg.write(db / "x.png", two_tone())
        pngimg.write(db / "y.png", two_tone())
        found = build_diff(da, db)
        self.assertEqual(found.status, "FAIL")  # y.png only on one side
        self.assertEqual(found.fields["bad"], 1)

    def test_missing_path_is_fail(self):
        # Round-15 audit F1: this used to pin INFO — a missing named
        # input is a refusal (FAIL), matching `shot show` and the
        # img group; a driver could not tell "input missing" from
        # success by exit code.
        found = build_diff(self.dir / "nope.png", self.dir / "also-nope.png")
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["found"], 0)
        # One side missing is the same refusal.
        a, _b = self._pair(two_tone(), two_tone())
        found = build_diff(a, self.dir / "nope.png")
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["found"], 0)

    def test_file_against_folder_is_fail(self):
        # Round-15 audit F1: one file and one folder cannot pair up;
        # that refusal is FAIL too, not INFO.
        a, _b = self._pair(two_tone(), two_tone())
        found = build_diff(a, self.dir)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["found"], 0)

    def test_identical_non_png_is_unreadable_not_same(self):
        bad = self.dir / "bad.png"
        bad.write_bytes(b"this is not a png\n")
        found = build_diff(bad, bad)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["bad"], 1)
        self.assertEqual(found.fields["same"], 0)
        self.assertIn("unreadable", found.lines[1])

    def test_identical_corrupt_frame_in_both_dirs_fails(self):
        da, db = self.dir / "da", self.dir / "db"
        for d in (da, db):
            d.mkdir()
            (d / "x.png").write_bytes(b"corrupt in both runs")
        found = build_diff(da, db)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["bad"], 1)

    def test_unreadable_side_is_the_one_named(self):
        a = self.dir / "a.png"
        a.write_bytes(b"not a png")
        b = self.dir / "b.png"
        pngimg.write(b, two_tone())
        found = build_diff(a, b)
        self.assertEqual(found.status, "FAIL")
        self.assertIn("a.png: not a PNG file", found.lines[1])

    def test_heatmap_out_through_a_file_refused_not_traceback(self):
        # Round-12 audit F1: the diff heatmap's destination parent
        # ran through an existing file, so the PNG writer's mkdir
        # died as a raw FileExistsError traceback with no RESULT.
        blocker = self.dir / "blocker"
        blocker.write_bytes(b"a file, not a folder")
        mod = bytearray(two_tone().pixels)
        mod[0] = 0
        a, b = self._pair(two_tone(), pngimg.Image(8, 8, bytes(mod)))
        found = build_diff(a, b, out_dir=blocker / "diffs")
        self.assertEqual(found.fields["found"], 0)
        self.assertIn("cannot write", "\n".join(found.lines))
        self.assertNotIn("Traceback", "\n".join(found.lines))
