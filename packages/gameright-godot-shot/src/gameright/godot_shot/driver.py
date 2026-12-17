"""Driving Godot: preflight, the import-on-demand pass, the run
itself (with its run log), and the capture / flow command handlers
on top of that machinery."""
from __future__ import annotations

import re
import shutil
import subprocess
from datetime import datetime
from pathlib import Path

from gameright.core import contract, enginefact
from gameright.core.found import Found, _missing_root, _rel, _root

from .flows import (
    SCENE_DATA,
    _cfg_from_flow,
    _count_ops,
    flow_files,
    flow_header_error,
    flow_steps_error,
    load_flow,
    load_scenes,
)
from .images import _bad_png_out
from .parse import _float
from .protocol import (
    FLOW_DIR,
    RunOutcome,
    ShotConfig,
    _display_wrap,
    assess_run,
    capture_argv,
    godot_binary,
)

JOB = "shots"


def _write_run_log(root: Path, log_dir: Path, lines: list[str], status: str, fields: dict,
                   engine_output: str | None = None) -> Path:
    """Append one run to the demo-layout run log under log_dir's job folder.

    The layout is the one ``gameright look summary`` reads: a stamped summary
    file plus a newest-first index.txt row, in ``<root>/_logs/shots/``
    by default (redirect with --log-dir, e.g. when the root is a
    read-only reference tree). When the caller hands over the run's
    full engine output, it is kept verbatim in a sibling
    <stamp>-<job>-engine.log and named in the body: the summary's
    lines are an extract (the SHOT protocol lines and the first
    errors), and a run whose engine said more than that — the game's
    own plain narration of its state, say — must not lose the rest
    (#389).
    """
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    name = f"{stamp}-{JOB}.txt"
    log_dir.mkdir(parents=True, exist_ok=True)
    shown = list(lines)
    if engine_output is not None:
        engine_name = f"{stamp}-{JOB}-engine.log"
        (log_dir / engine_name).write_text(engine_output, encoding="utf-8")
        shown.append(f"engine log: {engine_name} "
                     "(the run's full engine output, kept beside this log)")
    body = "\n".join(shown + [contract.format_result(status, **fields)]) + "\n"
    (log_dir / name).write_text(body, encoding="utf-8")
    index = log_dir / "index.txt"
    note = " ".join(f"{k}={v}" for k, v in fields.items() if k in ("band", "errors", "frames"))
    row = f"{stamp}\t{status}\t{name}\t{note}\n"
    old = ""
    if index.is_file():
        old = index.read_text(encoding="utf-8", errors="replace")
    head, _, rest = old.partition("\n")
    if head.startswith("#"):
        index.write_text(head + "\n" + row + rest, encoding="utf-8")
    else:
        index.write_text(row + old, encoding="utf-8")
    return log_dir / name


def _preflight(root: Path, godot_arg: str) -> tuple[str, Found | None]:
    """(binary, None) when a run can start, else ("", the INFO result)."""
    if not root.is_dir():
        return "", _missing_root(root, "a shot run")
    if not (root / "project.godot").is_file():
        # The tree's engine fact (issue #949): when the tree
        # declares an engine, the refusal names it — the
        # declared engine is the reason this Godot surface
        # stands down, stated instead of left to inference.
        # No fact stands: the standing words, unchanged.
        engine, declared, problem = enginefact.tree_engine(root)
        if problem is not None:
            return "", Found(
                lines=[problem],
                fields={"root": str(root), "found": 0},
            )
        if declared and engine == enginefact.GODOT:
            lines = [
                f"No project.godot under {root}.",
                "The tree declares engine: godot in SETUP_NOTES.md, "
                "but no project.godot stands at its root — the "
                "declaration and the tree disagree, and a shot run "
                "launches the project.godot, not the declaration.",
            ]
        elif declared:
            lines = [
                f"No project.godot under {root}.",
                f"The tree declares engine: {engine} in "
                "SETUP_NOTES.md; shot runs launch a Godot project, "
                "and this tree declares it serves another engine. "
                "Pass --root with a Godot game repo tree.",
            ]
        else:
            lines = [
                f"No project.godot under {root}.",
                "Shot runs launch a Godot project; pass --root with a game repo tree.",
            ]
        return "", Found(
            lines=lines,
            fields={"root": str(root), "found": 0},
        )
    binary = godot_binary(godot_arg)
    # A resolved binary is judged by what it is: a path —
    # carrying either platform's separator — must stand as
    # a file; a bare name must stand on PATH. The separator
    # test once read only "/", so on Windows a resolved
    # C:\... path fell through to the name judgement and
    # every standing binary was refused (issue #946).
    is_path = "/" in binary or "\\" in binary
    if not binary or (is_path and not Path(binary).is_file()) or (
        not is_path and shutil.which(binary) is None
    ):
        return "", Found(
            lines=[
                "No Godot binary found (looked at --godot, $GODOT_BIN, PATH, and the pinned install).",
                "Install Godot 4 or pass --godot with the binary's path.",
            ],
            fields={"root": str(root), "found": 0},
        )
    return binary, None


def _needs_import(root: Path) -> bool:
    """True when the tree has never been imported (no .godot/imported)."""
    return not (root / ".godot" / "imported").is_dir()


def _ensure_imported(root: Path, binary: str, timeout: int) -> str:
    """Run a Godot import pass on a fresh tree; returns a note line.

    A shot run on an unimported tree dies mid-boot (the engine imports
    and restarts under the shot driver), so capture and flow import
    first — the same order the demo's gate applies. Returns "" when
    the tree was already imported or the pass ran clean, else a
    plain-words line about what happened.
    """
    if not _needs_import(root):
        return ""
    try:
        proc = subprocess.run(
            [binary, "--headless", "--path", str(root), "--import"],
            capture_output=True, text=True, errors="replace", timeout=max(30, timeout),
        )
    except (subprocess.TimeoutExpired, OSError) as exc:
        return f"import pass did not complete ({exc}); the shot run may fail."
    if proc.returncode != 0:
        return f"import pass exited {proc.returncode}; the shot run may fail."
    return "first boot on this tree: ran a Godot import pass first."


_AUTOLOAD_ENTRY = re.compile(r'^([A-Za-z_]\w*)\s*=\s*"\*?(res://[^"]+)"')
_PLUGIN_ENABLED = re.compile(r"enabled\s*=\s*PackedStringArray\((.*?)\)", re.S)
_PLUGIN_PATH = re.compile(r'"(res://[^"]+)"')


def _project_section(text: str, section: str) -> str:
    """One [section]'s body text from project.godot ("" when absent)."""
    body: list[str] = []
    current = ""
    for raw in text.splitlines():
        stripped = raw.strip()
        if stripped.startswith("[") and stripped.endswith("]"):
            current = stripped[1:-1].strip()
            continue
        if current == section:
            body.append(raw)
    return "\n".join(body)


def _absent_ref_notes(root: Path) -> list[str]:
    """Preflight notes for project.godot entries pointing outside the tree.

    An autoload whose file is not in the tree makes every run print
    an engine ERROR, and the verdict counts errors — so a fresh
    clone whose project registers an addon the tree does not carry
    (the godot_ai helper, fetched by the project's own setup rather
    than committed) fails every shot with no hint at the cause. An
    enabled editor plugin in the same state breaks the import pass,
    which runs the editor. Name each missing path before the run so
    the ERROR lines are expected, not opaque. The run still
    proceeds: providing the file, or dropping the declaration, is
    the tree's call.
    """
    project = root / "project.godot"
    if not project.is_file():
        return []
    text = project.read_text(encoding="utf-8", errors="replace")
    notes: list[str] = []
    for raw in _project_section(text, "autoload").splitlines():
        entry = _AUTOLOAD_ENTRY.match(raw.strip())
        if entry is None:
            continue
        name, res_path = entry.groups()
        if not (root / res_path[len("res://"):]).exists():
            notes.append(
                f"preflight: project.godot declares autoload {name} at {res_path}, "
                "which is not in this tree. Every run will print an autoload ERROR "
                "for it, and the shot verdict counts errors, so expect this run to "
                "fail on that line unless the tree provides the file (an addon "
                "fetched by the project's own setup, not committed, is the usual "
                "cause on a fresh clone)."
            )
    enabled = _PLUGIN_ENABLED.search(_project_section(text, "editor_plugins"))
    if enabled is not None:
        for res_path in _PLUGIN_PATH.findall(enabled.group(1)):
            if not (root / res_path[len("res://"):]).exists():
                notes.append(
                    f"preflight: project.godot enables the editor plugin at {res_path}, "
                    "which is not in this tree. The import pass runs the editor, so "
                    "expect ERROR lines for the missing plugin there unless the tree "
                    "provides the file."
                )
    return notes


def _run_godot(
    root: Path,
    binary: str,
    out_png: Path,
    cfg: ShotConfig,
    timeout: int,
) -> RunOutcome:
    argv = _display_wrap(capture_argv(binary, root, out_png, cfg), cfg.no_pixels)
    try:
        proc = subprocess.run(
            argv, capture_output=True, text=True, errors="replace",
            timeout=max(10, timeout),
        )
        output = (proc.stdout or "") + (proc.stderr or "")
        return assess_run(root=root, out_png=out_png, returncode=proc.returncode, output=output)
    except subprocess.TimeoutExpired as exc:
        output = ""
        if exc.output:
            output += exc.output.decode("utf-8", "replace") if isinstance(exc.output, bytes) else exc.output
        if exc.stderr:
            output += exc.stderr.decode("utf-8", "replace") if isinstance(exc.stderr, bytes) else exc.stderr
        return assess_run(root=root, out_png=out_png, returncode=None, output=output, timed_out=True)
    except OSError as exc:
        return RunOutcome(
            lines=[f"Godot could not be started: {exc}"],
            status="INFO",
            fields={"found": 0},
        )


def _log_dir(ctx, root: Path) -> Path:
    arg = getattr(ctx.args, "log_dir", None)
    if arg:
        return Path(str(arg)).expanduser()
    return root / "_logs" / JOB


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
