from __future__ import annotations
from pathlib import Path
from .. import statuspacket
from ..found import (
    Found,
    _clip,
    _content_line,
    _root,
    _subset_scan_problem,
    _yaml_scalar,
    parse_routes,
)
from ..statusreport import _resolve
from ..doclayout import tree_path
from .declaration import LANDING_REL
from .run import run_landing_check


def _refusal(ctx, lines: list[str], error: str) -> tuple[str, dict]:
    ctx.out.extend(lines)
    return "FAIL", {"error": error}


def landing_check(ctx) -> tuple[str, dict]:
    """Handler for ``gameright status landing-check``."""
    args = ctx.args
    config_arg = str(getattr(args, "config", "") or "")
    issue = getattr(args, "issue", None)
    if not isinstance(issue, int) or issue < 1:
        issue = None
    root = _root(ctx)
    if config_arg:
        # The declaration is the run's only config input
        # (the gates-check --registry discipline): the
        # status config is not loaded at all.
        found, _detail = run_landing_check(
            Path(config_arg).expanduser(), root, issue=issue
        )
        ctx.out.extend(found.lines)
        return found.status, dict(found.fields)
    config, problems = statuspacket.load_config(root)
    if problems:
        return _refusal(
            ctx, problems + ["The gate did not run."], "bad-config"
        )
    requester = str(
        getattr(args, "requester", "")
        or statuspacket.DEFAULT_REQUESTER
    )
    watch = statuspacket.resolve_watch(config, requester, None, "", "")
    if watch.landing:
        declared = _resolve(root, watch.landing)
    elif (tree_path(root, LANDING_REL)).is_file():
        declared = tree_path(root, LANDING_REL)
    else:
        return _refusal(
            ctx,
            [
                "landing check: no landing checks are "
                "declared for this tree — no --config named "
                "a declaration, design/status.yaml declares "
                f"no landing: path, and {LANDING_REL} does "
                f"not stand in {root}. The gate renders no "
                "verdict over a set it did not read. Declare "
                f"the tree's preventable checks in "
                f"{LANDING_REL}: one checks: entry per "
                "check, each with its run: command and the "
                "fix: its miss prints."
            ],
            "no-declaration",
        )
    found, _detail = run_landing_check(declared, root, issue=issue)
    ctx.out.extend(found.lines)
    return found.status, dict(found.fields)
