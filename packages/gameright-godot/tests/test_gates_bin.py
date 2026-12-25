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
from gateskit import write


class GodotBinTests(unittest.TestCase):
    def test_explicit_missing_is_none(self):
        self.assertIsNone(godot_bin("/no/such/godot"))

    def test_explicit_file_wins(self):
        with tempfile.TemporaryDirectory() as td:
            exe = write(Path(td), "godot", "")
            self.assertEqual(godot_bin(str(exe)), exe)

    def test_env_var(self):
        with tempfile.TemporaryDirectory() as td:
            exe = write(Path(td), "godot", "")
            # The consolidated finder is gameright-core's deps
            # resolver (step 5): its env step applies the deps
            # check's bar — the candidate must exist *and be
            # executable* — where this module's retired copy asked
            # only is-file. The fixture binary is made executable to
            # meet the shared bar.
            exe.chmod(0o755)
            with mock.patch.dict(os.environ, {"GODOT_BIN": str(exe)}):
                self.assertEqual(godot_bin(), exe)
