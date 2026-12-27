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
GATE_SPECIMENS: dict[str, tuple[dict, dict]] = {
    "img keytest": ({"make_truth": True}, {}),
    "prove unused": ({"plan_out": "plan.md"}, {}),
    "shot bake": ({}, {"list": True}),
    "prove chunk-finish": ({"plan_out": "plan.md"}, {}),
    "prove affected-tests": ({"emit_ci": "ci.yml"}, {}),
    "prove baselines": ({"save": True}, {}),
    "prove conditional-deps": ({"exercise": True}, {}),
    "prove docs-size": ({"save_baseline": "b.json"}, {}),
    "prove file-cap": ({"save_baseline": "b.json"}, {}),
    "prove script-cap": ({"save_baseline": "b.json"}, {}),
    "prove warnscan": ({"save_baseline": "b.json"}, {}),
    "lint blanks": ({}, {"dry_run": True}),
    "lint move": ({}, {"dry_run": True}),
    "lint requal": ({}, {"check": True}),
    "lint split": ({"plan": "plan.json"}, {}),
    "lint pysplit": ({"plan": "plan.json"}, {"dry_run": True}),
    "shot campaign": ({"dry_run": False}, {"dry_run": True}),
    "shot diff": ({"out": "o.png"}, {}),
    "shot movie": ({}, {"dry_run": True}),
    "shot textsize": ({"from_dir": "d", "out": "o"}, {"from_dir": "d"}),
    "shot timeline": ({}, {"dry_run": True}),
    "shot tutorial": ({"run": True}, {}),
    "media clip": ({"op": "concat"}, {"op": "info"}),
    "media composite": ({}, {"verify": "still.png"}),
    "media sfx": ({}, {"dry_run": True}),
    "img compare": ({"heatmap": "h.png"}, {}),
    "ship mips": ({}, {"check": True}),
    "ship pages-hash": ({"out": "stamp.txt"}, {}),
    "doc changelog": ({"action": "assemble"}, {"action": "check"}),
    "doc code-map": ({"action": "sync"}, {"action": "check"}),
    "doc mcp-fresh": ({"refresh": True}, {}),
    "doc mcp-providers": ({"action": "enumerate"}, {"action": "list"}),
    "doc new": ({}, {"dry_run": True}),
    "doc patch": ({}, {"dry_run": True}),
    "doc prune": ({"apply": True}, {}),
    "doc task": ({"action": "new"}, {"action": "list"}),
    "doc tunable": ({"action": "set"}, {"action": "get"}),
    "setup ci": ({}, {"check": True}),
    "setup hooks": ({}, {"check": True}),
    "setup pretool": ({}, {"check": True}),
    "setup merge-driver": ({}, {"list": True}),
    "setup proof": ({"record": True}, {}),
    "status bot-status": ({}, {"dry_run": True}),
    "status friction-scrape": ({"record": "hit"}, {}),
    "status populate": ({}, {"dry_run": True}),
    "signal board-reconcile": ({"apply": True}, {}),
    "signal figcheck": ({"apply": True}, {}),
    "signal merge-regen": ({"apply": True}, {}),
    "signal token": ({"action": "issue"}, {"action": "list"}),
    "signal worktrees": ({"action": "assign"}, {"action": "list"}),
}
