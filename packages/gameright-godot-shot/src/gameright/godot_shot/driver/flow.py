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
from ..protocol import (
    FLOW_DIR,
    RunOutcome,
    ShotConfig,
    _display_wrap,
    assess_run,
    capture_argv,
    godot_binary,
)
from .preflight import _absent_ref_notes, _ensure_imported, _preflight, _run_godot
from .runlog import _log_dir, _write_run_log


def flow(ctx) -> tuple[str, dict]:
    root = _root(ctx)
    name = str(getattr(ctx.args, "flow", "") or "")
    binary, blocked = _preflight(root, str(getattr(ctx.args, "godot", "") or ""))
    if blocked is not None:
        ctx.out.extend(blocked.lines)
        return blocked.status, blocked.fields
    # Resolve the flow: a path, or a name under tools/data/shot-flows/.
    candidate = Path(name).expanduser()
    if not candidate.is_absolute():
        candidate = root / candidate
    if candidate.is_file():
        flow_path = candidate
    else:
        flow_path = root / FLOW_DIR / (name if name.endswith(".json") else f"{name}.json")
    # Every refusal below is a FAIL, like the shot group's other
    # refusals: as INFO with exit 0, a driver could not tell "the
    # flow ran" from "the flow never ran" by exit code (round-14
    # audit F3).
    if not flow_path.is_file():
        known = [p.stem for p in flow_files(root)]
        ctx.out.line(f"Shot flow not found: {name}.")
        ctx.out.line("Flows here: " + (", ".join(known[:12]) if known else "(none)"))
        return "FAIL", {"found": 0, "flows": len(known)}
    data = load_flow(flow_path)
    if data is None:
        ctx.out.line(f"Shot flow {flow_path.name} is not readable JSON.")
        return "FAIL", {"found": 0}
    header_err = flow_header_error(data)
    if header_err:
        ctx.out.line(f"Bad flow in {flow_path.name}: {header_err}.")
        return "FAIL", {"found": 0}
    steps_err = flow_steps_error(data)
    if steps_err:
        ctx.out.line(f"Bad flow in {flow_path.name}: {steps_err}.")
        return "FAIL", {"found": 0}
    cfg = _cfg_from_flow(data)
    cfg.no_pixels = bool(getattr(ctx.args, "no_pixels", False))
    cfg.steps = str(flow_path)
    log_dir = _log_dir(ctx, root)
    frames_dir = log_dir / flow_path.stem
    cfg.frames_dir = str(frames_dir)
    out_png = frames_dir / "last.png"
    timeout = int(getattr(ctx.args, "timeout", 300) or 300)
    import_note = _ensure_imported(root, binary, timeout)
    ref_notes = _absent_ref_notes(root)
    outcome = _run_godot(root, binary, out_png, cfg, timeout)
    if cfg.no_pixels and outcome.fields.get("band") == "fail" and not outcome.fields.get("errors"):
        # Asserts-only run: no PNG is expected, so the missing last
        # frame is not a failure — the verdict rides on errors and the
        # process exit code, which assess_run already folded in. Undo
        # only the band's contribution.
        if outcome.fields.get("rc") == 0:
            outcome.status = "PASS"
            outcome.lines.append("no-pixels run: no frames expected; verdict from asserts and errors.")
    frames = sorted(p.name for p in frames_dir.glob("*.png") if p.name != "last.png")
    lines = [
        f"# shot flow: {flow_path.stem} scene={cfg.scene} seed={cfg.seed} floor={cfg.floor} "
        f"shots={_count_ops(data.get('steps', []), 'shot')}",
    ]
    if import_note:
        lines.append(import_note)
    lines += ref_notes
    lines += outcome.lines + [
        f"frames: {len(frames)} in {_rel(root, frames_dir)}/"
        + (f" ({', '.join(frames[:8])}" + (f", +{len(frames) - 8} more" if len(frames) > 8 else "") + ")" if frames else ""),
    ]
    ctx.out.extend(lines)
    fields = dict(outcome.fields)
    fields["flow"] = flow_path.stem
    fields["frames"] = len(frames)
    if outcome.fields.get("found", 1):
        log_file = _write_run_log(root, log_dir, lines, outcome.status, fields)
        ctx.out.line(f"run log: {_rel(root, log_file)} (read it back with `gameright look summary shots`)")
    return outcome.status, fields
