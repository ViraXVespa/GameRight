"""``gameright prove platform``."""
from __future__ import annotations

from gameright.core.found import Found, _root
from .run import run_platform


def platform_cmd(ctx) -> tuple[str, dict]:
    args = ctx.args
    timeout = int(getattr(args, "timeout", 900) or 900)
    jobs = int(getattr(args, "jobs", 1) or 1)
    if timeout <= 0 or jobs <= 0:
        found = Found(["--timeout and --jobs must be above 0."], "FAIL", {"error": "arguments"})
    else:
        found = run_platform(
            _root(ctx),
            only=str(getattr(args, "case", "") or ""),
            python=str(getattr(args, "python", "") or ""),
            timeout=timeout,
            jobs=jobs,
            out=str(getattr(args, "out", "") or ""),
            listing=bool(getattr(args, "list", False)),
        )
    ctx.out.extend(found.lines)
    return found.status, found.fields
