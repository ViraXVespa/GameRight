"""The bench group's command handlers (issue #1360).

Each handler reads the tree's bench declaration first (a
missing or unfit declaration refuses in plain words before
anything runs), runs its form, extends the output with the
form's report lines, and returns its status and fields. The
forms themselves live in their own modules; this module is
only the registry's bridge to them.
"""
from __future__ import annotations

from gameright.core.found import _root

from . import bars, declare, desktop, frame, frameweb, load, web


def _decl(ctx) -> tuple[dict, object]:
    root = _root(ctx)
    decl, _path = declare.load_decl(root, getattr(ctx.args, "decl", "") or "")
    return decl, root


def _refused(ctx, exc: declare.DeclRefusal) -> tuple[str, dict]:
    ctx.out.append(str(exc))
    return "FAIL", {"found": 0}


def frame_command(ctx) -> tuple[str, dict]:
    try:
        decl, root = _decl(ctx)
        name = getattr(ctx.args, "subject", "")
        leg = getattr(ctx.args, "leg", "desktop")
        if leg == "web":
            lines, status, fields = frameweb.web_leg(
                root, decl, name, getattr(ctx.args, "site", "") or "",
                getattr(ctx.args, "godot", "") or "")
        else:
            lines, status, fields = frame.desktop_leg(
                root, decl, name, getattr(ctx.args, "godot", "") or "",
                display=True)
    except declare.DeclRefusal as exc:
        return _refused(ctx, exc)
    ctx.out.extend(lines)
    return status, fields


def web_command(ctx) -> tuple[str, dict]:
    try:
        decl, root = _decl(ctx)
        names = [n for n in (getattr(ctx.args, "flows", "") or "").split(",") if n]
        lines, status, fields = web.run(
            root, decl, names,
            site_arg=getattr(ctx.args, "site", "") or "",
            save_baseline=getattr(ctx.args, "save_baseline", "") or "",
            diff_baseline=getattr(ctx.args, "diff", "") or "",
            repeat=int(getattr(ctx.args, "repeat", 1) or 1),
            strict=bool(getattr(ctx.args, "strict", False)),
            max_worse_pct=(float(ctx.args.max_worse_pct)
                           if getattr(ctx.args, "max_worse_pct", None) else None),
            release_ref=bool(getattr(ctx.args, "release_ref", False)),
            mbps=float(getattr(ctx.args, "mbps", 0.0) or 0.0))
    except declare.DeclRefusal as exc:
        return _refused(ctx, exc)
    ctx.out.extend(lines)
    return status, fields


def desktop_command(ctx) -> tuple[str, dict]:
    try:
        decl, root = _decl(ctx)
        names = [n for n in (getattr(ctx.args, "builds", "") or "").split(",") if n]
        lines, status, fields = desktop.run(
            root, decl, names,
            runs=int(getattr(ctx.args, "runs", 2) or 2),
            write_md=bool(getattr(ctx.args, "write_md", False)),
            export=bool(getattr(ctx.args, "export", False)),
            godot_arg=getattr(ctx.args, "godot", "") or "")
    except declare.DeclRefusal as exc:
        return _refused(ctx, exc)
    ctx.out.extend(lines)
    return status, fields


def load_command(ctx) -> tuple[str, dict]:
    try:
        decl, root = _decl(ctx)
        lines, status, fields = load.run_leg(
            root, decl, getattr(ctx.args, "leg", ""),
            godot_arg=getattr(ctx.args, "godot", "") or "")
    except declare.DeclRefusal as exc:
        return _refused(ctx, exc)
    ctx.out.extend(lines)
    return status, fields


def bars_command(ctx) -> tuple[str, dict]:
    try:
        decl, root = _decl(ctx)
        lines, status, fields = bars.run(
            root, decl, site_arg=getattr(ctx.args, "site", "") or "",
            mbps=float(getattr(ctx.args, "mbps", 3.0) or 3.0))
    except declare.DeclRefusal as exc:
        return _refused(ctx, exc)
    ctx.out.extend(lines)
    return status, fields
