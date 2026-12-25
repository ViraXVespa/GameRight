from __future__ import annotations
import hashlib
import json
import re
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
from ..protocol import FLOW_DIR, SHOT_MARK_RE, scan_output
from .textsize_covers import _load_json_object


TUTORIAL_DATA = "tools/data/tutorial_shots.json"


TUTORIAL_ID_RE = re.compile(r"^[a-z][a-z0-9_]*$")


def _flow_shot_names(flow: dict) -> set[str]:
    """Every shot name a flow produces, including inside repeats."""
    names: set[str] = set()

    def walk(steps: list) -> None:
        for step in steps:
            if isinstance(step, dict):
                if step.get("op") == "shot" and step.get("name"):
                    names.add(str(step["name"]))
                if isinstance(step.get("steps"), list):
                    walk(step["steps"])

    walk(flow.get("steps", []) if isinstance(flow, dict) else [])
    return names


def tutorial_problems(root: Path, data: dict) -> list[str]:
    """Manifest mistakes, checked without running the game."""
    problems: list[str] = []
    dest = str(data.get("dest", ""))
    if not dest or dest.startswith(("/", "\\")) or ".." in Path(dest).parts:
        problems.append(f"dest {dest!r} must be a folder inside the tree")
    topics = data.get("topics")
    if not isinstance(topics, dict) or not topics:
        problems.append("topics is empty")
        return problems
    for tid, spec in sorted(topics.items()):
        if not TUTORIAL_ID_RE.match(tid):
            problems.append(f"{tid}: id must be lower_snake")
            continue
        if not isinstance(spec, dict):
            problems.append(f"{tid}: topic must name a flow and a shot")
            continue
        flow_name, shot = str(spec.get("flow", "")), str(spec.get("shot", ""))
        path = root / FLOW_DIR / f"{flow_name}.json"
        flow = load_flow(path)
        if flow is None:
            problems.append(f"{tid}: no flow {flow_name} in {FLOW_DIR}")
        else:
            header_err = flow_header_error(flow)
            if header_err:
                problems.append(f"{tid}: flow {flow_name} header {header_err}")
            elif shot not in _flow_shot_names(flow):
                problems.append(f"{tid}: flow {flow_name} has no shot {shot!r}")
    return problems


def tutorial(ctx) -> tuple[str, dict]:
    args = ctx.args
    root = _root(ctx)
    if not root.is_dir():
        found = _missing_root(root, "the tutorial manifest")
        ctx.out.extend(found.lines)
        return found.status, found.fields
    data_path = root / TUTORIAL_DATA
    if not data_path.is_file():
        ctx.out.line(f"No {_rel(root, data_path)} under this root.")
        ctx.out.line("Tutorial shots are driven by that manifest "
                     "(a dest folder and one flow+shot per topic); this tree has none.")
        return "INFO", {"found": 0}
    data, failure = _load_json_object(
        ctx, root, data_path,
        "The tutorial manifest is an object in that file "
        "(a dest folder and one flow+shot per topic); a bare "
        "value has no topics to check.",
    )
    if failure is not None:
        return failure
    problems = tutorial_problems(root, data)
    topics = data.get("topics", {}) if isinstance(data.get("topics"), dict) else {}
    if problems or not bool(getattr(args, "run", False)):
        lines = [f"# shot tutorial: {len(topics)} topic(s), problems={len(problems)}"]
        lines += [f"  {p}" for p in problems]
        if not problems:
            lines.append("manifest checks pass; --run captures the frames.")
        ctx.out.extend(lines)
        return ("FAIL" if problems else "PASS"), {
            "topics": len(topics), "problems": len(problems), "found": 1}
    out_arg = getattr(args, "out", None)
    out = Path(str(out_arg)).expanduser() if out_arg else root / "_out" / "tutorial"
    if not out.is_absolute():
        out = root / out
    try:
        rel_out = out.resolve().relative_to(root.resolve())
    except ValueError:
        rel_out = None
    if rel_out is not None and rel_out.parts and rel_out.parts[0] == "assets":
        ctx.out.line(f"Refused: {out} is under assets/ — tooling never writes there.")
        return "FAIL", {"found": 1}
    binary, blocked = _preflight(root, str(getattr(args, "godot", "") or ""))
    if blocked is not None:
        ctx.out.extend(blocked.lines)
        return blocked.status, blocked.fields
    timeout = int(getattr(args, "timeout", 600) or 600)
    _ensure_imported(root, binary, timeout)
    for note in _absent_ref_notes(root):
        ctx.out.line(note)
    log_dir = _log_dir(ctx, root)
    by_flow: dict[str, list[str]] = {}
    for tid, spec in topics.items():
        by_flow.setdefault(str(spec.get("flow", "")), []).append(tid)
    run_problems: list[str] = []
    frames_for: dict[str, Path] = {}
    for flow_name, ids in sorted(by_flow.items()):
        flow_path = root / FLOW_DIR / f"{flow_name}.json"
        fdir = log_dir / flow_name
        fdir.mkdir(parents=True, exist_ok=True)
        flow_data = load_flow(flow_path)
        if flow_data is None:
            run_problems.append(f"flow {flow_name} is not readable JSON")
            continue
        header_err = flow_header_error(flow_data)
        if header_err:
            # The run coerces the header it loads HERE, so the
            # header is checked here: tutorial_problems validated
            # the file it read, but _cfg_from_flow's bare int()
            # coercions assume a check on THIS read — without one,
            # a bad header reaching this load died as a traceback
            # mid-run (the GR-04 sweep's _cfg_from_flow finding).
            run_problems.append(f"flow {flow_name} header {header_err}")
            continue
        cfg = _cfg_from_flow(flow_data)
        cfg.steps = str(flow_path)
        cfg.frames_dir = str(fdir)
        outcome = _run_godot(root, binary, fdir / "last.png", cfg, timeout)
        if outcome.status != "PASS":
            run_problems.append(f"flow {flow_name} did not run clean ({outcome.status})")
            continue
        for tid in ids:
            shot = str(topics[tid].get("shot", ""))
            hits = sorted(fdir.glob(f"*-{shot}.png")) or sorted(fdir.glob(f"{shot}.png"))
            if hits:
                frames_for[tid] = hits[0]
            else:
                run_problems.append(f"{tid}: flow {flow_name} wrote no frame for shot {shot!r}")
    if run_problems:
        lines = ["# shot tutorial: the run did not produce every frame"]
        lines += [f"  {p}" for p in run_problems]
        ctx.out.extend(lines)
        return "FAIL", {"topics": len(topics), "problems": len(run_problems), "found": 1}
    out.mkdir(parents=True, exist_ok=True)
    staged: dict[str, dict] = {}
    for tid in sorted(topics):
        src_frame = frames_for[tid]
        target = out / f"{tid}.png"
        shutil.copy2(src_frame, target)
        staged[tid] = {
            "file": target.name, "flow": str(topics[tid].get("flow", "")),
            "shot": str(topics[tid].get("shot", "")),
            "sha256": hashlib.sha256(target.read_bytes()).hexdigest(),
        }
    (out / "tutorial_shots.json").write_text(
        json.dumps({"dest": data.get("dest", ""), "topics": staged}, indent=1) + "\n",
        encoding="utf-8",
    )
    lines = [f"# shot tutorial: staged {len(staged)} frame(s) in {out}"]
    lines += [f"  {tid}: {s['file']} (flow {s['flow']}, shot {s['shot']})"
              for tid, s in sorted(staged.items())]
    lines.append(f"staged manifest: {out / 'tutorial_shots.json'} "
                 f"(copy it to {data.get('dest', '')} when it looks right)")
    ctx.out.extend(lines)
    return "PASS", {"topics": len(staged), "problems": 0, "found": 1}
