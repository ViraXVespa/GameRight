from shipkit import *  # noqa: F401,F403
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from gameright.godot.ship import (
    _version_label,
    build_mips,
    build_ship_check,
    parse_preset_details,
    parse_presets,
    publish_notes,
    run_export,
    run_export_content,
    run_export_itch,
    stamp_export,
)
from shipkit import TreeCase
from test_ship_export import make_project


FAKE_GODOT_BLOCKING = """#!/usr/bin/env python3
import sys, time
from pathlib import Path

args = sys.argv[1:]
if "--import" in args:
    sys.exit(0)
if "--export-release" in args or "--export-debug" in args:
    Path(MARKER).write_text("started", encoding="utf-8")
    time.sleep(60)
    sys.exit(0)
sys.exit(3)
"""


FAKE_GODOT_DELETE_SIDECAR = """#!/usr/bin/env python3
import sys
from pathlib import Path

args = sys.argv[1:]
root = Path(args[args.index("--path") + 1])
if "--import" in args:
    (root / "assets" / "sprites" / "x.png.import").unlink()
    sys.exit(0)
if "--export-release" in args or "--export-debug" in args:
    target = Path(args[-1])
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text("<html><head></head><body></body></html>", encoding="utf-8")
    (target.parent / "index.pck").write_bytes(b"pck")
    sys.exit(0)
sys.exit(3)
"""


FAKE_GODOT_DELETE_PROJECT = """#!/usr/bin/env python3
import sys
from pathlib import Path

args = sys.argv[1:]
root = Path(args[args.index("--path") + 1])
if "--import" in args:
    sys.exit(0)
if "--export-release" in args or "--export-debug" in args:
    (root / "project.godot").unlink()
    target = Path(args[-1])
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text("<html><head></head><body></body></html>", encoding="utf-8")
    (target.parent / "index.pck").write_bytes(b"pck")
    sys.exit(0)
sys.exit(3)
"""


_EXPORT_DRIVER = """
import sys
from pathlib import Path

sys.path.insert(0, sys.argv[4])
sys.path.insert(0, sys.argv[5])
from gameright.godot.ship import run_export

found = run_export(Path(sys.argv[1]), Path(sys.argv[2]), godot=sys.argv[3])
print(found.status)
"""


class ExportAtomicityTests(TreeCase):
    """Issue #302: the export is failure-atomic. Its steps write in
    a scratch copy of the tree, so a failed or killed export leaves
    the user's tree byte-unchanged — the guarantee the old
    snapshot-and-restore discipline could not keep (a hard kill
    outran the restore, a sidecar deleted mid-flight was never
    restored, and the restore itself could raise)."""

    def _harness(self) -> Path:
        harness = Path(tempfile.mkdtemp(prefix="export-atomicity-"))
        self.addCleanup(shutil.rmtree, harness, ignore_errors=True)
        return harness

    def _tree_bytes(self) -> dict[str, bytes]:
        return {
            path.relative_to(self.root).as_posix(): path.read_bytes()
            for path in sorted(self.root.rglob("*"))
            if path.is_file()
        }

    def test_sidecar_deleted_mid_flight_leaves_tree_unchanged(self):
        exe = make_project(self.root, FAKE_GODOT_DELETE_SIDECAR)
        before = self._tree_bytes()
        found = run_export(self.root, self._harness() / "out", godot=str(exe))
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(self._tree_bytes(), before)

    def test_project_deleted_mid_flight_leaves_tree_unchanged(self):
        exe = make_project(self.root, FAKE_GODOT_DELETE_PROJECT)
        before = self._tree_bytes()
        found = run_export(self.root, self._harness() / "out", godot=str(exe))
        self.assertEqual(found.status, "PASS", found.lines)
        self.assertEqual(self._tree_bytes(), before)

    def test_killed_export_leaves_tree_byte_unchanged(self):
        harness = self._harness()
        marker = harness / "export-started"
        exe = make_project(
            self.root, FAKE_GODOT_BLOCKING.replace("MARKER", repr(str(marker)))
        )
        driver = harness / "export_driver.py"
        driver.write_text(_EXPORT_DRIVER, encoding="utf-8")
        godot_src = str(Path(__file__).resolve().parents[1] / "src")
        core_src = str(Path(__file__).resolve().parents[2] / "gameright-core" / "src")
        before = self._tree_bytes()
        proc = subprocess.Popen(
            [
                sys.executable,
                str(driver),
                str(self.root),
                str(harness / "out"),
                str(exe),
                godot_src,
                core_src,
            ],
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
        )
        try:
            deadline = time.time() + 60
            while not marker.is_file():
                if proc.poll() is not None:
                    out = proc.stdout.read() if proc.stdout else ""
                    self.fail(f"export ended before its export step:\n{out}")
                if time.time() > deadline:
                    self.fail("the export step never started (no marker in 60s)")
                time.sleep(0.05)
            # The export step is running: the mips flip and the
            # autoload strip have already happened — in the scratch
            # copy, not in this tree. Kill hard; nothing may change.
            proc.kill()
            proc.wait()
        finally:
            if proc.poll() is None:
                proc.kill()
                proc.wait()
        self.assertEqual(self._tree_bytes(), before)
