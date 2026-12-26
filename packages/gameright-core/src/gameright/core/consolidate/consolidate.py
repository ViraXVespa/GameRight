from __future__ import annotations
from gameright.core.found import Found, _root, git_stand_down
from .consolidate_run import consolidate_run


def consolidate(ctx) -> tuple[str, dict]:
    """Handler for ``gameright setup consolidate``."""
    root = _root(ctx)
    down = git_stand_down(
        root,
        "The consolidation",
        "the renders and the commit — there is no branch "
        "to render into and no index to stage into",
    )
    if down is not None:
        ctx.out.extend(down.lines)
        return down.status, dict(down.fields)
    found = consolidate_run(
        root, commit=bool(getattr(ctx.args, "commit", False))
    )
    ctx.out.extend(found.lines)
    return found.status, dict(found.fields)
