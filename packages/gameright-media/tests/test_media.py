"""Tests for the media group: ``gameright media clip``,
``gameright media frames``, ``gameright media audiocheck``,
``gameright media sfx``, and the verification group of issue
#385 — ``gameright media seqextract``, ``gameright media
joincheck`` and ``gameright media freezescan``.

The sfx goldens are sha256 hashes of wavs rendered by the DEMO's own
audio_lib/make_sfx (run against the frozen demo during the port), so
the byte-identity the demo's committed assets depend on is pinned,
not just asserted. The demo itself is also the live check target:
``sfx --check`` against the frozen demo tree passes 21/21 cues (that
run is manual evidence in the PR, not a unit test — the suite never
reads outside its own fixtures).

Clip tests drive the real CLI against tiny lavfi-generated clips and
are skipped when ffmpeg/ffprobe are not on PATH.
"""
from __future__ import annotations

import hashlib
import io
import json
import random
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
import wave
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "gameright-core" / "src"))

from gameright.core import cli, generate  # noqa: E402
from gameright.media import audiocheck_corr, clip, compose, promo, seqframes, sfx, track  # noqa: E402
from gameright.core.registry import load_registry  # noqa: E402

HAVE_FFMPEG = shutil.which("ffmpeg") is not None and shutil.which("ffprobe") is not None
try:
    import PIL  # noqa: F401

    HAVE_PIL = True
except ImportError:
    HAVE_PIL = False

SPEC = {
    "cues": [
        {"name": "p1_blip", "scale": 32000,
         "graph": ["mix", ["sine", 440, 0.05, 0.3, True, 1.0], ["noise", 0.04, 0.2, 0.0]]},
        {"name": "p1_thud", "scale": 16000,
         "graph": ["cat", ["sine", 220, 0.03, 0.25, True, 0.7], ["sine", 330, 0.02, 0.25, False, 1.0]]},
        {"name": "p2_chime", "scale": 32000, "graph": ["sine", 660, 0.04, 0.3, True, 1.0]},
    ]
}


def run_cli(argv: list[str], log_root: Path) -> tuple[int, str]:
    stream = io.StringIO()
    code = cli.main(argv, stream=stream, log_root=log_root)
    return code, stream.getvalue()


class TestRegistryExtensions(unittest.TestCase):
    def test_media_group_and_commands_exist(self):
        registry = load_registry()
        self.assertIn("media", dict(registry.groups()))
        self.assertEqual(
            [c.name for c in registry.commands("media")],
            ["about", "animatic", "audiocheck", "book", "capture-review-media",
             "clip", "composite",
             "frames", "freezescan", "joincheck", "letter", "seqextract", "sfx"],
        )

    def test_frames_help_renders_its_percents(self):
        # Issue #1809's specimen, on the card's own strings: the
        # frames help carries a bare percent, which kept the CLI
        # from starting under Python 3.15 (argparse validates help
        # at parser build) and crashed its display under the
        # standing interpreters. The parser builds and the help
        # renders, the percents reading single.
        import contextlib

        parser = cli.build_parser(load_registry())
        stream = io.StringIO()
        with contextlib.redirect_stdout(stream):
            with self.assertRaises(SystemExit) as caught:
                parser.parse_args(["media", "frames", "--help"])
        self.assertEqual(caught.exception.code, 0)
        rendered = stream.getvalue()
        self.assertIn("25%", rendered)
        self.assertNotIn("25%%", rendered)

    def test_float_and_many_parse(self):
        parser = cli.build_parser(load_registry())
        args = parser.parse_args(
            ["media", "clip", "trim", "a.mp4",
             "--start", "0.5", "--fade", "0.25",
             "--box", "1,2,3,4", "--box", "5,6,7,8"]
        )
        self.assertEqual(args.start, 0.5)
        self.assertIsInstance(args.start, float)
        self.assertEqual(args.inputs, ["a.mp4"])
        self.assertEqual(args.box, ["1,2,3,4", "5,6,7,8"])

    def test_generated_schema_types(self):
        # The roots×actions projection (#524): clip's schema is the
        # media root's `clip` op schema, and clip's own `op`
        # argument rides under its projected key, `clip_op`.
        op_schemas = generate.mcp_op_schemas(load_registry())
        clip = op_schemas["gameright_media"]["clip"]["properties"]
        self.assertEqual(clip["start"]["type"], "number")
        self.assertEqual(clip["inputs"]["type"], "array")
        self.assertEqual(clip["box"]["type"], "array")
        self.assertEqual(clip["clip_op"]["enum"][0], "info")


class TestSfxSynth(unittest.TestCase):
    def test_golden_mix_graph(self):
        data = sfx.wav_bytes(sfx.render(SPEC["cues"][0]["graph"]), 32000)
        self.assertEqual(
            hashlib.sha256(data).hexdigest(),
            "c2d679df6dbfcc33634a9454ec9ca563f3d3b658488f5498197d5eb0268fa23b",
        )

    def test_golden_cat_graph(self):
        data = sfx.wav_bytes(sfx.render(SPEC["cues"][1]["graph"]), 16000)
        self.assertEqual(
            hashlib.sha256(data).hexdigest(),
            "2247716db4b1a3f4e80cf4f0bfff3adfc3307ca2ca1d9407a9ed24bf713e26b6",
        )

    def test_render_lengths_and_unknown_node(self):
        self.assertEqual(len(sfx.sine(440, 0.1)), 2205)
        self.assertEqual(len(sfx.noise(0.1, seed=0.0)), 2205)
        with self.assertRaises(ValueError):
            sfx.render(["bogus", 1])

    def test_render_refuses_nonpositive_duration(self):
        # A zero/negative duration renders a 0-frame wav that --check
        # then verifies as matching: a sign typo must refuse instead.
        for graph in (
            ["sine", 440, 0, 0.3, True, 1.0],
            ["sine", 440, -1.0, 0.3, True, 1.0],
            ["noise", -0.5, 0.2, 0.0],
            ["mix", ["sine", 440, 0.05, 0.3, True, 1.0], ["noise", 0, 0.2, 0.0]],
        ):
            with self.assertRaises(ValueError, msg=repr(graph)):
                sfx.render(graph)

    def test_split_and_select(self):
        self.assertEqual(sfx.split_names("a, b  c"), ["a", "b", "c"])
        self.assertEqual(sfx.split_names(None), [])
        cues = sfx.select_cues(SPEC["cues"], [], "p1_")
        self.assertEqual([c["name"] for c in cues], ["p1_blip", "p1_thud"])
        cues = sfx.select_cues(SPEC["cues"], ["p2_chime"], "")
        self.assertEqual([c["name"] for c in cues], ["p2_chime"])


class TestSfxCommand(unittest.TestCase):
    def setUp(self):
        self._td = tempfile.TemporaryDirectory()
        self.root = Path(self._td.name)
        spec_dir = self.root / "tools" / "data"
        spec_dir.mkdir(parents=True)
        (spec_dir / "sfx-cues.json").write_text(json.dumps(SPEC), encoding="utf-8")

    def tearDown(self):
        self._td.cleanup()

    def build(self, **kw):
        return sfx.build_sfx(self.root, **kw)

    def test_write_then_check_passes(self):
        found = self.build()
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["written"], 3)
        for cue in SPEC["cues"]:
            self.assertTrue((self.root / "assets" / "audio" / f"{cue['name']}.wav").is_file())

    def test_sfx_dispatches_through_the_cli(self):
        # Issue #310: the command itself, not only build_sfx — the
        # media package guard's id list was the only test naming
        # `media sfx`.
        code, out = run_cli(["media", "sfx", "--root", str(self.root)], self.root / "logs")
        self.assertEqual(code, 0, out)
        self.assertIn("RESULT PASS", out)
        for cue in SPEC["cues"]:
            self.assertTrue((self.root / "assets" / "audio" / f"{cue['name']}.wav").is_file())
        checked = self.build(check=True)
        self.assertEqual(checked.status, "PASS")
        self.assertEqual(checked.fields["differ"], 0)

    def test_check_detects_a_changed_wav(self):
        self.build()
        wav = self.root / "assets" / "audio" / "p1_blip.wav"
        data = bytearray(wav.read_bytes())
        data[-1] ^= 0xFF
        wav.write_bytes(bytes(data))
        checked = self.build(check=True)
        self.assertEqual(checked.status, "FAIL")
        self.assertEqual(checked.fields["differ"], 1)
        self.assertIn("differs p1_blip.wav", checked.lines)

    def test_check_missing_wavs_differ(self):
        checked = self.build(check=True)
        self.assertEqual(checked.status, "FAIL")
        self.assertEqual(checked.fields["differ"], 3)

    def test_list_only_prefix(self):
        found = self.build(list_only=True, prefix="p1_")
        self.assertEqual(found.status, "INFO")
        self.assertEqual(found.lines, ["p1_blip", "p1_thud"])

    def test_dry_run_writes_nothing(self):
        found = self.build(dry_run=True)
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["written"], 0)
        self.assertFalse((self.root / "assets").exists())

    def test_unknown_cue_fails_plainly(self):
        found = self.build(only="nope")
        self.assertEqual(found.status, "FAIL")
        self.assertIn("Unknown cue(s): nope.", found.lines[0])

    def test_missing_spec_fails_plainly(self):
        found = sfx.build_sfx(self.root, spec="tools/data/absent.json")
        self.assertEqual(found.status, "FAIL")
        self.assertIn("no cue spec at", found.lines[0])

    def test_malformed_spec_fails_plainly(self):
        (self.root / "tools" / "data" / "bad.json").write_text("{nope", encoding="utf-8")
        found = sfx.build_sfx(self.root, spec="tools/data/bad.json")
        self.assertEqual(found.status, "FAIL")
        self.assertIn("not valid JSON", found.lines[0])

    def _write_spec(self, cues: list) -> None:
        (self.root / "tools" / "data" / "sfx-cues.json").write_text(
            json.dumps({"cues": cues}), encoding="utf-8"
        )

    def test_scale_not_a_number_fails_plainly(self):
        graph = ["sine", 440, 0.05, 0.3, True, 1.0]
        for scale in ("big", [1], None, True):
            self._write_spec([{"name": "beep", "scale": scale, "graph": graph}])
            found = self.build()
            self.assertEqual(found.status, "FAIL", repr(scale))
            self.assertIn("not a number", found.lines[0])
            self.assertFalse((self.root / "assets").exists())

    def test_duplicate_cue_names_fail_and_write_nothing(self):
        # Round-13 audit F6: two cues named "hit" both rendered to
        # hit.wav — PASS written=3 over 2 files, the first render
        # silently overwritten. Duplicates refuse at load.
        graph = ["sine", 440, 0.05, 0.3, True, 1.0]
        self._write_spec([
            {"name": "hit", "scale": 1.0, "graph": graph},
            {"name": "hit", "scale": 1.0, "graph": graph},
        ])
        found = self.build()
        self.assertEqual(found.status, "FAIL")
        self.assertIn("also named 'hit'", found.lines[0])
        self.assertFalse((self.root / "assets").exists())

    def test_out_of_range_sine_frequency_fails_plainly(self):
        # Round-13 audit F7: frequencies were type-checked but never
        # range-checked — -50 and 999999 rendered under PASS. The
        # bound is (0, 11025]: the Nyquist limit of the 22050 Hz
        # render rate.
        for freq in (-50, 0, 11026, 999999):
            self._write_spec([{
                "name": "beep", "scale": 1.0,
                "graph": ["sine", freq, 0.05, 0.3, True, 1.0],
            }])
            found = self.build()
            self.assertEqual(found.status, "FAIL", freq)
            self.assertFalse((self.root / "assets").exists(), freq)

    def test_nyquist_edge_frequency_still_renders(self):
        # Control: exactly half the render rate is in range.
        self._write_spec([{
            "name": "beep", "scale": 1.0,
            "graph": ["sine", 11025, 0.05, 0.3, True, 1.0],
        }])
        found = self.build()
        self.assertEqual(found.status, "PASS")
        self.assertTrue((self.root / "assets" / "audio" / "beep.wav").is_file())

    def test_escaping_cue_name_fails_plainly_and_writes_nothing(self):
        graph = ["sine", 440, 0.05, 0.3, True, 1.0]
        out_dir = self.root / "assets" / "audio"
        for name in ("../evil", "../../../evil2", "a/b", "a\\b", "", ".", "..", 42):
            self._write_spec([{"name": name, "scale": 32000, "graph": graph}])
            found = self.build()
            self.assertEqual(found.status, "FAIL", repr(name))
            self.assertIn("not a plain file name", found.lines[0])
            self.assertFalse((self.root / "assets").exists(), repr(name))
            if isinstance(name, str) and name:
                self.assertFalse((out_dir / f"{name}.wav").exists(), repr(name))

    def test_negative_duration_fails_plainly(self):
        self._write_spec(
            [{"name": "neg", "scale": 32000,
              "graph": ["sine", 440, -1.0, 0.3, True, 1.0]}]
        )
        found = self.build()
        self.assertEqual(found.status, "FAIL")
        self.assertIn("not a positive number of seconds", found.lines[0])
        self.assertFalse((self.root / "assets").exists())

    def test_graph_string_freq_fails_plainly_at_load(self):
        # The numbers inside a graph node were validated nowhere: a
        # string freq died at render time quoting the raw Python
        # error. The loader refuses it in the scale check's words,
        # before anything is written.
        self._write_spec(
            [{"name": "beep", "scale": 32000,
              "graph": ["sine", "660", 0.04, 0.3, True, 1.0]}]
        )
        found = self.build()
        self.assertEqual(found.status, "FAIL")
        self.assertIn("not a number", found.lines[0])
        self.assertNotIn("can't multiply", found.lines[0])
        self.assertFalse((self.root / "assets").exists())

    def test_graph_short_node_fails_plainly_at_load(self):
        self._write_spec(
            [{"name": "beep", "scale": 32000, "graph": ["sine", 440, 0.2]}]
        )
        found = self.build()
        self.assertEqual(found.status, "FAIL")
        self.assertIn("not the 6 a sine node takes", found.lines[0])
        self.assertNotIn("list index out of range", found.lines[0])
        self.assertFalse((self.root / "assets").exists())

    def test_graph_bad_child_inside_mix_fails_plainly_at_load(self):
        self._write_spec(
            [{"name": "beep", "scale": 32000,
              "graph": ["mix", ["noise", 0.1, "loud", 0.0]]}]
        )
        found = self.build()
        self.assertEqual(found.status, "FAIL")
        self.assertIn("in a mix node", found.lines[0])
        self.assertIn("not a number", found.lines[0])
        self.assertFalse((self.root / "assets").exists())

    def test_graph_not_a_node_fails_plainly_at_load(self):
        # A dict graph used to reach render() and die on an uncaught
        # KeyError; the loader refuses the shape itself.
        for graph in ({"0": "sine"}, "sine", [], 42):
            self._write_spec([{"name": "beep", "scale": 32000, "graph": graph}])
            found = self.build()
            self.assertEqual(found.status, "FAIL", repr(graph))
            self.assertIn("unusable graph", found.lines[0])
            self.assertFalse((self.root / "assets").exists())

    def test_graph_unknown_kind_fails_plainly_at_load(self):
        self._write_spec(
            [{"name": "beep", "scale": 32000, "graph": ["warp", 440, 0.2]}]
        )
        found = self.build()
        self.assertEqual(found.status, "FAIL")
        self.assertIn("not one of sine, noise, mix, cat", found.lines[0])
        self.assertFalse((self.root / "assets").exists())

    def test_nested_graph_still_renders(self):
        # Happy-path control: the load validation accepts the graphs
        # the runner renders — nesting included — byte for byte.
        self._write_spec(
            [{"name": "combo", "scale": 32000,
              "graph": ["cat",
                        ["mix", ["sine", 440, 0.05, 0.3, True, 1.0],
                         ["noise", 0.05, 0.1, 0.0]],
                        ["sine", 220, 0.05, 0.2, False, 2.0]]}]
        )
        found = self.build()
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertTrue((self.root / "assets" / "audio" / "combo.wav").is_file())
        checked = self.build(check=True)
        self.assertEqual(checked.status, "PASS")

    def test_out_dir_escaping_the_root_refused(self):
        # Round-12 audit F5: --out-dir is documented root-relative
        # and cue names already refuse traversal, but the folder
        # itself did not: ../../escaped wrote the wavs outside the
        # tree and PASSed.
        escaped = (self.root / ".." / ".." / "escaped").resolve()
        found = self.build(out_dir="../../escaped")
        self.assertEqual(found.status, "FAIL")
        self.assertIn("outside the tree", found.lines[0])
        self.assertFalse(escaped.exists())
        self.assertFalse((self.root / "assets").exists())
        # Control: a root-relative folder inside the tree still writes.
        found = self.build(out_dir="sound/fx")
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["written"], 3)
        self.assertTrue((self.root / "sound" / "fx" / "p1_blip.wav").is_file())

    def test_out_dir_through_a_file_refused_not_traceback(self):
        # Round-12 audit F1: the out folder's path ran through the
        # existing spec file, so the first wav write's mkdir died
        # as a raw FileExistsError traceback with no RESULT.
        found = self.build(out_dir="tools/data/sfx-cues.json/sub")
        self.assertEqual(found.status, "FAIL")
        self.assertIn("cannot be written", "\n".join(found.lines))
        self.assertNotIn("Traceback", "\n".join(found.lines))

    def test_write_wav_raises_plain_words(self):
        # Round-12 audit F1, the shared writer: an uncreatable
        # destination raises ValueError naming the path and the OS
        # reason, not a raw OSError.
        blocker = self.root / "blocker"
        blocker.write_bytes(b"a file, not a folder")
        with self.assertRaises(ValueError) as caught:
            sfx.write_wav(blocker / "x.wav", [0.0, 0.1])
        self.assertIn("cannot write", str(caught.exception))


class TestIsNumberShared(unittest.TestCase):
    """Issue #324: sfx and track carried the same bool-excluding number
    predicate twice; track's definition (with the rationale docstring)
    is the one survivor and sfx imports it."""

    def test_sfx_uses_tracks_definition(self):
        self.assertIs(sfx._is_number, track._is_number)

    def test_edges(self):
        is_number = track._is_number
        for value in (0, 1, -3, 1.5, -0.25, float("nan"), float("inf")):
            self.assertTrue(is_number(value), repr(value))
        # bools are not numbers, and a numeric string is a wrong type,
        # not a coercion — the edges both copies always agreed on.
        for value in (True, False, None, "1e3", "nan", "0x10", "12", [], {}):
            self.assertFalse(is_number(value), repr(value))


@unittest.skipUnless(HAVE_FFMPEG, "ffmpeg/ffprobe not on PATH")
class TestClipCommand(unittest.TestCase):
    def setUp(self):
        self._td = tempfile.TemporaryDirectory()
        self.root = Path(self._td.name)
        self.logs = self.root / "_cli-logs"
        for name, src in (("a", "testsrc2"), ("b", "smptebars")):
            subprocess.run(
                ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
                 "-f", "lavfi", "-i", f"{src}=size=160x120:rate=10:duration=1",
                 "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p",
                 str(self.root / f"{name}.mp4")],
                check=True, capture_output=True, text=True,
            )
        self.a = self.root / "a.mp4"
        self.b = self.root / "b.mp4"

    def tearDown(self):
        self._td.cleanup()

    def clip(self, *argv: str) -> tuple[int, str]:
        return run_cli(["media", "clip", *argv], self.logs)

    def out(self, name: str) -> Path:
        return self.root / name

    def test_info(self):
        code, text = self.clip("info", str(self.a))
        self.assertEqual(code, 0)
        self.assertIn("RESULT PASS", text)
        self.assertIn('"w": 160', text)

    def test_trim(self):
        target = self.out("t.mp4")
        code, text = self.clip("trim", str(self.a), "--start", "0.2", "--end", "0.7",
                               "--out", str(target))
        self.assertEqual(code, 0, text)
        self.assertAlmostEqual(clip.info(target)["sec"], 0.5, delta=0.15)

    def test_trim_negative_start_refused(self):
        # Round-13 audit F11: --start -1 was silently treated as 0
        # (ffmpeg clamps a negative -ss). Negative times refuse.
        target = self.out("t.mp4")
        code, text = self.clip("trim", str(self.a), "--start", "-1", "--end", "0.7",
                               "--out", str(target))
        self.assertEqual(code, 1)
        self.assertIn("RESULT FAIL", text)
        self.assertIn("must be 0 or more", text)
        self.assertFalse(target.exists())

    def test_trim_reversed_range_refused(self):
        # Round-18 audit F2: a reversed range reached ffmpeg, whose
        # refusal was its own raw wording ("Error opening output
        # files: Invalid argument"); caption/zoom refuse the same
        # shape at load in plain words, and now trim does too. The
        # happy path is test_trim above; end 0 (to the end) stays
        # sanctioned.
        target = self.out("t.mp4")
        code, text = self.clip("trim", str(self.a), "--start", "0.7", "--end", "0.2",
                               "--out", str(target))
        self.assertEqual(code, 1)
        self.assertIn("RESULT FAIL", text)
        self.assertIn("trim ends at 0.2 but starts at 0.7", text)
        self.assertNotIn("ffmpeg failed", text)
        self.assertFalse(target.exists())

    def test_trim_extensionless_out_refused_plainly(self):
        # Round-19 audit F5: an --out with no extension reached
        # ffmpeg, which cannot infer a format from it, and the
        # refusal was ffmpeg's raw text. The destination now
        # refuses up front in plain words, like the folder and
        # uncreatable-parent destinations already did.
        target = self.out("t")
        code, text = self.clip("trim", str(self.a), "--start", "0.2", "--end", "0.7",
                               "--out", str(target))
        self.assertEqual(code, 1)
        self.assertIn("RESULT FAIL", text)
        self.assertIn("has no extension", text)
        self.assertNotIn("ffmpeg failed", text)
        self.assertFalse(target.exists())

    def test_trim_unknown_extension_out_refused_plainly(self):
        target = self.out("t.xyz")
        code, text = self.clip("trim", str(self.a), "--start", "0.2", "--end", "0.7",
                               "--out", str(target))
        self.assertEqual(code, 1)
        self.assertIn("RESULT FAIL", text)
        self.assertIn("not a format ffmpeg can write", text)
        self.assertNotIn("ffmpeg failed", text)
        self.assertFalse(target.exists())

    def test_extensionless_out_refused_for_other_ops(self):
        # The validation sits in build_clip, so every op that
        # takes --out gets it, not just trim.
        target = self.out("z")
        code, text = self.clip("zoom", str(self.a), "--start", "0.2", "--end", "0.7",
                               "--out", str(target))
        self.assertEqual(code, 1)
        self.assertIn("has no extension", text)
        self.assertFalse(target.exists())

    def test_trim_to_another_video_extension_still_runs(self):
        # Happy-path control: a non-default but real video
        # extension is a legitimate destination.
        target = self.out("t.mkv")
        code, text = self.clip("trim", str(self.a), "--start", "0.2", "--end", "0.7",
                               "--out", str(target))
        self.assertEqual(code, 0, text)
        self.assertIn("RESULT PASS", text)
        self.assertTrue(target.is_file())

    def test_info_on_a_text_file_named_png_fails(self):
        # Round-13 audit F9: ffprobe invents a 0x0 "video" stream
        # for a text file named .png, and info PASSed w=0 h=0.
        fake = self.root / "fake.png"
        fake.write_text("not an image at all\n", encoding="utf-8")
        code, text = self.clip("info", str(fake))
        self.assertEqual(code, 1)
        self.assertIn("RESULT FAIL", text)
        self.assertIn("no real video stream", text)

    def test_caption_without_text_or_cues_refused(self):
        # Round-13 audit F8: caption with nothing to caption PASSed
        # as an uncaptioned re-encode.
        target = self.out("c.mp4")
        code, text = self.clip("caption", str(self.a), "--out", str(target))
        self.assertEqual(code, 1)
        self.assertIn("RESULT FAIL", text)
        self.assertIn("nothing to caption", text)
        self.assertFalse(target.exists())

    def test_caption_reversed_range_refused(self):
        # Round-13 audit F8: a cue (or single caption) whose end is
        # not after its start can never display; trim refuses the
        # same shape and now caption does too.
        target = self.out("c.mp4")
        code, text = self.clip("caption", str(self.a), "--text", "hi",
                               "--start", "0.8", "--end", "0.2",
                               "--out", str(target))
        self.assertEqual(code, 1)
        self.assertIn("RESULT FAIL", text)
        self.assertFalse(target.exists())
        code, text = self.clip("caption", str(self.a),
                               "--cue", "0.8,0.2,late", "--out", str(target))
        self.assertEqual(code, 1)
        self.assertIn("RESULT FAIL", text)
        self.assertFalse(target.exists())

    def test_caption_empty_cue_text_refused(self):
        target = self.out("c.mp4")
        code, text = self.clip("caption", str(self.a),
                               "--cue", "0.1,0.5,", "--out", str(target))
        self.assertEqual(code, 1)
        self.assertIn("RESULT FAIL", text)
        self.assertFalse(target.exists())

    def test_zoom_reversed_range_refused(self):
        # Round-13 audit F11 sweep: zoom's reversed range clamped
        # to a zero duration, which zoom() reads as the whole clip.
        target = self.out("z.mp4")
        code, text = self.clip("zoom", str(self.a), "--box", "0,0,80,60",
                               "--start", "0.8", "--end", "0.2",
                               "--out", str(target))
        self.assertEqual(code, 1)
        self.assertIn("RESULT FAIL", text)
        self.assertFalse(target.exists())

    def test_failed_trim_preserves_the_previous_output(self):
        # Round-11 audit F3: a render that fails midway wrote its
        # partial file straight onto the destination, destroying the
        # previous good output and leaving a corrupt husk. The write
        # now stages beside the destination and renames on success,
        # so a failed run leaves the old output byte-identical.
        target = self.out("keep.mp4")
        code, text = self.clip("trim", str(self.a), "--start", "0", "--end", "0.5",
                               "--out", str(target))
        self.assertEqual(code, 0, text)
        before = target.read_bytes()
        code, text = self.clip("trim", str(self.a), "--start", "10", "--end", "20",
                               "--out", str(target))
        self.assertEqual(code, 1, text)
        self.assertIn("RESULT FAIL", text)
        self.assertEqual(target.read_bytes(), before)
        self.assertFalse(self.out("keep.part.mp4").exists())

    def test_failed_trim_preserves_the_default_output(self):
        # The same guarantee on the default _logs/clip destination.
        dest = self.root / "_logs" / "clip" / "trim.mp4"
        code, text = self.clip("trim", str(self.a), "--start", "0", "--end", "0.5",
                               "--root", str(self.root))
        self.assertEqual(code, 0, text)
        self.assertTrue(dest.is_file())
        before = dest.read_bytes()
        code, text = self.clip("trim", str(self.a), "--start", "10", "--end", "20",
                               "--root", str(self.root))
        self.assertEqual(code, 1, text)
        self.assertIn("RESULT FAIL", text)
        self.assertEqual(dest.read_bytes(), before)

    def test_out_folder_refused_plainly(self):
        code, text = self.clip("trim", str(self.a), "--out", str(self.root))
        self.assertEqual(code, 1, text)
        self.assertIn("RESULT FAIL", text)
        self.assertIn("output is a folder", text)
        self.assertNotIn("Traceback", text)

    def test_trim_out_through_a_file_refused_not_traceback(self):
        # Round-12 audit F1: --out under an existing file died in
        # the destination mkdir as a raw FileExistsError traceback
        # with no RESULT line.
        blocker = self.root / "blocker"
        blocker.write_bytes(b"a file, not a folder")
        code, text = self.clip("trim", str(self.a), "--start", "0", "--end", "0.5",
                               "--out", str(blocker / "t.mp4"))
        self.assertEqual(code, 1, text)
        self.assertIn("RESULT FAIL", text)
        self.assertIn("cannot be created", text)
        self.assertNotIn("Traceback", text)
        # Control: a creatable missing parent still trims.
        target = self.out("new/t.mp4")
        code, text = self.clip("trim", str(self.a), "--start", "0", "--end", "0.5",
                               "--out", str(target))
        self.assertEqual(code, 0, text)
        self.assertTrue(target.is_file())

    def test_export_negative_width_refused(self):
        # Round-12 audit F2: --width -100 PASSed and produced a
        # nonsense-scaled video through ffmpeg's scale expression;
        # types were validated at the argument point, ranges were not.
        target = self.out("x.mp4")
        code, text = self.clip("export", str(self.a), "--out", str(target),
                               "--width", "-100")
        self.assertEqual(code, 1, text)
        self.assertIn("RESULT FAIL", text)
        self.assertIn("export width is -100, not 0", text)
        self.assertFalse(target.exists())

    def test_pip_nonpositive_scale_refused(self):
        # Round-12 audit F2: --scale -1 and 0 PASSed with a
        # meaningless scale baked into the overlay expression.
        target = self.out("p.mp4")
        for scale in ("-1", "0"):
            code, text = self.clip("pip", str(self.a), str(self.b),
                                   "--scale", scale, "--out", str(target))
            self.assertEqual(code, 1, (scale, text))
            self.assertIn("RESULT FAIL", text)
            self.assertIn("not a positive share", text)
            self.assertFalse(target.exists())

    def test_fit_zero_width_refused(self):
        # Round-12 audit F2: a 0 in --size reached ffmpeg's scale
        # expression; the size parser now refuses non-positives.
        code, text = self.clip("fit", str(self.a), "--size", "0x720",
                               "--out", str(self.out("f.mp4")))
        self.assertEqual(code, 1, text)
        self.assertIn("RESULT FAIL", text)
        self.assertIn("must be positive", text)

    def test_join_crossfade_duration(self):
        target = self.out("j.mp4")
        code, text = self.clip("join", str(self.a), str(self.b), "--fade", "0.3",
                               "--out", str(target))
        self.assertEqual(code, 0, text)
        self.assertAlmostEqual(clip.info(target)["sec"], 1.7, delta=0.15)

    def test_join_fade_zero_refused(self):
        # Round-18 audit F1: --fade 0 built an xfade of duration 0,
        # which ends the output at the first cut's offset — the
        # join PASSed at ~1 s with the second 1 s clip silently
        # dropped. Join has no concat path (every join crossfades;
        # the hard cut is the montage "cut" join), so a fade of 0
        # or less refuses plainly instead.
        target = self.out("j0.mp4")
        code, text = self.clip("join", str(self.a), str(self.b), "--fade", "0",
                               "--out", str(target))
        self.assertEqual(code, 1, text)
        self.assertIn("RESULT FAIL", text)
        self.assertIn("not a positive number of seconds", text)
        self.assertNotIn("ffmpeg failed", text)
        self.assertFalse(target.exists())

    def test_join_fade_negative_refused(self):
        # Round-18 audit F1: a negative fade died as raw ffmpeg text
        # ("Numerical result out of range"); it refuses in the same
        # plain words as zero.
        target = self.out("jn.mp4")
        code, text = self.clip("join", str(self.a), str(self.b), "--fade", "-0.5",
                               "--out", str(target))
        self.assertEqual(code, 1, text)
        self.assertIn("RESULT FAIL", text)
        self.assertIn("not a positive number of seconds", text)
        self.assertNotIn("ffmpeg failed", text)
        self.assertFalse(target.exists())

    def test_montage_fade_zero_refused(self):
        # Round-18 audit F1, the montage surface: the CLI montage's
        # seams are styled "fade", so --fade 0 spent the same broken
        # xfade and dropped the second clip under a PASS. The
        # control is test_montage_two_inputs_still_runs (the
        # default fade) — and a spec montage whose seams are all
        # "cut" never spends the fade at all (see the spec tests).
        target = self.out("m0.mp4")
        code, text = self.clip("montage", str(self.a), str(self.b), "--fade", "0",
                               "--out", str(target))
        self.assertEqual(code, 1, text)
        self.assertIn("RESULT FAIL", text)
        self.assertIn("not a positive number of seconds", text)
        self.assertNotIn("ffmpeg failed", text)
        self.assertFalse(target.exists())

    def test_join_single_input_refused(self):
        # Round-14 audit F2: join (and montage) accepted one input
        # and PASSed a plain re-encode — nothing was joined, and an
        # agent that lost its second input got a green PASS. The
        # two-input siblings (sbs/wipe/pip/ba) already refused in
        # this shape; join/montage now refuse too. The two-input
        # join above is the control.
        target = self.out("j1.mp4")
        code, text = self.clip("join", str(self.a), "--out", str(target))
        self.assertEqual(code, 1, text)
        self.assertIn("RESULT FAIL", text)
        self.assertIn("clip join takes 2 input(s); got 1.", text)
        self.assertFalse(target.exists())

    def test_montage_single_input_refused(self):
        target = self.out("m1.mp4")
        code, text = self.clip("montage", str(self.a), "--out", str(target))
        self.assertEqual(code, 1, text)
        self.assertIn("RESULT FAIL", text)
        self.assertIn("clip montage takes 2 input(s); got 1.", text)
        self.assertFalse(target.exists())

    def test_montage_two_inputs_still_runs(self):
        target = self.out("m2.mp4")
        code, text = self.clip("montage", str(self.a), str(self.b),
                               "--out", str(target))
        self.assertEqual(code, 0, text)
        self.assertTrue(target.is_file())

    def test_caption_text_and_cues(self):
        target = self.out("c.mp4")
        code, text = self.clip("caption", str(self.a), "--text", "Roof: shadows",
                               "--out", str(target))
        self.assertEqual(code, 0, text)
        self.assertTrue(target.is_file())
        target2 = self.out("c2.mp4")
        code, text = self.clip("caption", str(self.a),
                               "--cue", "0,0.5,First", "--cue", "0.5,0,Second",
                               "--out", str(target2))
        self.assertEqual(code, 0, text)
        self.assertTrue(target2.is_file())

    def test_sbs_doubles_width(self):
        target = self.out("s.mp4")
        code, text = self.clip("sbs", str(self.a), str(self.b), "--out", str(target))
        self.assertEqual(code, 0, text)
        self.assertEqual(clip.info(target)["w"], 320)

    def test_export_x_and_gif(self):
        target = self.out("x.mp4")
        code, text = self.clip("export", str(self.a), "--kind", "x", "--out", str(target))
        self.assertEqual(code, 0, text)
        got = clip.info(target)
        self.assertLessEqual(got["w"], 1280)
        self.assertEqual(got["codec"], "h264")
        gif = self.out("g.gif")
        code, text = self.clip("export", str(self.a), "--kind", "gif", "--width", "80",
                               "--out", str(gif))
        self.assertEqual(code, 0, text)
        self.assertEqual(clip.info(gif)["w"], 80)

    def test_crop_and_fit_sizes(self):
        target = self.out("crop.mp4")
        code, text = self.clip("crop", str(self.a), "--box", "10,10,80,60",
                               "--size", "80x60", "--out", str(target))
        self.assertEqual(code, 0, text)
        got = clip.info(target)
        self.assertEqual((got["w"], got["h"]), (80, 60))
        target2 = self.out("fit.mp4")
        code, text = self.clip("fit", str(self.a), "--size", "320x240", "--fill", "blur",
                               "--out", str(target2))
        self.assertEqual(code, 0, text)
        got = clip.info(target2)
        self.assertEqual((got["w"], got["h"]), (320, 240))

    def test_zoom_wipe_pip_produce_output(self):
        for argv, name in (
            (("zoom", str(self.a), "--box", "0,0,160,120", "--to", "40,30,80,60"), "zoom.mp4"),
            (("wipe", str(self.a), str(self.b), "--hold", "0.2", "--sweep", "0.4", "--once"), "wipe.mp4"),
            (("pip", str(self.a), str(self.b), "--scale", "0.5"), "pip.mp4"),
        ):
            target = self.out(name)
            code, text = self.clip(*argv, "--out", str(target))
            self.assertEqual(code, 0, f"{name}: {text}")
            self.assertTrue(target.is_file())

    @unittest.skipUnless(HAVE_PIL, "Pillow not installed")
    def test_mark_produces_output(self):
        target = self.out("mark.mp4")
        code, text = self.clip("mark", str(self.a), "--box", "20,20,60,40",
                               "--out", str(target))
        self.assertEqual(code, 0, text)
        self.assertTrue(target.is_file())

    def test_default_out_lands_under_root_logs(self):
        code, text = self.clip("trim", str(self.a), "--root", str(self.root),
                               "--start", "0.1", "--end", "0.6")
        self.assertEqual(code, 0, text)
        self.assertTrue((self.root / "_logs" / "clip" / "trim.mp4").is_file())

    def test_missing_input_fails_plainly(self):
        code, text = self.clip("info", str(self.root / "absent.mp4"))
        self.assertEqual(code, 1)
        self.assertIn("RESULT FAIL", text)
        self.assertIn("Input not found", text)

    def test_wrong_input_count_fails_plainly(self):
        code, text = self.clip("sbs", str(self.a))
        self.assertEqual(code, 1)
        self.assertIn("takes 2 input(s)", text)

    def test_crop_without_box_fails_plainly(self):
        code, text = self.clip("crop", str(self.a), "--out", str(self.out("nope.mp4")))
        self.assertEqual(code, 1)
        self.assertIn("needs --box", text)

    def test_bad_cue_fails_plainly(self):
        code, text = self.clip("caption", str(self.a), "--cue", "soon,First",
                               "--out", str(self.out("nope.mp4")))
        self.assertEqual(code, 1)
        self.assertIn("is not START,END,TEXT", text)


def _static_clip(path: Path, size: str = "160x120", dur: float = 3.0,
                 extra: str = "") -> Path:
    vf = f"drawbox=x=96:y=66:w=40:h=30:color=0xff4040@1:t=fill{extra}"
    subprocess.run(
        ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
         "-f", "lavfi", "-i", f"color=c=0x182028:size={size}:rate=10:duration={dur}",
         "-vf", vf, "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p",
         str(path)],
        check=True, capture_output=True, text=True,
    )
    return path


def _banded_clip(path: Path, dur: float = 1.5) -> Path:
    """A 240x180 clip in three vertical bands: red | green | blue."""
    cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y"]
    for colour in ("0xff0000", "0x00c000", "0x0000ff"):
        cmd += ["-f", "lavfi", "-i", f"color=c={colour}:size=80x180:rate=10:duration={dur}"]
    cmd += ["-filter_complex", "[0][1][2]hstack=inputs=3", "-c:v", "libx264",
            "-preset", "ultrafast", "-pix_fmt", "yuv420p", str(path)]
    subprocess.run(cmd, check=True, capture_output=True, text=True)
    return path


def _frame_pixel(clip: Path, t: float, xy: tuple[int, int], tmp: Path) -> tuple[int, int, int]:
    from PIL import Image

    png = tmp / "frame.png"
    subprocess.run(
        ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(clip),
         "-ss", str(t), "-frames:v", "1", str(png)],
        check=True, capture_output=True, text=True,
    )
    with Image.open(png) as img:
        return img.convert("RGB").getpixel(xy)


@unittest.skipUnless(HAVE_FFMPEG, "ffmpeg/ffprobe not on PATH")
class TestClipComposeCommand(unittest.TestCase):
    def setUp(self):
        self._td = tempfile.TemporaryDirectory()
        self.root = Path(self._td.name)
        self.logs = self.root / "_cli-logs"
        self.a = _static_clip(self.root / "a.mp4")          # bg + red block at 96,66,40x30
        self.plain = _static_clip(self.root / "plain.mp4", extra=":enable='eq(0,1)'")
        self.ba_a = _static_clip(self.root / "ba_a.mp4", size="320x240", dur=2.0,
                                 extra=":enable='eq(0,1)'")
        self.ba_b = _static_clip(self.root / "ba_b.mp4", size="320x240", dur=2.0)
        big = self.root / "ba_big.mp4"
        subprocess.run(
            ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "lavfi",
             "-i", "color=c=0x802020:size=320x240:rate=10:duration=2",
             "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p", str(big)],
            check=True, capture_output=True, text=True)
        self.ba_big = big

    def tearDown(self):
        self._td.cleanup()

    def clip(self, *argv: str) -> tuple[int, str]:
        return run_cli(["media", "clip", *argv], self.logs)

    def out(self, name: str) -> Path:
        return self.root / name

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

    def test_montage_duration_includes_fades_and_end_card(self):
        one = _static_clip(self.root / "m1.mp4", dur=1.5)
        two = _static_clip(self.root / "m2.mp4", dur=1.5)
        target = self.out("montage.mp4")
        code, text = self.clip("montage", str(one), str(two), "--labels", "First,Second",
                               "--end-card", "Thanks|bye", "--out", str(target))
        self.assertEqual(code, 0, text)
        sec = clip.info(target)["sec"]    # 1.5+1.5-0.5 join + 1.8 card - 0.5 join
        self.assertTrue(3.5 <= sec <= 4.1, sec)

    def test_ba_small_change_zooms_and_wipes(self):
        target = self.out("ba.mp4")
        code, text = self.clip("ba", str(self.ba_a), str(self.ba_b), "--out", str(target))
        self.assertEqual(code, 0, text)
        self.assertIn("layout=wipe", text)
        pick = json.loads(text.split("ba pick: ", 1)[1].splitlines()[0])
        bx, by, bw, bh = pick["box"]            # the found box covers the drawn block
        self.assertLessEqual(bx, 96)
        self.assertLessEqual(by, 66)
        self.assertGreaterEqual(bx + bw, 136)
        self.assertGreaterEqual(by + bh, 96)

    def test_ba_big_change_goes_side_by_side(self):
        target = self.out("ba_sbs.mp4")
        code, text = self.clip("ba", str(self.ba_a), str(self.ba_big), "--out", str(target))
        self.assertEqual(code, 0, text)
        self.assertIn("layout=sbs", text)
        got = clip.info(target)
        self.assertEqual((got["w"], got["h"]), (640, 240))

    def test_wipe_promo_writes_recipe_sidecar(self):
        target = self.out("promo.mp4")
        code, text = self.clip("wipe", str(self.ba_a), str(self.ba_b), "--style", "promo",
                               "--subs", "Week 8,Week 9", "--out", str(target))
        self.assertEqual(code, 0, text)
        self.assertIn("promo:", text)
        sidecar = self.root / "promo.comparison.json"
        self.assertTrue(sidecar.is_file())
        recipe = json.loads(sidecar.read_text(encoding="utf-8"))
        self.assertEqual(recipe["labels"], ["Before", "After"])
        self.assertEqual(recipe["subs"], ["Week 8", "Week 9"])

    def test_fit_fill_box_crops_to_portrait(self):
        target = self.out("fitbox.mp4")
        code, text = self.clip("fit", str(self.a), "--fill", "box", "--box", "40,30,60,40",
                               "--size", "120x150", "--out", str(target))
        self.assertEqual(code, 0, text)
        got = clip.info(target)
        self.assertEqual((got["w"], got["h"]), (120, 150))

    def test_spec_runs_steps_in_order(self):
        spec = {"in": "a.mp4", "steps": [
            {"op": "punch", "box": "96,66,40,30", "start": 0.5, "dur": 0.4, "hold": 1.0},
            {"op": "callout", "box": "96,66,40,30", "text": "LOOK", "start": 1.0, "end": 2.5},
            {"op": "export", "for": "x"},
        ]}
        sp = self.root / "edit.json"
        sp.write_text(json.dumps(spec), encoding="utf-8")
        target = self.out("spec.mp4")
        code, text = self.clip("spec", str(sp), "--out", str(target))
        self.assertEqual(code, 0, text)
        rows = json.loads(text.split("spec: ", 1)[1].splitlines()[0])
        self.assertEqual([r["op"] for r in rows], ["punch", "callout", "export"])

    def test_spec_native_portrait_track_export(self):
        spec = {"in": "a.mp4", "steps": [
            {"op": "callout", "box": "96,66,40,30", "text": "LOOK", "start": 0.5, "end": 2.5},
            {"op": "export", "for": "portrait", "fill": "track", "size": "120x150"},
        ]}
        sp = self.root / "native.json"
        sp.write_text(json.dumps(spec), encoding="utf-8")
        target = self.out("native.mp4")
        code, text = self.clip("spec", str(sp), "--out", str(target))
        self.assertEqual(code, 0, text)
        got = clip.info(target)
        self.assertEqual((got["w"], got["h"]), (120, 150))

    def _native_spec(self, name: str = "sidecar.json") -> Path:
        spec = {"in": "a.mp4", "steps": [
            {"op": "export", "for": "portrait", "fill": "track", "size": "120x150"},
        ]}
        sp = self.root / name
        sp.write_text(json.dumps(spec), encoding="utf-8")
        return sp

    def _assert_sidecar_refused(self, sidecar_text: str, *needles: str):
        (self.root / "a.comparison.json").write_text(sidecar_text, encoding="utf-8")
        code, text = self.clip("spec", str(self._native_spec()),
                               "--out", str(self.out("sc.mp4")))
        self.assertEqual(code, 1)
        self.assertNotIn("Traceback", text)
        self.assertIn("comparison sidecar", text)
        self.assertIn("is not usable", text)
        for needle in needles:
            self.assertIn(needle, text)

    def test_spec_comparison_sidecar_malformed_refused(self):
        self._assert_sidecar_refused("not json {", "not readable JSON")

    def test_spec_comparison_sidecar_missing_after_refused(self):
        self._assert_sidecar_refused(
            json.dumps({"before": "a.mp4"}), '"before" and "after"')

    def test_spec_comparison_sidecar_nonobject_refused(self):
        self._assert_sidecar_refused("[1, 2]", '"before" and "after"')

    def test_spec_comparison_sidecar_valid_runs(self):
        (self.root / "a.comparison.json").write_text(
            json.dumps({"before": "a.mp4", "after": "plain.mp4"}), encoding="utf-8")
        target = self.out("sc_ok.mp4")
        code, text = self.clip("spec", str(self._native_spec()),
                               "--out", str(target))
        self.assertEqual(code, 0, text)
        got = clip.info(target)
        self.assertEqual((got["w"], got["h"]), (120, 150))

    def test_spec_montage_dict_segments_with_callouts(self):
        one = _static_clip(self.root / "s1.mp4", dur=1.5)
        two = _static_clip(self.root / "s2.mp4", dur=1.5)
        spec = {"montage": [
                    {"clip": "s1.mp4", "title": "One", "callouts": [
                        {"op": "callout", "box": "40,30,60,40", "text": "LOOK",
                         "start": 0.2, "end": 1.2}]},
                    "s2.mp4"],
                "join": "cut"}
        sp = self.root / "mont.json"
        sp.write_text(json.dumps(spec), encoding="utf-8")
        target = self.out("mont.mp4")
        code, text = self.clip("spec", str(sp), "--out", str(target))
        self.assertEqual(code, 0, text)
        self.assertAlmostEqual(clip.info(target)["sec"], 3.0, delta=0.3)

    @unittest.skipUnless(HAVE_PIL, "Pillow not installed")
    def test_compose_runs_do_not_share_regions(self):
        # Issue #294: compose kept a run's callout/track regions in
        # a module global (REGIONS) that spec() emptied on entry but
        # montage() never touched, so a montage's regions stayed
        # visible to any later step that read them — a caller who
        # did not know the clearing ritual got the previous run's
        # regions. Regions now live on a per-run object. First run:
        # a montage whose segment callout sits in the left (red)
        # band. Second run: a montage whose only step is a portrait
        # export with fill track and no regions of its own — it
        # must crop to the fallback centre region (the green band),
        # not to the first run's callout box.
        banded = _banded_clip(self.root / "banded.mp4")
        compose.montage(
            [{"clip": str(banded), "callouts": [
                {"op": "callout", "box": "8,60,40,40", "text": "LOOK",
                 "start": 0.2, "end": 1.2}]}],
            self.out("runs1.mp4"))
        second = self.out("runs2.mp4")
        compose.montage(
            [{"clip": str(banded), "callouts": [
                {"op": "export", "for": "portrait", "fill": "track",
                 "size": "120x150"}]}],
            second)
        centre = _frame_pixel(second, 0.5, (60, 75), self.root)
        self.assertGreater(centre[1], centre[0])   # green centre band
        self.assertGreater(centre[1], centre[2])   # not red, not blue

    def _assert_spec_refused(self, spec_text: str, *needles: str):
        sp = self.root / "bad.json"
        sp.write_text(spec_text, encoding="utf-8")
        code, text = self.clip("spec", str(sp), "--out", str(self.out("bad.mp4")))
        self.assertEqual(code, 1)
        self.assertNotIn("Traceback", text)
        for needle in needles:
            self.assertIn(needle, text)

    def test_spec_top_level_list_refused(self):
        self._assert_spec_refused("[1, 2]", "is not usable", "not a JSON object")

    def test_spec_without_in_or_montage_refused(self):
        self._assert_spec_refused('{"steps": []}', "is not usable", 'no "in" clip')

    def test_spec_in_not_a_clip_path_refused(self):
        # "in" was the one spec field that reached Path() unchecked:
        # a non-string died as a raw TypeError traceback (exit 120,
        # no RESULT line) where every sibling shape refuses plainly.
        self._assert_spec_refused('{"in": 42, "steps": []}',
                                  "is not usable", '"in" is 42, not a clip path')
        self._assert_spec_refused('{"in": ["a.mp4"], "steps": []}',
                                  "is not usable", "not a clip path")

    def test_spec_steps_not_a_list_refused(self):
        self._assert_spec_refused('{"in": "a.mp4", "steps": {}}',
                                  "is not usable", '"steps" is not a list of objects')

    def test_spec_steps_entry_not_an_object_refused(self):
        self._assert_spec_refused('{"in": "a.mp4", "steps": [5]}',
                                  "is not usable", '"steps" is not a list of objects')

    def test_spec_montage_not_a_list_refused(self):
        self._assert_spec_refused('{"montage": {}}',
                                  "is not usable", '"montage" is not a list')

    def test_spec_montage_single_segment_refused(self):
        # Round-14 audit F2, spec surface: a one-entry "montage"
        # list reached montage() and PASSed as a re-encode of the
        # one clip — the spec twin of the CLI's single-input join.
        # The two-segment montage above is the control.
        self._assert_spec_refused('{"montage": ["a.mp4"]}',
                                  "is not usable", "joins two or more")

    def test_spec_montage_empty_refused(self):
        # Zero segments died inside montage() as a raw IndexError
        # traceback with no RESULT line; the same load refusal
        # covers it (the helper asserts no traceback appears).
        self._assert_spec_refused('{"montage": []}',
                                  "is not usable", "joins two or more")

    def test_spec_invalid_json_refused(self):
        self._assert_spec_refused("not json {", "is not valid JSON")

    def test_spec_caption_start_not_a_number_refused(self):
        self._assert_spec_refused(
            '{"in": "a.mp4", "steps": [{"op": "caption", "text": "hi", "start": "abc"}]}',
            "is not usable", "\"start\" is 'abc', not a number")

    def test_spec_step_end_not_a_number_refused(self):
        self._assert_spec_refused(
            '{"in": "a.mp4", "steps": [{"op": "caption", "text": "hi", "end": "abc"}]}',
            "is not usable", "\"end\" is 'abc', not a number")

    def test_spec_hold_at_not_a_number_refused(self):
        self._assert_spec_refused(
            '{"in": "a.mp4", "steps": [{"op": "hold", "at": "abc"}]}',
            "is not usable", "\"at\" is 'abc', not a number")

    def test_spec_hold_dur_not_a_number_refused(self):
        self._assert_spec_refused(
            '{"in": "a.mp4", "steps": [{"op": "hold", "at": 0.5, "dur": "abc"}]}',
            "is not usable", "\"dur\" is 'abc', not a number")

    def test_spec_lower_third_sub_size_not_a_number_refused(self):
        self._assert_spec_refused(
            '{"in": "a.mp4", "steps": [{"op": "lower_third", "title": "T", "sub_size": "abc"}]}',
            "is not usable", "\"sub_size\" is 'abc', not a number")

    def test_spec_montage_hold_end_not_a_number_refused(self):
        self._assert_spec_refused(
            '{"montage": ["a.mp4"], "hold_end": "abc"}',
            "is not usable", "\"hold_end\" is 'abc', not a number")

    def test_spec_segment_sub_size_not_a_number_refused(self):
        self._assert_spec_refused(
            '{"montage": [{"clip": "a.mp4", "title": "One", "sub_size": "abc"}]}',
            "is not usable", "\"sub_size\" is 'abc', not a number")

    def test_spec_segment_callout_start_not_a_number_refused(self):
        self._assert_spec_refused(
            '{"montage": [{"clip": "a.mp4", "callouts": [{"op": "callout", '
            '"box": "40,30,60,40", "text": "LOOK", "start": "abc"}]}]}',
            "is not usable", "\"start\" is 'abc', not a number")

    def test_spec_step_without_op_refused(self):
        self._assert_spec_refused(
            '{"in": "a.mp4", "steps": [{"start": 0, "end": 1}]}',
            "is not usable", 'step 0 has no "op" key')

    def test_spec_lower_third_without_title_refused(self):
        self._assert_spec_refused(
            '{"in": "a.mp4", "steps": [{"op": "lower_third", "start": 0, "end": 1}]}',
            "is not usable", '(lower_third) has no "title" key')

    def test_spec_ba_without_after_refused(self):
        self._assert_spec_refused(
            '{"in": "a.mp4", "steps": [{"op": "ba", "start": 0, "end": 1}]}',
            "is not usable", '(ba) has no "after" key')

    def test_spec_callout_without_text_refused(self):
        self._assert_spec_refused(
            '{"in": "a.mp4", "steps": [{"op": "callout", "box": "40,30,60,40"}]}',
            "is not usable", '(callout) has no "text" key')

    def test_spec_hold_without_at_refused(self):
        self._assert_spec_refused(
            '{"in": "a.mp4", "steps": [{"op": "hold", "dur": 1}]}',
            "is not usable", '(hold) has no "at" key')

    def test_spec_montage_segment_without_clip_refused(self):
        self._assert_spec_refused(
            '{"montage": [{"start": 0, "end": 1}]}',
            "is not usable", 'a montage segment has no "clip" key')

    def test_spec_montage_segment_title_not_text_refused(self):
        self._assert_spec_refused(
            '{"montage": [{"clip": "a.mp4", "title": 7}]}',
            "is not usable", '"title" is 7, not text')

    def test_spec_montage_segment_sub_not_text_refused(self):
        self._assert_spec_refused(
            '{"montage": [{"clip": "a.mp4", "title": "T", "sub": 42}]}',
            "is not usable", '"sub" is 42, not text')

    def test_spec_montage_segment_clip_not_a_path_refused(self):
        self._assert_spec_refused(
            '{"montage": [{"clip": 5}]}',
            "is not usable", '"clip" is 5, not a path')

    def test_spec_montage_segment_not_a_path_or_object_refused(self):
        self._assert_spec_refused(
            '{"montage": [5]}',
            "is not usable", "is 5, not a clip path or an object")

    def test_spec_montage_segment_trim_not_a_pair_refused(self):
        self._assert_spec_refused(
            '{"montage": [{"clip": "a.mp4", "trim": "soon"}]}',
            "is not usable", "\"trim\" is 'soon', not an [in, out] pair of numbers")

    def test_spec_montage_segment_trim_bad_entry_refused(self):
        self._assert_spec_refused(
            '{"montage": [{"clip": "a.mp4", "trim": [0, "x"]}]}',
            "is not usable", "not an [in, out] pair of numbers")

    def test_spec_montage_segment_join_unknown_refused(self):
        self._assert_spec_refused(
            '{"montage": [{"clip": "a.mp4", "join": "weld"}]}',
            "is not usable", "\"join\" is 'weld', not one of fade, cut, dip, whip")

    def test_spec_montage_segment_callouts_not_a_list_refused(self):
        self._assert_spec_refused(
            '{"montage": [{"clip": "a.mp4", "callouts": "nope"}]}',
            "is not usable", '"callouts" is not a list of objects')

    def test_spec_montage_segment_box_wrong_shape_refused(self):
        self._assert_spec_refused(
            '{"montage": [{"clip": "a.mp4", "box": 5}]}',
            "is not usable", '"box" is 5, not X,Y,W,H or a region name')

    def test_spec_montage_join_unknown_refused(self):
        self._assert_spec_refused(
            '{"montage": ["a.mp4"], "join": "weld"}',
            "is not usable", "\"join\" is 'weld', not one of fade, cut, dip, whip")

    def test_spec_montage_fade_not_a_number_refused(self):
        self._assert_spec_refused(
            '{"montage": ["a.mp4"], "fade": "lots"}',
            "is not usable", "\"fade\" is 'lots', not a number")

    def test_spec_montage_fade_zero_refused(self):
        # Round-18 audit F1: a spec fade of 0 on the default "fade"
        # seams built the same broken xfade as the CLI's --fade 0
        # and dropped every clip after the first under a PASS; the
        # load refuses it where the type is refused.
        self._assert_spec_refused(
            '{"montage": ["a.mp4", "b.mp4"], "fade": 0}',
            "is not usable", "\"fade\" is 0, not a positive number of seconds")

    def test_spec_montage_fade_negative_refused(self):
        self._assert_spec_refused(
            '{"montage": ["a.mp4", "b.mp4"], "fade": -0.5}',
            "is not usable", "\"fade\" is -0.5, not a positive number of seconds")

    def test_spec_montage_fade_zero_cut_join_still_runs(self):
        # The control beside the refusals above: with every seam
        # styled "cut" (and no end card) the fade is never spent,
        # so fade 0 is dead config, not a broken crossfade — the
        # montage runs and both clips survive whole.
        _static_clip(self.root / "s1.mp4", dur=1.5)
        _static_clip(self.root / "s2.mp4", dur=1.5)
        spec = {"montage": ["s1.mp4", "s2.mp4"], "join": "cut", "fade": 0}
        sp = self.root / "cutfade.json"
        sp.write_text(json.dumps(spec), encoding="utf-8")
        target = self.out("cutfade.mp4")
        code, text = self.clip("spec", str(sp), "--out", str(target))
        self.assertEqual(code, 0, text)
        self.assertAlmostEqual(clip.info(target)["sec"], 3.0, delta=0.2)

    def test_spec_montage_titles_not_a_list_of_text_refused(self):
        self._assert_spec_refused(
            '{"montage": ["a.mp4"], "titles": "notalist"}',
            "is not usable", "\"titles\" is 'notalist', not a list of text")

    def test_spec_montage_end_card_not_a_pair_refused(self):
        self._assert_spec_refused(
            '{"montage": ["a.mp4"], "end_card": 5}',
            "is not usable", '"end_card" is 5, not a [title, sub] pair of text')

    def test_spec_montage_title_style_unknown_refused(self):
        self._assert_spec_refused(
            '{"montage": ["a.mp4"], "title_style": "big"}',
            "is not usable", "\"title_style\" is 'big', not one of chip, lower")

    def test_spec_montage_full_shape_still_runs(self):
        # The control beside the refusals above: every montage-level
        # and segment field in its proper shape runs, including a
        # numeric-string trim (read as the numbers it names).
        _static_clip(self.root / "s1.mp4", dur=1.5)
        _static_clip(self.root / "s2.mp4", dur=1.5)
        spec = {"montage": [
                    {"clip": "s1.mp4", "title": "One", "trim": ["0", "1.0"], "join": "cut"},
                    {"clip": "s2.mp4", "title": "Two"}],
                "titles": ["One", "Two"],
                "end_card": ["Done", "thanks"],
                "join": "fade", "title_style": "chip", "fade": 0.2}
        sp = self.root / "mont_full.json"
        sp.write_text(json.dumps(spec), encoding="utf-8")
        target = self.out("mont_full.mp4")
        code, text = self.clip("spec", str(sp), "--out", str(target))
        self.assertEqual(code, 0, text)
        self.assertTrue(target.is_file())

    def test_spec_segment_callout_without_text_refused(self):
        self._assert_spec_refused(
            '{"montage": [{"clip": "a.mp4", "callouts": [{"op": "callout", '
            '"box": "40,30,60,40"}]}]}',
            "is not usable", '(callout) has no "text" key')

    def test_spec_numeric_string_fields_still_run(self):
        # The acceptance is float()'s own: a numeric string is read
        # as the number it names (the load rewrites it, since
        # clip.caption compares the raw value it is handed) — the
        # control beside the refusals above.
        spec = {"in": "a.mp4", "steps": [
            {"op": "caption", "text": "hi", "start": "0.1", "end": "1.0"}]}
        sp = self.root / "strnum.json"
        sp.write_text(json.dumps(spec), encoding="utf-8")
        target = self.out("strnum.mp4")
        code, text = self.clip("spec", str(sp), "--out", str(target))
        self.assertEqual(code, 0, text)

    def test_spec_caption_text_not_text_refused(self):
        self._assert_spec_refused(
            '{"in": "a.mp4", "steps": [{"op": "caption", "text": 123}]}',
            "is not usable", "\"text\" is 123, not text")

    def test_spec_caption_without_text_refused(self):
        # Round-13 audit F8, the spec half: a caption step with no
        # text rendered an uncaptioned re-encode under PASS.
        self._assert_spec_refused(
            '{"in": "a.mp4", "steps": [{"op": "caption"}]}',
            "is not usable", "captions nothing")
        self._assert_spec_refused(
            '{"in": "a.mp4", "steps": [{"op": "caption", "text": "  "}]}',
            "is not usable", "captions nothing")

    def test_spec_caption_reversed_range_refused(self):
        # Round-13 audit F8, the spec half: end at or before start
        # (end 0 stays the sanctioned to-the-end).
        self._assert_spec_refused(
            '{"in": "a.mp4", "steps": [{"op": "caption", "text": "hi",'
            ' "start": 0.8, "end": 0.2}]}',
            "is not usable", "can never display")

    def test_spec_lower_third_title_not_text_refused(self):
        self._assert_spec_refused(
            '{"in": "a.mp4", "steps": [{"op": "lower_third", "title": 42}]}',
            "is not usable", "\"title\" is 42, not text")

    def test_spec_lower_third_sub_not_text_refused(self):
        self._assert_spec_refused(
            '{"in": "a.mp4", "steps": [{"op": "lower_third", "title": "T", "sub": 42}]}',
            "is not usable", "\"sub\" is 42, not text")

    def test_spec_export_width_not_a_number_refused(self):
        self._assert_spec_refused(
            '{"in": "a.mp4", "steps": [{"op": "export", "width": "wide"}]}',
            "is not usable", "\"width\" is 'wide', not a number")

    def test_spec_export_negative_width_refused(self):
        # Round-12 audit F2, the spec half: a negative width passed
        # load validation and produced the same nonsense-scaled
        # video as the CLI flag did.
        self._assert_spec_refused(
            '{"in": "a.mp4", "steps": [{"op": "export", "width": -100}]}',
            "is not usable", "\"width\" is -100, not 0 or more")

    def test_spec_export_for_not_a_kind_refused(self):
        self._assert_spec_refused(
            '{"in": "a.mp4", "steps": [{"op": "export", "for": "banana"}]}',
            "is not usable", "(export) \"for\" is 'banana', not one of x, gif, portrait")

    def test_spec_export_kind_not_a_kind_refused(self):
        self._assert_spec_refused(
            '{"in": "a.mp4", "steps": [{"op": "export", "kind": "banana"}]}',
            "is not usable", "(export) \"kind\" is 'banana', not one of x, gif, portrait")

    def test_spec_export_width_numeric_string_still_runs(self):
        # The control beside the export refusals: a numeric-string
        # width is read as the number it names, and a valid kind runs.
        spec = {"in": "a.mp4", "steps": [
            {"op": "export", "for": "x", "width": "120"}]}
        sp = self.root / "expw.json"
        sp.write_text(json.dumps(spec), encoding="utf-8")
        target = self.out("expw.mp4")
        code, text = self.clip("spec", str(sp), "--out", str(target))
        self.assertEqual(code, 0, text)
        self.assertEqual(clip.info(target)["w"], 120)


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


class MoviesJsonRefusals(unittest.TestCase):
    """Malformed or mis-shaped user JSON refuses as ClipError naming
    the file, never a traceback out of region()/keys() (audit F5)."""

    def make_root(self, td: str, movies_text: str) -> Path:
        root = Path(td)
        data_dir = root / "tools" / "data"
        data_dir.mkdir(parents=True)
        (data_dir / "movies.json").write_text(movies_text, encoding="utf-8")
        return root

    def test_region_happy_path(self):
        with tempfile.TemporaryDirectory() as td:
            root = self.make_root(td, json.dumps(
                {"movies": {"a.mp4": {"regions": {"intro": [0.1, 0.2, 0.3, 0.4]}}}}))
            self.assertEqual(clip.region(root, "intro"), [0.1, 0.2, 0.3, 0.4])

    def test_region_malformed_movies_json(self):
        with tempfile.TemporaryDirectory() as td:
            root = self.make_root(td, "not json {")
            with self.assertRaises(clip.ClipError) as cm:
                clip.region(root, "intro")
            self.assertIn("is not usable", str(cm.exception))

    def test_region_movies_json_without_movies(self):
        with tempfile.TemporaryDirectory() as td:
            root = self.make_root(td, '{"films": {}}')
            with self.assertRaises(clip.ClipError) as cm:
                clip.region(root, "intro")
            self.assertIn('no "movies" object', str(cm.exception))

    def test_region_regions_not_an_object(self):
        with tempfile.TemporaryDirectory() as td:
            root = self.make_root(td, json.dumps(
                {"movies": {"a.mp4": {"regions": ["intro"]}}}))
            with self.assertRaises(clip.ClipError) as cm:
                clip.region(root, "intro")
            self.assertIn("is not usable", str(cm.exception))
            self.assertIn('"regions" is not an object', str(cm.exception))

    def test_region_value_is_an_object(self):
        with tempfile.TemporaryDirectory() as td:
            root = self.make_root(td, json.dumps(
                {"movies": {"a.mp4": {"regions": {"intro": {"x": 1}}}}}))
            with self.assertRaises(clip.ClipError) as cm:
                clip.region(root, "intro")
            self.assertIn("is not a list of numbers", str(cm.exception))

    def test_region_value_has_non_numeric_entry(self):
        with tempfile.TemporaryDirectory() as td:
            root = self.make_root(td, json.dumps(
                {"movies": {"a.mp4": {"regions": {"intro": [0.1, "x", 0.2, 0.2]}}}}))
            with self.assertRaises(clip.ClipError) as cm:
                clip.region(root, "intro")
            self.assertIn("is not a list of numbers", str(cm.exception))

    def test_keys_malformed_movies_json(self):
        with tempfile.TemporaryDirectory() as td:
            root = self.make_root(td, "not json {")
            with self.assertRaises(clip.ClipError) as cm:
                track.keys("hero", 200, 100, root, "a.mp4")
            self.assertIn("is not usable", str(cm.exception))

    def test_keys_movies_json_without_movies(self):
        with tempfile.TemporaryDirectory() as td:
            root = self.make_root(td, '{"films": {}}')
            with self.assertRaises(clip.ClipError) as cm:
                track.keys("hero", 200, 100, root, "a.mp4")
            self.assertIn('no "movies" object', str(cm.exception))

    def test_keys_malformed_frame_file(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "track.json").write_text("not json {", encoding="utf-8")
            with self.assertRaises(clip.ClipError) as cm:
                track.keys("track.json", 200, 100, base=root)
            self.assertIn("is not usable", str(cm.exception))

    def test_keys_frame_rows_missing_t_or_box(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "track.json").write_text(
                '[{"t": 0}, {"box": [1, 2, 3, 4]}]', encoding="utf-8")
            with self.assertRaises(clip.ClipError) as cm:
                track.keys("track.json", 200, 100, base=root)
            self.assertIn('"t" and "box"', str(cm.exception))

    def test_keys_frame_row_string_t_refused(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "track.json").write_text(
                '[{"t": "abc", "box": [0, 0, 10, 10]}]', encoding="utf-8")
            with self.assertRaises(clip.ClipError) as cm:
                track.keys("track.json", 200, 100, base=root)
            self.assertIn("is not usable", str(cm.exception))
            self.assertIn("is not a number", str(cm.exception))

    def test_keys_frame_row_string_box_entry_refused(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "track.json").write_text(
                '[{"t": 0, "box": [0, 0, "x", 10]}]', encoding="utf-8")
            with self.assertRaises(clip.ClipError) as cm:
                track.keys("track.json", 200, 100, base=root)
            self.assertIn("is not usable", str(cm.exception))
            self.assertIn("is not a number", str(cm.exception))

    def test_keys_frame_row_short_box_refused(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "track.json").write_text(
                '[{"t": 0, "box": [0, 0]}]', encoding="utf-8")
            with self.assertRaises(clip.ClipError) as cm:
                track.keys("track.json", 200, 100, base=root)
            self.assertIn("is not usable", str(cm.exception))
            self.assertIn("is not a [t, x, y, w, h] row", str(cm.exception))

    def test_keys_movies_track_string_t_refused(self):
        with tempfile.TemporaryDirectory() as td:
            root = self.make_root(td, json.dumps(
                {"movies": {"a.mp4": {"tracks": {"hero": [["abc", 0, 0, 10, 10]]}}}}))
            with self.assertRaises(clip.ClipError) as cm:
                track.keys("hero", 200, 100, root, "a.mp4")
            self.assertIn("is not usable", str(cm.exception))
            self.assertIn("is not a number", str(cm.exception))

    def test_keys_movies_track_not_a_list_refused(self):
        with tempfile.TemporaryDirectory() as td:
            root = self.make_root(td, json.dumps(
                {"movies": {"a.mp4": {"tracks": {"hero": {"t": 0}}}}}))
            with self.assertRaises(clip.ClipError) as cm:
                track.keys("hero", 200, 100, root, "a.mp4")
            self.assertIn("is not usable", str(cm.exception))
            self.assertIn("is not a list of rows", str(cm.exception))


@unittest.skipUnless(HAVE_FFMPEG, "ffmpeg/ffprobe not on PATH")
class TestFramesCommand(unittest.TestCase):
    """``gameright media frames`` (issue #380): a 2 s / 10 fps lavfi
    clip has exactly 20 frames, so every position's frame index and
    timestamp are known before the command runs."""

    def setUp(self):
        self._td = tempfile.TemporaryDirectory()
        self.root = Path(self._td.name)
        self.logs = self.root / "_cli-logs"
        self.vid = self.root / "vid.mp4"
        subprocess.run(
            ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
             "-f", "lavfi", "-i", "testsrc2=size=160x120:rate=10:duration=2",
             "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p",
             str(self.vid)],
            check=True, capture_output=True, text=True,
        )
        self.out = self.root / "stills"

    def tearDown(self):
        self._td.cleanup()

    def frames(self, *argv: str) -> tuple[int, str]:
        return run_cli(["media", "frames", *argv], self.logs)

    def pngs(self) -> list[str]:
        if not self.out.is_dir():
            return []
        return sorted(p.name for p in self.out.glob("*.png"))

    def test_default_head_mid_tail(self):
        code, text = self.frames(str(self.vid), "--out", str(self.out),
                                 "--root", str(self.root))
        self.assertEqual(code, 0, text)
        self.assertIn("RESULT PASS", text)
        self.assertIn("20 frames", text)
        self.assertEqual(self.pngs(),
                         ["vid-head.png", "vid-mid.png", "vid-tail.png"])
        # The manifest lines carry source, frame index, timestamp, path.
        self.assertIn(f"head: {self.vid} frame 0 at 0.000s", text)
        self.assertIn(f"mid: {self.vid} frame 10 at 1.000s", text)
        self.assertIn(f"tail: {self.vid} frame 19 at 1.900s", text)
        # The stills are the frames they claim to be: head and tail
        # differ, and mid is byte-identical to a direct extraction of
        # frame 10 through the same ffmpeg select.
        def digest(path: Path) -> str:
            return hashlib.sha256(path.read_bytes()).hexdigest()

        self.assertNotEqual(digest(self.out / "vid-head.png"),
                            digest(self.out / "vid-tail.png"))
        direct = self.root / "direct.png"
        subprocess.run(
            ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
             "-i", str(self.vid), "-vf", "select='eq(n\\,10)'",
             "-vsync", "vfr", "-frames:v", "1", str(direct)],
            check=True, capture_output=True, text=True,
        )
        self.assertEqual(digest(self.out / "vid-mid.png"), digest(direct))

    def test_default_out_folder_under_root(self):
        code, text = self.frames(str(self.vid), "--root", str(self.root))
        self.assertEqual(code, 0, text)
        landed = self.root / "_logs" / "frames"
        self.assertEqual(sorted(p.name for p in landed.glob("*.png")),
                         ["vid-head.png", "vid-mid.png", "vid-tail.png"])

    def test_named_positions(self):
        code, text = self.frames(
            str(self.vid), "--out", str(self.out), "--root", str(self.root),
            "--at", "10%", "--at", "50%", "--at", "1.0s", "--at", "f3",
        )
        self.assertEqual(code, 0, text)
        self.assertEqual(
            self.pngs(),
            ["vid-1.0s.png", "vid-10pct.png", "vid-50pct.png", "vid-f3.png"],
        )
        self.assertIn("10pct: ", text)
        self.assertIn("frame 2 at 0.200s", text)
        self.assertIn("frame 10 at 1.000s", text)
        self.assertIn("frame 3 at 0.300s", text)

    def test_missing_clip_refused(self):
        code, text = self.frames(str(self.root / "nope.mp4"),
                                 "--out", str(self.out))
        self.assertNotEqual(code, 0)
        self.assertIn("RESULT FAIL", text)
        self.assertIn("Clip not found", text)
        self.assertEqual(self.pngs(), [])

    def test_bad_positions_refused_before_any_write(self):
        # A valid spec rides along in each run: the refusal must land
        # before the head frame is written, not after it.
        for spec, needle in (
            ("bogus", "names no position"),
            ("101%", "past the end"),
            ("2.5s", "past the end"),
            ("f20", "no frame f20"),
        ):
            with self.subTest(spec=spec):
                code, text = self.frames(
                    str(self.vid), "--out", str(self.out),
                    "--at", "head", "--at", spec,
                )
                self.assertNotEqual(code, 0, text)
                self.assertIn("RESULT FAIL", text)
                self.assertIn(needle, text)
                self.assertEqual(self.pngs(), [])


class TestAudiocheckMath(unittest.TestCase):
    """The correlation engine (issue #384) against arrays whose
    alignment is known by construction — the #304 discipline: a
    checker that only agrees with itself proves nothing."""

    def test_fft_matches_naive_dft(self):
        import cmath
        import math

        data = [complex(v, 0) for v in (1, 2, 3, 4, 0, 0, 0, 0)]
        got = audiocheck_corr._fft(list(data))
        for k in range(8):
            ref = sum(data[i] * cmath.exp(-2j * math.pi * k * i / 8)
                      for i in range(8))
            self.assertAlmostEqual(got[k].real, ref.real, places=9)
            self.assertAlmostEqual(got[k].imag, ref.imag, places=9)

    def test_measure_offset_known_alignments(self):
        from array import array

        rng = random.Random(42)
        sig = array("f", [rng.uniform(-1, 1) for _ in range(40000)])
        tpl = sig[10000:15000]
        best, val = audiocheck_corr.measure_offset(sig, tpl, 10000, 3000)
        self.assertEqual((best, round(val, 4)), (10000, 1.0))
        shifted = array("f", [0.0] * 40000)
        shifted[12500:17500] = tpl
        best, val = audiocheck_corr.measure_offset(shifted, tpl, 10000, 3000)
        self.assertEqual((best, round(val, 4)), (12500, 1.0))
        other = array("f", [rng.uniform(-1, 1) for _ in range(40000)])
        _best, val = audiocheck_corr.measure_offset(other, tpl, 10000, 3000)
        self.assertLess(val, 0.3)
        # Local normalisation: a half-loud, slightly noisy copy of
        # the signal still measures at the same start.
        noisy = array("f", [0.5 * v + rng.uniform(-0.05, 0.05) for v in sig])
        best, val = audiocheck_corr.measure_offset(noisy, tpl, 10000, 3000)
        self.assertEqual(best, 10000)
        self.assertGreater(val, 0.9)


@unittest.skipUnless(HAVE_FFMPEG, "ffmpeg/ffprobe not on PATH")
class TestAudiocheckCommand(unittest.TestCase):
    """``gameright media audiocheck`` (issue #384) against delivered
    files whose audio alignment is known by construction.

    The source is built sample by sample in Python at 12000 Hz
    (a rate chosen so every named time is a whole sample): a
    quiet noise pad, a louder distinctive stretch between 3.20 s
    and 4.10 s — the template window — and a single 0.99 impulse
    at exactly 3.4500 s, inside frame 103 at 30 fps. Each
    delivered file muxes a Python-built variant of that audio
    (shifted by an exact sample count, holed, faded, replaced)
    with a testsrc2 picture; ffmpeg only muxes, so the offsets
    the command must measure are the offsets that were built.
    """

    RATE = 12000
    N = 6 * RATE
    W0, W1 = int(3.20 * RATE), int(4.10 * RATE)

    @classmethod
    def _wav(cls, path: Path, samples: list[float]) -> None:
        with wave.open(str(path), "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(cls.RATE)
            w.writeframes(b"".join(
                int(max(-1.0, min(1.0, v)) * 32767).to_bytes(
                    2, "little", signed=True)
                for v in samples))

    @classmethod
    def setUpClass(cls):
        # The fixtures are immutable and every test only reads
        # them, so they are built once for the class: the muxes
        # and the searches are the suite's slow part.
        cls._td = tempfile.TemporaryDirectory()
        cls.root = Path(cls._td.name)
        cls.logs = cls.root / "_cli-logs"
        rng = random.Random(384)
        src = [rng.uniform(-0.5, 0.5) if cls.W0 <= i < cls.W1
               else rng.uniform(-0.12, 0.12) for i in range(cls.N)]
        src[int(3.45 * cls.RATE)] = 0.99
        cls.source = cls.root / "source.wav"
        cls._wav(cls.source, src)
        variants = {
            "aligned": src,
            "plus250": [0.0] * 3000 + src[: cls.N - 3000],
            "minus180": src[2160:] + [0.0] * 2160,
            "dropout": [0.0 if int(4.55 * cls.RATE) <= i
                        < int(5.55 * cls.RATE) else v
                        for i, v in enumerate(src)],
            "fadeout": [v * (1.0 if i < 5 * cls.RATE else
                             1.0 - (i - 5 * cls.RATE) / cls.RATE)
                        for i, v in enumerate(src)],
            "crescendo": [v * (0.2 if i < 5 * cls.RATE else
                               0.2 + 0.8 * (i - 5 * cls.RATE) / cls.RATE)
                          for i, v in enumerate(src)],
        }
        other = random.Random(999)
        variants["nomatch"] = [other.uniform(-0.3, 0.3)
                               for _ in range(cls.N)]
        cls.files = {}
        for name, samples in variants.items():
            wav = cls.root / f"{name}.wav"
            cls._wav(wav, samples)
            out = cls.root / f"{name}.mkv"
            subprocess.run(
                ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
                 "-f", "lavfi", "-i",
                 "testsrc2=size=160x120:rate=30:duration=6",
                 "-i", str(wav), "-map", "0:v", "-map", "1:a",
                 "-c:v", "libx264", "-preset", "ultrafast",
                 "-pix_fmt", "yuv420p", "-c:a", "pcm_s16le",
                 "-t", "6", str(out)],
                check=True, capture_output=True, text=True)
            cls.files[name] = out

    @classmethod
    def tearDownClass(cls):
        cls._td.cleanup()

    def check(self, name: str, *extra: str) -> tuple[int, str]:
        return run_cli(
            ["media", "audiocheck", str(self.files[name]),
             str(self.source), "--window", "3.20,4.10",
             "--root", str(self.root), *extra],
            self.logs)

    @staticmethod
    def offset_ms(text: str) -> float:
        m = re.search(r"([+-]\d+\.\d+) ms", text)
        assert m, text
        return float(m.group(1))

    def test_aligned_measures_zero_and_peak_in_frame(self):
        code, text = self.check("aligned", "--peak", "3.40,3.52",
                                "--frame", "103")
        self.assertEqual(code, 0, text)
        self.assertIn("RESULT PASS", text)
        self.assertAlmostEqual(self.offset_ms(text), 0.0, delta=1.0)
        self.assertIn("NCC 1.0000", text)
        self.assertIn("peak: PASS", text)
        self.assertIn("frame 103", text)
        self.assertIn("continuity: PASS", text)

    def test_known_offsets_are_measured_as_built(self):
        for name, built in (("plus250", 250.0), ("minus180", -180.0)):
            with self.subTest(name=name):
                code, text = self.check(name, "--tolerance", "300")
                self.assertEqual(code, 0, text)
                self.assertIn("RESULT PASS", text)
                self.assertAlmostEqual(self.offset_ms(text), built,
                                       delta=1.0)
                # At the default tolerance the same measurement is
                # a FAIL — the verdict follows the numbers.
                code, text = self.check(name)
                self.assertNotEqual(code, 0, text)
                self.assertIn("offset: FAIL", text)
                self.assertAlmostEqual(self.offset_ms(text), built,
                                        delta=1.0)

    def test_shifted_peak_lands_in_the_shifted_frame(self):
        code, text = self.check("plus250", "--tolerance", "300",
                                "--peak", "3.65,3.75", "--frame", "111")
        self.assertEqual(code, 0, text)
        self.assertIn("peak: PASS", text)
        self.assertIn("frame 111", text)
        code, text = self.check("plus250", "--tolerance", "300",
                                "--peak", "3.65,3.75", "--frame", "103")
        self.assertNotEqual(code, 0, text)
        self.assertIn("peak: FAIL", text)
        self.assertIn("frame 111", text)

    def test_no_match_refuses_to_measure(self):
        code, text = self.check("nomatch")
        self.assertNotEqual(code, 0, text)
        self.assertIn("RESULT FAIL", text)
        self.assertIn("no convincing match", text)

    def test_dropout_fails_continuity_only(self):
        code, text = self.check("dropout")
        self.assertNotEqual(code, 0, text)
        self.assertIn("offset: PASS", text)
        self.assertIn("continuity: FAIL", text)
        self.assertIn("a dropout", text)
        self.assertIn("problems=1", text)

    def test_fade_verdicts(self):
        code, text = self.check("fadeout", "--fade", "5.0")
        self.assertEqual(code, 0, text)
        self.assertIn("fade: PASS", text)
        code, text = self.check("crescendo", "--fade", "5.0")
        self.assertNotEqual(code, 0, text)
        self.assertIn("fade: FAIL", text)
        self.assertIn("not falling", text)

    def test_refusals(self):
        def raw(*argv: str) -> tuple[int, str]:
            return run_cli(["media", "audiocheck", *argv], self.logs)

        aligned = str(self.files["aligned"])
        source = str(self.source)
        for argv, needle in (
            ((str(self.root / "nope.mkv"), source,
              "--window", "3.20,4.10"), "Delivered file not found"),
            ((aligned, source), "--window must be START,END"),
            ((aligned, source, "--window", "5.50,6.50"),
             "runs past the source's end"),
            ((aligned, source, "--window", "3.20,4.10",
              "--frame", "103"), "--frame needs --peak"),
            ((aligned, source, "--window", "3.20,4.10",
              "--peak", "5.50,6.50"), "runs past the end of the delivered"),
        ):
            with self.subTest(needle=needle):
                code, text = raw(*argv)
                self.assertNotEqual(code, 0, text)
                self.assertIn("RESULT FAIL", text)
                self.assertIn(needle, text)

    def test_video_only_delivered_refused(self):
        silent = self.root / "silent.mkv"
        subprocess.run(
            ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
             "-f", "lavfi", "-i", "testsrc2=size=160x120:rate=30:duration=2",
             "-c:v", "libx264", "-preset", "ultrafast",
             "-pix_fmt", "yuv420p", str(silent)],
            check=True, capture_output=True, text=True)
        code, text = run_cli(
            ["media", "audiocheck", str(silent), str(self.source),
             "--window", "3.20,4.10"], self.logs)
        self.assertNotEqual(code, 0, text)
        self.assertIn("no audio stream", text)


def _lavfi_clip(path: Path, source: str, size: str = "160x120",
                rate: int = 10, duration: float = 2) -> None:
    # lavfi attaches a source's first option with '=' and the
    # rest with ':' — "color=c=red" already carries its first.
    sep = ":" if "=" in source else "="
    subprocess.run(
        ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
         "-f", "lavfi", "-i",
         f"{source}{sep}size={size}:rate={rate}:duration={duration}",
         "-c:v", "libx264", "-preset", "ultrafast",
         "-pix_fmt", "yuv420p", str(path)],
        check=True, capture_output=True, text=True)


def _concat_copy(paths: list[Path], out: Path) -> None:
    """A stream-copy join through the concat demuxer — the join
    shape that preserves each segment's frames bit for bit, and
    (when the segments differ) the parameter change."""
    listing = out.with_suffix(".txt")
    listing.write_text(
        "".join(f"file '{p}'\n" for p in paths), encoding="utf-8")
    subprocess.run(
        ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
         "-f", "concat", "-safe", "0", "-i", str(listing),
         "-c", "copy", str(out)],
        check=True, capture_output=True, text=True)


def _mean_rgb(path: Path) -> tuple[float, float, float]:
    from PIL import Image

    with Image.open(path) as im:
        px = list(im.convert("RGB").get_flattened_data())
    n = len(px)
    return tuple(sum(p[i] for p in px) / n for i in range(3))


@unittest.skipUnless(HAVE_PIL, "Pillow not installed")
class TestSeqframesMath(unittest.TestCase):
    """The diff helpers over synthetic raw frames: identical
    frames differ by 0; a pure red frame against a pure blue
    one differs by (255 + 0 + 255) / 3 on average, 255 at
    most."""

    W, H = 160, 120

    def frame(self, rgb: tuple[int, int, int]) -> bytes:
        return bytes(rgb) * (self.W * self.H)

    def test_identical_frames(self):
        red = self.frame((255, 0, 0))
        self.assertEqual(
            seqframes.mean_abs_diff(red, red, self.W, self.H), 0.0)
        self.assertEqual(
            seqframes.max_abs_diff(red, red, self.W, self.H), 0)

    def test_red_against_blue(self):
        red, blue = self.frame((255, 0, 0)), self.frame((0, 0, 255))
        self.assertAlmostEqual(
            seqframes.mean_abs_diff(red, blue, self.W, self.H),
            170.0, places=6)
        self.assertEqual(
            seqframes.max_abs_diff(red, blue, self.W, self.H), 255)


@unittest.skipUnless(HAVE_FFMPEG and HAVE_PIL,
                     "ffmpeg/ffprobe not on PATH or Pillow missing")
class TestSeqextractCommand(unittest.TestCase):
    """``gameright media seqextract`` (issue #385) on the
    hazard-shaped fixture: a stream-copy join of a red 160x120
    segment and a blue 128x96 segment, 20 frames each. The
    mid-stream size change restarts ffmpeg's filter counters —
    measured on this fixture's shape, ``select='eq(n,5)'``
    fires twice (once per segment) and ``select='eq(n,25)'``
    never fires — so the known answers are the sequential
    ones: frame 5 is red, frame 25 is blue, the file holds
    exactly 40 frames, and there is no frame 40."""

    def setUp(self):
        self._td = tempfile.TemporaryDirectory()
        self.root = Path(self._td.name)
        self.logs = self.root / "_cli-logs"
        seg_a = self.root / "seg-a.mp4"
        seg_b = self.root / "seg-b.mp4"
        _lavfi_clip(seg_a, "color=c=red")
        _lavfi_clip(seg_b, "color=c=blue", size="128x96")
        self.seg_a = seg_a
        self.hazard = self.root / "hazard.mkv"
        _concat_copy([seg_a, seg_b], self.hazard)
        self.out = self.root / "stills"

    def tearDown(self):
        self._td.cleanup()

    def extract(self, *argv: str) -> tuple[int, str]:
        return run_cli(["media", "seqextract", *argv], self.logs)

    def pngs(self) -> list[str]:
        if not self.out.is_dir():
            return []
        return sorted(p.name for p in self.out.glob("*.png"))

    def test_hazard_frames_by_sequential_count(self):
        code, text = self.extract(
            str(self.hazard), "--at", "f5", "--at", "f25",
            "--out", str(self.out), "--root", str(self.root))
        self.assertEqual(code, 0, text)
        self.assertIn("RESULT PASS", text)
        self.assertIn("40 frames by sequential count", text)
        self.assertEqual(self.pngs(),
                         ["hazard-f25.png", "hazard-f5.png"])
        r, g, b = _mean_rgb(self.out / "hazard-f5.png")
        self.assertGreater(r, 200)
        self.assertLess(g, 60)
        self.assertLess(b, 60)
        r, g, b = _mean_rgb(self.out / "hazard-f25.png")
        self.assertLess(r, 60)
        self.assertLess(g, 60)
        self.assertGreater(b, 200)
        self.assertIn("f25: ", text)
        self.assertIn("frame 25 at 2.500s", text)

    def test_plain_clip_and_bare_indices(self):
        code, text = self.extract(
            str(self.seg_a), "--at", "0", "--at", "f19",
            "--out", str(self.out), "--root", str(self.root))
        self.assertEqual(code, 0, text)
        self.assertIn("20 frames by sequential count", text)
        self.assertEqual(self.pngs(),
                         ["seg-a-f0.png", "seg-a-f19.png"])

    def test_missing_frame_fails_with_nothing_written(self):
        code, text = self.extract(
            str(self.hazard), "--at", "f5", "--at", "f40",
            "--out", str(self.out), "--root", str(self.root))
        self.assertNotEqual(code, 0, text)
        self.assertIn("RESULT FAIL", text)
        self.assertIn("decoded 40 frames", text)
        self.assertIn("f40", text)
        self.assertEqual(self.pngs(), [])

    def test_no_position_and_bad_grammar_refused(self):
        code, text = self.extract(
            str(self.hazard), "--out", str(self.out))
        self.assertNotEqual(code, 0, text)
        self.assertIn("names no frames", text)
        code, text = self.extract(
            str(self.hazard), "--at", "bogus",
            "--out", str(self.out))
        self.assertNotEqual(code, 0, text)
        self.assertIn("names no frame", text)
        self.assertEqual(self.pngs(), [])

    def test_missing_clip_refused(self):
        code, text = self.extract(
            str(self.root / "nope.mp4"), "--at", "f0",
            "--out", str(self.out))
        self.assertNotEqual(code, 0, text)
        self.assertIn("Clip not found", text)
        self.assertEqual(self.pngs(), [])


@unittest.skipUnless(HAVE_FFMPEG and HAVE_PIL,
                     "ffmpeg/ffprobe not on PATH or Pillow missing")
class TestJoincheckCommand(unittest.TestCase):
    """``gameright media joincheck`` (issue #385) against joins
    whose truth is known by construction: three solid-colour
    segments (red, blue, green; 20 frames each at 160x120).
    The clean stream-copy join of red+blue passes every
    verdict; the same file claimed as red+green is a swapped
    segment and fails at the boundary and the exit contract;
    a crossfade join of red+blue fails the frame count and
    classifies its blend frame as neither side."""

    def setUp(self):
        self._td = tempfile.TemporaryDirectory()
        self.root = Path(self._td.name)
        self.logs = self.root / "_cli-logs"
        self.seg = {}
        for name, colour in (("a", "red"), ("b", "blue"),
                             ("c", "green")):
            path = self.root / f"seg-{name}.mp4"
            _lavfi_clip(path, f"color=c={colour}")
            self.seg[name] = path
        self.clean = self.root / "clean.mp4"
        _concat_copy([self.seg["a"], self.seg["b"]], self.clean)

    def tearDown(self):
        self._td.cleanup()

    def check(self, *argv: str) -> tuple[int, str]:
        return run_cli(["media", "joincheck", *argv], self.logs)

    def test_clean_join_passes(self):
        code, text = self.check(
            str(self.clean), str(self.seg["a"]), str(self.seg["b"]))
        self.assertEqual(code, 0, text)
        self.assertIn("RESULT PASS", text)
        self.assertIn(
            "frames: PASS — the joined file holds 40 frames; "
            "the segments hold 40 (20 + 20)", text)
        self.assertIn("frame 20: PASS", text)
        self.assertIn("exit frame: PASS", text)
        self.assertIn("max channel diff 0", text)

    def test_swapped_segment_fails(self):
        code, text = self.check(
            str(self.clean), str(self.seg["a"]), str(self.seg["c"]))
        self.assertNotEqual(code, 0, text)
        self.assertIn("RESULT FAIL", text)
        self.assertIn("frame 20: FAIL", text)
        self.assertIn("frame 21: FAIL", text)
        self.assertIn("exit frame: FAIL", text)

    def test_blend_join_fails(self):
        blend = self.root / "blend.mp4"
        code, text = run_cli(
            ["media", "clip", "join", str(self.seg["a"]),
             str(self.seg["b"]), "--fade", "0.2",
             "--out", str(blend), "--root", str(self.root)],
            self.logs)
        self.assertEqual(code, 0, text)
        code, text = self.check(
            str(blend), str(self.seg["a"]), str(self.seg["b"]))
        self.assertNotEqual(code, 0, text)
        self.assertIn("RESULT FAIL", text)
        self.assertIn(
            "frames: FAIL — the joined file holds 38 frames", text)
        self.assertIn("a blend or a foreign frame", text)

    def test_refusals(self):
        code, text = self.check(str(self.clean), str(self.seg["a"]))
        self.assertNotEqual(code, 0, text)
        self.assertIn("at least two segments", text)
        code, text = self.check(
            str(self.clean), str(self.seg["a"]),
            str(self.root / "nope.mp4"))
        self.assertNotEqual(code, 0, text)
        self.assertIn("Segment not found", text)
        code, text = self.check(
            str(self.root / "nope.mp4"), str(self.seg["a"]),
            str(self.seg["b"]))
        self.assertNotEqual(code, 0, text)
        self.assertIn("Joined file not found", text)


@unittest.skipUnless(HAVE_FFMPEG, "ffmpeg/ffprobe not on PATH")
class TestFreezescanCommand(unittest.TestCase):
    """``gameright media freezescan`` (issue #385) against a
    clip with a frozen stretch built into it: testsrc2 at
    10 fps with frame 10 looped 14 extra times by the loop
    filter, in one encode — 4.9 s holding one frozen run of
    about 1.1–1.5 s (freezedetect reports the run it can
    measure; the suite asserts the range, not a point). A
    plain moving clip is the control: no runs at all."""

    def setUp(self):
        self._td = tempfile.TemporaryDirectory()
        self.root = Path(self._td.name)
        self.logs = self.root / "_cli-logs"
        self.frozen = self.root / "frozen.mp4"
        subprocess.run(
            ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
             "-f", "lavfi", "-i",
             "testsrc2=size=160x120:rate=10:duration=3.5",
             "-vf", "loop=loop=14:size=1:start=10",
             "-c:v", "libx264", "-preset", "ultrafast",
             "-pix_fmt", "yuv420p", str(self.frozen)],
            check=True, capture_output=True, text=True)
        self.moving = self.root / "moving.mp4"
        _lavfi_clip(self.moving, "testsrc2")

    def tearDown(self):
        self._td.cleanup()

    def scan(self, *argv: str) -> tuple[int, str]:
        return run_cli(["media", "freezescan", *argv], self.logs)

    def test_freeze_statistics(self):
        code, text = self.scan(str(self.frozen))
        self.assertEqual(code, 0, text)
        self.assertIn("RESULT PASS", text)
        self.assertIn("1 freeze run(s)", text)
        m = re.search(r"worst run ([0-9.]+)s", text)
        self.assertIsNotNone(m, text)
        self.assertTrue(0.9 <= float(m.group(1)) <= 1.6, text)

    def test_moving_clip_has_no_freeze(self):
        code, text = self.scan(str(self.moving))
        self.assertEqual(code, 0, text)
        self.assertIn("0 freeze run(s)", text)
        self.assertIn("worst run 0.00s", text)

    def test_threshold_verdicts(self):
        code, text = self.scan(str(self.frozen), "--max-worst", "0.5")
        self.assertNotEqual(code, 0, text)
        self.assertIn("worst run: FAIL", text)
        code, text = self.scan(str(self.frozen), "--max-total", "5")
        self.assertEqual(code, 0, text)
        self.assertIn("frozen total: PASS", text)

    def test_missing_clip_refused(self):
        code, text = self.scan(str(self.root / "nope.mp4"))
        self.assertNotEqual(code, 0, text)
        self.assertIn("Clip not found", text)
        self.assertIn("Nothing was checked", text)


if __name__ == "__main__":
    unittest.main()
