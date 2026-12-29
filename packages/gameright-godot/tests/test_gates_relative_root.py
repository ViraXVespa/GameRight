from gateskit import *  # noqa: F401,F403
import io
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock
from gameright.core import cli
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
from gateskit import GODOT, MAIN_GD, MAIN_TSCN, make_project, write


@unittest.skipUnless(GODOT, "no Godot binary on this machine")
class RelativeRootTests(unittest.TestCase):
    """The gates run Godot with cwd=root AND --path str(root): a
    relative root was applied twice (proj1/proj1), so import, gd-load
    and build FAILed a healthy project while warnscan vacuously
    PASSed the dead run. A relative root must behave identically to
    the same root given absolutely."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.parent = Path(self._tmp.name)
        self.project = make_project(self.parent / "proj1", main=True)
        write(self.project, "main.gd", MAIN_GD)
        write(self.project, "main.tscn", MAIN_TSCN)
        self._cwd = os.getcwd()
        os.chdir(self.parent)
        self.addCleanup(os.chdir, self._cwd)
        self.rel = Path("proj1")

    def test_import_relative_root_passes_like_absolute(self):
        found = godot_import(self.rel, timeout=120)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["clean"], "true")

    def test_gd_load_relative_root_passes(self):
        # The judged work is the load. gd_load's import-first leg on
        # an unimported project is precondition machinery whose run
        # the gate itself discards unread, and on this fixture's
        # shape (scripts and a scene, no imported resources) the
        # load's verdict is identical imported or not — so the
        # fixture stands imported by construction (the .godot/imported
        # dir the gate checks for) and this test pays no editor
        # import it does not judge. The leg itself is judged at the
        # seam in the next test.
        (self.project / ".godot" / "imported").mkdir(parents=True)
        found = gd_load(self.rel, all_files=True, timeout=120)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["failed"], 0)
        self.assertFalse(
            any("importing the project first" in line for line in found.lines),
            found.lines,
        )

    def test_gd_load_import_first_leg_carries_the_resolved_root(self):
        # The import-first leg, judged at the _run_godot seam: on an
        # unimported project gd_load imports first, then loads, and
        # both runs carry the resolved root — as cwd and as --path —
        # never the relative spelling doubled against itself. The
        # fake's load run answers the loader's listing with ok lines,
        # so the gate's verdict is composed from the fake's output.
        calls = []

        def fake_run(exe, root, argv, timeout):
            calls.append((Path(root), list(argv)))
            if "--editor" in argv:
                return GodotRun(0, False, 1, "", "")
            listing = Path(argv[argv.index("--") + 1])
            out = "".join(
                f"GDLOAD ok {line}\n"
                for line in listing.read_text(encoding="utf-8").splitlines()
                if line.strip()
            )
            return GodotRun(0, False, 1, out, "")

        with mock.patch.object(gates_mod.runner, "_run_godot", fake_run):
            found = gd_load(self.rel, all_files=True, timeout=120)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["failed"], 0)
        self.assertTrue(
            any("importing the project first" in line for line in found.lines),
            found.lines,
        )
        self.assertEqual(len(calls), 2)
        self.assertIn("--editor", calls[0][1])
        self.assertIn("--import", calls[0][1])
        resolved = self.project.resolve()
        for root, argv in calls:
            self.assertEqual(root, resolved)
            self.assertEqual(argv[argv.index("--path") + 1], str(resolved))

    def test_build_relative_root_passes(self):
        # The audit's fixture shape — scripts under scripts/, no
        # autoload — so every build step can pass on the merits (the
        # make_project fixture's root-level scripts are script-cap
        # strays by layout, whatever the root's spelling).
        bare = self.parent / "proj2"
        write(bare, "project.godot",
              'config_version=5\n[application]\nconfig/name="t"\n')
        write(bare, "scripts/main.gd",
              "extends Node\n\nfunc _ready() -> void:\n\tpass\n")
        write(bare, "scripts/player.gd",
              "extends Node2D\n\nvar speed: float = 3.0\n")
        found = build_gate(Path("proj2"), timeout=120)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(found.fields["failed"], 0)

    def test_warnscan_relative_root_passes(self):
        found = warnscan(self.rel, timeout=120)
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertFalse(any("run failure" in line for line in found.lines))

    def test_smoke_relative_root_passes(self):
        found = smokes(self.rel, phases=[1], timeout=120)
        self.assertEqual(found.status, "PASS", found.lines)

    def test_smoke_invocation_carries_the_resolved_root(self):
        # The constructed-invocation half of the smoke fix: the phase
        # run's cwd and its --path argument are the resolved root,
        # never the relative spelling doubled against itself.
        captured = {}

        def fake_run(argv, **kwargs):
            captured["argv"] = argv
            captured["kwargs"] = kwargs
            return mock.Mock(returncode=0, stdout="", stderr="")

        with mock.patch.object(gates_mod.subprocess, "run", fake_run):
            found = smokes(self.rel, phases=[1], timeout=120)
        self.assertEqual(found.status, "PASS", found.lines)
        resolved = str(self.project.resolve())
        argv = captured["argv"]
        self.assertEqual(argv[argv.index("--path") + 1], resolved)
        self.assertEqual(str(captured["kwargs"]["cwd"]), resolved)

    def test_cli_import_relative_root_passes(self):
        stream = io.StringIO()
        rc = cli.main(
            ["prove", "import", "--root", "proj1"],
            stream=stream,
            log_root=self.parent / "_logs",
        )
        self.assertEqual(rc, 0, stream.getvalue())
        self.assertIn("RESULT PASS", stream.getvalue())
