from __future__ import annotations
from ..parse import _float
from ..protocol import (
    FLOW_DIR,
    RunOutcome,
    ShotConfig,
    _display_wrap,
    assess_run,
    capture_argv,
    godot_binary,
)


def _int_arg(args, name: str, default: int) -> int:
    """An int option's value, honouring an explicit 0.

    The ``int(getattr(...) or default)`` shape silently replaces an
    explicit 0 with the default — a different run than the one
    asked for. Only a missing/None value takes the default; range
    refusals belong to the caller (the protocol clamps seed/floor
    to its 1-based contract; capture refuses a non-positive scale).
    """
    value = getattr(args, name, None)
    return default if value is None else int(value)


def _cfg_from_args(args, zoom_default: float = 1.0) -> tuple[ShotConfig, str]:
    zoom, err = _float(getattr(args, "zoom", ""), zoom_default)
    cfg = ShotConfig(
        scene=str(getattr(args, "scene", "dungeon") or "dungeon"),
        seed=_int_arg(args, "seed", 42),
        floor=_int_arg(args, "floor", 1),
        zoom=zoom,
        px=str(getattr(args, "px", "") or ""),
        pz=str(getattr(args, "pz", "") or ""),
        scale=_int_arg(args, "scale", 100),
        width=int(getattr(args, "width", 0) or 0),
        height=int(getattr(args, "height", 0) or 0),
        settle_ms=int(getattr(args, "settle_ms", 1000) or 0),
        hud=int(getattr(args, "hud", -1) if getattr(args, "hud", None) is not None else -1),
        show=_int_arg(args, "show", 0),
        fixed_fps=int(getattr(args, "fixed_fps", 0) or 0),
        aim_line=bool(getattr(args, "aim_line", False)),
        no_pixels=bool(getattr(args, "no_pixels", False)),
    )
    return cfg, err
