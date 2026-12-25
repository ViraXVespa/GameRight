from __future__ import annotations
from mediakit import *  # noqa: F401,F403
from mediakit import ClipComposeCase  # noqa: E402
import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock
from gameright.media import audiocheck_corr, clip, compose, promo, seqframes, sfx, track  # noqa: E402
from mediakit import HAVE_FFMPEG, HAVE_PIL, _banded_clip, _frame_pixel, _static_clip, run_cli


@unittest.skipUnless(HAVE_FFMPEG, "ffmpeg/ffprobe not on PATH")
class TestClipComposeCommand(ClipComposeCase):
    @unittest.skipUnless(HAVE_PIL, "Pillow not installed")
    def test_punch_zooms_in_and_back_out(self):
        target = self.out("punch.mp4")
        code, text = self.clip("punch", str(self.a), "--box", "96,66,40,30",
                               "--out", str(target))
        self.assertEqual(code, 0, text)
        centre = (80, 60)  # outside the block in the full frame, inside it once zoomed
        before = _frame_pixel(target, 0.2, centre, self.root)
        during = _frame_pixel(target, 1.5, centre, self.root)
        after = _frame_pixel(target, 2.9, centre, self.root)
        self.assertLess(before[0], 80)          # background
        self.assertGreater(during[0], 150)      # the red block, magnified
        self.assertLess(after[0], 80)           # eased back out

    @unittest.skipUnless(HAVE_PIL, "Pillow not installed")
    def test_punch_explicit_sweep_default_is_honoured(self):
        # --sweep 1.6 is the shared flag's wipe default; punch used
        # to compare against that literal and substitute its own
        # 0.4, so an explicit 1.6 was silently overridden (#292).
        # Honoured, the zoom-in runs 0.5..2.1 and the hold runs to
        # 3.3, so at 2.9 the frame is still punched in; the old
        # substitution (dur 0.4, hold 1.2) had eased back out by 2.5
        # — the shape test_punch_zooms_in_and_back_out pins for the
        # unspecified case, whose behaviour is unchanged.
        target = self.out("punch_sweep.mp4")
        code, text = self.clip("punch", str(self.a), "--box", "96,66,40,30",
                               "--sweep", "1.6", "--out", str(target))
        self.assertEqual(code, 0, text)
        during = _frame_pixel(target, 2.9, (80, 60), self.root)
        self.assertGreater(during[0], 150)      # still the red block, magnified

    @unittest.skipUnless(HAVE_PIL, "Pillow not installed")
    def test_punch_explicit_hold_default_is_honoured(self):
        # --hold 0.6 is the shared flag's wipe default; punch used
        # to substitute its own 1.2 whenever the value equalled
        # 0.6 (#292). Honoured, the hold ends at 0.9 + 0.6 = 1.5
        # and the ease back out (dur 0.4) is done by 1.9; the old
        # substitution held fully zoomed until 2.1.
        target = self.out("punch_hold.mp4")
        code, text = self.clip("punch", str(self.a), "--box", "96,66,40,30",
                               "--hold", "0.6", "--out", str(target))
        self.assertEqual(code, 0, text)
        held = _frame_pixel(target, 1.2, (80, 60), self.root)
        after = _frame_pixel(target, 2.0, (80, 60), self.root)
        self.assertGreater(held[0], 150)        # punched in during the hold
        self.assertLess(after[0], 80)           # eased back out on schedule

    @unittest.skipUnless(HAVE_PIL, "Pillow not installed")
    def test_punch_explicit_start_zero_is_honoured(self):
        # --start 0 used to be swallowed by `or 0.5` (#292).
        # Honoured, the zoom-in runs 0..0.4, so at 0.3 the eased
        # view is most of the way to the box and the frame centre
        # sits inside the block; the old 0.5 start had not begun
        # moving yet at 0.3.
        target = self.out("punch_start.mp4")
        code, text = self.clip("punch", str(self.a), "--box", "96,66,40,30",
                               "--start", "0", "--out", str(target))
        self.assertEqual(code, 0, text)
        early = _frame_pixel(target, 0.3, (80, 60), self.root)
        self.assertGreater(early[0], 150)       # already the red block

    @unittest.skipUnless(HAVE_PIL, "Pillow not installed")
    def test_montage_explicit_default_labels_still_title(self):
        # --labels Before,After is the shared flag's documented
        # default for the other ops; montage used to compare
        # against that literal and drop the titles to None, so
        # asking for those exact titles silently got none (#292).
        # The gold title chip (accent bar + word) sits top-left
        # over the first segment's opening seconds.
        one = _static_clip(self.root / "ml1.mp4", dur=1.5)
        two = _static_clip(self.root / "ml2.mp4", dur=1.5)

        def gold_hits(path: Path) -> int:
            png = self.root / (path.stem + ".frame.png")
            subprocess.run(
                ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(path),
                 "-ss", "0.8", "-frames:v", "1", str(png)],
                check=True, capture_output=True, text=True)
            from PIL import Image
            with Image.open(png) as img:
                rgb = img.convert("RGB")
                return sum(
                    1 for x in range(4, 60) for y in range(4, 24)
                    if rgb.getpixel((x, y))[0] > 200 and rgb.getpixel((x, y))[1] > 150
                )

        titled = self.out("montage_titled.mp4")
        code, text = self.clip("montage", str(one), str(two), "--labels", "Before,After",
                               "--out", str(titled))
        self.assertEqual(code, 0, text)
        plain = self.out("montage_plain.mp4")
        code, text = self.clip("montage", str(one), str(two), "--out", str(plain))
        self.assertEqual(code, 0, text)
        self.assertGreater(gold_hits(titled), 0)    # the chip is there
        self.assertEqual(gold_hits(plain), 0)       # unspecified: no titles

    @unittest.skipUnless(HAVE_PIL, "Pillow not installed")
    def test_callout_outline_only_inside_its_window(self):
        target = self.out("callout.mp4")
        code, text = self.clip("callout", str(self.plain), "--box", "40,30,60,40",
                               "--text", "LOOK", "--start", "1", "--end", "2.5",
                               "--out", str(target))
        self.assertEqual(code, 0, text)
        edge = (70, 30)  # top edge midpoint of the box
        early = _frame_pixel(target, 0.3, edge, self.root)
        shown = _frame_pixel(target, 1.5, edge, self.root)
        self.assertLess(early[0], 80)
        self.assertGreater(shown[0], 180)       # the gold outline
        self.assertGreater(shown[1], 150)

    @unittest.skipUnless(HAVE_PIL, "Pillow not installed")
    def test_tracked_encodes_only_window_frames_plus_one_blank(self):
        # Issue #291: tracked() wrote a full-frame PNG per frame for
        # the whole clip, including frames outside [start, end) whose
        # content is the blank. Out-of-window frames now link one
        # encoded blank, so full-frame saves = window frames + 1.
        from PIL import Image

        src = _static_clip(self.root / "trksrc.mp4", dur=2.0)  # 160x120, 10 fps, 20 frames
        rows = [[0.0, 10, 10, 40, 30], [2.0, 60, 40, 40, 30]]
        saves = []
        real_save = Image.Image.save

        def counting(img, fp, *a, **k):
            if img.size == (160, 120):
                saves.append(fp)
            return real_save(img, fp, *a, **k)

        target = self.out("trk.mp4")
        with mock.patch.object(Image.Image, "save", counting):
            track.tracked(src, rows, "LBL", target, 0.5, 1.0)
        self.assertEqual(len(saves), 6)  # 5 frames in [0.5, 1.0) + the one blank
        got = clip.info(target)
        self.assertEqual((got["w"], got["h"]), (160, 120))
        self.assertTrue(1.8 <= got["sec"] <= 2.2, got)
