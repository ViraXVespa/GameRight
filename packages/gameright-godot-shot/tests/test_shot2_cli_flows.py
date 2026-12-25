from __future__ import annotations
from shot2kit import *  # noqa: F401,F403
import json
import sys
import tempfile
import unittest
from pathlib import Path
from fakebin import executable_form
from gameright.godot_shot import images, imgops, parse, pngimg, protocol, record
import test_shot2_gaps as _test_shot2_gaps  # noqa: E402
import test_shot2_movie as _test_shot2_movie  # noqa: E402
import test_shot2_textsize as _test_shot2_textsize  # noqa: E402
import test_shot2_fullmap as _test_shot2_fullmap  # noqa: E402
from shot2kit import _RunCliMixin, solid, write_png

from shot2kit import CliDispatch2Case  # noqa: E402


class CliFlowRecordTests(CliDispatch2Case):

    def test_gaps_binary_states_file_fails_as_unreadable(self):
        # Round-13 audit F12: a binary states.json reported
        # found=0, as if absent. It is present but unreadable.
        with tempfile.TemporaryDirectory() as td:
            cfg = Path(td) / "tools" / "data" / "shot-flows" / "states.json"
            cfg.parent.mkdir(parents=True)
            cfg.write_bytes(b"\xff\xfe\x00\x01")
            code, out = self.run_cli(["shot", "gaps", "--root", td])
            self.assertEqual(code, 1)
            self.assertIn("is not readable JSON", out)
            self.assertIn("RESULT FAIL found=1 unreadable=1 problems=1", out)

    def test_tutorial_check_dispatch(self):
        with tempfile.TemporaryDirectory() as td:
            root = _test_shot2_fullmap.TutorialTests()._root(td)
            manifest = root / "tools" / "data" / "tutorial_shots.json"
            manifest.write_text(json.dumps(
                {"dest": "assets/ui/tutorial",
                 "topics": {"gate": {"flow": "intro", "shot": "gate"}}}), encoding="utf-8")
            code, out = self.run_cli(["shot", "tutorial", "--root", td])
            self.assertEqual(code, 0)
            self.assertIn("RESULT PASS", out)

    def test_flow_bad_header_refused(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "project.godot").write_text(
                "; fake project\n", encoding="utf-8")
            flow = root / "tools" / "data" / "shot-flows" / "badflow.json"
            flow.parent.mkdir(parents=True)
            flow.write_text(json.dumps(
                {"name": "badflow", "width": "720p",
                 "steps": [{"op": "shot", "name": "s1"}]}), encoding="utf-8")
            code, out = self.run_cli(
                ["shot", "flow", "badflow", "--root", td,
                 "--godot", sys.executable])
            # Round-14 audit F3: this asserted exit 0 / RESULT INFO
            # when the refusal was all that was pinned; the refusal
            # shape is now FAIL + exit 1, like every sibling shot
            # refusal, so a driver can tell "the flow never ran".
            self.assertEqual(code, 1)
            self.assertNotIn("Traceback", out)
            self.assertIn("Bad flow in badflow.json", out)
            self.assertIn("\"width\" is '720p', not a whole number", out)
            self.assertIn("RESULT FAIL found=0", out)

    def test_flow_unrunnable_steps_refused_before_launch(self):
        # Round-11 audit F4: a flow with no steps (or a steps value
        # that is not a list of step objects) launched Godot and
        # burned the whole per-flow timeout before failing. The
        # runner must refuse at load — observable here as the plain
        # refusal and no run ever starting (no _logs run folder).
        for payload, needle in (
            ({"name": "badflow", "steps": []}, '"steps" is an empty list'),
            ({"name": "badflow", "steps": "notalist"},
             "\"steps\" is 'notalist', not a list of steps"),
            ({"name": "badflow"}, '"steps" is missing'),
            ({"name": "badflow", "steps": [42]},
             "step 0 is 42, not a step object"),
        ):
            with tempfile.TemporaryDirectory() as td:
                root = Path(td)
                (root / "project.godot").write_text(
                    "; fake project\n", encoding="utf-8")
                flow = root / "tools" / "data" / "shot-flows" / "badflow.json"
                flow.parent.mkdir(parents=True)
                flow.write_text(json.dumps(payload), encoding="utf-8")
                code, out = self.run_cli(
                    ["shot", "flow", "badflow", "--root", td,
                     "--godot", sys.executable])
                # Round-14 audit F3: the verdict shape is FAIL +
                # exit 1 now (was INFO + exit 0); the round-11
                # point stands — the refusal is at load and no run
                # ever starts.
                self.assertEqual(code, 1, payload)
                self.assertNotIn("Traceback", out)
                self.assertIn("Bad flow in badflow.json", out)
                self.assertIn(needle, out, payload)
                self.assertIn("RESULT FAIL found=0", out)
                self.assertFalse((root / "_logs").exists(), payload)
