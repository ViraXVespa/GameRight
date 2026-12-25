from shotkit import *  # noqa: F401,F403
import json
import tempfile
import unittest
from pathlib import Path
from gameright.godot_shot import pngimg
from gameright.godot_shot.flows import (
    bake_stamp,
    build_bake_check,
    build_flows,
    build_gaps,
)
from shotkit import two_tone


HUB_PAIR = {
    "png": "assets/baked/hub_light.png",
    "source": "scripts/graphics/light_rt/hub_bake.gd",
    "stamp": "HUB_BAKE_STAMP",
}


GROUND_PAIR = {
    "png": "assets/baked/ground_wear.png",
    "source": "scripts/graphics/ground_shader.gd",
    "stamp": "GROUND_WEAR_STAMP",
}


class BakeCheckTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        self.img = two_tone(32, 32)
        self._write_pair(HUB_PAIR, self.img)
        self._declare([HUB_PAIR])

    def tearDown(self):
        self._tmp.cleanup()

    def _declare(self, pairs):
        path = self.root / "tools/data/bakes.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({"pairs": pairs}), encoding="utf-8")

    def _write_pair(self, pair, img, stamp=None):
        png_path = self.root / pair["png"]
        pngimg.write(png_path, img)
        src = self.root / pair["source"]
        src.parent.mkdir(parents=True, exist_ok=True)
        src.write_text(
            f'const {pair["stamp"]} := "{stamp or bake_stamp(img)}"\n',
            encoding="utf-8")

    def test_matching_stamp_passes(self):
        found = build_bake_check(self.root)
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["checked"], 1)

    def test_stale_stamp_fails(self):
        src = self.root / "scripts/graphics/light_rt/hub_bake.gd"
        src.write_text('const HUB_BAKE_STAMP := "0123456789abcdef"\n', encoding="utf-8")
        self.assertEqual(build_bake_check(self.root).status, "FAIL")

    def test_missing_png_fails_and_empty_tree_is_info(self):
        (self.root / "assets/baked/hub_light.png").unlink()
        self.assertEqual(build_bake_check(self.root).status, "FAIL")
        empty = Path(self._tmp.name) / "bare"
        empty.mkdir()
        found = build_bake_check(empty)
        self.assertEqual(found.status, "INFO")
        self.assertEqual(found.fields["checked"], 0)
        # The INFO names the declaration to make, not the demo's pairs.
        self.assertIn("tools/data/bakes.json", "\n".join(found.lines))

    def test_non_demo_pair_passes(self):
        pair = {
            "png": "assets/baked/roof_light.png",
            "source": "scripts/lighting/roof_bake.gd",
            "stamp": "ROOF_BAKE_STAMP",
        }
        self._write_pair(pair, self.img)
        self._declare([pair])
        found = build_bake_check(self.root)
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["checked"], 1)
        self.assertIn("ok   assets/baked/roof_light.png", "\n".join(found.lines))

    def test_demo_declaration_checks_both_pairs(self):
        # The demo's own declaration (its two pairs, as documented)
        # reproduces the old hardcoded behaviour: the matching pair
        # passes, the stale one fails, both are counted.
        self._write_pair(GROUND_PAIR, self.img, stamp="0123456789abcdef")
        self._declare([HUB_PAIR, GROUND_PAIR])
        found = build_bake_check(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["checked"], 2)
        text = "\n".join(found.lines)
        self.assertIn("ok   assets/baked/hub_light.png", text)
        self.assertIn("FAIL assets/baked/ground_wear.png stamp", text)

    def test_declared_pair_with_no_files_fails(self):
        # A declared pair is an assertion: both files gone is a
        # stale declaration, not a pair to skip.
        self._declare([HUB_PAIR, GROUND_PAIR])
        found = build_bake_check(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["checked"], 2)
        self.assertIn("neither", "\n".join(found.lines))

    def test_malformed_declaration_fails(self):
        path = self.root / "tools/data/bakes.json"
        path.write_bytes(b"\xff\xfe\x00\x01")
        found = build_bake_check(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertEqual(found.fields["found"], 1)
        self.assertIn("is not readable JSON", "\n".join(found.lines))
        path.write_text(json.dumps({"pairz": []}), encoding="utf-8")
        found = build_bake_check(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertIn('has no "pairs"', "\n".join(found.lines))
        path.write_text(
            json.dumps({"pairs": [{"png": "a.png", "source": "a.gd"}]}),
            encoding="utf-8")
        found = build_bake_check(self.root)
        self.assertEqual(found.status, "FAIL")
        self.assertIn('"stamp" is None', "\n".join(found.lines))

    def test_empty_pairs_declaration_passes(self):
        self._declare([])
        found = build_bake_check(self.root)
        self.assertEqual(found.status, "PASS")
        self.assertEqual(found.fields["checked"], 0)
        self.assertEqual(found.fields["found"], 1)
        self.assertIn("declares no bake pairs", "\n".join(found.lines))
