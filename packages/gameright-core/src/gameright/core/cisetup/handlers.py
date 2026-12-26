from __future__ import annotations
import argparse
from pathlib import Path
from .. import __version__, contract
from ..found import Found, _git, _missing_root, _root, _subset_scan_problem, _walk, code_roots, file_types, git_stand_down, github_stand_down, parse_routes, read_routes
from .doc_2 import CI_STAND_DOWN_DISABLES
from .build_ci import build_ci
from .regenerate_workflows import regenerate_workflows


def ci(ctx) -> tuple[str, dict]:
    """Handler for ``gameright setup ci``."""
    down = github_stand_down(
        _root(ctx), "The CI setup", CI_STAND_DOWN_DISABLES,
    )
    if down is not None:
        ctx.out.extend(down.lines)
        return down.status, dict(down.fields)
    found = build_ci(
        _root(ctx),
        check=bool(getattr(ctx.args, "check", False)),
        force=bool(getattr(ctx.args, "force", False)),
    )
    ctx.out.extend(found.lines)
    return found.status, dict(found.fields)


def main(argv: list[str] | None = None) -> int:
    """``python3 -m gameright.core.cisetup``: the module as a script.

    One subcommand: the workflows regeneration the merge
    resolver and the commit-time machinery dispatch into a
    tree's own generator. (The script's second subcommand
    was the auto-render workflow's step; its authoring role
    is retired, issue #1308, and the subcommand retired
    with it.)
    """
    parser = argparse.ArgumentParser(
        prog="gameright.core.cisetup",
        description="The scripted half of `gameright setup ci`.",
    )
    sub = parser.add_subparsers(dest="action", required=True)
    regen = sub.add_parser(
        "workflows",
        help="Regenerate the tree's generated CI workflows from "
        "its own generator and verify the regeneration clean "
        "(the regeneration for the workflows surface).",
    )
    regen.add_argument("--root", default=".", help="Tree to regenerate the workflows for (default: this directory).")
    args = parser.parse_args(argv)

    def body(out: contract.Reporter) -> tuple[str, dict]:
        found = regenerate_workflows(Path(args.root))
        for line in found.lines:
            out.line(line)
        return found.status, dict(found.fields)

    return contract.run(body)
