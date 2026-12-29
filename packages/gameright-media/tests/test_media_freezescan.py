"""``freezescan.scan_clip``'s first_info threading (GR #2651):
a caller that already probed the clip threads its result in,
in clip.join's form (issue #346), instead of the scan paying a
second ffprobe for the same file. The campaign's freeze leg is
the standing caller — its verify probed the clip one act
earlier and held the probe.
"""
from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from mediakit import HAVE_FFMPEG, _static_clip  # noqa: E402

from gameright.media import clip, freezescan  # noqa: E402


@unittest.skipUnless(HAVE_FFMPEG, "ffmpeg/ffprobe not on PATH")
class FreezeScanFirstInfoTests(unittest.TestCase):
    def setUp(self):
        self._td = tempfile.TemporaryDirectory()
        self.base = Path(self._td.name)
        # A static source: the clip is frozen end to end, so its
        # one freeze run opens at the start and is still open at
        # the file's end.
        self.path = _static_clip(self.base / "still.mp4", dur=3.0)

    def tearDown(self):
        self._td.cleanup()

    def test_threaded_true_probe_matches_the_unthreaded_scan(self):
        probe = clip.info(self.path)
        threaded = freezescan.scan_clip(self.path, noise=-55.0,
                                        min_dur=0.4, first_info=probe)
        plain = freezescan.scan_clip(self.path, noise=-55.0, min_dur=0.4)
        self.assertEqual(threaded, plain)
        self.assertGreater(threaded["worst_run"], 0.4)

    def test_the_duration_stands_from_the_threaded_probe(self):
        # The seam, pinned: thread a duration the clip does not
        # have. The record's duration — and the end the still-open
        # run runs to — read the threaded figure whole; had the
        # scan probed the file itself, both would read the clip's
        # true ~3s.
        stats = freezescan.scan_clip(self.path, noise=-55.0, min_dur=0.4,
                                     first_info={"sec": 9.0})
        self.assertEqual(stats["duration"], 9.0)
        self.assertEqual(stats["worst_run"], 9.0)
        self.assertEqual(stats["freeze_total"], 9.0)


if __name__ == "__main__":
    unittest.main()
