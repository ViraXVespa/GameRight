from __future__ import annotations
from pathlib import Path
from .. import statuspacket
from ..found import Found, _gh_json, _root, github_stand_down
from ..statusreport import _resolve
from .patterns import REGISTER_REL
from .cards import run_cards
from .section import run_decisions_check


def _refusal(ctx, lines: list[str], error: str) -> tuple[str, dict]:
    ctx.out.extend(lines)
    return "FAIL", {"error": error}


def decisions_check(ctx) -> tuple[str, dict]:
    """Handler for ``gameright status decisions-check``."""
    args = ctx.args
    down = github_stand_down(
        _root(ctx), "The decisions check",
        "the read of each registered issue's state on GitHub",
    )
    if down is not None:
        ctx.out.extend(down.lines)
        return down.status, dict(down.fields)
    register_arg = str(getattr(args, "register", "") or "")
    issues = [str(i) for i in (getattr(args, "issue", None) or [])]
    if register_arg:
        register_path = Path(register_arg).expanduser()
        if issues:
            found, _summary = run_cards(register_path, issues)
        else:
            found, _section = run_decisions_check(register_path)
        ctx.out.extend(found.lines)
        return found.status, dict(found.fields)
    root = _root(ctx)
    config, problems = statuspacket.load_config(root)
    if problems:
        return _refusal(
            ctx, problems + ["The check did not run."], "bad-config"
        )
    requester = str(
        getattr(args, "requester", "")
        or statuspacket.DEFAULT_REQUESTER
    )
    watch = statuspacket.resolve_watch(config, requester, None, "", "")
    declared = watch.decisions or REGISTER_REL
    register_path = _resolve(root, declared)
    if issues:
        found, _summary = run_cards(
            register_path, issues, root=root
        )
    else:
        found, _section = run_decisions_check(
            register_path, root=root
        )
    ctx.out.extend(found.lines)
    return found.status, dict(found.fields)
