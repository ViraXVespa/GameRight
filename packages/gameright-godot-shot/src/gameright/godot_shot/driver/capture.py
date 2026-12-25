from __future__ import annotations
from pathlib import Path
from gameright.core.found import Found, _missing_root, _rel, _root
from ..flows import (
    SCENE_DATA,
    _cfg_from_flow,
    _count_ops,
    flow_files,
    flow_header_error,
    flow_steps_error,
    load_flow,
    load_scenes,
)
from ..images import _bad_png_out
from .preflight import _absent_ref_notes, _ensure_imported, _preflight, _run_godot
from .args import _cfg_from_args
from .runlog import _log_dir, _write_run_log


def capture(ctx) -> tuple[str, dict]:
    root = _root(ctx)
    binary, blocked = _preflight(root, str(getattr(ctx.args, "godot", "") or ""))
    if blocked is not None:
        ctx.out.extend(blocked.lines)
        return blocked.status, blocked.fields
    cfg, zoom_err = _cfg_from_args(ctx.args)
    if zoom_err:
        ctx.out.line(f"Bad --zoom: {zoom_err}.")
        return "FAIL", {"found": 0}
    if cfg.scale < 1:
        ctx.out.line(f"Bad --scale: {cfg.scale} is not a positive percent.")
        return "FAIL", {"found": 0}
    if cfg.seed < 1:
        # The protocol clamps seed/floor to its 1-based contract, so
        # --seed -5 silently ran (and was labelled) as seed 1: a
        # different run than the one asked for. Refuse instead.
        ctx.out.line(f"Bad --seed: {cfg.seed} is not a positive whole number. Seeds are 1-based.")
        return "FAIL", {"found": 0}
    if cfg.floor < 1:
        ctx.out.line(f"Bad --floor: {cfg.floor} is not a positive whole number. Floors are 1-based.")
        return "FAIL", {"found": 0}
    if cfg.show not in (0, 1):
        ctx.out.line(f"Bad --show: {cfg.show} is not 0 or 1. "
                     "1 presents the game window while shooting, 0 keeps it hidden.")
        return "FAIL", {"found": 0}
    scenes, scene_err = load_scenes(root)
    if scene_err:
        ctx.out.line(scene_err)
        return "FAIL", {"found": 0}
    if scenes is not None:
        # The tree declares its scenes: they are the vocabulary.
        # An undeclared --scene refuses here, before any launch —
        # the run it asks for is not one this tree can pose.
        scene_rel = _rel(root, root / SCENE_DATA)
        if not scenes:
            ctx.out.line(
                f"{scene_rel} declares no scenes: there is no scene "
                "capture can shoot. Declare a scene there first.")
            return "FAIL", {"found": 0}
        declared = dict(scenes)
        if not str(getattr(ctx.args, "scene", "") or ""):
            # No --scene asked: the first declared scene is the
            # default on a declaring tree (the Arg's own default
            # would name a scene the tree may not carry).
            cfg.scene = scenes[0][0]
        if cfg.scene not in declared:
            names = ", ".join(name for name, _flag in scenes)
            ctx.out.line(
                f"Scene {cfg.scene!r} is not declared in {scene_rel}. "
                f"This tree declares: {names}. "
                "Declare the scene there, or capture one of those.")
            return "FAIL", {"found": 0}
        # A declared scene is shot under its declared flag, or
        # under its own name when the entry names no flag:
        # pass-through is the protocol's contract, and this
        # declaration is the only aliasing there is.
        cfg.scene_flag = declared[cfg.scene] or cfg.scene
    log_dir = _log_dir(ctx, root)
    out_arg = getattr(ctx.args, "out", None)
    if out_arg:
        out_png = Path(str(out_arg)).expanduser()
        if not out_png.is_absolute():
            out_png = root / out_png
    else:
        out_png = log_dir / f"{cfg.scene}-s{max(1, cfg.seed)}-f{max(1, cfg.floor)}.png"
    bad_out = _bad_png_out(out_png)
    if bad_out is not None:
        # Round-16 audit F2 sweep: capture's --out names the PNG
        # file the game writes — a folder there, or a name ending
        # in anything but .png, puts PNG bytes under a name that
        # denies them (or nowhere at all). Refused up front through
        # the same helper crop/zoom/fullmap use, before any launch.
        ctx.out.extend(bad_out.lines)
        return bad_out.status, bad_out.fields
    steps = str(getattr(ctx.args, "steps", "") or "")
    if steps:
        steps_path = Path(steps).expanduser()
        if not steps_path.is_absolute():
            steps_path = root / steps_path
        if not steps_path.is_file():
            # Round-15 audit F1 sweep: an explicitly named input
            # file that does not exist is a refusal (FAIL), not
            # INFO — the same shape as `shot flow`'s not-found
            # refusal (round-14 F3); capture cannot run the steps
            # it was handed if they are not there.
            ctx.out.line(f"Steps file not found: {steps_path}. A shot flow is a JSON file of steps; see `gameright shot flows`.")
            return "FAIL", {"found": 0}
        cfg.steps = str(steps_path)
        frames = getattr(ctx.args, "frames_dir", None)
        cfg.frames_dir = str(Path(str(frames)).expanduser()) if frames else str(out_png.parent)
    timeout = int(getattr(ctx.args, "timeout", 180) or 180)
    import_note = _ensure_imported(root, binary, timeout)
    ref_notes = _absent_ref_notes(root)
    outcome = _run_godot(root, binary, out_png, cfg, timeout)
    lines = [f"# shot capture: scene={cfg.scene} seed={cfg.seed} floor={cfg.floor}"]
    if import_note:
        lines.append(import_note)
    lines += ref_notes
    lines += outcome.lines
    ctx.out.extend(lines)
    if outcome.fields.get("found", 1):
        log_file = _write_run_log(root, log_dir, lines, outcome.status, outcome.fields)
        ctx.out.line(f"run log: {_rel(root, log_file)} (read it back with `gameright look summary shots`)")
    return outcome.status, outcome.fields
