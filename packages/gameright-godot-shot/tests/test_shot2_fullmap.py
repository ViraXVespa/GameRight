from __future__ import annotations
from shot2kit import *  # noqa: F401,F403
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock
from unittest import mock
from gameright.core import cli
from gameright.godot_shot import images, imgops, parse, pngimg, protocol, record
from shot2kit import write_png


class FullmapTests(unittest.TestCase):
    def _sweep(self, td: str) -> Path:
        tiles = Path(td) / "tiles"
        (tiles / "tiles").mkdir(parents=True)

        def canvas_px(x, y):
            return (x * 8 % 256, y * 8 % 256, 128, 255)

        def tile_image(ox):
            px = bytearray()
            for y in range(16):
                for x in range(16):
                    px += bytes(canvas_px(ox + x, y))
            return pngimg.Image(16, 16, bytes(px))

        write_png(tiles / "tiles" / "t0.png", tile_image(0))
        write_png(tiles / "tiles" / "t1.png", tile_image(12))
        meta = {
            "ppu": 1, "sinp": 1, "tile_w": 16, "tile_h": 16,
            "crop_x": 4, "crop_y": 0, "w": 28, "h": 16, "x0": 0, "z0": 0,
            "cols": 2, "rows": 1,
            "tiles": [
                {"px": 0, "pz": 0, "ux": 0, "uy": 0, "r": 0, "c": 0, "file": "t0.png"},
                {"px": 12, "pz": 0, "ux": 0, "uy": 0, "r": 0, "c": 1, "file": "t1.png"},
            ],
        }
        (tiles / "sweep.json").write_text(json.dumps(meta), encoding="utf-8")
        return tiles

    def test_stitch(self):
        with tempfile.TemporaryDirectory() as td:
            tiles = self._sweep(td)
            out = Path(td) / "map.png"
            facts = record.stitch_full_map(tiles, out, 8192, keep=True)
            self.assertEqual(facts["out"], (28, 16))
            self.assertEqual(facts["tiles"], 2)
            self.assertEqual(facts["seam_bad_px"], 0)
            self.assertEqual(facts["seam_mean_diff"], 0)
            image = pngimg.read(out)
            self.assertEqual(image.pixel(20, 4), (160, 32, 128, 255))

    def test_stitch_reduces(self):
        with tempfile.TemporaryDirectory() as td:
            tiles = self._sweep(td)
            out = Path(td) / "map.png"
            facts = record.stitch_full_map(tiles, out, 10, keep=True)
            self.assertEqual(facts["reduce"], 4)
            self.assertEqual(facts["out"], (7, 4))

    def test_stitch_without_sweep_is_a_plain_error(self):
        with tempfile.TemporaryDirectory() as td:
            with self.assertRaises(ValueError):
                record.stitch_full_map(Path(td), Path(td) / "m.png", 8192, keep=True)

    def test_stitch_missing_key_is_a_plain_error(self):
        with tempfile.TemporaryDirectory() as td:
            tiles = self._sweep(td)
            meta = json.loads((tiles / "sweep.json").read_text(encoding="utf-8"))
            del meta["sinp"]
            (tiles / "sweep.json").write_text(json.dumps(meta), encoding="utf-8")
            with self.assertRaises(ValueError) as cm:
                record.stitch_full_map(tiles, Path(td) / "m.png", 8192, keep=True)
            self.assertIn("'sinp'", str(cm.exception))
            self.assertIn("stale or partial", str(cm.exception))

    def test_stitch_nonobject_sweep_is_a_plain_error(self):
        with tempfile.TemporaryDirectory() as td:
            tiles = Path(td) / "tiles"
            tiles.mkdir(parents=True)
            (tiles / "sweep.json").write_text("[1, 2]", encoding="utf-8")
            with self.assertRaises(ValueError) as cm:
                record.stitch_full_map(tiles, Path(td) / "m.png", 8192, keep=True)
            self.assertIn("not a JSON object", str(cm.exception))

    def test_stitch_tile_missing_key_is_a_plain_error(self):
        with tempfile.TemporaryDirectory() as td:
            tiles = self._sweep(td)
            meta = json.loads((tiles / "sweep.json").read_text(encoding="utf-8"))
            del meta["tiles"][0]["px"]
            (tiles / "sweep.json").write_text(json.dumps(meta), encoding="utf-8")
            with self.assertRaises(ValueError) as cm:
                record.stitch_full_map(tiles, Path(td) / "m.png", 8192, keep=True)
            self.assertIn("tile entry", str(cm.exception))


class TutorialTests(unittest.TestCase):
    def _root(self, td: str) -> Path:
        root = Path(td)
        flow = root / "tools" / "data" / "shot-flows" / "intro.json"
        flow.parent.mkdir(parents=True)
        flow.write_text(json.dumps({"steps": [
            {"op": "repeat", "steps": [{"op": "shot", "name": "gate"}]},
        ]}), encoding="utf-8")
        return root

    def test_problems_clean_manifest(self):
        with tempfile.TemporaryDirectory() as td:
            root = self._root(td)
            data = {"dest": "assets/ui/tutorial",
                    "topics": {"gate": {"flow": "intro", "shot": "gate"}}}
            self.assertEqual(record.tutorial_problems(root, data), [])

    def test_problems_flag_bad_topics(self):
        with tempfile.TemporaryDirectory() as td:
            root = self._root(td)
            data = {"dest": "assets/ui/tutorial", "topics": {
                "Gate": {"flow": "intro", "shot": "gate"},
                "lost": {"flow": "intro", "shot": "nope"},
                "gone": {"flow": "nope", "shot": "gate"},
            }}
            problems = record.tutorial_problems(root, data)
            self.assertEqual(len(problems), 3)

    def test_problems_flag_bad_flow_header(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            flow = root / "tools" / "data" / "shot-flows" / "intro.json"
            flow.parent.mkdir(parents=True)
            flow.write_text(json.dumps({"seed": "first", "steps": [
                {"op": "shot", "name": "gate"}]}), encoding="utf-8")
            data = {"dest": "assets/ui/tutorial",
                    "topics": {"gate": {"flow": "intro", "shot": "gate"}}}
            problems = record.tutorial_problems(root, data)
            self.assertEqual(len(problems), 1)
            self.assertIn('"seed"', problems[0])
            self.assertIn("not a whole number", problems[0])

    def test_run_refuses_a_bad_header_at_the_run_load(self):
        # tutorial_problems validated the flow file IT read; the
        # run loop coerces the header from its own load, so a
        # header that is bad in THAT load refuses in plain words
        # instead of dying inside _cfg_from_flow's bare int()
        # (the GR-04 sweep's _cfg_from_flow finding). The flaky
        # load below stands in for the file the run loop reads.
        with tempfile.TemporaryDirectory() as td:
            root = self._root(td)
            (root / "project.godot").write_text(
                "; fake project\n", encoding="utf-8")
            manifest = root / "tools" / "data" / "tutorial_shots.json"
            manifest.write_text(json.dumps(
                {"dest": "assets/ui/tutorial",
                 "topics": {"gate": {"flow": "intro", "shot": "gate"}}}),
                encoding="utf-8")
            fake = root / "fake-godot.py"
            fake.write_text("#!/usr/bin/env python3\nimport sys\nsys.exit(0)\n",
                            encoding="utf-8")
            fake.chmod(0o755)
            real_load = record.load_flow
            loads = []

            def flaky_load(path):
                loads.append(path)
                if len(loads) > 1:
                    return {"seed": "first",
                            "steps": [{"op": "shot", "name": "gate"}]}
                return real_load(path)

            stream = io.StringIO()
            with mock.patch("gameright.godot_shot.record.tutorial.load_flow", side_effect=flaky_load):
                code = cli.main(
                    ["shot", "tutorial", "--root", td, "--run",
                     "--godot", str(fake)], stream=stream)
            out = stream.getvalue()
            self.assertEqual(code, 1, out)
            self.assertIn("flow intro header", out)
            self.assertIn("\"seed\" is 'first', not a whole number", out)
