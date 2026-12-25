from __future__ import annotations
from mediakit import *  # noqa: F401,F403
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock
from gameright.media import audiocheck_corr, clip, compose, promo, seqframes, sfx, track  # noqa: E402
from mediakit import HAVE_FFMPEG, HAVE_PIL, _static_clip


class EndBackdropPolicyTests(unittest.TestCase):
    """promo._end_backdrop: the end-card backdrop trim guards the
    settb frame drop where it is recorded (6.1) and wherever the
    version is unread, and only there."""

    def test_recorded_drop_version_guarded(self):
        self.assertEqual(promo._end_backdrop((6, 1, 1)), (2, None))

    def test_current_version_plain_last_frame(self):
        self.assertEqual(promo._end_backdrop((8, 1, 2)), (1, None))

    def test_unread_version_guarded_with_notice(self):
        margin, notice = promo._end_backdrop(None)
        self.assertEqual(margin, 2)
        self.assertIn("could not be read", notice)
        self.assertIn("6.1", notice)


@unittest.skipUnless(HAVE_PIL, "Pillow not installed")
class PromoWipeEndCardVersionTests(unittest.TestCase):
    """promo.wipe's end-card backdrop trim start follows the probed
    ffmpeg version — the probe is stubbed at the boundary and _run
    is captured, so no render happens. Default timings make the
    comparison 5.0 s at 30 fps: two frames early is 4.933, one frame
    (the plain last-frame grab) is 4.967."""

    INFO = {"w": 320, "h": 240, "fps": 30.0, "sec": 5.0, "mb": 1.0, "codec": "h264"}

    def _wipe(self, version):
        commands = []
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            with mock.patch("gameright.media.promo.wipe.ffmpeg_version", return_value=version), \
                    mock.patch("gameright.media.promo.wipe.info", return_value=dict(self.INFO)), \
                    mock.patch("gameright.media.promo.wipe._font", return_value=""), \
                    mock.patch("gameright.media.promo.wipe._run", side_effect=commands.append):
                result = promo.wipe(root / "a.mp4", root / "b.mp4", root / "o.mp4",
                                    end=("Title", "sub"), record=False)
        graph = next(cmd[cmd.index("-filter_complex") + 1] for cmd in commands)
        return result, graph

    def test_ffmpeg_61_guards_the_backdrop_trim(self):
        result, graph = self._wipe((6, 1, 1))
        self.assertIn("trim=start=4.933", graph)
        self.assertNotIn("notice", result)

    def test_current_ffmpeg_takes_the_plain_last_frame(self):
        result, graph = self._wipe((8, 1, 2))
        self.assertIn("trim=start=4.967", graph)
        self.assertNotIn("notice", result)

    def test_unread_version_guards_and_notices(self):
        result, graph = self._wipe(None)
        self.assertIn("trim=start=4.933", graph)
        self.assertIn("could not be read", result["notice"])


@unittest.skipUnless(HAVE_FFMPEG, "ffmpeg/ffprobe not on PATH")
class ReframeSidecarRefusals(unittest.TestCase):
    """reframe() called with comparison=None loads the producer's
    .comparison.json sidecar itself; a bad one refuses as ClipError
    through the same guarded loader the montage compose site uses,
    never a raw JSONDecodeError / TypeError / KeyError out of the
    API surface."""

    def setUp(self):
        self._td = tempfile.TemporaryDirectory()
        self.root = Path(self._td.name)
        self.a = _static_clip(self.root / "a.mp4")
        self.plain = _static_clip(self.root / "plain.mp4", extra=":enable='eq(0,1)'")
        self.sidecar = self.root / "a.comparison.json"
        self.region = [40, 0, 80, 120]

    def tearDown(self):
        self._td.cleanup()

    def _reframe(self, **kw) -> bool:
        return track.reframe(self.a, self.region, self.root / "out.mp4", (120, 150), **kw)

    def test_malformed_sidecar_refused(self):
        self.sidecar.write_text("not json {", encoding="utf-8")
        with self.assertRaises(clip.ClipError) as cm:
            self._reframe()
        self.assertIn("comparison sidecar", str(cm.exception))
        self.assertIn("is not usable: not readable JSON", str(cm.exception))

    def test_nonobject_sidecar_refused(self):
        self.sidecar.write_text("[1, 2]", encoding="utf-8")
        with self.assertRaises(clip.ClipError) as cm:
            self._reframe()
        self.assertIn('it must be an object naming "before" and "after"', str(cm.exception))

    def test_sidecar_missing_after_refused(self):
        self.sidecar.write_text(json.dumps({"before": "a.mp4"}), encoding="utf-8")
        with self.assertRaises(clip.ClipError) as cm:
            self._reframe()
        self.assertIn('it must be an object naming "before" and "after"', str(cm.exception))

    @unittest.skipUnless(HAVE_PIL, "Pillow not installed")
    def test_valid_sidecar_reframes(self):
        self.sidecar.write_text(
            json.dumps({"before": "a.mp4", "after": "plain.mp4"}), encoding="utf-8")
        self.assertTrue(self._reframe())
        got = clip.info(self.root / "out.mp4")
        self.assertEqual((got["w"], got["h"]), (120, 150))

    @unittest.skipUnless(HAVE_PIL, "Pillow not installed")
    def test_explicit_comparison_ignores_sidecar(self):
        # An explicit recipe is the untouched path: the sidecar is
        # never read, so even a malformed one cannot refuse the call.
        self.sidecar.write_text("not json {", encoding="utf-8")
        ok = track.reframe(self.a, self.region, self.root / "out.mp4", (120, 150),
                           comparison={"before": "a.mp4", "after": "plain.mp4"},
                           base=self.root)
        self.assertTrue(ok)
        got = clip.info(self.root / "out.mp4")
        self.assertEqual((got["w"], got["h"]), (120, 150))
