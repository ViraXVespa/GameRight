"""The platform form of a fixture executable (issue #946).

A fake in these suites is a Python script the product is
handed as a program path. POSIX launches the script itself
(its shebang line); Windows cannot launch a .py — the run
dies with WinError 193, "not a valid Win32 application" —
but it does launch a .cmd shim. So the form a launcher is
handed is denominated by the platform: the script itself
where the platform executes scripts, and beside the
script a shim that forwards to it under the suite's own
interpreter where it does not.
"""
import os
import sys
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
