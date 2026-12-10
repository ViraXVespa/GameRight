"""Tests for shot timeline mode (issue #354): the pure half —
the timeline catalog's validation, entry resolution, the run's
command line, the verdict reasons, and the frame manifest. The
capture side (CLI dispatch over a fake Godot, and the real-Godot
end-to-end over a built stage fixture) lives in
test_timeline_stage.py."""
from __future__ import annotations

import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "gameright-core" / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "gameright-media" / "src"))

from gameright.godot_shot import pngimg, timeline_data as td


def solid(w: int, h: int, rgba=(200, 30, 30, 255)) -> pngimg.Image:
    return pngimg.Image(w, h, bytes(rgba) * (w * h))


def write_png(path: Path, image: pngimg.Image) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    pngimg.write(path, image)
    return path


class CatalogTests(unittest.TestCase):
    GOOD = {"timelines": {"seg-a": {"about": "canary", "args": ["a"], "fps": 30,
                                    "width": 1280, "height": 720, "frames": 165}}}

    def test_catalog_error_accepts_good_and_numeric_strings(self):
        self.assertEqual(td.timeline_catalog_error(self.GOOD), "")
        self.assertEqual(td.timeline_catalog_error(
            {"timelines": {"a": {"frames": "12", "fps": "30"}}}), "")

    def test_catalog_error_names_the_gaps(self):
        for data, needle in (
            ({}, 'no "timelines"'),
            ({"timelines": [1]}, '"timelines" is not an object'),
            ({"timelines": {"a": 5}}, "entry 'a' is not an object"),
            ({"timelines": {"a": {}}}, 'no "frames"'),
            ({"timelines": {"a": {"frames": 0}}}, '"frames" is 0'),
            ({"timelines": {"a": {"frames": "six"}}}, '"frames" is \'six\''),
            ({"timelines": {"a": {"frames": 3, "fps": 0}}}, '"fps" is 0'),
            ({"timelines": {"a": {"frames": 3, "args": "a"}}}, '"args" is not a list'),
            ({"timelines": {"a": {"frames": 3, "scene": 7}}}, '"scene" is not a string'),
        ):
            self.assertIn(needle, td.timeline_catalog_error(data), data)

    def test_entry_defaults_and_unknown(self):
        entry, err = td.timeline_entry(self.GOOD, "seg-a")
        self.assertEqual(err, "")
        self.assertEqual((entry["fps"], entry["frames"], entry["args"]), (30, 165, ["a"]))
        entry, err = td.timeline_entry({"timelines": {"b": {"frames": 4}}}, "b")
        self.assertEqual((entry["fps"], entry["args"], entry["scene"]), (30, [], ""))
        _entry, err = td.timeline_entry(self.GOOD, "nope")
        self.assertIn("no timeline 'nope' (have: seg-a)", err)

    def test_list_lines(self):
        lines = td.build_timeline_list(self.GOOD)
        self.assertEqual(len(lines), 1)
        self.assertIn("timeline seg-a | 165 frames @ 30 fps | args: a | canary", lines[0])

    def test_argv_shape(self):
        entry, _ = td.timeline_entry(self.GOOD, "seg-a")
        argv = td.timeline_argv("/opt/godot", Path("/game"), Path("/out/f.png"), entry)
        self.assertIn("--write-movie", argv)
        self.assertEqual(argv[argv.index("--fixed-fps") + 1], "30")
        # The stage's args go after --, and NO protocol flag is
        # emitted: a timeline stage implements no shot protocol.
        self.assertEqual(argv[argv.index("--") + 1:], ["a"])
        self.assertFalse(any(a.startswith("--gameright-shot") for a in argv))
        entry["scene"] = "res://stage.tscn"
        argv = td.timeline_argv("/opt/godot", Path("/game"), Path("/out/f.png"), entry)
        self.assertEqual(argv[argv.index("--") - 1], "res://stage.tscn")


class ReasonTests(unittest.TestCase):
    ENTRY = {"frames": 3, "fps": 30, "width": 0, "height": 0, "args": [], "scene": ""}

    def test_clean_run_has_no_reasons(self):
        self.assertEqual(td.stage_reasons("", 0, False, self.ENTRY, [0, 1, 2], (16, 16)), [])

    def test_reasons_name_each_miss(self):
        sized = dict(self.ENTRY, width=32, height=32)
        for output, rc, timed_out, entry, numbers, size, needle in (
            ("", 0, False, self.ENTRY, [0, 1], (16, 16),
             "wrote 2 frame(s); the timeline declares 3"),
            ("", 0, False, self.ENTRY, [0, 2, 3], (16, 16),
             "numbering has gaps (missing: 1"),
            ("", 3, False, self.ENTRY, [0, 1, 2], (16, 16), "exited with code 3"),
            ("", None, True, self.ENTRY, [], (0, 0), "did not finish inside the timeout"),
            ("ERROR: Failed to load res://x\n", 0, False, self.ENTRY,
             [0, 1, 2], (16, 16), "1 error line(s)"),
            ("", 0, False, sized, [0, 1, 2], (16, 16),
             "frames are 16x16; the timeline declares 32x32"),
        ):
            reasons = td.stage_reasons(output, rc, timed_out, entry, numbers, size)
            self.assertTrue(any(needle in r for r in reasons), (needle, reasons))


class ManifestTests(unittest.TestCase):
    def test_frame_facts_and_manifest(self):
        with tempfile.TemporaryDirectory() as td_:
            frames = Path(td_) / "frames"
            write_png(frames / "f00000000.png", solid(16, 16, (255, 0, 0, 255)))
            write_png(frames / "f00000001.png", solid(16, 16, (0, 0, 255, 255)))
            numbers, hashes, size = td.frame_facts(frames)
            self.assertEqual(numbers, [0, 1])
            self.assertEqual(size, (16, 16))
            self.assertEqual(hashes[0], hashlib.sha256(
                (frames / "f00000000.png").read_bytes()).hexdigest())
            entry = {"about": "x", "args": ["a"], "scene": "", "fps": 30,
                     "width": 16, "height": 16, "frames": 2}
            man = td.timeline_manifest("seg", entry, numbers, hashes, size)
            self.assertEqual(man["frames"], 2)
            self.assertEqual(man["declared"], {"frames": 2, "width": 16, "height": 16})
            self.assertEqual(man["sha256"], [hashes[0], hashes[1]])
            self.assertEqual(json.loads(json.dumps(man)), man)


if __name__ == "__main__":
    unittest.main()
