from __future__ import annotations
from pathlib import Path
from gameright.core.found import DEFAULT_CODE_ROOTS, Found, _fail, _missing_root, _pass, _rel, code_roots, git_stand_down
from .common import _tree_root
from .move_build import build_move
from .split_build import build_split


def split(ctx) -> tuple[str, dict]:
    args = ctx.args
    file_arg = str(getattr(args, "file", "") or "")
    cand = Path(file_arg)
    anchor = cand if cand.is_absolute() else Path.cwd() / cand
    down = git_stand_down(
        _tree_root(ctx, anchor), "The lint split",
        "the split's read of the tracked set — there is no "
        "git history to read it from",
    )
    if down is not None:
        ctx.out.extend(down.lines)
        return down.status, dict(down.fields)
    found = build_split(
        _tree_root(ctx, anchor),
        file_arg,
        {
            "plan": getattr(args, "plan", None),
            "list": bool(getattr(args, "list", False)),
            "in_folder": bool(getattr(args, "in_folder", False)),
            "dry_run": bool(getattr(args, "dry_run", False)),
        },
    )
    ctx.out.extend(found.lines)
    return found.status, found.fields


def move(ctx) -> tuple[str, dict]:
    args = ctx.args
    if not bool(getattr(args, "no_git", False)):
        # The git form of the move (issue #944): it reads
        # and writes the tracked set through git, and under
        # the none posture it stands down by name. The
        # --no-git form is the operator's own non-git path
        # and proceeds in every state.
        down = git_stand_down(
            _tree_root(ctx), "The lint move",
            "the move's read of the tracked set — there is "
            "no git history to move files in; --no-git "
            "names the move's filesystem form",
        )
        if down is not None:
            ctx.out.extend(down.lines)
            return down.status, dict(down.fields)
    found = build_move(
        _tree_root(ctx),
        {
            "stem": getattr(args, "stem", None),
            "from_dir": getattr(args, "from_dir", None),
            "to_dir": getattr(args, "to_dir", None),
            "files": getattr(args, "files", None) or [],
            "plan": getattr(args, "plan", None),
            "map": getattr(args, "map", None),
            "list_cluster": getattr(args, "list_cluster", None),
            "wrapper": bool(getattr(args, "wrapper", False)),
            "no_git": bool(getattr(args, "no_git", False)),
            "dry_run": bool(getattr(args, "dry_run", False)),
        },
    )
    ctx.out.extend(found.lines)
    return found.status, found.fields
