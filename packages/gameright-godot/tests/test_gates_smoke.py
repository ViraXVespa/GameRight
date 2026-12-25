from gateskit import *  # noqa: F401,F403
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock
from gameright.godot.gates import (
    GodotRun,
    _baseline_rows,
    _smoke_argv,
    _smoke_fatal,
    build_gate,
    gd_load,
    godot_bin,
    godot_import,
    parse_warn_log,
    smoke_fatal_lines,
    smoke_flag_pattern,
    smoke_phases_for,
    smokes,
    warnscan,
)


class SmokeLogicTests(unittest.TestCase):
    # The demo bot_smokes selftest's own red/green line sets.
    RED = [
        "SCRIPT ERROR: x",
        "P5: extract_ok=false",
        "P5: campfire hp 1->2 ok=false",
        "P3: genF2 ok=false gate=true",
        "P6: bleed_chip closed=true leak=false fresh_ok=false",
    ]
    GREEN = [
        "P5: extract_ok=true",
        "P5: prompt_no_a=false",
        "SHOT: ok=false err=host_gone",
        "P6: leak=false",
    ]

    def test_fatal_classification(self):
        self.assertTrue(all(_smoke_fatal(line) for line in self.RED))
        self.assertFalse(any(_smoke_fatal(line) for line in self.GREEN))

    def test_fatal_lines_carry_at(self):
        text = "SCRIPT ERROR: boom\n   at: f (res://a.gd:3)\nP5: x_ok=false"
        self.assertEqual(
            smoke_fatal_lines(text),
            ["  SCRIPT ERROR: boom", "    at: f (res://a.gd:3)", "  P5: x_ok=false"],
        )

    def test_phases_for_job_wins_over_door(self):
        routes = {"smokes": {"default": "1", "ui": "7", "ui.pause": "5,6"}}
        self.assertEqual(smoke_phases_for(routes, job="ui.pause"), [5, 6])
        self.assertEqual(smoke_phases_for(routes, door="ui"), [7])
        self.assertEqual(smoke_phases_for(routes), [1])
        self.assertEqual(smoke_phases_for({}, door="ui"), [1])

    def test_flag_pattern_default_and_declared(self):
        # Undeclared is the original WDB spelling; a declared
        # pattern is the tree's own. A non-string declaration is
        # not a pattern (smokes() refuses it before running).
        default = "--wdb-phase{phase}-smoke"
        self.assertEqual(smoke_flag_pattern({}), default)
        self.assertEqual(smoke_flag_pattern({"smokes": {"default": "1"}}), default)
        self.assertEqual(smoke_flag_pattern({"smoke_flag": {"a": "b"}}), default)
        self.assertEqual(
            smoke_flag_pattern({"smoke_flag": "--acme-phase{phase}-check"}),
            "--acme-phase{phase}-check",
        )

    def test_smoke_argv_carries_the_flag_in_both_modes(self):
        exe, root = Path("/godot"), Path("/proj")
        for mode in ("headless", "display"):
            with mock.patch.dict(os.environ, {"DISPLAY": ":0"}):
                argv, _ = _smoke_argv(exe, root, 3, mode, "--wdb-phase3-smoke")
                self.assertEqual(argv[-1], "--wdb-phase3-smoke")
                argv, _ = _smoke_argv(exe, root, 3, mode, "--acme-phase3-check")
                self.assertEqual(argv[-1], "--acme-phase3-check")


class NegativeTimeoutTests(unittest.TestCase):
    """Round-14 audit F1 sweep: a negative --timeout was accepted
    and expired instantly, so a gate reported a timeout that never
    happened. Every gate refuses it plainly, before Godot is even
    looked for; a sane timeout is the control (it reaches the
    ordinary missing-project degradation instead)."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)

    def test_every_gate_refuses_a_negative_timeout(self):
        for gate in (gd_load, godot_import, warnscan, smokes, build_gate):
            found = gate(self.root, timeout=-1)
            self.assertEqual(found.status, "FAIL", (gate.__name__, found.lines))
            self.assertEqual(found.fields["error"], "negative-timeout")
            self.assertIn("--timeout must be 0 or more", found.lines[0])

    def test_sane_timeout_is_not_the_refusal(self):
        found = gd_load(self.root, timeout=10)
        self.assertNotEqual(found.fields.get("error"), "negative-timeout")
