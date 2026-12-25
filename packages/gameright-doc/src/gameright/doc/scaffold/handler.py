from __future__ import annotations
from gameright.core.found import Found, _fail, _missing_root, _pass, _root, read_routes
from .new_doc import build_new


# ---------------------------------------------------------------------------
# handler — thin registry adapter
# ---------------------------------------------------------------------------


def new(ctx) -> tuple[str, dict]:
    args = ctx.args
    opts = {
        name: getattr(args, name, None)
        for name in (
            "name", "folder", "kind", "lifecycle", "read_when",
            "covers", "title", "dry_run",
        )
    }
    found = build_new(_root(ctx), opts)
    ctx.out.extend(found.lines)
    return found.status, {**found.fields}
