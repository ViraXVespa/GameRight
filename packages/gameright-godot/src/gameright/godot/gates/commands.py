from __future__ import annotations
import re
from gameright.core.found import Found, _git, _missing_root, _rel, _root, _walk, parse_routes
from .runner import DEFAULT_GATE_TIMEOUT, DEFAULT_SMOKE_TIMEOUT
from .smoke import build_gate, smokes
from .load import gd_load, godot_import
from .warnscan import warnscan


def _emit(ctx, found: Found) -> tuple[str, dict]:
    ctx.out.extend(found.lines)
    return found.status, found.fields


def _split(value) -> list[str]:
    if not value:
        return []
    return [part for part in re.split(r"[,\s]+", str(value)) if part]


def gd_load_cmd(ctx) -> tuple[str, dict]:
    files = _split(getattr(ctx.args, "files", None)) or None
    return _emit(
        ctx,
        gd_load(
            _root(ctx),
            files=files,
            all_files=bool(getattr(ctx.args, "all", False)),
            base=getattr(ctx.args, "base", None),
            timeout=int(getattr(ctx.args, "timeout", DEFAULT_GATE_TIMEOUT) or DEFAULT_GATE_TIMEOUT),
            godot=getattr(ctx.args, "godot", None),
        ),
    )


def import_cmd(ctx) -> tuple[str, dict]:
    return _emit(
        ctx,
        godot_import(
            _root(ctx),
            timeout=int(getattr(ctx.args, "timeout", DEFAULT_GATE_TIMEOUT) or DEFAULT_GATE_TIMEOUT),
            godot=getattr(ctx.args, "godot", None),
            static=not bool(getattr(ctx.args, "no_static", False)),
        ),
    )


def smoke_cmd(ctx) -> tuple[str, dict]:
    raw = _split(getattr(ctx.args, "phases", None))
    phases: list[int] = []
    for token in raw:
        if not token.isdigit():
            return _emit(
                ctx,
                Found(
                    lines=[
                        f"bad phase {token!r} in --phases (comma list of "
                        "phase numbers, e.g. 1,2,6)."
                    ],
                    status="FAIL",
                    fields={"phases": ""},
                ),
            )
        phases.append(int(token))
    return _emit(
        ctx,
        smokes(
            _root(ctx),
            phases=phases or None,
            door=str(getattr(ctx.args, "door", "") or ""),
            job=str(getattr(ctx.args, "job", "") or ""),
            mode=str(getattr(ctx.args, "mode", "headless") or "headless"),
            timeout=int(getattr(ctx.args, "timeout", DEFAULT_SMOKE_TIMEOUT) or DEFAULT_SMOKE_TIMEOUT),
            godot=getattr(ctx.args, "godot", None),
        ),
    )


def warnscan_cmd(ctx) -> tuple[str, dict]:
    return _emit(
        ctx,
        warnscan(
            _root(ctx),
            baseline=getattr(ctx.args, "baseline", None),
            save_baseline=getattr(ctx.args, "save_baseline", None),
            timeout=int(getattr(ctx.args, "timeout", DEFAULT_SMOKE_TIMEOUT) or DEFAULT_SMOKE_TIMEOUT),
            godot=getattr(ctx.args, "godot", None),
            areas=getattr(ctx.args, "areas", None),
            list_areas=bool(getattr(ctx.args, "list", False)),
            repeat=int(getattr(ctx.args, "repeat", 1) or 1),
            out_md=getattr(ctx.args, "out_md", None),
        ),
    )


def build_cmd(ctx) -> tuple[str, dict]:
    return _emit(
        ctx,
        build_gate(
            _root(ctx),
            timeout=int(getattr(ctx.args, "timeout", DEFAULT_GATE_TIMEOUT) or DEFAULT_GATE_TIMEOUT),
            godot=getattr(ctx.args, "godot", None),
            baseline=getattr(ctx.args, "baseline", None),
        ),
    )
