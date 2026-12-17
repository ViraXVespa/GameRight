"""The platform forms of the godot suites' fixtures
(issue #946): a fake executable's launchable form, and the
filesystem's case sensitivity, probed from the filesystem
itself.

A fake in these suites is a Python script the product is
handed as a program path. POSIX launches the script
itself (its shebang line); Windows cannot launch a .py —
the run dies with WinError 193, "not a valid Win32
application" — but it does launch a .cmd shim. So the
form a launcher is handed is denominated by the platform:
the script itself where the platform executes scripts,
and beside the script a shim that forwards to it under
the suite's own interpreter where it does not.

Case sensitivity is the filesystem's property, not the
platform's name: two names differing only by case stand
side by side exactly where the filesystem lets them, and
the probe asks the filesystem, not the OS.
"""
import os
import sys
import tempfile
from pathlib import Path


def executable_form(script: Path) -> Path:
    """The path to hand a launcher for the script fake at
    ``script``: the script itself off Windows; on Windows,
    a .cmd shim beside it forwarding every argument."""
    if os.name != "nt":
        return script
    shim = script.with_suffix(".cmd")
    shim.write_bytes(
        f'@echo off\r\n"{sys.executable}" "{script}" %*\r\n'.encode("utf-8")
    )
    return shim


def filesystem_is_case_sensitive() -> bool:
    """True when two names differing only by case can stand
    side by side on this host's filesystem."""
    with tempfile.TemporaryDirectory() as tmp:
        Path(tmp, "CaseProbe.txt").write_text("x", encoding="utf-8")
        return not Path(tmp, "caseprobe.txt").exists()
