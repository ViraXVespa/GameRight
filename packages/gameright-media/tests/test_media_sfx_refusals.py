from __future__ import annotations
from mediakit import *  # noqa: F401,F403
from mediakit import SfxCommandCase  # noqa: E402
import json
import tempfile
import unittest
from pathlib import Path
from gameright.media import audiocheck_corr, clip, compose, promo, seqframes, sfx, track  # noqa: E402
from mediakit import SPEC, run_cli


class TestSfxCommand(SfxCommandCase):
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
