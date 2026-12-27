from __future__ import annotations
import argparse
import io
import sys
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from types import SimpleNamespace
from gameright.core import cli, mcp, readonly, scenarioprofile
from gameright.core.registry import GROUP_NAMES, load_registry




def _full_surface() -> bool:
    """Every built-in toolset installed (the full-install CI job)."""
    groups = {c.group for c in load_registry().commands()}
    return set(GROUP_NAMES) <= groups


requires_full_surface = unittest.skipUnless(
    _full_surface(), "needs every toolset installed (full-install job)"
)


def run_cli(root: Path, *argv: str) -> tuple[int, str]:
    """Run the CLI with ``root`` as the working directory."""
    import os

    previous = Path.cwd()
    os.chdir(root)
    try:
        stream = io.StringIO()
        err = io.StringIO()
        with redirect_stdout(stream), redirect_stderr(err):
            code = cli.main(list(argv))
        return code, stream.getvalue() + err.getvalue()
    finally:
        os.chdir(previous)


def write_notes(root: Path, posture: scenarioprofile.Posture) -> None:
    (root / "SETUP_NOTES.md").write_text(
        "# Notes\n\n"
        + scenarioprofile.render_block("shared", "2026-12-17", posture),
        encoding="utf-8",
    )


class _Out:
    """The gate's reporter surface: lines, collected."""

    def __init__(self) -> None:
        self.lines: list[str] = []

    def line(self, text: str) -> None:
        self.lines.append(text)

    def extend(self, lines) -> None:
        self.lines.extend(lines)


def gate_call(root: Path, command_id: str, arguments: dict):
    """One dispatch-gate call over a specimen argument set.

    Returns (found, args, out): the gate's Found (None when the
    handler may run), the (possibly transformed) arguments, and
    the reporter's lines.
    """
    registry = load_registry()
    group, name = command_id.split(" ", 1)
    command = registry.get(group, name)
    args = argparse.Namespace(root=str(root), **arguments)
    out = _Out()
    ctx = SimpleNamespace(args=args, out=out)
    return readonly.gate(command, ctx), args, out


# Stated specimen arguments for every argument-decided
# (predicate) command the gate governs: a writing form and a
# reading form, read against mcp.command_writes' own predicates.
# The specimens ride on the commands' posture declarations
# (issue #2237); the table composes from the registry at load.
GATE_SPECIMENS: dict[str, tuple[dict, dict]] = {
    command.id: command.posture.specimens
    for command in load_registry().commands()
    if command.posture is not None and command.posture.specimens is not None
}
