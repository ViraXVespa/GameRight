"""``wdb shot``: screenshots and image evidence, rebuilt from the demo.

The tools audit assigns the shot group "shots + bake-check + perf
visuals" — evidence production. This module is the screenshot and
image-QA half of the demo's shots.py, plus bake.py's check, rebuilt on
the registry (stdlib-only; the PNG work is in ``pngimg.py``):

    capture    a posed-camera postcard of one scene (shots.py capture)
    flow       one scripted shot flow, frames + asserts (shots.py flow)
    flows      the flow survey: one line per flow, no pictures
    diff       before/after pixel diff of two PNGs or folders
    crop       one region of a shot, enlarged (shots.py crop)
    inspect    named image facts: describe / blank / contrast
    gaps       UI states with no shot flow (shots.py gaps)
    bake-check committed bake PNGs vs their stamps (bake.py check)

Capture and flow drive the game through the demo's shot protocol: the
tool launches Godot with ``--wdb-shot-*`` user args and the game's own
shot driver poses the camera, runs flow steps, and writes the PNGs.
That protocol is the contract; any Godot project that implements it
can be shot with these commands. Everything takes ``--root`` the way
the look group does, and a tree or file that is not there degrades to
a plain-words INFO result with exit 0 — except where the check *is*
the verdict (a stale bake, a diff over its limit), which is FAIL.

Deliberately not in this batch, by name: movie (Godot movie-maker
clips), ocr (its Tesseract binary is now a declared, required dep
in deps.toml — the port itself is a later shot batch), textsize (reads flow text
artifacts; its own batch), review (an isolated-session second opinion
— agent workflows own that now), show and tutorial (desktop staging
rituals, game-specific), the full-map sweep stitch, shot zoom's
multi-region montage (crop covers the single-region evidence need),
gaps --changed and the publish-manifest checks, bake inputs-staleness
and the leak/roof/soles analyses (game-side data; the stamp check is
the reusable pattern), and the perf visuals (they need a real renderer
and the game's own walks — they belong to the perf batch).
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

from . import contract, pngimg
from .look import Found, _clip, _missing_root, _rel, _root

JOB = "shots"
WARN_BYTES = 2048
ERROR_NEEDLES = (
    "SCRIPT ERROR:",
    "Parse Error",
    "Compile Error",
    "ERROR: Failed to",
    "SHADER ERROR:",
    "Shader compilation failed",
)
SCENES = ("dungeon", "camp", "hub", "title", "splash", "fs_gate")
FLOW_KEYS = ("scene", "hud", "zoom", "settle_ms", "seed", "floor", "px", "pz", "width", "height", "fixed_fps")
FLOW_DIR = "tools/data/shot-flows"


# --------------------------------------------------------------------------
# small parsing helpers (registry args are str/int; floats arrive as text)
# --------------------------------------------------------------------------


def _float(text: object, default: float) -> tuple[float, str]:
    """Parse a float arg; (value, "") or (default, plain-words error)."""
    if text in (None, ""):
        return default, ""
    try:
        return float(str(text)), ""
    except ValueError:
        return default, f"{text!r} is not a number"


def _box(text: object) -> tuple[tuple[int, int, int, int] | None, str]:
    """Parse "X,Y,W,H"; (box, "") or (None, plain-words error)."""
    try:
        parts = [int(v) for v in str(text).replace(" ", "").split(",")]
    except ValueError:
        parts = []
    if len(parts) != 4 or parts[2] <= 0 or parts[3] <= 0:
        return None, f"{text!r} is not a box: want X,Y,W,H with W,H > 0 (example 40,20,200,48)"
    return (parts[0], parts[1], parts[2], parts[3]), ""


def _masks(text: object) -> tuple[list[tuple[int, int, int, int]], str]:
    """Parse "X,Y,W,H;X,Y,W,H" ignore rectangles (1920x1080 reference px)."""
    if not text:
        return [], ""
    out = []
    for piece in str(text).split(";"):
        box, err = _box(piece)
        if err:
            return [], f"bad --mask: {err}"
        out.append(box)  # type: ignore[arg-type]
    return out, ""


# --------------------------------------------------------------------------
# capture / flow — driving Godot through the --wdb-shot protocol
# --------------------------------------------------------------------------


@dataclass
class ShotConfig:
    scene: str = "dungeon"
    seed: int = 42
    floor: int = 1
    zoom: float = 1.0
    px: str = ""
    pz: str = ""
    scale: int = 100
    width: int = 0
    height: int = 0
    settle_ms: int = 1000
    hud: int = -1
    fixed_fps: int = 0
    aim_line: bool = False
    no_pixels: bool = False
    steps: str = ""  # flow JSON path, for flow runs
    frames_dir: str = ""


def godot_binary(explicit: str = "") -> str:
    """Resolve the Godot binary: --godot, $GODOT_BIN, then PATH."""
    if explicit:
        return explicit
    env = os.environ.get("GODOT_BIN", "")
    if env:
        return env
    return shutil.which("godot") or ""


def _scene_flag(scene: str) -> str:
    if scene in ("camp", "hub"):
        return "camp"
    if scene in ("title", "splash", "fs_gate"):
        return scene
    return "dungeon"


def capture_argv(binary: str, root: Path, out_png: Path, cfg: ShotConfig) -> list[str]:
    """The Godot command line for one shot run (pure; the demo's protocol)."""
    if cfg.no_pixels:
        head = ["--headless", "--display-driver", "headless", "--audio-driver", "Dummy"]
    else:
        head = ["--audio-driver", "Dummy", "--rendering-method", "gl_compatibility",
                "--rendering-driver", "opengl3"]
    if cfg.fixed_fps > 0:
        head += ["--fixed-fps", str(cfg.fixed_fps)]
    args = head + [
        "--path", str(root),
        "--",
        "--wdb-shot",
        f"--wdb-shot-seed={max(1, cfg.seed)}",
        "--wdb-shot-show=0",
        f"--wdb-shot-floor={max(1, cfg.floor)}",
        f"--wdb-shot-out={out_png}",
        f"--wdb-shot-scale={cfg.scale}",
        f"--wdb-shot-settle-ms={max(0, cfg.settle_ms)}",
        f"--wdb-shot-scene={_scene_flag(cfg.scene)}",
        f"--wdb-shot-zoom={cfg.zoom}",
    ]
    if cfg.hud >= 0:
        args.append(f"--wdb-shot-hud={1 if cfg.hud else 0}")
    if cfg.width > 0:
        args.append(f"--wdb-shot-width={cfg.width}")
    if cfg.height > 0:
        args.append(f"--wdb-shot-height={cfg.height}")
    if cfg.px != "":
        args.append(f"--wdb-shot-px={cfg.px}")
    if cfg.pz != "":
        args.append(f"--wdb-shot-pz={cfg.pz}")
    if cfg.steps:
        args.append(f"--wdb-shot-steps={Path(cfg.steps).resolve()}")
    if cfg.frames_dir:
        args.append(f"--wdb-shot-frames={Path(cfg.frames_dir).resolve()}")
    if cfg.no_pixels:
        args.append("--wdb-shot-nopix=1")
    if not cfg.aim_line:
        args.append("--wdb-shot-aim=0")
    return [binary] + args


def _display_wrap(argv: list[str], no_pixels: bool) -> list[str]:
    """Wrap with xvfb-run when a pixel run has no display to render on."""
    if no_pixels or os.environ.get("DISPLAY"):
        return argv
    xvfb = shutil.which("xvfb-run")
    if xvfb:
        return [xvfb, "-a"] + argv
    return argv


def png_band(nbytes: int, width: int, height: int) -> str:
    """The demo's shot health band: fail / warn (suspiciously small) / good."""
    if nbytes <= 0 or width <= 0 or height <= 0:
        return "fail"
    if nbytes < WARN_BYTES:
        return "warn"
    return "good"


def scan_output(text: str) -> tuple[list[str], list[str]]:
    """(SHOT lines, error lines) in a Godot run's combined output."""
    shots = [ln for ln in text.splitlines() if ln.startswith("SHOT:")]
    errors = [ln for ln in text.splitlines() if any(n in ln for n in ERROR_NEEDLES)]
    return shots, errors


@dataclass
class RunOutcome:
    lines: list[str] = field(default_factory=list)
    status: str = "INFO"
    fields: dict = field(default_factory=dict)


def assess_run(
    *,
    root: Path,
    out_png: Path,
    returncode: int | None,
    output: str,
    timed_out: bool = False,
) -> RunOutcome:
    """Verdict for one Godot shot run (pure: output text + PNG in, verdict out)."""
    shots, errors = scan_output(output)
    nbytes, width, height = 0, 0, 0
    if out_png.is_file():
        nbytes = out_png.stat().st_size
        try:
            width, height = pngimg.png_size(out_png)
        except pngimg.PngError:
            nbytes, width, height = 0, 0, 0
    band = png_band(nbytes, width, height)
    lines = [
        f"png: {_rel(root, out_png)} bytes={nbytes} size={width}x{height} band={band}",
    ]
    for ln in shots[:6]:
        lines.append(f"  {_clip(ln)}")
    if len(shots) > 6:
        lines.append(f"  ... and {len(shots) - 6} more SHOT line(s) in the run log")
    for ln in errors[:6]:
        lines.append(f"  error: {_clip(ln)}")
    if len(errors) > 6:
        lines.append(f"  ... and {len(errors) - 6} more error line(s) in the run log")
    if timed_out:
        lines.append("godot did not finish inside the timeout; the run was stopped.")
    status = "PASS"
    if timed_out or errors or band == "fail" or (returncode not in (0, None)):
        status = "FAIL"
    return RunOutcome(
        lines=lines,
        status=status,
        fields={
            "png": str(out_png),
            "bytes": nbytes,
            "width": width,
            "height": height,
            "band": band,
            "shots": len(shots),
            "errors": len(errors),
            "rc": returncode if returncode is not None else -1,
        },
    )


def _write_run_log(root: Path, log_dir: Path, lines: list[str], status: str, fields: dict) -> Path:
    """Append one run to the demo-layout run log under log_dir's job folder.

    The layout is the one ``wdb look summary`` reads: a stamped summary
    file plus a newest-first index.txt row, in ``<root>/_logs/shots/``
    by default (redirect with --log-dir, e.g. when the root is a
    read-only reference tree).
    """
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    name = f"{stamp}-{JOB}.txt"
    log_dir.mkdir(parents=True, exist_ok=True)
    body = "\n".join(lines + [contract.format_result(status, **fields)]) + "\n"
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
        return "", Found(
            lines=[
                f"No project.godot under {root}.",
                "Shot runs launch a Godot project; pass --root with a game repo tree.",
            ],
            fields={"root": str(root), "found": 0},
        )
    binary = godot_binary(godot_arg)
    if not binary or ("/" in binary and not Path(binary).is_file()) or (
        "/" not in binary and shutil.which(binary) is None
    ):
        return "", Found(
            lines=[
                "No Godot binary found (looked at --godot, $GODOT_BIN, then PATH).",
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


def _cfg_from_args(args, zoom_default: float = 1.0) -> tuple[ShotConfig, str]:
    zoom, err = _float(getattr(args, "zoom", ""), zoom_default)
    cfg = ShotConfig(
        scene=str(getattr(args, "scene", "dungeon") or "dungeon"),
        seed=int(getattr(args, "seed", 42) or 42),
        floor=int(getattr(args, "floor", 1) or 1),
        zoom=zoom,
        px=str(getattr(args, "px", "") or ""),
        pz=str(getattr(args, "pz", "") or ""),
        scale=int(getattr(args, "scale", 100) or 100),
        width=int(getattr(args, "width", 0) or 0),
        height=int(getattr(args, "height", 0) or 0),
        settle_ms=int(getattr(args, "settle_ms", 1000) or 0),
        hud=int(getattr(args, "hud", -1) if getattr(args, "hud", None) is not None else -1),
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
        return "INFO", {"found": 0}
    log_dir = _log_dir(ctx, root)
    out_arg = getattr(ctx.args, "out", None)
    if out_arg:
        out_png = Path(str(out_arg)).expanduser()
        if not out_png.is_absolute():
            out_png = root / out_png
    else:
        out_png = log_dir / f"{cfg.scene}-s{max(1, cfg.seed)}-f{max(1, cfg.floor)}.png"
    steps = str(getattr(ctx.args, "steps", "") or "")
    if steps:
        steps_path = Path(steps).expanduser()
        if not steps_path.is_absolute():
            steps_path = root / steps_path
        if not steps_path.is_file():
            ctx.out.line(f"Steps file not found: {steps_path}. A shot flow is a JSON file of steps; see `wdb shot flows`.")
            return "INFO", {"found": 0}
        cfg.steps = str(steps_path)
        frames = getattr(ctx.args, "frames_dir", None)
        cfg.frames_dir = str(Path(str(frames)).expanduser()) if frames else str(out_png.parent)
    timeout = int(getattr(ctx.args, "timeout", 180) or 180)
    import_note = _ensure_imported(root, binary, timeout)
    outcome = _run_godot(root, binary, out_png, cfg, timeout)
    lines = [f"# shot capture: scene={cfg.scene} seed={cfg.seed} floor={cfg.floor}"]
    if import_note:
        lines.append(import_note)
    lines += outcome.lines
    ctx.out.extend(lines)
    if outcome.fields.get("found", 1):
        log_file = _write_run_log(root, log_dir, lines, outcome.status, outcome.fields)
        ctx.out.line(f"run log: {_rel(root, log_file)} (read it back with `wdb look summary shots`)")
    return outcome.status, outcome.fields


# --------------------------------------------------------------------------
# flow / flows — scripted shot flows
# --------------------------------------------------------------------------


def flow_files(root: Path) -> list[Path]:
    folder = root / FLOW_DIR
    if not folder.is_dir():
        return []
    return sorted(p for p in folder.glob("*.json") if p.name != "states.json")


def _count_ops(steps: object, op: str) -> int:
    if not isinstance(steps, list):
        return 0
    total = 0
    for step in steps:
        if isinstance(step, dict):
            total += 1 if step.get("op") == op else 0
            total += _count_ops(step.get("steps"), op)
    return total


def load_flow(path: Path) -> dict | None:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    return data if isinstance(data, dict) else None


def build_flows(root: Path) -> Found:
    """The flow survey: one line per flow, no pictures taken."""
    if not root.is_dir():
        return _missing_root(root, "the shot flow survey")
    files = flow_files(root)
    if not files:
        return Found(
            lines=[
                f"No shot flows under {_rel(root, root / FLOW_DIR)}/.",
                "Flows are JSON files of scripted steps (scene, input, shots, asserts); "
                "a game repo carries them in tools/data/shot-flows/.",
            ],
            fields={"root": str(root), "found": 0, "flows": 0},
        )
    lines = [f"# shot flows under {_rel(root, root / FLOW_DIR)}/ ({len(files)})"]
    bad = 0
    for path in files:
        data = load_flow(path)
        if data is None:
            bad += 1
            lines.append(f"  {path.stem}: (unreadable JSON)")
            continue
        steps = data.get("steps", [])
        about = _clip(str(data.get("about", "")), 90)
        lines.append(
            f"  {path.stem}: shots={_count_ops(steps, 'shot')} "
            f"asserts={_count_ops(steps, 'assert') + _count_ops(steps, 'assert_texts')} "
            f"covers={len(data.get('covers', []))} smoke={bool(data.get('smoke'))}"
            + (f" — {about}" if about else "")
        )
    return Found(
        lines=lines,
        status="PASS" if not bad else "INFO",
        fields={"flows": len(files), "unreadable": bad, "found": 1},
    )


def flows(ctx) -> tuple[str, dict]:
    found = build_flows(_root(ctx))
    ctx.out.extend(found.lines)
    return found.status, found.fields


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
    if not flow_path.is_file():
        known = [p.stem for p in flow_files(root)]
        ctx.out.line(f"Shot flow not found: {name}.")
        ctx.out.line("Flows here: " + (", ".join(known[:12]) if known else "(none)"))
        return "INFO", {"found": 0, "flows": len(known)}
    data = load_flow(flow_path)
    if data is None:
        ctx.out.line(f"Shot flow {flow_path.name} is not readable JSON.")
        return "INFO", {"found": 0}
    cfg = ShotConfig(no_pixels=bool(getattr(ctx.args, "no_pixels", False)))
    for key in FLOW_KEYS:
        if key not in data:
            continue
        value = data[key]
        if key == "scene":
            cfg.scene = str(value)
        elif key == "hud":
            cfg.hud = 1 if value else 0
        elif key == "zoom":
            cfg.zoom, _ = _float(value, cfg.zoom)
        elif key == "settle_ms":
            cfg.settle_ms = int(value)
        elif key == "seed":
            cfg.seed = int(value)
        elif key == "floor":
            cfg.floor = int(value)
        elif key == "px":
            cfg.px = str(value)
        elif key == "pz":
            cfg.pz = str(value)
        elif key == "width":
            cfg.width = int(value)
        elif key == "height":
            cfg.height = int(value)
        elif key == "fixed_fps":
            cfg.fixed_fps = int(value)
    cfg.steps = str(flow_path)
    log_dir = _log_dir(ctx, root)
    frames_dir = log_dir / flow_path.stem
    cfg.frames_dir = str(frames_dir)
    out_png = frames_dir / "last.png"
    timeout = int(getattr(ctx.args, "timeout", 300) or 300)
    import_note = _ensure_imported(root, binary, timeout)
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
        ctx.out.line(f"run log: {_rel(root, log_file)} (read it back with `wdb look summary shots`)")
    return outcome.status, fields


# --------------------------------------------------------------------------
# diff — before/after pixel comparison (pure)
# --------------------------------------------------------------------------


def _masked(x: int, y: int, masks: list[tuple[int, int, int, int]], scale: float) -> bool:
    for mx, my, mw, mh in masks:
        if mx * scale <= x < (mx + mw) * scale and my * scale <= y < (my + mh) * scale:
            return True
    return False


def compare_pair(
    a_path: Path,
    b_path: Path,
    tol: int = 0,
    masks: list[tuple[int, int, int, int]] | None = None,
    out_png: Path | None = None,
) -> dict:
    """Compare two PNGs. status: same | changed | size | missing | unreadable."""
    row: dict = {"name": b_path.name, "changed_px": 0, "ratio": 0.0}
    if not a_path.is_file() or not b_path.is_file():
        row["status"] = "missing"
        return row
    if hashlib.sha256(a_path.read_bytes()).digest() == hashlib.sha256(b_path.read_bytes()).digest():
        row["status"] = "same"
        return row
    try:
        ia = pngimg.read(a_path)
        ib = pngimg.read(b_path)
    except pngimg.PngError as exc:
        row["status"] = "unreadable"
        row["error"] = str(exc)
        return row
    if ia.size != ib.size:
        row.update(status="size", before=list(ia.size), after=list(ib.size), ratio=1.0)
        return row
    scale = ia.width / 1920.0
    pa, pb = ia.pixels, ib.pixels
    changed = 0
    max_delta = 0
    min_x, min_y, max_x, max_y = ia.width, ia.height, -1, -1
    heat = bytearray(len(pa)) if out_png is not None else None
    if heat is not None:
        for i in range(0, len(pa), 4):
            heat[i] = pa[i] // 2
            heat[i + 1] = pa[i + 1] // 2
            heat[i + 2] = pa[i + 2] // 2
            heat[i + 3] = 255
    for idx in range(0, len(pa), 4):
        delta = max(
            abs(pa[idx] - pb[idx]),
            abs(pa[idx + 1] - pb[idx + 1]),
            abs(pa[idx + 2] - pb[idx + 2]),
            abs(pa[idx + 3] - pb[idx + 3]),
        )
        if delta <= tol:
            continue
        px = idx // 4
        x, y = px % ia.width, px // ia.width
        if masks and _masked(x, y, masks, scale):
            continue
        changed += 1
        if delta > max_delta:
            max_delta = delta
        if x < min_x:
            min_x = x
        if x > max_x:
            max_x = x
        if y < min_y:
            min_y = y
        if y > max_y:
            max_y = y
        if heat is not None:
            heat[idx] = 255
            heat[idx + 1] = 0
            heat[idx + 2] = 0
            heat[idx + 3] = 255
    total = ia.width * ia.height
    row.update(
        status="changed" if changed else "same",
        changed_px=changed,
        ratio=round(changed / total, 6) if total else 0.0,
        max_delta=max_delta,
    )
    if changed:
        row["bbox"] = [min_x, min_y, max_x - min_x + 1, max_y - min_y + 1]
    if changed and out_png is not None and heat is not None:
        pngimg.write(out_png, pngimg.Image(ia.width, ia.height, bytes(heat)))
        row["diff_png"] = str(out_png)
    return row


def compare_dirs(
    a_dir: Path,
    b_dir: Path,
    tol: int = 0,
    masks: list[tuple[int, int, int, int]] | None = None,
    out_dir: Path | None = None,
) -> list[dict]:
    names = sorted({p.name for p in a_dir.glob("*.png")} | {p.name for p in b_dir.glob("*.png")})
    rows = []
    for name in names:
        if not (a_dir / name).is_file():
            rows.append({"status": "added", "name": name, "changed_px": 0, "ratio": 0.0})
        elif not (b_dir / name).is_file():
            rows.append({"status": "removed", "name": name, "changed_px": 0, "ratio": 0.0})
        else:
            out_png = (out_dir / (name[:-4] + ".diff.png")) if out_dir else None
            rows.append(compare_pair(a_dir / name, b_dir / name, tol, masks, out_png))
    return rows


def build_diff(
    before: Path,
    after: Path,
    *,
    tol: int = 0,
    max_ratio: float | None = None,
    masks: list[tuple[int, int, int, int]] | None = None,
    out_dir: Path | None = None,
) -> Found:
    if not before.exists() or not after.exists():
        missing = before if not before.exists() else after
        return Found(
            lines=[
                f"Not found: {missing}.",
                "Diff compares two PNGs, or two folders of PNGs paired by file name.",
            ],
            fields={"found": 0},
        )
    if before.is_dir() != after.is_dir():
        return Found(
            lines=["Give two PNG files or two folders of PNGs — one of each does not pair up."],
            fields={"found": 0},
        )
    if before.is_dir():
        rows = compare_dirs(before, after, tol, masks, out_dir)
    else:
        out_png = (out_dir / (after.stem + ".diff.png")) if out_dir else None
        rows = [compare_pair(before, after, tol, masks, out_png)]
    bad = [r for r in rows if r["status"] in ("size", "missing", "added", "removed", "unreadable")]
    over = [r for r in rows if max_ratio is not None and r["ratio"] > max_ratio]
    changed_rows = [r for r in rows if r["status"] == "changed"]
    if bad or over:
        status = "FAIL"
    elif changed_rows:
        status = "INFO"
    else:
        status = "PASS"
    lines = [f"# shot diff: {before} vs {after} tol={tol}"]
    for r in rows:
        line = f"  {r['status']:<10} {r['name']} changed_px={r['changed_px']} ratio={r['ratio']}"
        if r["status"] == "changed":
            line += f" max_delta={r.get('max_delta')} bbox={r.get('bbox')}"
        if r.get("diff_png"):
            line += f" diff={r['diff_png']}"
        if r.get("error"):
            line += f" ({r['error']})"
        lines.append(line)
    if max_ratio is not None:
        lines.append(f"limit: max-ratio={max_ratio}; over it: {len(over)}")
    return Found(
        lines=lines,
        status=status,
        fields={
            "frames": len(rows),
            "same": sum(1 for r in rows if r["status"] == "same"),
            "changed": len(changed_rows),
            "bad": len(bad),
            "found": 1,
        },
    )


def diff(ctx) -> tuple[str, dict]:
    args = ctx.args
    masks, mask_err = _masks(getattr(args, "mask", ""))
    max_ratio, ratio_err = _float(getattr(args, "max_ratio", ""), -1.0)
    if mask_err or ratio_err:
        ctx.out.line(f"Bad argument: {mask_err or ratio_err}.")
        return "INFO", {"found": 0}
    out_arg = getattr(args, "out", None)
    found = build_diff(
        Path(str(args.before)).expanduser(),
        Path(str(args.after)).expanduser(),
        tol=int(getattr(args, "tol", 0) or 0),
        max_ratio=None if max_ratio < 0 else max_ratio,
        masks=masks,
        out_dir=Path(str(out_arg)).expanduser() if out_arg else None,
    )
    ctx.out.extend(found.lines)
    return found.status, found.fields


# --------------------------------------------------------------------------
# crop — one region, enlarged (pure)
# --------------------------------------------------------------------------


def build_crop(png: Path, box_text: str, zoom: int = 2, out: Path | None = None) -> Found:
    if not png.is_file():
        return Found(
            lines=[f"Not found: {png}. Crop reads one PNG file."],
            fields={"found": 0},
        )
    box, err = _box(box_text)
    if err:
        return Found(lines=[f"Bad --box: {err}."], fields={"found": 0})
    if not 1 <= zoom <= 16:
        return Found(
            lines=[f"--zoom {zoom} is outside 1-16. Zoom is a whole-number enlargement."],
            fields={"found": 0},
        )
    try:
        image = pngimg.read(png)
    except pngimg.PngError as exc:
        return Found(lines=[f"{png.name} is not readable: {exc}."], fields={"found": 0})
    x, y, w, h = box  # type: ignore[misc]
    cx0, cy0 = max(0, x), max(0, y)
    cx1, cy1 = min(image.width, x + w), min(image.height, y + h)
    if cx1 <= cx0 or cy1 <= cy0:
        return Found(
            lines=[f"Box {box_text} does not overlap the {image.width}x{image.height} image."],
            fields={"found": 0},
        )
    clamped = (cx0, cy0, cx1 - cx0, cy1 - cy0) != (x, y, w, h)
    cw, ch = cx1 - cx0, cy1 - cy0
    src = image.pixels
    out_w, out_h = cw * zoom, ch * zoom
    out_px = bytearray(out_w * out_h * 4)
    for oy in range(out_h):
        sy = cy0 + oy // zoom
        src_row = sy * image.width * 4
        dst_row = oy * out_w * 4
        for ox in range(out_w):
            sx = cx0 + ox // zoom
            s = src_row + sx * 4
            d = dst_row + ox * 4
            out_px[d : d + 4] = src[s : s + 4]
    target = out if out is not None else png.with_name(png.stem + ".crop.png")
    pngimg.write(target, pngimg.Image(out_w, out_h, bytes(out_px)))
    lines = [
        f"# shot crop: {png.name} box={cx0},{cy0},{cw},{ch}" + (" (clamped to the image)" if clamped else ""),
        f"out: {target} size={out_w}x{out_h} zoom={zoom} bytes={target.stat().st_size}",
    ]
    return Found(
        lines=lines,
        status="PASS",
        fields={"out": str(target), "width": out_w, "height": out_h, "found": 1},
    )


def crop(ctx) -> tuple[str, dict]:
    args = ctx.args
    out_arg = getattr(args, "out", None)
    found = build_crop(
        Path(str(args.png)).expanduser(),
        str(getattr(args, "box", "") or ""),
        zoom=int(getattr(args, "zoom", 2) or 2),
        out=Path(str(out_arg)).expanduser() if out_arg else None,
    )
    ctx.out.extend(found.lines)
    return found.status, found.fields


# --------------------------------------------------------------------------
# inspect — named image facts (pure)
# --------------------------------------------------------------------------

_SAMPLE_CAP = 100_000


def _luminance(r: int, g: int, b: int) -> float:
    return (0.2126 * r + 0.7152 * g + 0.0722 * b) / 255.0


def inspect_facts(image: pngimg.Image, nbytes: int) -> dict:
    """Sampled facts about one image: palette, coverage, luminance."""
    px = image.pixels
    total = image.width * image.height
    stride = max(1, total // _SAMPLE_CAP)
    counts: dict[tuple[int, int, int, int], int] = {}
    sampled = 0
    alpha_clear = 0
    lum_sum = 0.0
    lum_sq = 0.0
    lum_min, lum_max = 1.0, 0.0
    for i in range(0, total, stride):
        o = i * 4
        color = (px[o], px[o + 1], px[o + 2], px[o + 3])
        counts[color] = counts.get(color, 0) + 1
        sampled += 1
        if color[3] == 0:
            alpha_clear += 1
        lum = _luminance(color[0], color[1], color[2])
        lum_sum += lum
        lum_sq += lum * lum
        lum_min = min(lum_min, lum)
        lum_max = max(lum_max, lum)
    mean = lum_sum / sampled if sampled else 0.0
    var = max(0.0, lum_sq / sampled - mean * mean) if sampled else 0.0
    top = sorted(counts.items(), key=lambda kv: -kv[1])[:5]
    # Content box: pixels differing from the top-left (background) pixel.
    bg = (px[0], px[1], px[2], px[3])
    min_x, min_y, max_x, max_y = image.width, image.height, -1, -1
    for yy in range(image.height):
        row = yy * image.width * 4
        for xx in range(image.width):
            o = row + xx * 4
            if (px[o], px[o + 1], px[o + 2], px[o + 3]) != bg:
                if xx < min_x:
                    min_x = xx
                if xx > max_x:
                    max_x = xx
                if yy < min_y:
                    min_y = yy
                if yy > max_y:
                    max_y = yy
    bbox = None
    if max_x >= 0:
        bbox = [min_x, min_y, max_x - min_x + 1, max_y - min_y + 1]
    return {
        "bytes": nbytes,
        "sampled": sampled,
        "colors": len(counts),
        "top": top,
        "alpha_clear_pct": round(100.0 * alpha_clear / sampled, 1) if sampled else 0.0,
        "lum_mean": round(mean, 3),
        "lum_sd": round(var**0.5, 3),
        "lum_min": round(lum_min, 3),
        "lum_max": round(lum_max, 3),
        "contrast_ratio": round((lum_max + 0.05) / (lum_min + 0.05), 2),
        "content_box": bbox,
        "blank": len(counts) <= 2 and var**0.5 < 0.02,
    }


def build_inspect(png: Path, check: str = "all") -> Found:
    if not png.is_file():
        return Found(lines=[f"Not found: {png}. Inspect reads one PNG file."], fields={"found": 0})
    try:
        image = pngimg.read(png)
    except pngimg.PngError as exc:
        return Found(lines=[f"{png.name} is not readable: {exc}."], fields={"found": 0})
    facts = inspect_facts(image, png.stat().st_size)
    lines = [f"# shot inspect: {png.name} size={image.width}x{image.height} bytes={facts['bytes']}"]
    if check in ("all", "describe"):
        lines.append(
            f"describe: colors~{facts['colors']} (sampled {facts['sampled']}) "
            f"alpha-clear={facts['alpha_clear_pct']}% content-box={facts['content_box']}"
        )
        palette = " ".join(
            f"#{r:02x}{g:02x}{b:02x}{a:02x}x{n}" for (r, g, b, a), n in facts["top"]
        )
        lines.append(f"  palette (top sampled): {palette}")
    if check in ("all", "contrast"):
        lines.append(
            f"contrast: luminance mean={facts['lum_mean']} sd={facts['lum_sd']} "
            f"range={facts['lum_min']}..{facts['lum_max']} ratio={facts['contrast_ratio']}:1"
        )
    blank = bool(facts["blank"])
    if check in ("all", "blank"):
        lines.append(f"blank: {'yes — the image is (near-)uniform' if blank else 'no — the image has content'}")
    status = "FAIL" if (blank and check in ("all", "blank")) else "PASS"
    return Found(
        lines=lines,
        status=status,
        fields={
            "width": image.width,
            "height": image.height,
            "bytes": facts["bytes"],
            "blank": 1 if blank else 0,
            "contrast_ratio": facts["contrast_ratio"],
            "found": 1,
        },
    )


def inspect(ctx) -> tuple[str, dict]:
    found = build_inspect(
        Path(str(ctx.args.png)).expanduser(),
        str(getattr(ctx.args, "check", "all") or "all"),
    )
    ctx.out.extend(found.lines)
    return found.status, found.fields


# --------------------------------------------------------------------------
# gaps — UI states with no shot flow (pure)
# --------------------------------------------------------------------------


def _derived_cover(steps: object) -> set[str]:
    cover: set[str] = set()
    if not isinstance(steps, list):
        return cover
    for step in steps:
        if not isinstance(step, dict):
            continue
        if step.get("op") == "interact" and step.get("kind"):
            cover.add("interact:" + str(step["kind"]))
        if (
            step.get("op") == "assert"
            and str(step.get("target", "")).endswith("ui.mode")
            and "equals" in step
        ):
            cover.add("ui:" + str(step["equals"]))
        cover |= _derived_cover(step.get("steps"))
    return cover


def find_states(root: Path, cfg: dict) -> dict[str, str]:
    """state id -> source file, from the states.json regex sources."""
    states: dict[str, str] = {}
    for src in cfg.get("sources", []):
        try:
            rx = re.compile(str(src.get("regex", "")))
        except re.error:
            continue
        prefix = str(src.get("prefix", ""))
        for path in sorted(root.glob(str(src.get("glob", "")))):
            if not path.is_file():
                continue
            text = path.read_text(encoding="utf-8", errors="replace")
            for match in rx.finditer(text):
                states.setdefault(prefix + match.group(1), _rel(root, path))
    return states


def build_gaps(root: Path, strict: bool = False) -> Found:
    if not root.is_dir():
        return _missing_root(root, "the shot-gap check")
    cfg_path = root / FLOW_DIR / "states.json"
    if not cfg_path.is_file():
        return Found(
            lines=[
                f"No {_rel(root, cfg_path)} under this root.",
                "The gap check reads its UI-state sources from that file; "
                "a tree without shot flows has no states to check.",
            ],
            fields={"root": str(root), "found": 0},
        )
    try:
        cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return Found(lines=[f"{_rel(root, cfg_path)} is not readable JSON."], fields={"found": 0})
    states = find_states(root, cfg)
    ignore = cfg.get("ignore", {}) if isinstance(cfg.get("ignore"), dict) else {}
    covered: set[str] = set()
    problems: list[str] = []
    flow_count = 0
    for path in flow_files(root):
        data = load_flow(path)
        if data is None:
            problems.append(f"{path.stem}: unreadable JSON")
            continue
        flow_count += 1
        steps = data.get("steps", [])
        if _count_ops(steps, "shot") == 0:
            problems.append(f"{path.stem}: no shot step")
        if _count_ops(steps, "assert") + _count_ops(steps, "assert_texts") == 0:
            problems.append(f"{path.stem}: no assert (a shot of the wrong state would pass)")
        for entry in data.get("covers", []) or []:
            if entry not in states:
                problems.append(f"{path.stem}: covers {entry} but no such state in the sources")
            covered.add(str(entry))
        covered |= _derived_cover(steps)
        by = str(data.get("covered_by") or "")
        if by and not (root / FLOW_DIR / f"{by}.json").is_file():
            problems.append(f"{path.stem}: covered_by {by} but no such flow")
    gaps = sorted(s for s in states if s not in covered and s not in ignore)
    lines = [
        f"# shot gaps: states={len(states)} covered={len(states) - len(gaps) - sum(1 for s in states if s in ignore and s not in covered)} "
        f"ignored={len([s for s in ignore if s in states])} flows={flow_count}",
    ]
    for state in gaps:
        lines.append(f"  gap {state} (from {states[state]})")
    for problem in problems:
        lines.append(f"  problem {problem}")
    if not gaps and not problems:
        lines.append("  every state has a flow, and every flow shoots and asserts.")
    if problems or (strict and gaps):
        status = "FAIL"
    elif gaps:
        status = "INFO"
    else:
        status = "PASS"
    return Found(
        lines=lines,
        status=status,
        fields={
            "states": len(states),
            "gaps": len(gaps),
            "problems": len(problems),
            "flows": flow_count,
            "found": 1,
        },
    )


def gaps(ctx) -> tuple[str, dict]:
    found = build_gaps(_root(ctx), strict=bool(getattr(ctx.args, "strict", False)))
    ctx.out.extend(found.lines)
    return found.status, found.fields


# --------------------------------------------------------------------------
# bake-check — committed bake PNGs vs their stamps (pure)
# --------------------------------------------------------------------------

# (png, source file, stamp constant) — the demo's bake.py check pairs.
# The bakes themselves stay game-side; the check is the reusable part:
# the game crashes on a mismatch, so the check fails first, in words.
BAKE_PAIRS = (
    ("assets/baked/hub_light.png", "scripts/graphics/light_rt/hub_bake.gd", "HUB_BAKE_STAMP"),
    ("assets/baked/ground_wear.png", "scripts/graphics/ground_shader.gd", "GROUND_WEAR_STAMP"),
)


def bake_stamp(image: pngimg.Image) -> str:
    """First 16 hex of SHA-256 over the RGBA pixels — the game's stamp."""
    return hashlib.sha256(image.pixels).hexdigest()[:16]


def build_bake_check(root: Path) -> Found:
    if not root.is_dir():
        return _missing_root(root, "the bake check")
    lines: list[str] = []
    checked = 0
    failed = 0
    for png_rel, src_rel, const in BAKE_PAIRS:
        png, src = root / png_rel, root / src_rel
        if not src.is_file() and not png.is_file():
            continue
        checked += 1
        want = ""
        if src.is_file():
            match = re.search(rf'const {const} := "([0-9a-f]*)"', src.read_text(encoding="utf-8", errors="replace"))
            want = match.group(1) if match else ""
        if not want:
            lines.append(f"FAIL {src_rel}: no `const {const}` stamp line (or it is empty)")
            failed += 1
            continue
        if not png.is_file():
            lines.append(f"FAIL {png_rel} is missing: the game crashes on a missing bake")
            failed += 1
            continue
        try:
            image = pngimg.read(png)
        except pngimg.PngError as exc:
            lines.append(f"FAIL {png_rel} is not readable: {exc}")
            failed += 1
            continue
        got = bake_stamp(image)
        if min(image.width, image.height) < 16:
            lines.append(f"FAIL {png_rel} is {image.width}x{image.height} (under 16px)")
            failed += 1
        elif got != want:
            lines.append(
                f"FAIL {png_rel} stamp {got} != {const} {want}: the bake is stale — "
                "rebake it and paste the new stamp into the source"
            )
            failed += 1
        else:
            lines.append(f"ok   {png_rel} {image.width}x{image.height} stamp={got} matches {const}")
    if not checked:
        return Found(
            lines=[
                "No bake pairs under this root (no hub_light / ground_wear bakes or stamp sources).",
                "The bake check verifies a game repo's committed bake PNGs against the "
                "stamps in its light sources; this tree carries neither.",
            ],
            fields={"root": str(root), "found": 0, "checked": 0},
        )
    lines.insert(0, f"# shot bake-check: {checked} bake(s)")
    return Found(
        lines=lines,
        status="FAIL" if failed else "PASS",
        fields={"checked": checked, "failed": failed, "found": 1},
    )


def bake_check(ctx) -> tuple[str, dict]:
    found = build_bake_check(_root(ctx))
    ctx.out.extend(found.lines)
    return found.status, found.fields
