from __future__ import annotations
from mediakit import *  # noqa: F401,F403
import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock
from gameright.media import audiocheck_corr, clip, compose, promo, seqframes, sfx, track  # noqa: E402


class TestComposePure(unittest.TestCase):
    def test_track_at_interpolates_between_keys(self):
        rows = [[0.0, 0, 0, 10, 10], [2.0, 20, 4, 10, 10]]
        self.assertEqual(track.at(rows, 1.0), [10.0, 2.0, 10.0, 10.0])
        self.assertEqual(track.at(rows, -1.0), [0, 0, 10, 10])
        self.assertEqual(track.at(rows, 9.0), [20, 4, 10, 10])

    def test_place_chip_avoids_the_label_corners(self):
        avoid = track.corners(320, 240)
        x, y = track.place_chip(80, 24, (130, 100, 60, 40), 320, 240, avoid, 4)
        for ax, ay, aw, ah in avoid:
            self.assertFalse(x < ax + aw and ax < x + 80 and y < ay + ah and ay < y + 24)

    def test_chip_windows_are_half_open(self):
        placed = [((0, 0, 10, 10), 0.0, 2.0, object())]
        self.assertEqual(len(track.live_chips(placed, 1.0)), 1)
        self.assertEqual(len(track.live_chips(placed, 2.0)), 0)
        self.assertEqual(list(track.chip_records(placed))[0][1:], (0.0, 2.0, placed[0][3]))

    def test_portrait_geometry_maps_the_region_to_the_canvas(self):
        geo = track.portrait_geometry([40, 0, 80, 120], 160, 120, (120, 150))
        self.assertEqual(geo, ((26, 0, 106, 120), (0, 8, 120, 134)))
        region = track.portrait_box([40, 0, 80, 120], geo)
        self.assertEqual([round(v, 3) for v in region], [15.849, 8.0, 90.566, 134.0])
        inner = track.portrait_box([80, 60, 40, 30], geo)
        self.assertEqual([round(v, 3) for v in inner], [61.132, 75.0, 45.283, 33.5])

    def test_ease_round_trips_through_t_at(self):
        for f in (0.0, 0.37, 0.5, 1.0):
            self.assertAlmostEqual(promo._t_at(promo._ease(f), 0.0, 1.0), f, delta=0.02)

    def test_join_kinds(self):
        self.assertEqual(set(track.JOINS), {"fade", "cut", "dip", "whip"})

    def test_keys_from_movies_json_and_frame_file(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            data_dir = root / "tools" / "data"
            data_dir.mkdir(parents=True)
            (data_dir / "movies.json").write_text(json.dumps(
                {"movies": {"a.mp4": {"tracks": {"hero": [[0, 0.1, 0.1, 0.2, 0.2],
                                                          [2, 0.3, 0.1, 0.2, 0.2]]}}}}),
                encoding="utf-8")
            rows = track.keys("hero", 200, 100, root, "a.mp4")
            self.assertEqual(rows, [[0.0, 20.0, 10.0, 40.0, 20.0],
                                    [2.0, 60.0, 10.0, 40.0, 20.0]])
            with self.assertRaises(clip.ClipError):
                track.keys("ghost", 200, 100, root, "a.mp4")
            (root / "track.json").write_text(json.dumps(
                [{"t": 0, "box": [10, 10, 20, 20]}, {"t": 1, "box": [30, 10, 20, 20]}]),
                encoding="utf-8")
            rows = track.keys("track.json", 200, 100, base=root)
            self.assertEqual(rows, [[0.0, 10, 10, 20, 20], [1.0, 30, 10, 20, 20]])

    def test_focus_region_defaults_to_the_centre_half(self):
        info = {"w": 160, "h": 120}
        self.assertEqual(compose.focus_region([], info), [40.0, 0, 80.0, 120])


class FrameRateParsing(unittest.TestCase):
    """ffprobe's r_frame_rate is trusted as "num/den"; a rate in any
    other shape refuses as ClipError, never a ValueError traceback
    out of info() (audit F13)."""

    def _info_with_rate(self, rate: str) -> dict:
        payload = {"streams": [{"width": 320, "height": 240,
                                "r_frame_rate": rate, "codec_name": "h264"}],
                   "format": {"duration": "1.5", "size": "1048576"}}
        done = subprocess.CompletedProcess(
            [], 0, stdout=json.dumps(payload), stderr="")
        with mock.patch.object(clip.subprocess, "run", return_value=done):
            return clip.info(Path("x.mp4"))

    def test_rate_without_slash_refused(self):
        with self.assertRaises(clip.ClipError) as cm:
            self._info_with_rate("30")
        self.assertIn("unusable frame rate", str(cm.exception))
        self.assertIn("'30'", str(cm.exception))

    def test_rate_non_numeric_refused(self):
        with self.assertRaises(clip.ClipError) as cm:
            self._info_with_rate("abc/def")
        self.assertIn("unusable frame rate", str(cm.exception))

    def test_rate_fraction_read(self):
        self.assertEqual(self._info_with_rate("30000/1001")["fps"], 29.97)

    def test_rate_missing_defaults_to_zero(self):
        self.assertEqual(self._info_with_rate("")["fps"], 0.0)


class FfmpegVersionProbeTests(unittest.TestCase):
    """clip.ffmpeg_version asks ffmpeg itself (the probe the deps
    manifest declares) and caches the answer; a banner without a
    dotted version (a git-snapshot build) reads as unknown, never
    as a guessed version."""

    def setUp(self):
        self._saved = (clip.formats._ffmpeg_version, clip.formats._ffmpeg_version_probed)
        clip.formats._ffmpeg_version, clip.formats._ffmpeg_version_probed = None, False

    def tearDown(self):
        clip.formats._ffmpeg_version, clip.formats._ffmpeg_version_probed = self._saved

    def _probe(self, stdout: str, returncode: int = 0):
        done = subprocess.CompletedProcess([], returncode, stdout=stdout, stderr="")
        with mock.patch.object(clip.subprocess, "run", return_value=done) as run:
            return clip.ffmpeg_version(), run

    def test_dotted_banner_parsed(self):
        version, _ = self._probe(
            "ffmpeg version 6.1.1-3ubuntu5 Copyright (c) 2000-2024 the FFmpeg developers\n")
        self.assertEqual(version, (6, 1, 1))

    def test_two_part_banner_parsed(self):
        version, _ = self._probe(
            "ffmpeg version 7.1 Copyright (c) 2000-2024 the FFmpeg developers\n")
        self.assertEqual(version, (7, 1))

    def test_snapshot_banner_is_unknown(self):
        version, _ = self._probe(
            "ffmpeg version N-113843-g0123abc Copyright (c) 2000-2024 the FFmpeg developers\n")
        self.assertIsNone(version)

    def test_failed_probe_is_unknown(self):
        version, _ = self._probe("", returncode=1)
        self.assertIsNone(version)

    def test_probe_runs_once(self):
        done = subprocess.CompletedProcess(
            [], 0, stderr="",
            stdout="ffmpeg version 8.1.2 Copyright (c) 2000-2025 the FFmpeg developers\n")
        with mock.patch.object(clip.subprocess, "run", return_value=done) as run:
            self.assertEqual(clip.ffmpeg_version(), (8, 1, 2))
            self.assertEqual(clip.ffmpeg_version(), (8, 1, 2))
        self.assertEqual(run.call_count, 1)
