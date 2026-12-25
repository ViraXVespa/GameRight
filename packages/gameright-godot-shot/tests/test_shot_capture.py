from shotkit import *  # noqa: F401,F403
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from gameright.core import cli
from gameright.godot_shot import pngimg
from gameright.godot_shot.protocol import (
    ShotConfig,
    assess_run,
    capture_argv,
    png_band,
    scan_output,
)
from shotkit import two_tone


class CapturePlumbingTests(unittest.TestCase):
    def test_argv_carries_the_protocol(self):
        argv = capture_argv(
            "/opt/godot", Path("/game"), Path("/out/p.png"),
            ShotConfig(scene="hub", seed=7, floor=2),
        )
        self.assertEqual(argv[0], "/opt/godot")
        self.assertIn("--path", argv)
        self.assertIn("--gameright-shot", argv)
        self.assertIn("--gameright-shot-scene=hub", argv)  # the name passes through verbatim
        self.assertIn("--gameright-shot-seed=7", argv)
        self.assertIn("--gameright-shot-aim=0", argv)  # aim line off unless asked

    def test_scene_flag_override_wins_and_names_pass_through(self):
        # A scenes.json entry's "flag" is the protocol flag verbatim;
        # without one, the scene name itself reaches the driver
        # unchanged — no name is mapped to another, not even to
        # "dungeon" (the retired table's fallback).
        argv = capture_argv(
            "/opt/godot", Path("/game"), Path("/out/p.png"),
            ShotConfig(scene="lobby", scene_flag="menu"),
        )
        self.assertIn("--gameright-shot-scene=menu", argv)
        argv = capture_argv(
            "/opt/godot", Path("/game"), Path("/out/p.png"),
            ShotConfig(scene="arena"),
        )
        self.assertIn("--gameright-shot-scene=arena", argv)
        argv = capture_argv(
            "/opt/godot", Path("/game"), Path("/out/p.png"),
            ShotConfig(scene="dungeon"),
        )
        self.assertIn("--gameright-shot-scene=dungeon", argv)

    def test_argv_show_defaults_hidden_and_passes_1_verbatim(self):
        # --gameright-shot-show= carries cfg.show (#231): hidden
        # unless a run asks to present the game — the request a
        # movie run needs when the host hides the game in an
        # uncontained viewport and the movie maker records the
        # root viewport instead.
        argv = capture_argv(
            "godot", Path("/game"), Path("/out/p.png"), ShotConfig(scene="hub"))
        self.assertIn("--gameright-shot-show=0", argv)
        argv = capture_argv(
            "godot", Path("/game"), Path("/out/p.png"),
            ShotConfig(scene="hub", show=1))
        self.assertIn("--gameright-shot-show=1", argv)
        self.assertNotIn("--gameright-shot-show=0", argv)

    def test_no_pixels_goes_headless(self):
        argv = capture_argv(
            "godot", Path("/game"), Path("/out/p.png"), ShotConfig(no_pixels=True)
        )
        self.assertIn("--headless", argv)
        self.assertIn("--gameright-shot-nopix=1", argv)

    def test_needs_import(self):
        from gameright.godot_shot.driver import _needs_import

        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            self.assertTrue(_needs_import(root))
            (root / ".godot" / "imported").mkdir(parents=True)
            self.assertFalse(_needs_import(root))

    def test_band_and_scan(self):
        self.assertEqual(png_band(0, 0, 0), "fail")
        self.assertEqual(png_band(100, 10, 10), "warn")
        self.assertEqual(png_band(5000, 10, 10), "good")
        shots, errors = scan_output("SHOT: ok\nSCRIPT ERROR: boom\nnoise\n")
        self.assertEqual(len(shots), 1)
        self.assertEqual(len(errors), 1)

    def test_assess_run_verdicts(self):
        with tempfile.TemporaryDirectory() as td:
            png = Path(td) / "p.png"
            # Deterministic noise, so the PNG stays over the warn band.
            import random

            px = bytearray(random.Random(7).randbytes(64 * 64 * 4))
            for i in range(3, len(px), 4):
                px[i] = 255
            pngimg.write(png, pngimg.Image(64, 64, bytes(px)))
            ok = assess_run(root=Path(td), out_png=png, returncode=0, output="SHOT: done\n")
            self.assertEqual(ok.status, "PASS")
            self.assertEqual(ok.fields["band"], "good")
            bad = assess_run(
                root=Path(td), out_png=png, returncode=0, output="SCRIPT ERROR: x\n"
            )
            self.assertEqual(bad.status, "FAIL")
            gone = assess_run(
                root=Path(td), out_png=Path(td) / "nope.png", returncode=0, output=""
            )
            self.assertEqual(gone.status, "FAIL")
            slow = assess_run(
                root=Path(td), out_png=png, returncode=None, output="", timed_out=True
            )
            self.assertEqual(slow.status, "FAIL")


class FlowRefusalTests(unittest.TestCase):
    """Round-14 audit F3: shot flow's refusals (flow not found,
    unreadable JSON, bad header/steps) came back RESULT INFO with
    exit 0, where every sibling shot refusal is FAIL + exit 1 — a
    driver could not tell "the flow ran" from "the flow never ran"
    by exit code. The refusals happen before Godot launches, so
    these tests pass the test interpreter itself as the --godot
    binary: preflight accepts the file and the binary never runs.
    """

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        (self.root / "project.godot").write_text(
            '[application]\nconfig/name="Fixture"\n', encoding="utf-8")
        self.flows = self.root / "tools" / "data" / "shot-flows"
        self.flows.mkdir(parents=True)

    def run_flow(self, name):
        stream = io.StringIO()
        code = cli.main(
            ["shot", "flow", name, "--root", str(self.root),
             "--godot", sys.executable, "--no-pixels"],
            stream=stream,
        )
        return code, stream.getvalue()

    def test_flow_not_found_fails(self):
        code, text = self.run_flow("nosuchflow")
        self.assertEqual(code, 1, text)
        self.assertIn("Shot flow not found: nosuchflow.", text)
        self.assertIn("RESULT FAIL", text)

    def test_unreadable_flow_fails(self):
        (self.flows / "bad.json").write_text("{bad json", encoding="utf-8")
        code, text = self.run_flow("bad")
        self.assertEqual(code, 1, text)
        self.assertIn("is not readable JSON.", text)
        self.assertIn("RESULT FAIL", text)

    def test_empty_steps_flow_fails(self):
        (self.flows / "empty.json").write_text('{"steps": []}', encoding="utf-8")
        code, text = self.run_flow("empty")
        self.assertEqual(code, 1, text)
        self.assertIn("Bad flow in empty.json", text)
        self.assertIn("RESULT FAIL", text)

    def test_non_list_steps_flow_fails(self):
        (self.flows / "strsteps.json").write_text(
            '{"steps": "notalist"}', encoding="utf-8")
        code, text = self.run_flow("strsteps")
        self.assertEqual(code, 1, text)
        self.assertIn("Bad flow in strsteps.json", text)
        self.assertIn("RESULT FAIL", text)

    def test_valid_flow_is_not_refused_at_load(self):
        # Control: a well-formed flow gets past every load refusal
        # and reaches the run (the header line prints). The run
        # itself then fails — the "binary" is the test interpreter,
        # not Godot — but that verdict comes from the run, not from
        # a refusal, and no refusal text appears.
        (self.flows / "ok.json").write_text(
            json.dumps({"steps": [{"op": "shot", "name": "gate"}]}),
            encoding="utf-8")
        code, text = self.run_flow("ok")
        self.assertIn("# shot flow: ok", text)
        self.assertNotIn("Bad flow", text)
        self.assertNotIn("not readable JSON", text)
        self.assertNotIn("RESULT INFO", text)


class CliDispatchTests(unittest.TestCase):
    def test_shot_commands_dispatch(self):
        with tempfile.TemporaryDirectory() as td:
            png = Path(td) / "t.png"
            pngimg.write(png, two_tone(8, 8))
            stream = io.StringIO()
            code = cli.main(["shot", "inspect", str(png)], stream=stream)
            self.assertEqual(code, 0)
            self.assertIn("RESULT PASS", stream.getvalue())
            stream = io.StringIO()
            code = cli.main(["shot", "bake-check", "--root", td], stream=stream)
            self.assertEqual(code, 0)
            self.assertIn("RESULT INFO", stream.getvalue())


if __name__ == "__main__":
    unittest.main()
