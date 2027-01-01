from __future__ import annotations
from gameright.core.found import DEFAULT_CODE_ROOTS, Found, _missing_root, _root, code_roots
from .bodyform import drift_body
from .check import build_check_sets
from .patch import build_patch
from .row import build_row
from .sweep import build_sweep


# ---------------------------------------------------------------------------
# handler — thin registry adapter
# ---------------------------------------------------------------------------


def _split_list(value: object) -> list[str]:
    """A comma-separated option value -> its non-empty items."""
    if not value:
        return []
    return [item.strip() for item in str(value).split(",") if item.strip()]


def code_map(ctx) -> tuple[str, dict]:
    action = str(getattr(ctx.args, "action", "") or "")
    root = _root(ctx)
    if action == "check":
        found, unplaceable, ambiguous = build_check_sets(root)
        # The served body is the drift form (GR #2720); --all
        # serves the judge's whole listing, as it always has.
        if not bool(getattr(ctx.args, "all", False)):
            found = drift_body(
                found, unplaceable=unplaceable, ambiguous=ambiguous
            )
    elif action == "sync":
        # codemapsync builds on this module's core, so the import
        # is lazy — the same shape cisetup's autorender dispatch
        # uses for the CLI.
        from ..codemapsync import build_sync

        found = build_sync(
            root, dry_run=bool(getattr(ctx.args, "dry_run", False))
        )
    elif action == "row":
        found = build_row(root, str(getattr(ctx.args, "path", "") or ""))
    elif action == "patch":
        found = build_patch(
            root,
            str(getattr(ctx.args, "system", "") or ""),
            _split_list(getattr(ctx.args, "add", None)),
            _split_list(getattr(ctx.args, "remove", None)),
            _split_list(getattr(ctx.args, "rename", None)),
            dry_run=bool(getattr(ctx.args, "dry_run", False)),
            retire=bool(getattr(ctx.args, "retire", False)),
        )
    elif action == "sweep":
        found = build_sweep(root, str(getattr(ctx.args, "system", "") or ""))
    else:  # argparse choices make this unreachable; stay plain-words anyway
        ctx.out.line(f"Unknown code-map action {action!r}: use check, row, patch, sync, or sweep.")
        return "FAIL", {"action": action}
    ctx.out.extend(found.lines)
    return found.status, found.fields
