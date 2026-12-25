from gateskit import *  # noqa: F401,F403
import tempfile
import unittest
from pathlib import Path
from unittest import mock
from gameright.godot import gates as gates_mod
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
from gateskit import make_project


class WarnscanDeadRunTests(unittest.TestCase):
    """A warnscan run that dies produced no output worth scanning:
    the scan must FAIL plainly instead of reporting the silence as a
    clean project (the vacuous PASS a dead import run used to get)."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = make_project(Path(self._tmp.name))
        self.fake_exe = str(Path(__file__).resolve())

    def _scan(self, **kw):
        dead = GodotRun(1, False, 3, "", "")
        with mock.patch.object(gates_mod.runner, "_run_godot", return_value=dead):
            return warnscan(self.root, godot=self.fake_exe, timeout=10, **kw)

    def test_dead_import_run_fails_without_baseline(self):
        found = self._scan()
        self.assertEqual(found.status, "FAIL", found.lines)
        self.assertTrue(
            any("run failure: import EXIT=1" in line for line in found.lines),
            found.lines,
        )

    def test_dead_import_run_fails_even_with_a_matching_baseline(self):
        baseline = self.root / "baseline.json"
        baseline.write_text("[]", encoding="utf-8")
        found = self._scan(baseline=str(baseline))
        self.assertEqual(found.status, "FAIL", found.lines)
        self.assertEqual(found.fields["new"], 0)
