"""Tests for ``gameright media composite`` (issue #387): the panel
composition pipeline ported from the Video A novel build. The
fixtures make the verdicts known before the command runs: a
faithful build PASSes its own re-check; a missing subject, a
shifted subject, a prop painted onto the plate and a swapped
plate each FAIL it. Sizes are checked against the DD records the
fixtures carry, never against the frame.
"""
from __future__ import annotations

import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "gameright-core" / "src"))

from gameright.core import cli  # noqa: E402

try:
    from PIL import Image, ImageDraw

    HAVE_PIL = True
except ImportError:
    HAVE_PIL = False


def run_cli(argv: list[str], log_root: Path) -> tuple[int, str]:
    stream = io.StringIO()
    return cli.main(argv, stream=stream, log_root=log_root), stream.getvalue()


@unittest.skipUnless(HAVE_PIL, "Pillow not installed")
class TestCompositeCommand(unittest.TestCase):
    def setUp(self):
        self._td = tempfile.TemporaryDirectory()
        self.root = Path(self._td.name)
        self.logs = self.root / "_cli-logs"
        plate = Image.new("RGB", (240, 160))
        d = ImageDraw.Draw(plate)
        d.rectangle((0, 0, 240, 100), fill=(150, 190, 230))
        d.rectangle((0, 100, 240, 160), fill=(190, 170, 130))
        d.rectangle((200, 0, 214, 100), fill=(240, 240, 240))
        plate.save(self.root / "plate.png")
        hero = Image.new("RGB", (120, 90), (0, 200, 0))
        d = ImageDraw.Draw(hero)
        d.rectangle((30, 20, 90, 65), fill=(200, 40, 40))
        d.rectangle((52, 30, 68, 45), fill=(250, 220, 60))
        hero.save(self.root / "hero.png")
        walker = Image.new("RGBA", (50, 80), (0, 0, 0, 0))
        ImageDraw.Draw(walker).rectangle((10, 5, 40, 75), fill=(40, 60, 200, 255))
        walker.save(self.root / "walker.png")
        for name, scale in (("hero", 2), ("walker", "exempt")):
            (self.root / f"{name}.json").write_text(json.dumps(
                {"id": name, "schema": "dd.export/1", "draw_scale": scale}))
        self.spec = {"plate": "plate.png", "out": "panel", "layers": [
            {"id": "hero", "image": "hero.png", "record": "hero.json", "x": 20, "ground": 150},
            {"id": "walker", "image": "walker.png", "record": "walker.json", "height": 100, "x": 150, "ground": 155}]}
        self.write_spec(self.spec)

    def tearDown(self):
        self._td.cleanup()

    def write_spec(self, spec: dict, name: str = "spec.json"):
        (self.root / name).write_text(json.dumps(spec))
        return name

    def composite(self, *argv: str) -> tuple[int, str]:
        return run_cli(["media", "composite", *argv,
                        "--root", str(self.root)], self.logs)

    def build(self, name: str = "spec.json") -> tuple[int, str]:
        return self.composite(str(self.root / name))

    def test_build_from_records_passes_its_own_check(self):
        code, out = self.build()
        self.assertEqual(code, 0, out)
        self.assertIn("RESULT PASS", out)
        for name in ("panel-flat.png", "panel.png", "panel-masks.png", "panel.composite.json"):
            self.assertTrue((self.root / name).is_file(), name)
        record = json.loads((self.root / "panel.composite.json").read_text())
        hero, walker = record["layers"]
        self.assertEqual(hero["size_source"], "record")
        self.assertEqual(walker["size_source"], "spec (record exempt)")
        self.assertEqual(walker["height"], 100)
        # record size, measured independently: the hero plate's
        # non-green pixels stand 46px; draw_scale 2 stages 92,
        # within the key's blur halo.
        img = Image.open(self.root / "hero.png").convert("RGB")
        rows = [y for y in range(img.height) for x in range(img.width)
                if not (lambda p: p[1] - p[0] > 20 and p[1] - p[2] > 20)(
                    img.getpixel((x, y)))]
        self.assertEqual(max(rows) - min(rows) + 1, 46)
        self.assertLessEqual(abs(hero["height"] - 92), 10)
        # the shadow lands on the plate: inside the hero's sheared
        # silhouette, outside the subject — darkened; sky untouched.
        flat = Image.open(self.root / "panel-flat.png").convert("RGB")
        plate = Image.open(self.root / "plate.png").convert("RGB")
        self.assertLess(flat.getpixel((12, 140))[0],
                        plate.getpixel((12, 140))[0] - 15)
        self.assertEqual(flat.getpixel((230, 20)), plate.getpixel((230, 20)))

    def test_verify_standalone_passes_the_faithful_frame(self):
        code, out = self.build()
        self.assertEqual(code, 0, out)
        before = sorted(p.name for p in self.root.iterdir())
        code, out = self.composite(str(self.root / "panel.composite.json"), "--verify", str(self.root / "panel.png"))
        self.assertEqual(code, 0, out)
        self.assertIn("RESULT PASS", out)
        self.assertEqual(before, sorted(p.name for p in self.root.iterdir()))

    def test_the_recheck_catches_unfaithful_frames(self):
        code, out = self.build()
        self.assertEqual(code, 0, out)
        record = str(self.root / "panel.composite.json")
        # missing: a sound one-subject build, the two-subject record.
        spec = json.loads(json.dumps(self.spec))
        spec["layers"] = spec["layers"][1:]
        spec["out"] = "missing"
        code, out = self.build(self.write_spec(spec, "spec-missing.json"))
        self.assertEqual(code, 0, out)
        code, out = self.composite(record, "--verify", str(self.root / "missing.png"))
        self.assertNotEqual(code, 0, out)
        self.assertIn("layer hero: FAIL", out)
        self.assertIn("coverage", out)
        # shifted: the hero 35px to the right.
        spec = json.loads(json.dumps(self.spec))
        spec["layers"][0]["x"] = 55
        spec["out"] = "shifted"
        self.build(self.write_spec(spec, "spec-shifted.json"))
        code, out = self.composite(record, "--verify", str(self.root / "shifted.png"))
        self.assertNotEqual(code, 0, out)
        self.assertIn("layer hero: FAIL", out)
        # tampered: a prop painted onto the plate.
        frame = Image.open(self.root / "panel.png").convert("RGB")
        ImageDraw.Draw(frame).rectangle((205, 10, 232, 40), fill=(255, 0, 255))
        frame.save(self.root / "tampered.png")
        code, out = self.composite(record, "--verify", str(self.root / "tampered.png"))
        self.assertNotEqual(code, 0, out)
        self.assertIn("plate outside the subjects: FAIL", out)
        # swapped: the plate replaced after the build.
        Image.new("RGB", (240, 160), (1, 2, 3)).save(self.root / "plate.png")
        code, out = self.composite(record, "--verify", str(self.root / "panel.png"))
        self.assertNotEqual(code, 0, out)
        self.assertIn("not the plate of record", out)

    def test_polish_build_transfers_light_only_and_passes(self):
        code, _ = self.build()
        self.assertEqual(code, 0)
        flat = Image.open(self.root / "panel-flat.png").convert("RGB")
        grad = Image.linear_gradient("L").resize(flat.size)
        polish = Image.composite(Image.new("RGB", flat.size, (255, 255, 255)),
                                 flat, grad.point(lambda v: v // 6))
        polish.save(self.root / "polished.png")
        spec = json.loads(json.dumps(self.spec))
        spec.update(polish="polished.png", out="panelpol")
        code, out = self.build(self.write_spec(spec, "spec-polish.json"))
        self.assertEqual(code, 0, out)
        self.assertIn("shade transfer over the flat", out)
        self.assertIn("RESULT PASS", out)
        final = Image.open(self.root / "panelpol.png").convert("RGB")
        self.assertNotEqual(final.getpixel((120, 30)), flat.getpixel((120, 30)))

    def test_crop_and_scale_frame_the_canvas(self):
        spec = json.loads(json.dumps(self.spec))
        spec.update(crop=[0.25, 0.0, 0.75, 1.0], scale=2, out="crop")
        spec["layers"][0].update(x=20, ground=300)
        spec["layers"][1].update(x=100, ground=310)
        code, out = self.build(self.write_spec(spec, "spec-crop.json"))
        self.assertEqual(code, 0, out)
        record = json.loads((self.root / "crop.composite.json").read_text())
        self.assertEqual(record["canvas"], [240, 320])

    def refusals(self, spec: dict, needle: str):
        code, out = self.build(self.write_spec(spec, "spec-bad.json"))
        self.assertNotEqual(code, 0, out)
        self.assertIn("RESULT FAIL", out)
        self.assertIn(needle, out)
        self.assertFalse((self.root / "panel-flat.png").exists())

    def test_refusals(self):
        cases = [
            (lambda s: s["layers"][0].update(height=90),
             "one source for a size, never both"),
            (lambda s: s["layers"][1].pop("height"),
             "declares the scale exemption"),
            (lambda s: s["layers"][0].pop("record"),
             "never off the frame it lands in"),
            (lambda s: s.update(plate="nope.png"), "master plate not found"),
            (lambda s: s.update(bogus=1), "unknown key 'bogus'"),
            (lambda s: s["layers"][0].update(x=900),
             "wholly outside the canvas"),
        ]
        for mutate, needle in cases:
            with self.subTest(needle=needle):
                spec = json.loads(json.dumps(self.spec))
                mutate(spec)
                self.refusals(spec, needle)

    def test_refusal_layer_keyed_to_nothing(self):
        Image.new("RGB", (40, 40), (0, 200, 0)).save(self.root / "green.png")
        spec = json.loads(json.dumps(self.spec))
        spec["layers"] = [{"id": "ghost", "image": "green.png",
                           "height": 30, "x": 10, "ground": 100}]
        self.refusals(spec, "keyed to nothing")


if __name__ == "__main__":
    unittest.main()
