from __future__ import annotations
import json
import os
import shutil
from pathlib import Path
from gameright.core.found import Found, _clip, _missing_root, _rel, _root
from ..driver import (
    _absent_ref_notes,
    _ensure_imported,
    _log_dir,
    _preflight,
    _run_godot,
    _write_run_log,
)
from ..flows import _cfg_from_flow, _flows_by_name, flow_header_error, load_flow
from ..parse import _float, _int
from ..protocol import FLOW_DIR, SHOT_MARK_RE, scan_output
from .textsize import TEXTSIZE_DATA, textsize_config_error, textsize_summarize
from .textsize_covers import _load_json_object, build_textsize, textsize_cover_error, textsize_covers


def textsize(ctx) -> tuple[str, dict]:
    args = ctx.args
    root = _root(ctx)
    if not root.is_dir():
        found = _missing_root(root, "the textsize check")
        ctx.out.extend(found.lines)
        return found.status, found.fields
    cfg_path = root / TEXTSIZE_DATA
    if not cfg_path.is_file():
        ctx.out.line(f"No {_rel(root, cfg_path)} under this root.")
        ctx.out.line("Textsize reads its screens, viewports and floors from that file; "
                     "a tree without it has no text-size contract to check.")
        return "INFO", {"found": 0}
    cfg, failure = _load_json_object(
        ctx, root, cfg_path,
        "Textsize reads its screens, viewports and floors from an "
        "object in that file; a bare value has no text-size "
        "contract to check.",
    )
    if failure is not None:
        return failure
    # Refusals below (a bad --min, a config or cover that fails
    # validation, an unknown viewport or flow, a named flow whose
    # header is bad) are FAIL, like this command's unreadable-config
    # refusal above and every sibling shot refusal: the user named
    # the thing and it cannot be used, so a driver chaining on the
    # exit code must not proceed as if a check had run. Only the
    # absent-config answer above stays INFO — nothing was named
    # against state that does not exist. (Round-17 audit F1.)
    min_override, err = _float(getattr(args, "min", ""), 0.0)
    if err:
        ctx.out.line(f"Bad --min: {err}.")
        return "FAIL", {"found": 0}
    if min_override > 0:
        cfg["min_css"] = min_override
    cfg_err = textsize_config_error(cfg)
    if cfg_err:
        ctx.out.line(f"Bad config in {_rel(root, cfg_path)}: {cfg_err}.")
        return "FAIL", {"found": 0}
    cover_err = textsize_cover_error(cfg)
    if cover_err:
        ctx.out.line(f"Bad cover in {_rel(root, cfg_path)}: {cover_err}.")
        return "FAIL", {"found": 0}
    gate = bool(getattr(args, "gate", False))
    vps = [v for v in str(getattr(args, "viewport", "") or "").split(",") if v] or (
        list(cfg.get("gate", [])) if gate else list(cfg["viewports"]))
    flows = [f for f in str(getattr(args, "flow", "") or "").split(",") if f] or list(cfg.get("flows", []))
    known = _flows_by_name(root)
    unknown = [v for v in vps if v not in cfg["viewports"]] + [f for f in flows if f not in known]
    if unknown:
        ctx.out.line("Unknown viewport or flow: " + ", ".join(unknown) + ".")
        return "FAIL", {"found": 0}
    src = str(getattr(args, "from_dir", "") or "")
    out_arg = getattr(args, "out", None)
    out = (Path(src).expanduser() if src else
           Path(str(out_arg)).expanduser() if out_arg else _log_dir(ctx, root) / ".." / "textsize" / "run")
    out = Path(os.path.normpath(out))
    run_errors: list[str] = []
    if not src:
        for name in flows:
            header_err = flow_header_error(known[name])
            if header_err:
                ctx.out.line(f"Bad flow in {FLOW_DIR}/{name}.json: {header_err}.")
                return "FAIL", {"found": 0}
        binary, blocked = _preflight(root, str(getattr(args, "godot", "") or ""))
        if blocked is not None:
            ctx.out.extend(blocked.lines)
            return blocked.status, blocked.fields
        timeout = int(getattr(args, "timeout", 300) or 300)
        _ensure_imported(root, binary, timeout)
        for note in _absent_ref_notes(root):
            ctx.out.line(note)
        for vp in vps:
            w, h, dpr = cfg["viewports"][vp]
            for name in flows:
                fdir = out / vp / name
                shutil.rmtree(fdir, ignore_errors=True)
                fdir.mkdir(parents=True, exist_ok=True)
                flow_path = root / FLOW_DIR / f"{name}.json"
                cfg_run = _cfg_from_flow(known[name])
                cfg_run.width, cfg_run.height = int(w * float(dpr)), int(h * float(dpr))
                cfg_run.texts = True
                cfg_run.dpr = float(dpr)
                cfg_run.steps = str(flow_path)
                cfg_run.frames_dir = str(fdir)
                outcome = _run_godot(root, binary, fdir / "last.png", cfg_run, timeout)
                if outcome.status != "PASS":
                    run_errors.append(f"{vp} {name}: {outcome.status}")
    rep = textsize_summarize(out, cfg)
    cov = textsize_covers(out, cfg, vps)
    compare = str(getattr(args, "compare", "") or "")
    old = textsize_summarize(Path(compare).expanduser(), cfg) if compare else None
    found = build_textsize(root, cfg, rep, cov, vps=vps, gate=gate,
                           run_errors=run_errors, old=old)
    out.mkdir(parents=True, exist_ok=True)
    (out / "report.json").write_text(
        json.dumps({"min_css": cfg["min_css"], "screens": rep, "cover": cov}, indent=1) + "\n",
        encoding="utf-8",
    )
    ctx.out.extend(found.lines)
    ctx.out.line(f"report: {out / 'report.json'}")
    return found.status, found.fields
