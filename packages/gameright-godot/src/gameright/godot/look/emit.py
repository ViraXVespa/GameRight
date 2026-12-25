from __future__ import annotations
from gameright.core.found import (
    Found,
    _missing_root,
    _rel,
    _root,
    _walk,
)


def _emit(ctx, found: Found) -> tuple[str, dict]:
    ctx.out.extend(found.lines)
    return found.status, found.fields
