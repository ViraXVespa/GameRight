"""``gameright shot``: screenshots and image evidence, rebuilt from the demo.

The tools audit assigns the shot group "shots + bake-check + perf
visuals" — evidence production. This module is the screenshot and
image-QA half of the demo's shots.py, plus bake.py's check, rebuilt on
the registry (stdlib-only; the PNG work is in ``pngimg.py``):

    capture    a posed-camera postcard of one scene (shots.py capture)
    flow       one scripted shot flow, frames + asserts (shots.py flow)
    flows      the flow survey: one line per flow, no pictures
    diff       before/after pixel diff of two PNGs or folders
    crop       one region of a shot, enlarged (shots.py crop)
    zoom       regions of a shot's full-size original, enlarged, with
               a labeled montage for several (shots.py zoom)
    inspect    named image facts: describe / blank / contrast
    gaps       UI states with no shot flow (shots.py gaps)
    bake-check committed bake PNGs vs their stamps (bake.py check)
    ocr        local Tesseract OCR with a READ ok|weak|fail rating
    textsize   on-screen text size per screen and viewport, in CSS px
    movie      scenario + input timeline -> Godot movie-maker clip
    fullmap    the whole dungeon floor in one stitched PNG
    review     a second opinion on PNGs from an external reviewer
    show       stage picture sheets in one folder, open the first
    tutorial   How-to-Play screenshots from the tutorial manifest

Capture and flow drive the game through the demo's shot protocol: the
tool launches Godot with ``--wdb-shot-*`` user args and the game's own
shot driver poses the camera, runs flow steps, and writes the PNGs.
That protocol is the contract; any Godot project that implements it
can be shot with these commands. Everything takes ``--root`` the way
the look group does, and a tree or file that is not there degrades to
a plain-words INFO result with exit 0 — except where the check *is*
the verdict (a stale bake, a diff over its limit), which is FAIL.

Named as not portable, and left with the game repos by Vira's
game-specific rulings (the graphs / playtester principle): the bake
inputs-staleness record and the leak / roof / soles analyses (they
read the demo game's own hub bake data — its footprints file, its
layout spec, its actor scenes), and the perf visuals (the perf
group's own walks on a real renderer; the playtest curve reads the
game's playtest DB). Movie's --refs two-ref comparison also stays
unported: it stands on the media compose layer (the before/after
reel), which is a separate unported batch, and it injects the target
game's own debug shot tooling into the ref worktrees by path.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import shlex
import shutil
import subprocess
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

from gameright.core import contract

from . import pngimg
from gameright.core.deps import find_program
from gameright.core.found import Found, _clip, _missing_root, _rel, _root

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
    movie: str = ""  # --write-movie target (movie-maker frame stem)
    texts: bool = False  # every shot also dumps its visible texts
    dpr: float = 0.0  # device pixel ratio the game assumes


def godot_binary(explicit: str = "") -> str:
    """Resolve the Godot binary: --godot, $GODOT_BIN, PATH, pinned install.

    The resolution is gameright-core's one finder
    (``gameright.core.deps.find_program`` over deps.toml's [godot]
    entry) since the step-5 consolidation: this module's own copy
    had neither the pinned-install fallback nor an existence check
    (a bogus --godot came back verbatim, for the preflight below to
    catch; an unset everything came back ""). The finder returns
    None for both, which maps to "" here — the preflight's
    plain-words refusal is unchanged, and a machine whose Godot is
    only the pinned home install now resolves.
    """
    found = find_program("godot", explicit or None)
    return str(found) if found is not None else ""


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
    if cfg.movie:
        head += ["--write-movie", str(Path(cfg.movie).resolve())]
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
    if cfg.texts:
        args.append("--wdb-shot-texts=1")
    if cfg.dpr > 0:
        args.append("--wdb-dpr=%g" % cfg.dpr)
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
    output: str = ""  # the run's full combined output (marks live here)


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
        output=output,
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

    The layout is the one ``gameright look summary`` reads: a stamped summary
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
            ctx.out.line(f"Steps file not found: {steps_path}. A shot flow is a JSON file of steps; see `gameright shot flows`.")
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
        ctx.out.line(f"run log: {_rel(root, log_file)} (read it back with `gameright look summary shots`)")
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
        ctx.out.line(f"run log: {_rel(root, log_file)} (read it back with `gameright look summary shots`)")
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


def _publish_problems(root: Path, data: dict, label: str) -> list[str]:
    """A flow's publish manifest, checked (the demo's gaps publish pass).

    Published frames live outside assets/ (they are docs of what the
    game looks like, not game art); the manifest's sha256 must match
    the file on disk, or the published picture is not what it claims.
    """
    problems: list[str] = []
    pub = data.get("publish")
    if not isinstance(pub, dict):
        return problems
    raw = str(pub.get("dir", ""))
    if not raw:
        return problems
    assets = (root / "assets").resolve()
    where = (root / raw).resolve()
    if str(where) == str(assets) or str(where).startswith(str(assets) + os.sep):
        problems.append(
            f"{label}: publish.dir {raw} is under assets/ — publish into the tree, not the asset folder")
        return problems
    man = where / (str(pub.get("prefix", "")) + "shots.json")
    if not man.is_file():
        problems.append(f"{label}: publish manifest {_rel(root, man)} is missing (run the flow's publish step)")
        return problems
    try:
        doc = json.loads(man.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        problems.append(f"{label}: publish manifest {_rel(root, man)} is not readable JSON")
        return problems
    for row in doc.get("frames", []) if isinstance(doc, dict) else []:
        name = str(row.get("file", "")) if isinstance(row, dict) else ""
        f = where / name
        if not f.is_file():
            problems.append(f"{label}: published frame {name} is missing")
        elif row.get("sha256") and hashlib.sha256(f.read_bytes()).hexdigest() != row["sha256"]:
            problems.append(f"{label}: published frame {name} changed since publish (sha mismatch)")
    return problems


def _glob_re(pat: str) -> re.Pattern:
    """A states.json glob as a regex over repo-relative paths."""
    out, i = "", 0
    while i < len(pat):
        if pat.startswith("**/", i):
            out += "(?:.*/)?"
            i += 3
        elif pat[i] == "*":
            out += "[^/]*"
            i += 1
        elif pat[i] == "?":
            out += "[^/]"
            i += 1
        else:
            out += re.escape(pat[i])
            i += 1
    return re.compile("^" + out + "$")


def find_states_at_ref(root: Path, cfg: dict, ref: str) -> tuple[dict[str, str], bool]:
    """find_states as of a git ref, read from the object store
    (ls-tree + show), never a checkout. ({}, False) when the ref or
    the repo cannot be read."""
    try:
        listed = subprocess.run(
            ["git", "-C", str(root), "ls-tree", "-r", "--name-only", ref],
            capture_output=True, text=True, timeout=60)
    except (OSError, subprocess.TimeoutExpired):
        return {}, False
    if listed.returncode != 0:
        return {}, False
    names = listed.stdout.splitlines()
    states: dict[str, str] = {}
    for src in cfg.get("sources", []):
        try:
            rx = re.compile(str(src.get("regex", "")))
        except re.error:
            continue
        prefix = str(src.get("prefix", ""))
        grx = _glob_re(str(src.get("glob", "")))
        for name in names:
            if not grx.match(name):
                continue
            try:
                got = subprocess.run(
                    ["git", "-C", str(root), "show", f"{ref}:{name}"],
                    capture_output=True, text=True, timeout=60)
            except (OSError, subprocess.TimeoutExpired):
                continue
            if got.returncode != 0:
                continue
            for match in rx.finditer(got.stdout):
                states.setdefault(prefix + match.group(1), name)
    return states, True


def build_gaps(root: Path, strict: bool = False, changed: str = "",
               advisory: bool = False) -> Found:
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
        problems += _publish_problems(root, data, path.stem)
    gaps = sorted(s for s in states if s not in covered and s not in ignore)
    lines = [
        f"# shot gaps: states={len(states)} covered={len(states) - len(gaps) - sum(1 for s in states if s in ignore and s not in covered)} "
        f"ignored={len([s for s in ignore if s in states])} flows={flow_count}",
    ]
    for state in gaps:
        lines.append(f"  gap {state} (from {states[state]})")
    for problem in problems:
        lines.append(f"  problem {problem}")
    new_count = 0
    new_gaps = 0
    if changed:
        before, ok = find_states_at_ref(root, cfg, changed)
        if not ok:
            lines.append(f"  changed: {changed!r} is not a readable git ref in this tree; "
                         "the new-state check did not run.")
        else:
            fresh = sorted(s for s in states if s not in before)
            new_count = len(fresh)
            for state in fresh:
                if state in covered:
                    lines.append(f"  new {state} [covered]")
                elif state in ignore:
                    lines.append(f"  new {state} [ignored]")
                else:
                    new_gaps += 1
                    lines.append(f"  new {state} [NOT COVERED]")
            lines.append(f"  changed since {changed}: {new_count} new state(s), {new_gaps} uncovered")
    if not gaps and not problems and not new_gaps:
        lines.append("  every state has a flow, and every flow shoots and asserts.")
    if problems or new_gaps or (strict and gaps):
        status = "FAIL"
    elif gaps:
        status = "INFO"
    else:
        status = "PASS"
    if advisory and status == "FAIL":
        status = "INFO"
    return Found(
        lines=lines,
        status=status,
        fields={
            "states": len(states),
            "gaps": len(gaps),
            "problems": len(problems),
            "flows": flow_count,
            "new": new_count,
            "new_gaps": new_gaps,
            "found": 1,
        },
    )


def gaps(ctx) -> tuple[str, dict]:
    found = build_gaps(
        _root(ctx),
        strict=bool(getattr(ctx.args, "strict", False)),
        changed=str(getattr(ctx.args, "changed", "") or ""),
        advisory=bool(getattr(ctx.args, "advisory", False)),
    )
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


# --------------------------------------------------------------------------
# shared image helpers for batch 2 (pure, on pngimg images)
# --------------------------------------------------------------------------


def resize_nearest(image: pngimg.Image, out_w: int, out_h: int) -> pngimg.Image:
    """Nearest-neighbour resample to exactly out_w x out_h."""
    if (image.width, image.height) == (out_w, out_h):
        return image
    src = image.pixels
    out = bytearray(out_w * out_h * 4)
    for oy in range(out_h):
        sy = min(image.height - 1, oy * image.height // out_h)
        srow = sy * image.width * 4
        drow = oy * out_w * 4
        for ox in range(out_w):
            sx = min(image.width - 1, ox * image.width // out_w)
            s = srow + sx * 4
            d = drow + ox * 4
            out[d : d + 4] = src[s : s + 4]
    return pngimg.Image(out_w, out_h, bytes(out))


def fit_within(image: pngimg.Image, max_w: int, max_h: int) -> pngimg.Image:
    """Thumbnail: shrink (never grow) to fit max_w x max_h, aspect kept."""
    if image.width <= max_w and image.height <= max_h:
        return image
    scale = min(max_w / image.width, max_h / image.height)
    return resize_nearest(
        image, max(1, round(image.width * scale)), max(1, round(image.height * scale))
    )


def _paste(dst: bytearray, dst_w: int, src: pngimg.Image, dx: int, dy: int, alpha: bool = True) -> None:
    """Paste src onto an RGBA bytearray canvas at (dx, dy), clipped."""
    dst_h = len(dst) // (dst_w * 4)
    sp = src.pixels
    for sy in range(src.height):
        ty = dy + sy
        if ty < 0 or ty >= dst_h:
            continue
        srow = sy * src.width * 4
        drow = ty * dst_w * 4
        for sx in range(src.width):
            tx = dx + sx
            if tx < 0 or tx >= dst_w:
                continue
            s = srow + sx * 4
            d = drow + tx * 4
            if alpha and sp[s + 3] < 255:
                a = sp[s + 3] / 255.0
                if a <= 0:
                    continue
                for c in range(3):
                    dst[d + c] = round(sp[s + c] * a + dst[d + c] * (1 - a))
                dst[d + 3] = 255
            else:
                dst[d : d + 4] = sp[s : s + 4]


# A 3x5 micro-font (uppercase), enough for montage captions. Each glyph
# is 5 rows of 3 columns; drawn at scale 2 it stands 10 px tall, the
# caption band's height in the demo's montage.
_FONT3X5 = {
    "A": (".#.", "#.#", "###", "#.#", "#.#"), "B": ("##.", "#.#", "##.", "#.#", "##."),
    "C": (".##", "#..", "#..", "#..", ".##"), "D": ("##.", "#.#", "#.#", "#.#", "##."),
    "E": ("###", "#..", "##.", "#..", "###"), "F": ("###", "#..", "##.", "#..", "#.."),
    "G": (".##", "#..", "#.#", "#.#", ".#."), "H": ("#.#", "#.#", "###", "#.#", "#.#"),
    "I": ("###", ".#.", ".#.", ".#.", "###"), "J": ("..#", "..#", "..#", "#.#", ".#."),
    "K": ("#.#", "#.#", "##.", "#.#", "#.#"), "L": ("#..", "#..", "#..", "#..", "###"),
    "M": ("#.#", "###", "###", "#.#", "#.#"), "N": ("#.#", "###", "###", "#.#", "#.#"),
    "O": (".#.", "#.#", "#.#", "#.#", ".#."), "P": ("##.", "#.#", "##.", "#..", "#.."),
    "Q": (".#.", "#.#", "#.#", "##.", ".##"), "R": ("##.", "#.#", "##.", "#.#", "#.#"),
    "S": (".##", "#..", ".#.", "..#", "##."), "T": ("###", ".#.", ".#.", ".#.", ".#."),
    "U": ("#.#", "#.#", "#.#", "#.#", "###"), "V": ("#.#", "#.#", "#.#", "#.#", ".#."),
    "W": ("#.#", "#.#", "###", "###", "#.#"), "X": ("#.#", "#.#", ".#.", "#.#", "#.#"),
    "Y": ("#.#", "#.#", ".#.", ".#.", ".#."), "Z": ("###", "..#", ".#.", "#..", "###"),
    "0": ("###", "#.#", "#.#", "#.#", "###"), "1": (".#.", "##.", ".#.", ".#.", "###"),
    "2": ("##.", "..#", ".#.", "#..", "###"), "3": ("##.", "..#", ".#.", "..#", "##."),
    "4": ("#.#", "#.#", "###", "..#", "..#"), "5": ("###", "#..", "##.", "..#", "##."),
    "6": (".##", "#..", "##.", "#.#", ".#."), "7": ("###", "..#", ".#.", ".#.", ".#."),
    "8": (".#.", "#.#", ".#.", "#.#", ".#."), "9": (".#.", "#.#", ".##", "..#", "##."),
    " ": ("...", "...", "...", "...", "..."), ".": ("...", "...", "...", "...", ".#."),
    ",": ("...", "...", "...", ".#.", "#.."), ":": ("...", ".#.", "...", ".#.", "..."),
    "-": ("...", "...", "###", "...", "..."), "+": ("...", ".#.", "###", ".#.", "..."),
    "/": ("..#", "..#", ".#.", "#..", "#.."), "(": ("..#", ".#.", ".#.", ".#.", "..#"),
    ")": ("#..", ".#.", ".#.", ".#.", "#.."), ">": ("#..", ".#.", "..#", ".#.", "#.."),
    "<": ("..#", ".#.", "#..", ".#.", "..#"), "=": ("...", "###", "...", "###", "..."),
    "'": (".#.", ".#.", "...", "...", "..."), "_": ("...", "...", "...", "...", "###"),
    "%": ("#.#", "..#", ".#.", "#..", "#.#"), "!": (".#.", ".#.", ".#.", "...", ".#."),
    "?": ("##.", "..#", ".#.", "...", ".#."),
}


def draw_text(canvas: bytearray, width: int, x: int, y: int, text: str,
              color: tuple[int, int, int] = (230, 230, 230), scale: int = 2) -> None:
    """Draw text in the 3x5 micro-font onto an RGBA bytearray canvas."""
    height = len(canvas) // (width * 4)
    cx = x
    for ch in text.upper():
        glyph = _FONT3X5.get(ch, _FONT3X5[" "])
        for gy, row in enumerate(glyph):
            for gx, cell in enumerate(row):
                if cell != "#":
                    continue
                for dy in range(scale):
                    for dx in range(scale):
                        tx, ty = cx + gx * scale + dx, y + gy * scale + dy
                        if 0 <= tx < width and 0 <= ty < height:
                            d = (ty * width + tx) * 4
                            canvas[d : d + 3] = bytes(color)
                            canvas[d + 3] = 255
        cx += 4 * scale


def montage(images: list[pngimg.Image], labels: list[str] | None = None,
            cols: int | None = None, gap: int = 8, cell: tuple[int, int] | None = None) -> pngimg.Image:
    """Grid of images with a caption above each (the demo's imglib montage).

    Cells share one size (the biggest image, or ``cell``); smaller
    images are thumbnailed to fit and sit top-left on a checkerboard
    so transparency shows.
    """
    n = len(images)
    cols = cols or n
    rows = -(-n // cols)
    cw = cell[0] if cell else max(i.width for i in images)
    ch = cell[1] if cell else max(i.height for i in images)
    cap = 14 if labels else 0
    width = cols * cw + (cols + 1) * gap
    height = rows * (ch + cap) + (rows + 1) * gap
    canvas = bytearray(bytes((32, 32, 32, 255)) * (width * height))
    for i, im in enumerate(images):
        x = gap + (i % cols) * (cw + gap)
        y = gap + (i // cols) * (ch + cap + gap)
        if labels:
            draw_text(canvas, width, x, y + 2, str(labels[i])[: max(1, cw // 8)])
        thumb = fit_within(im, cw, ch)
        # checkerboard under the thumbnail, then the thumbnail itself
        for cy in range(thumb.height):
            for cx in range(thumb.width):
                v = 90 if ((cx // 8) + (cy // 8)) % 2 == 0 else 130
                d = ((y + cap + cy) * width + (x + cx)) * 4
                canvas[d : d + 4] = bytes((v, v, v, 255))
        _paste(canvas, width, thumb, x, y + cap)
    return pngimg.Image(width, height, bytes(canvas))


def grid_shape(n: int, cell_w: int, cell_h: int) -> tuple[int, int]:
    """(cols, rows) for a sheet of n cells (the demo's imglib rule).

    Two frames: side by side if taller than wide, else stacked. More:
    wide cells get fewer columns, tall cells get more.
    """
    import math

    if n <= 1:
        return 1, 1
    if n == 2:
        return (2, 1) if cell_h >= cell_w else (1, 2)
    aspect = cell_w / max(1, cell_h)
    cols = max(1, min(n, round(math.sqrt(n / aspect))))
    return cols, -(-n // cols)


def compose_group(images: list[pngimg.Image], labels: list[str] | None = None,
                  max_side: int = 1920) -> pngimg.Image:
    """One sheet for one area: every frame fit to the smallest frame,
    then the long side stays within max_side (the demo's rule)."""
    if not images:
        raise ValueError("compose_group needs at least one image")
    cell = (min(i.width for i in images), min(i.height for i in images))
    cols, _rows = grid_shape(len(images), cell[0], cell[1])
    sheet = montage(images, labels, cols=cols, cell=cell)
    if max(sheet.width, sheet.height) > max_side:
        scale = max_side / max(sheet.width, sheet.height)
        sheet = resize_nearest(
            sheet, max(1, round(sheet.width * scale)), max(1, round(sheet.height * scale))
        )
    return sheet


def crop_region(image: pngimg.Image, box: tuple[int, int, int, int]) -> pngimg.Image:
    """The sub-image at (x, y, w, h); the box must lie inside the image."""
    x, y, w, h = box
    out = bytearray(w * h * 4)
    for row in range(h):
        s = ((y + row) * image.width + x) * 4
        d = row * w * 4
        out[d : d + w * 4] = image.pixels[s : s + w * 4]
    return pngimg.Image(w, h, bytes(out))


def scale_exact(image: pngimg.Image, factor: int) -> pngimg.Image:
    """Nearest-neighbour enlargement by a whole factor (exact blocks)."""
    if factor <= 1:
        return image
    return resize_nearest(image, image.width * factor, image.height * factor)


# --------------------------------------------------------------------------
# zoom — regions of a shot's full-size original (pure)
# --------------------------------------------------------------------------


def zoom_resolve(src: Path) -> tuple[Path | None, str]:
    """(kept original, note) for a downsized shot (the demo's rule).

    The original is ``full/<name>`` beside the shot (or ``<stem>_full``);
    it is refused when missing, stale (written > 120 s apart from the
    shot), a different aspect, or smaller than the shot — the caller
    then zooms the shot itself and must say so.
    """
    cands = [p for p in (src.parent / "full" / src.name, src.with_name(src.stem + "_full.png")) if p.is_file()]
    if not cands:
        return None, "NO original: none in full/"
    p = cands[0]
    apart = abs(p.stat().st_mtime - src.stat().st_mtime)
    if apart > 120:
        return None, f"NO original: {p.name} is stale (written {apart:.0f}s apart)"
    try:
        (a, b) = pngimg.png_size(p)
        (c, d) = pngimg.png_size(src)
    except pngimg.PngError as exc:
        return None, f"NO original: {exc}"
    if abs(a / b - c / d) > 0.01 or a < c:
        return None, f"NO original: {a}x{b} does not match {c}x{d} (aspect/size)"
    return p, f"original {a}x{b} for {c}x{d}, scale {a / c:.4g}x{b / d:.4g}"


def zoom_to_full(box: tuple[float, float, float, float], down_size: tuple[int, int],
                 full_size: tuple[int, int]) -> tuple[tuple[int, int, int, int], bool]:
    """(l, t, r, b) in one space -> full px: floored left/top, ceiled
    right/bottom (never cut short), clamped to the frame."""
    import math

    sx, sy = full_size[0] / down_size[0], full_size[1] / down_size[1]
    l, t, r, b = box
    raw = (math.floor(l * sx + 1e-9), math.floor(t * sy + 1e-9),
           math.ceil(r * sx - 1e-9), math.ceil(b * sy - 1e-9))
    out = (max(0, raw[0]), max(0, raw[1]), min(full_size[0], raw[2]), min(full_size[1], raw[3]))
    return out, out != raw


def _floats(text: str, n: int, what: str) -> tuple[list[float], str]:
    try:
        values = [float(v) for v in str(text).replace("x", ",").split(",")]
    except ValueError:
        values = []
    if len(values) != n:
        return [], f"{what} needs {n} comma numbers, got {text!r}"
    return values, ""


def zoom_regions(boxes: list[str], centers: list[str], size_text: str, norms: list[str],
                 space: str, down_size: tuple[int, int], full_size: tuple[int, int]
                 ) -> tuple[list[tuple[str, tuple[int, int, int, int]]], str]:
    """Each requested region as (label, full-pixel box l,t,r,b)."""
    ref = full_size if space == "full" else down_size
    wanted: list[tuple[str, tuple[float, float, float, float]]] = []
    for b in boxes:
        v, err = _floats(b, 4, "--box")
        if err:
            return [], err
        wanted.append((f"box {b}", (v[0], v[1], v[0] + v[2], v[1] + v[3])))
    size, err = _floats(size_text or "64,64", 2, "--size")
    if err:
        return [], err
    for c in centers:
        v, err = _floats(c, 2, "--center")
        if err:
            return [], err
        wanted.append((f"at {c}", (v[0] - size[0] / 2, v[1] - size[1] / 2,
                                   v[0] + size[0] / 2, v[1] + size[1] / 2)))
    for r in norms:
        v, err = _floats(r, 4, "--rect-norm")
        if err:
            return [], err
        wanted.append((f"norm {r}", (v[0] * ref[0], v[1] * ref[1], v[2] * ref[0], v[3] * ref[1])))
    out: list[tuple[str, tuple[int, int, int, int]]] = []
    for label, bx in wanted:
        box, clamped = zoom_to_full(bx, ref, full_size)
        if box[2] <= box[0] or box[3] <= box[1]:
            return [], f"{label} is outside the image"
        out.append((
            f"{label} ({space}) -> full {box[0]},{box[1]},{box[2] - box[0]}x{box[3] - box[1]}"
            + (" clamped" if clamped else ""),
            box,
        ))
    return out, ""


def zoom_tile(image: pngimg.Image, box: tuple[int, int, int, int], scale: int, grid: bool) -> pngimg.Image:
    """Crop a full-pixel box and enlarge it; grid lines at scale >= 4."""
    l, t, r, b = box
    tile = scale_exact(crop_region(image, (l, t, r - l, b - t)), max(1, scale))
    if grid and scale >= 4:
        px = bytearray(tile.pixels)
        for x in range(0, tile.width, scale):
            for y in range(tile.height):
                d = (y * tile.width + x) * 4
                px[d : d + 4] = bytes((0, 0, 0, 255))
        for y in range(0, tile.height, scale):
            for x in range(tile.width):
                d = (y * tile.width + x) * 4
                px[d : d + 4] = bytes((0, 0, 0, 255))
        tile = pngimg.Image(tile.width, tile.height, bytes(px))
    return tile


def build_zoom(src: Path, *, boxes: list[str], centers: list[str], size_text: str,
               norms: list[str], space: str, scale: int, grid: bool,
               out: Path | None) -> Found:
    if not src.is_file():
        return Found(lines=[f"Not found: {src}. Zoom reads one PNG file."], fields={"found": 0})
    try:
        down = pngimg.read(src)
    except pngimg.PngError as exc:
        return Found(lines=[f"{src.name} is not readable: {exc}."], fields={"found": 0})
    orig, note = zoom_resolve(src)
    image = down
    if orig is not None:
        try:
            image = pngimg.read(orig)
        except pngimg.PngError:
            orig, note = None, "NO original: the original in full/ is not readable"
    regs, err = zoom_regions(boxes, centers, size_text, norms, space, down.size, image.size)
    if err:
        return Found(lines=[f"Bad region: {err}."], fields={"found": 0})
    if not regs:
        return Found(
            lines=["Give at least one region: --box X,Y,W,H, --center X,Y (with --size), or --rect-norm X0,Y0,X1,Y1."],
            fields={"found": 0},
        )
    tiles = [zoom_tile(image, box, scale, grid) for _label, box in regs]
    labels = [label for label, _box in regs]
    sheet = tiles[0] if len(tiles) == 1 else montage(tiles, labels)
    target = out if out is not None else src.with_name(src.stem + "-zoom.png")
    pngimg.write(target, sheet)
    lines = [
        f"# shot zoom: source={orig or src} ({note}{'' if orig else '; zoomed the downsized PNG'}) "
        f"{image.width}x{image.height}, viewed {down.width}x{down.height}, space={space}",
    ]
    lines += [f"  {label}" for label in labels]
    lines.append(f"out: {target} size={sheet.width}x{sheet.height} bytes={target.stat().st_size}")
    return Found(
        lines=lines, status="PASS",
        fields={"out": str(target), "regions": len(regs), "original": 1 if orig else 0, "found": 1},
    )


def zoom(ctx) -> tuple[str, dict]:
    args = ctx.args
    out_arg = getattr(args, "out", None)
    found = build_zoom(
        Path(str(args.src)).expanduser(),
        boxes=[str(v) for v in (getattr(args, "box", None) or [])],
        centers=[str(v) for v in (getattr(args, "center", None) or [])],
        size_text=str(getattr(args, "size", "64,64") or "64,64"),
        norms=[str(v) for v in (getattr(args, "rect_norm", None) or [])],
        space=str(getattr(args, "space", "down") or "down"),
        scale=int(getattr(args, "scale", 4) or 4),
        grid=bool(getattr(args, "grid", False)),
        out=Path(str(out_arg)).expanduser() if out_arg else None,
    )
    ctx.out.extend(found.lines)
    return found.status, found.fields


# --------------------------------------------------------------------------
# ocr — local Tesseract OCR with a READ rating (pure measurements)
# --------------------------------------------------------------------------

OCR_OK_CONF, OCR_OK_XH, OCR_OK_CONTRAST, OCR_OK_MATCH = 80.0, 9.0, 4.5, 0.8


def tesseract_exe() -> str:
    """The Tesseract binary: $WDB_TESSERACT, then PATH (deps.toml)."""
    env = os.environ.get("WDB_TESSERACT", "")
    if env and Path(env).is_file():
        return env
    return shutil.which("tesseract") or ""


def _wcag_lum(r: int, g: int, b: int) -> float:
    def lin(c: int) -> float:
        c = c / 255.0
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4

    return 0.2126 * lin(r) + 0.7152 * lin(g) + 0.0722 * lin(b)


def ocr_contrast(image: pngimg.Image, words: list[dict]) -> float:
    """WCAG ratio: the luminance tail inside the word boxes (whichever
    tail is further from the background) vs the median of a 4 px ring
    around them — the demo's ocr_core.contrast, on the stdlib codec."""
    if not words:
        return 1.0
    x0 = max(0, min(w["left"] for w in words) - 4)
    y0 = max(0, min(w["top"] for w in words) - 4)
    x1 = min(image.width, max(w["left"] + w["width"] for w in words) + 4)
    y1 = min(image.height, max(w["top"] + w["height"] for w in words) + 4)
    inner: list[float] = []
    ring: list[float] = []
    boxes = [(w["left"], w["top"], w["left"] + w["width"], w["top"] + w["height"]) for w in words]
    area = (x1 - x0) * (y1 - y0)
    stride = max(1, area // 400_000)
    px = image.pixels
    idx = 0
    for y in range(y0, y1):
        row = y * image.width * 4
        for x in range(x0, x1):
            idx += 1
            if idx % stride:
                continue
            inside = any(bx0 <= x < bx1 and by0 <= y < by1 for bx0, by0, bx1, by1 in boxes)
            o = row + x * 4
            lum = _wcag_lum(px[o], px[o + 1], px[o + 2])
            (inner if inside else ring).append(lum)
    if not inner or not ring:
        return 1.0
    ring.sort()
    bg = ring[len(ring) // 2]
    inner.sort()
    lo = inner[int(0.05 * (len(inner) - 1))]
    hi = inner[int(0.95 * (len(inner) - 1))]
    fg = lo if abs(lo - bg) > abs(hi - bg) else hi
    a, b = max(fg, bg), min(fg, bg)
    return round((a + 0.05) / (b + 0.05), 2)


def ocr_x_height(words: list[dict], img_h: int) -> float:
    """Median x-height in px scaled to a 1080-row frame: 0.55 x word
    box height (0.7 for caps/digits, whose cap height stands in)."""
    import statistics

    if not words or img_h <= 0:
        return 0.0
    hs = [
        w["height"] * (0.7 if w["text"].isupper() or not any(c.isalpha() for c in w["text"]) else 0.55)
        for w in words
    ]
    return round(statistics.median(hs) * 1080.0 / img_h, 1)


def ocr_read_region(exe: str, image: pngimg.Image, psm: int) -> list[dict]:
    """Tesseract TSV words (conf >= 0) for one image region; the region
    is upscaled 2x when small so thin UI fonts read (the demo's rule,
    nearest-neighbour here instead of Pillow's Lanczos)."""
    import csv
    import io
    import tempfile

    scale = 2 if image.height < 200 else 1
    src = scale_exact(image, scale) if scale > 1 else image
    with tempfile.TemporaryDirectory() as td:
        probe = Path(td) / "region.png"
        pngimg.write(probe, src)
        try:
            # OMP_THREAD_LIMIT=1: Tesseract's OpenMP threads busy-wait
            # under a shared/throttled CPU quota and a small region can
            # blow the 60 s timeout doing no work; one thread reads it
            # in well under a second.
            proc = subprocess.run(
                [exe, str(probe), "stdout", "--psm", str(psm), "tsv"],
                capture_output=True, timeout=60,
                env={**os.environ, "OMP_THREAD_LIMIT": "1"},
            )
        except subprocess.TimeoutExpired as exc:
            raise RuntimeError("Tesseract timed out after 60s") from exc
    if proc.returncode != 0:
        raise RuntimeError(
            f"Tesseract exited {proc.returncode}: {proc.stderr.decode('utf-8', 'replace')[:300]}"
        )
    words = []
    rows = csv.DictReader(
        io.StringIO(proc.stdout.decode("utf-8", "replace")), delimiter="\t", quoting=csv.QUOTE_NONE
    )
    for row in rows:
        try:
            conf = float(row.get("conf") or -1)
        except ValueError:
            continue
        text = (row.get("text") or "").strip()
        if conf < 0 or not text:
            continue
        try:
            words.append({
                "text": text, "conf": conf,
                **{k: int(int(row[k]) / scale) for k in ("left", "top", "width", "height")},
            })
        except (KeyError, ValueError):
            continue
    return words


def ocr_rate(conf: float, xh: float, con: float, n: int, match: float | None = None) -> str:
    if not n:
        return "fail"
    miss = (
        (conf < OCR_OK_CONF) + (xh < OCR_OK_XH) + (con < OCR_OK_CONTRAST)
        + (2 if match is not None and match < OCR_OK_MATCH else 0)
    )
    return "ok" if miss == 0 else "weak" if miss == 1 else "fail"


def ocr_analyse(exe: str, png: Path, box: tuple[int, int, int, int] | None,
                expect: str, psm: int) -> dict:
    """One PNG (or one box in it) measured: words, confidence, x-height,
    contrast, optional fuzzy match, and the READ rating."""
    import difflib

    image = pngimg.read(png)
    region = image
    if box:
        x, y, w, h = box
        if x < 0 or y < 0 or x + w > image.width or y + h > image.height:
            raise ValueError(f"box {x},{y},{w},{h} is outside the {image.width}x{image.height} image")
        region = crop_region(image, box)
    words = ocr_read_region(exe, region, psm)
    text = " ".join(w["text"] for w in words)
    conf = round(sum(w["conf"] for w in words) / len(words), 1) if words else 0.0
    xh = ocr_x_height(words, image.height)
    con = ocr_contrast(region, words)
    match = None
    if expect:
        if len(expect.split()) > 1:
            a, b = expect.lower().split(), text.lower().split()
        else:
            a, b = expect.lower(), text.lower()
        match = round(difflib.SequenceMatcher(None, a, b).ratio(), 2)
    return {
        "png": str(png), "box": box, "text": text, "words": len(words), "conf": conf,
        "xh": xh, "contrast": con, "match": match,
        "read": ocr_rate(conf, xh, con, len(words), match),
    }


def ocr_format(row: dict) -> str:
    box = ",".join(map(str, row["box"])) if row["box"] else "full"
    m = f" match={row['match']}" if row["match"] is not None else ""
    return (
        f"READ {row['read']} {Path(row['png']).name} box={box} conf={row['conf']} "
        f"xh1080={row['xh']} contrast={row['contrast']}{m} words={row['words']} text={row['text']!r}"
    )


def build_ocr(pngs: list[Path], box_text: str = "", expect: str = "",
              psm: int = 6, min_conf: float = 70.0) -> Found:
    for png in pngs:
        if not png.is_file():
            return Found(lines=[f"Not a file: {png}. OCR reads PNG files."], fields={"found": 0})
    box = None
    if box_text:
        box, err = _box(box_text)
        if err:
            return Found(lines=[f"Bad --box: {err}."], fields={"found": 0})
    exe = tesseract_exe()
    if not exe:
        return Found(
            lines=[
                "Tesseract is not installed (looked at $WDB_TESSERACT, then PATH).",
                "It is a declared, required dependency of these tools (deps.toml): "
                "install it (apt: `sudo apt-get install tesseract-ocr`) and run "
                "`gameright prove deps` to prove the setup. OCR does not skip silently.",
            ],
            status="FAIL",
            fields={"found": 0, "regions": 0},
        )
    rows: list[dict] = []
    try:
        for png in pngs:
            rows.append(ocr_analyse(exe, png, box, expect, psm))
    except (ValueError, RuntimeError, pngimg.PngError) as exc:
        return Found(lines=[f"OCR failed: {exc}"], status="FAIL", fields={"found": 0, "regions": 0})
    bad = [r for r in rows if r["read"] == "fail" or r["conf"] < min_conf]
    lines = [f"# shot ocr: {len(rows)} region(s), min-conf={min_conf}"]
    lines += [ocr_format(r) for r in rows]
    return Found(
        lines=lines,
        status="FAIL" if bad else "PASS",
        fields={"regions": len(rows), "bad": len(bad), "found": 1},
    )


def ocr(ctx) -> tuple[str, dict]:
    args = ctx.args
    min_conf, err = _float(getattr(args, "min_conf", ""), 70.0)
    if err:
        ctx.out.line(f"Bad --min-conf: {err}.")
        return "INFO", {"found": 0}
    found = build_ocr(
        [Path(str(p)).expanduser() for p in (getattr(args, "pngs", None) or [])],
        box_text=str(getattr(args, "box", "") or ""),
        expect=str(getattr(args, "expect", "") or ""),
        psm=int(getattr(args, "psm", 6) or 6),
        min_conf=min_conf,
    )
    ctx.out.extend(found.lines)
    return found.status, found.fields


# --------------------------------------------------------------------------
# textsize — on-screen text size per screen and viewport (CSS px)
# --------------------------------------------------------------------------

TEXTSIZE_DATA = "tools/data/text-size.json"


def _flows_by_name(root: Path) -> dict[str, dict]:
    """Flow name -> flow data, for every flow file in the tree."""
    out: dict[str, dict] = {}
    for path in flow_files(root):
        data = load_flow(path)
        if data is not None:
            out[str(data.get("name") or path.stem)] = data
    return out


def _cfg_from_flow(data: dict) -> ShotConfig:
    """A ShotConfig from a flow's header keys (the flow() subset)."""
    cfg = ShotConfig()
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
    return cfg


def textsize_screen_rows(fdir: Path, dpr: float, skip: list[str]) -> dict[str, list[dict]]:
    """{state: rows sorted smallest first} from a flow's texts dumps."""
    out: dict[str, list[dict]] = {}
    for path in sorted(fdir.glob("[0-9]*.texts.json")):
        state = path.name.split("-", 1)[1][: -len(".texts.json")]
        try:
            raw = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        rows = [
            dict(r, css=round(float(r.get("px", 0)) / dpr, 1))
            for r in raw
            if r.get("px") is not None
            and not any(re.search(p, str(r.get("path", ""))) for p in skip)
        ]
        out[state] = sorted(rows, key=lambda r: r["css"])
    return out


def textsize_summarize(root_dir: Path, cfg: dict) -> dict:
    """{viewport: {flow/state: {min, text, n, under, ...}}} for a run folder."""
    rep: dict = {}
    allow = cfg.get("allow", {})
    for vp, spec in cfg["viewports"].items():
        dpr = float(spec[2])
        vp_dir = root_dir / vp
        if not vp_dir.is_dir():
            continue
        for fdir in sorted(vp_dir.glob("*")):
            if not fdir.is_dir():
                continue
            for state, rows in textsize_screen_rows(fdir, dpr, cfg.get("skip", [])).items():
                key = f"{fdir.name}/{state}"
                floor = min([float(v) for k, v in allow.items() if re.search(k, key)]
                            or [cfg["min_css"]])
                for r in rows:
                    r["floor"] = min(
                        [float(v) for k, v in allow.items()
                         if re.search(k, "%s %s" % (key, r.get("path", "")))] or [floor]
                    )
                if rows:
                    rep.setdefault(vp, {})[key] = {
                        "min": rows[0]["css"],
                        "text": rows[0]["text"][:40].replace("\n", " "),
                        "path": rows[0].get("path", "")[-60:],
                        "n": len(rows),
                        "floor": min(r["floor"] for r in rows),
                        "allow": min(r["floor"] for r in rows) < cfg["min_css"],
                        "under": sum(1 for r in rows if r["css"] < r["floor"]),
                    }
    return rep


def textsize_cover_share(doc: dict) -> float:
    """Share of the viewport under the union of the cover rects."""
    w, h = int(doc["vp"][0]), int(doc["vp"][1])
    grid = bytearray(w * h)
    covered = 0
    for rect in doc["rects"]:
        x, y, rw, rh = (int(v) for v in rect[:4])
        for yy in range(max(0, y), min(h, y + rh)):
            base = yy * w
            for xx in range(max(0, x), min(w, x + rw)):
                if not grid[base + xx]:
                    grid[base + xx] = 1
                    covered += 1
    return round(covered / (w * h), 3) if w * h else 0.0


def textsize_covers(root_dir: Path, cfg: dict, vps: list[str]) -> dict:
    """{viewport: {flow/state: share}} for the screens cfg names."""
    out: dict = {}
    for vp in vps:
        for key in cfg.get("cover", {}):
            flow, state = key.split("/", 1)
            hits = sorted((root_dir / vp / flow).glob("[0-9]*-%s.cover.json" % state))
            if hits:
                try:
                    doc = json.loads(hits[-1].read_text(encoding="utf-8"))
                except (OSError, json.JSONDecodeError):
                    continue
                out.setdefault(vp, {})[key] = textsize_cover_share(doc)
    return out


def textsize_table(rep: dict, old: dict | None, vps: list[str]) -> list[str]:
    lines = []
    for vp in vps:
        for key, r in sorted(rep.get(vp, {}).items(), key=lambda kv: kv[1]["min"]):
            was = (old or {}).get(vp, {}).get(key)
            lines.append(
                "%-8s %-44s min %5.1f%s  under=%d%s  \"%s\"" % (
                    vp, key, r["min"],
                    ("  (was %.1f)" % was["min"]) if was else "",
                    r["under"],
                    ("  floor=%g" % r["floor"]) if r.get("allow") else "",
                    r["text"],
                )
            )
    return lines


def build_textsize(root: Path, cfg: dict, rep: dict, cov: dict, *,
                   vps: list[str], gate: bool, run_errors: list[str],
                   old: dict | None = None) -> Found:
    """The verdict over a summarized run (pure)."""
    lines = [f"# shot textsize: min_css={cfg['min_css']:g} viewports={','.join(vps)}"]
    lines += textsize_table(rep, old, vps)
    gated = [v for v in vps if v in cfg.get("gate", [])]
    under = sum(r["under"] for v in gated for r in rep.get(v, {}).values())
    over = [
        "%s %s cover %.3f > %.3f" % (v, k, c, cfg["cover"][k])
        for v in gated for k, c in cov.get(v, {}).items() if c > cfg["cover"][k]
    ]
    for v in vps:
        for k, c in cov.get(v, {}).items():
            lines.append("%-8s %-44s cover %.3f%s" % (
                v, k, c, ("  (max %.3f)" % cfg["cover"][k]) if v in gated else ""))
    lines += over
    lines += [f"run error: {e}" for e in run_errors]
    if run_errors or (gate and (under or over)):
        status = "FAIL"
    elif under or over:
        status = "INFO"
    else:
        status = "PASS"
    screens = sum(len(v) for v in rep.values())
    pool = gated or vps
    smallest = min((r["min"] for v in pool for r in rep.get(v, {}).values()), default=None)
    return Found(
        lines=lines, status=status,
        fields={"screens": screens, "under": under, "over_cover": len(over),
                "smallest": smallest if smallest is not None else -1, "found": 1},
    )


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
    try:
        cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        ctx.out.line(f"{_rel(root, cfg_path)} is not readable JSON.")
        return "INFO", {"found": 0}
    min_override, err = _float(getattr(args, "min", ""), 0.0)
    if err:
        ctx.out.line(f"Bad --min: {err}.")
        return "INFO", {"found": 0}
    if min_override > 0:
        cfg["min_css"] = min_override
    gate = bool(getattr(args, "gate", False))
    vps = [v for v in str(getattr(args, "viewport", "") or "").split(",") if v] or (
        list(cfg.get("gate", [])) if gate else list(cfg["viewports"]))
    flows = [f for f in str(getattr(args, "flow", "") or "").split(",") if f] or list(cfg.get("flows", []))
    known = _flows_by_name(root)
    unknown = [v for v in vps if v not in cfg["viewports"]] + [f for f in flows if f not in known]
    if unknown:
        ctx.out.line("Unknown viewport or flow: " + ", ".join(unknown) + ".")
        return "INFO", {"found": 0}
    src = str(getattr(args, "from_dir", "") or "")
    out_arg = getattr(args, "out", None)
    out = (Path(src).expanduser() if src else
           Path(str(out_arg)).expanduser() if out_arg else _log_dir(ctx, root) / ".." / "textsize" / "run")
    out = Path(os.path.normpath(out))
    run_errors: list[str] = []
    if not src:
        binary, blocked = _preflight(root, str(getattr(args, "godot", "") or ""))
        if blocked is not None:
            ctx.out.extend(blocked.lines)
            return blocked.status, blocked.fields
        timeout = int(getattr(args, "timeout", 300) or 300)
        _ensure_imported(root, binary, timeout)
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


# --------------------------------------------------------------------------
# movie — scenario + timeline -> Godot movie-maker clip
# --------------------------------------------------------------------------

MOVIE_DATA = "tools/data/movies.json"
MOVIE_HEADER = ("scene", "hud", "zoom", "settle_ms", "seed", "floor", "px", "pz")
_MARK_RE = re.compile(r"SHOT: mark name=(\S+) frame=(\d+)")


def movie_state_flow(flow: dict, state: str) -> dict | None:
    """The flow cut after its top-level shot named `state`: earlier
    shots and their text asserts are dropped, setup steps stay."""
    steps = flow.get("steps", [])
    idx = next((i for i, s in enumerate(steps)
                if isinstance(s, dict) and s.get("op") == "shot" and s.get("name") == state), -1)
    if idx < 0:
        return None
    keep = [s for s in steps[:idx]
            if not (isinstance(s, dict) and s.get("op") in ("shot", "assert_texts"))]
    keep.append(steps[idx])
    return {**{k: v for k, v in flow.items() if k != "steps"}, "steps": keep}


def movie_scenario_flow(root: Path, sc: dict, flows: dict[str, dict]) -> tuple[dict, str]:
    """Header keys + setup steps of a scenario; ({}, error) on trouble."""
    if sc.get("flow"):
        base = flows.get(str(sc["flow"]))
        if base is None:
            return {}, f"scenario flow {sc['flow']!r} is not in {FLOW_DIR}"
        cut = movie_state_flow(base, str(sc.get("state", "")))
        if cut is None:
            return {}, f"flow {sc['flow']} has no state {sc.get('state')!r}"
        return ({**{k: cut[k] for k in MOVIE_HEADER if k in cut},
                 "steps": cut["steps"][:-1] + list(sc.get("steps", []))}, "")
    return ({**{k: sc[k] for k in MOVIE_HEADER if k in sc},
             "steps": list(sc.get("steps", []))}, "")


def movie_compose(data: dict, name: str, root: Path, flows: dict[str, dict]) -> tuple[dict, str]:
    """One shot flow for a movie: scenario setup, mark start, timeline,
    mark end, a closing still. ({}, error) on trouble."""
    mv = data.get("movies", {}).get(name)
    if mv is None:
        have = ", ".join(sorted(data.get("movies", {})))
        return {}, f"no movie {name!r} (have: {have})"
    sc = data.get("scenarios", {}).get(mv.get("scenario", ""))
    if sc is None:
        return {}, f"movie {name}: no scenario {mv.get('scenario')!r}"
    base, err = movie_scenario_flow(root, sc, flows)
    if err:
        return {}, f"movie {name}: {err}"
    head = {**{k: v for k, v in base.items() if k != "steps"},
            **{k: mv[k] for k in MOVIE_HEADER if k in mv}}
    fps = int(mv.get("fps", 30))
    return ({
        "about": f"movie {name}: {mv.get('about', '')}",
        **head,
        "width": int(mv.get("width", 1280)),
        "height": int(mv.get("height", 720)),
        "fixed_fps": fps,
        "steps": base["steps"] + [{"op": "mark", "name": "start"}]
        + list(mv.get("timeline", []))
        + [{"op": "mark", "name": "end"}, {"op": "shot", "name": "end"}],
    }, "")


def movie_marks(lines: list[str]) -> dict[str, int]:
    """{mark name: frame} from a shot run's SHOT: mark lines."""
    out: dict[str, int] = {}
    for ln in lines:
        m = _MARK_RE.search(ln)
        if m:
            out[m.group(1)] = int(m.group(2))
    return out


def movie_cut(raw: Path, at: dict[str, int], fps: int, out: Path,
              size: tuple[int, int] = (0, 0)) -> tuple[int, int, str]:
    """Encode raw/f%08d.png from the start mark to the end mark;
    (first frame, count, error)."""
    from gameright.media import clip as media_clip

    have = sorted(int(p.stem[1:]) for p in raw.glob("f[0-9]*.png") if p.stem[1:].isdigit())
    if not have:
        return 0, 0, f"movie maker wrote no frames in {raw}"
    first = max(have[0], min(at.get("start", have[0]), have[-1]))
    last = max(first, min(at.get("end", have[-1]), have[-1]))
    try:
        media_clip.encode_seq(raw / "f%08d.png", fps, first, last - first + 1, out, size)
    except media_clip.ClipError as exc:
        return 0, 0, str(exc)
    return first, last - first + 1, ""


def build_movie_list(data: dict) -> list[str]:
    lines = []
    for n, m in data.get("movies", {}).items():
        lines.append(f"movie {n} | {m.get('scenario')} | {m.get('about', '')}")
    for n, s in data.get("scenarios", {}).items():
        lines.append(f"scenario {n} | {s.get('about', '') or '%s@%s' % (s.get('flow'), s.get('state'))}")
    for n, v in data.get("views", {}).items():
        lines.append(f"view {n} | {v.get('about', '')}")
    for n, v in data.get("sets", {}).items():
        lines.append(f"set {n} | {', '.join(v)}")
    return lines


def movie(ctx) -> tuple[str, dict]:
    args = ctx.args
    root = _root(ctx)
    if not root.is_dir():
        found = _missing_root(root, "the movie catalog")
        ctx.out.extend(found.lines)
        return found.status, found.fields
    data_path = root / MOVIE_DATA
    if not data_path.is_file():
        ctx.out.line(f"No {_rel(root, data_path)} under this root.")
        ctx.out.line("Movies are catalogued in tools/data/movies.json "
                     "(movies, scenarios, views, sets); this tree has none.")
        return "INFO", {"found": 0}
    try:
        data = json.loads(data_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        ctx.out.line(f"{_rel(root, data_path)} is not readable JSON.")
        return "INFO", {"found": 0}
    name = str(getattr(args, "name", "") or "")
    if bool(getattr(args, "list", False)) or not name:
        lines = build_movie_list(data)
        ctx.out.line(f"# shot movie: {len(data.get('movies', {}))} movie(s) in {_rel(root, data_path)}")
        ctx.out.extend(lines)
        return "PASS", {"movies": len(data.get("movies", {})), "found": 1}
    flows = _flows_by_name(root)
    flow, err = movie_compose(data, name, root, flows)
    if err:
        ctx.out.line(f"Cannot compose movie: {err}.")
        return "INFO", {"found": 0}
    if bool(getattr(args, "dry_run", False)):
        ctx.out.line(f"# shot movie {name}: composed flow (dry run, nothing recorded)")
        for ln in json.dumps(flow, indent=1).splitlines():
            ctx.out.line(ln)
        return "INFO", {"movie": name, "steps": len(flow["steps"]), "found": 1}
    game_arg = str(getattr(args, "game", "") or "")
    game = Path(game_arg).expanduser() if game_arg else root
    binary, blocked = _preflight(game, str(getattr(args, "godot", "") or ""))
    if blocked is not None:
        ctx.out.extend(blocked.lines)
        return blocked.status, blocked.fields
    if shutil.which("ffmpeg") is None:
        ctx.out.line("ffmpeg is not on PATH; the recorded frames cannot be encoded without it.")
        ctx.out.line("It is a declared, required dependency (deps.toml); run `gameright prove deps`.")
        return "FAIL", {"found": 0}
    log_dir_arg = getattr(args, "log_dir", None)
    log_base = Path(str(log_dir_arg)).expanduser() if log_dir_arg else root / "_logs" / "movie"
    out_arg = getattr(args, "out", None)
    out = Path(str(out_arg)).expanduser() if out_arg else log_base / name / f"{name}.mp4"
    if not out.is_absolute():
        out = root / out
    work = out.parent
    work.mkdir(parents=True, exist_ok=True)
    (work / "movie-flow.json").write_text(json.dumps(flow, indent=1) + "\n", encoding="utf-8")
    raw = work / "raw"
    shutil.rmtree(raw, ignore_errors=True)
    raw.mkdir(parents=True)
    cfg = _cfg_from_flow(flow)
    cfg.steps = str(work / "movie-flow.json")
    cfg.frames_dir = str(work)
    cfg.movie = str(raw / "f.png")
    timeout = int(getattr(args, "timeout", 1800) or 1800)
    _ensure_imported(game, binary, timeout)
    outcome = _run_godot(game, binary, work / "end.png", cfg, timeout)
    at = movie_marks(outcome.output.splitlines())
    lines = [f"# shot movie: {name} scenario={data['movies'][name].get('scenario')} game={game}"]
    lines += outcome.lines
    if outcome.status != "PASS" or "end" not in at:
        lines.append("the recording did not reach its end mark; no clip was cut.")
        ctx.out.extend(lines)
        fields = dict(outcome.fields)
        fields["movie"] = name
        _write_run_log(root, log_base, lines, "FAIL", fields)
        return "FAIL", fields
    first, count, cut_err = movie_cut(
        raw, at, int(flow["fixed_fps"]), out, (int(flow["width"]), int(flow["height"])))
    if cut_err:
        lines.append(f"cut failed: {cut_err}")
        ctx.out.extend(lines)
        return "FAIL", {"movie": name, "found": 1}
    if not bool(getattr(args, "keep_raw", False)):
        shutil.rmtree(raw, ignore_errors=True)
    info_line = ""
    try:
        from gameright.media import clip as media_clip

        got = media_clip.info(out)
        info_line = f"clip: {_rel(root, out)} {got['w']}x{got['h']} fps={got['fps']} sec={got['sec']} mb={got['mb']}"
    except Exception as exc:  # ffprobe trouble is reported, not fatal
        info_line = f"clip: {_rel(root, out)} (ffprobe could not read it back: {exc})"
    lines.append(f"frames {first}..{first + count - 1} ({count}) -> {out}")
    lines.append(info_line)
    ctx.out.extend(lines)
    fields = {"movie": name, "out": str(out), "frames": count, "found": 1}
    _write_run_log(root, log_base, lines, "PASS", fields)
    ctx.out.line(f"run log: {_rel(root, log_base)} (read it back with `gameright look summary movie`)")
    return "PASS", fields


# --------------------------------------------------------------------------
# fullmap — the whole dungeon floor, swept in tiles and stitched
# --------------------------------------------------------------------------


def _downscale_exact(image: pngimg.Image, factor: int) -> pngimg.Image:
    """Downscale by an exact integer factor, block-averaged (the
    stitch's reduce step, like Pillow's Image.reduce)."""
    if factor <= 1:
        return image
    out_w = -(-image.width // factor)
    out_h = -(-image.height // factor)
    src = image.pixels
    out = bytearray(out_w * out_h * 4)
    for oy in range(out_h):
        for ox in range(out_w):
            acc = [0, 0, 0, 0]
            n = 0
            for dy in range(factor):
                sy = oy * factor + dy
                if sy >= image.height:
                    break
                for dx in range(factor):
                    sx = ox * factor + dx
                    if sx >= image.width:
                        break
                    s = (sy * image.width + sx) * 4
                    for c in range(4):
                        acc[c] += src[s + c]
                    n += 1
            d = (oy * out_w + ox) * 4
            for c in range(4):
                out[d + c] = acc[c] // max(1, n)
    return pngimg.Image(out_w, out_h, bytes(out))


def stitch_full_map(tiles_dir: Path, png: Path, max_px: int, keep: bool) -> dict:
    """Stitch a sweep's tiles into one map PNG (the demo's stitch).

    Reads tiles_dir/sweep.json (ppu, sinp, tile size, crop margins,
    floor extent, per-tile world positions) and tiles_dir/tiles/*.png.
    Returns the run's facts, including seam quality between neighbours.
    Raises ValueError with a plain message on a bad sweep.
    """
    meta_path = tiles_dir / "sweep.json"
    if not meta_path.is_file():
        raise ValueError(f"no sweep.json in {tiles_dir}: the game's sweep op did not run")
    import math

    d = json.loads(meta_path.read_text(encoding="utf-8"))
    ppu, sp = d["ppu"], d["sinp"]
    tw, th, mx, my = d["tile_w"], d["tile_h"], d["crop_x"], d["crop_y"]
    cw, ch = math.ceil(d["w"] * ppu), math.ceil(d["h"] * sp * ppu)
    f = 1
    while max_px > 0 and max(cw, ch) // f > max_px:
        f *= 2
    out_w, out_h = -(-cw // f), -(-ch // f)
    canvas = bytearray(bytes((10, 10, 10, 255)) * (out_w * out_h))
    place: dict[tuple[int, int], tuple[int, int, Path]] = {}
    resid = 0.0
    for t in d["tiles"]:
        fx = (t["px"] - d["x0"]) * ppu - t["ux"]
        fy = (t["pz"] - d["z0"]) * sp * ppu - t["uy"]
        resid = max(resid, abs(fx - round(fx)), abs(fy - round(fy)))
        ox, oy = round(fx), round(fy)
        tile_path = tiles_dir / "tiles" / t["file"]
        place[(t["r"], t["c"])] = (ox, oy, tile_path)
        left = 0 if t["c"] == 0 else mx
        right = tw if t["c"] == d["cols"] - 1 else tw - mx
        top = 0 if t["r"] == 0 else my
        bot = th if t["r"] == d["rows"] - 1 else th - my
        try:
            tile = pngimg.read(tile_path)
        except pngimg.PngError as exc:
            raise ValueError(f"tile {t['file']} is not readable: {exc}") from exc
        piece = crop_region(tile, (left, top, right - left, bot - top))
        if f > 1:
            piece = _downscale_exact(piece, f)
        _paste(canvas, out_w, piece, (ox + left) // f, (oy + top) // f, alpha=False)
    # Seam quality: mean |delta| over the overlap strip of each
    # neighbour pair, and how many pixels moved by more than 24.
    means: list[float] = []
    bad_px = 0
    cache: dict[Path, pngimg.Image] = {}

    def tile_at(p: Path) -> pngimg.Image:
        if p not in cache:
            cache[p] = pngimg.read(p)
        return cache[p]

    for (r, c), (ox, oy, fa) in place.items():
        for dr, dc in ((0, 1), (1, 0)):
            nb = place.get((r + dr, c + dc))
            if nb is None:
                continue
            x0, y0 = max(ox, nb[0]), max(oy, nb[1])
            x1, y1 = min(ox, nb[0]) + tw, min(oy, nb[1]) + th
            if dc:
                x0, x1 = max(x0, ox + tw - mx - 32), min(x1, ox + tw - mx + 32)
            else:
                y0, y1 = max(y0, oy + th - my - 32), min(y1, oy + th - my + 32)
            if x1 <= x0 or y1 <= y0:
                continue
            ia, ib = tile_at(fa), tile_at(nb[2])
            total = 0
            count = 0
            pair_bad = 0
            for yy in range(y0, y1):
                for xx in range(x0, x1):
                    pa = ia.pixel(xx - ox, yy - oy)
                    pb = ib.pixel(xx - nb[0], yy - nb[1])
                    delta = max(abs(pa[k] - pb[k]) for k in range(3))
                    total += delta
                    count += 1
                    if delta > 24:
                        pair_bad += 1
            if count:
                means.append(total / count)
                bad_px += pair_bad
    png.parent.mkdir(parents=True, exist_ok=True)
    pngimg.write(png, pngimg.Image(out_w, out_h, bytes(canvas)))
    if not keep:
        shutil.rmtree(tiles_dir, ignore_errors=True)
    return {
        "tiles": len(d["tiles"]), "full": (cw, ch), "out": (out_w, out_h),
        "ppu": ppu, "reduce": f, "offset_resid": round(resid, 3),
        "seam_pairs": len(means),
        "seam_mean_diff": round(sum(means) / max(1, len(means)), 3),
        "seam_worst_pair": round(max(means, default=0.0), 3),
        "seam_pairs_over_4": sum(1 for m in means if m > 4),
        "seam_bad_px": bad_px,
    }


def fullmap(ctx) -> tuple[str, dict]:
    args = ctx.args
    root = _root(ctx)
    binary, blocked = _preflight(root, str(getattr(args, "godot", "") or ""))
    if blocked is not None:
        ctx.out.extend(blocked.lines)
        return blocked.status, blocked.fields
    seed = max(1, int(getattr(args, "seed", 42) or 42))
    floor_n = max(1, int(getattr(args, "floor", 1) or 1))
    zoom_v, zoom_err = _float(getattr(args, "zoom", ""), 1.0)
    if zoom_err:
        ctx.out.line(f"Bad --zoom: {zoom_err}.")
        return "INFO", {"found": 0}
    max_px = int(getattr(args, "max_px", 8192) or 0)
    keep = bool(getattr(args, "keep_tiles", False))
    log_dir = _log_dir(ctx, root)
    stem = f"fullmap-s{seed}-f{floor_n}"
    out_arg = getattr(args, "out", None)
    out_png = Path(str(out_arg)).expanduser() if out_arg else log_dir / f"{stem}.png"
    if not out_png.is_absolute():
        out_png = root / out_png
    tiles = out_png.parent / f"{stem}-tiles"
    tiles.mkdir(parents=True, exist_ok=True)
    flow = {
        "name": "full-map", "scene": "dungeon", "seed": seed, "floor": floor_n,
        "zoom": zoom_v, "hud": 0, "settle_ms": 0, "fixed_fps": 60,
        "steps": [{"op": "sweep"}],
    }
    flow_path = tiles / "full-map-flow.json"
    flow_path.write_text(json.dumps(flow, indent=1) + "\n", encoding="utf-8")
    cfg = _cfg_from_flow(flow)
    cfg.steps = str(flow_path)
    cfg.frames_dir = str(tiles)
    timeout = max(int(getattr(args, "timeout", 900) or 900), 900)
    _ensure_imported(root, binary, timeout)
    outcome = _run_godot(root, binary, tiles / "last.png", cfg, timeout)
    lines = [f"# shot fullmap: seed={seed} floor={floor_n}"]
    lines += outcome.lines
    if outcome.status != "PASS":
        ctx.out.extend(lines)
        return outcome.status, dict(outcome.fields)
    try:
        facts = stitch_full_map(tiles, out_png, max_px, keep)
    except (ValueError, KeyError, json.JSONDecodeError) as exc:
        lines.append(f"stitch failed: {exc}")
        ctx.out.extend(lines)
        return "FAIL", {"found": 1}
    lines.append(
        f"map: {_rel(root, out_png)} size={facts['out'][0]}x{facts['out'][1]} "
        f"(full {facts['full'][0]}x{facts['full'][1]}, reduce {facts['reduce']}x, "
        f"tiles={facts['tiles']}, ppu={facts['ppu']})"
    )
    lines.append(
        f"seams: pairs={facts['seam_pairs']} mean_diff={facts['seam_mean_diff']} "
        f"worst={facts['seam_worst_pair']} over_4={facts['seam_pairs_over_4']} "
        f"bad_px={facts['seam_bad_px']} offset_resid={facts['offset_resid']}"
    )
    ctx.out.extend(lines)
    fields = {"out": str(out_png), "tiles": facts["tiles"],
              "seam_bad_px": facts["seam_bad_px"], "found": 1}
    log_file = _write_run_log(root, log_dir, lines, "PASS", fields)
    ctx.out.line(f"run log: {_rel(root, log_file)} (read it back with `gameright look summary shots`)")
    return "PASS", fields


# --------------------------------------------------------------------------
# review — a second opinion on PNGs from an external reviewer program
# --------------------------------------------------------------------------

REVIEW_MAX_REPORT = 6000


def review_turn_budget(n_images: int, n_zooms: int, requested: int = 0) -> int:
    """The demo's budget formula: enough turns to read every file
    once, capped; a requested budget raises the floor, never lowers."""
    need = 2 + 2 * (n_images + n_zooms)
    return min(24 if n_zooms else 16, max(8, need, requested))


def review_job_text(question: str, rubric: str, files: list[str],
                    out_dir_name: str, requested_turns: int = 0) -> str:
    """The reviewer's instructions: read each file once, one section
    per file, a bounded report ending in a VERDICT line."""
    n_zooms = sum(1 for f in files if " zoom" in f)
    budget = review_turn_budget(len(files) - n_zooms, n_zooms, requested_turns)
    listing = "\n".join("- " + f for f in files)
    rubric_block = f"\nRubric: {rubric}\n" if rubric else ""
    return (
        f"Visual review job. Working directory: {out_dir_name}\n\n"
        "Read each file listed below with your image-reading tool, exactly once "
        "each, in order. Do not re-read a file, do not read any other file, and "
        "do not list directories.\n\n"
        f"Question: {question}\n{rubric_block}\n"
        f"Files (relative to the working directory):\n{listing}\n\n"
        f"Turn budget: {budget}. Reading all {len(files)} files takes about "
        f"{len(files)} turns; spend the rest writing the report. If you are about "
        "to run out, write the report with what you have.\n\n"
        "Write your report to report.md in the working directory: one section per "
        "file, what you actually see (not what the file name suggests), at most "
        "400 words, ending with exactly one final line:\n"
        "VERDICT: PASS\nor\nVERDICT: FAIL\nor\nVERDICT: UNSURE\n"
        "PASS means the pictures answer the question well; FAIL means they "
        "clearly do not; UNSURE means the pictures do not settle it.\n"
    )


def stage_review(pngs: list[Path], out_dir: Path, zoom_specs: list[str],
                 question: str, rubric: str) -> tuple[list[str], str]:
    """Copy the PNGs into the scratch folder and write job.md;
    ([job file lines], error). Zoom specs are "N:X,Y,W,H" (1-based)."""
    out_dir.mkdir(parents=True, exist_ok=True)
    staged: list[str] = []
    for i, png in enumerate(pngs):
        name = f"{i + 1:02d}-{png.name}"
        shutil.copy2(png, out_dir / name)
        staged.append(name)
    files = list(staged)
    for spec in zoom_specs:
        head, _, box_text = str(spec).partition(":")
        try:
            idx = int(head)
        except ValueError:
            return [], f"zoom spec {spec!r}: the number before ':' is not a number"
        if not 1 <= idx <= len(pngs):
            return [], f"zoom spec {spec!r}: there is no image {idx}"
        box, err = _box(box_text)
        if err:
            return [], f"zoom spec {spec!r}: {err}"
        src = pngs[idx - 1]
        orig, _note = zoom_resolve(src)
        image = pngimg.read(orig or src)
        regs, err = zoom_regions([box_text], [], "64,64", [], "down",
                                 pngimg.png_size(src), image.size)
        if err or not regs:
            return [], f"zoom spec {spec!r}: {err or 'empty region'}"
        tile = zoom_tile(image, regs[0][1], 4, True)
        name = f"zoom{idx}-{box_text.replace(',', 'x')}.png"
        pngimg.write(out_dir / name, tile)
        files.append(f"{name} (zoom of image {idx}, box {box_text} in the downsized shot)")
    (out_dir / "job.md").write_text(
        review_job_text(question, rubric, files, out_dir.name), encoding="utf-8")
    return files, ""


def run_review(pngs: list[Path], out_dir: Path, reviewer: str, zoom_specs: list[str],
               question: str, rubric: str, timeout: int) -> Found:
    for png in pngs:
        if not png.is_file():
            return Found(lines=[f"Not a file: {png}. Review reads PNG files."],
                         status="FAIL", fields={"found": 0})
    files, err = stage_review(pngs, out_dir, zoom_specs, question, rubric)
    if err:
        return Found(lines=[f"Could not stage the review: {err}."], status="FAIL",
                     fields={"found": 0})
    lines = [f"# shot review: staged {len(files)} file(s) in {out_dir}"]
    if not reviewer.strip():
        lines.append("No reviewer program was given, so nothing was reviewed.")
        lines.append("Review runs an external reviewer: pass --reviewer with a command "
                     "that reads job.md in the staged folder and writes report.md there "
                     "(use {dir} for the folder). No verdict is invented without one.")
        return Found(lines=lines, status="FAIL", fields={"staged": len(files), "found": 1})
    cmd = [part.replace("{dir}", str(out_dir)) for part in shlex.split(reviewer)]
    if "{dir}" not in reviewer:
        cmd.append(str(out_dir))
    try:
        proc = subprocess.run(cmd, cwd=out_dir, capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        lines.append(f"the reviewer did not finish within {timeout}s.")
        return Found(lines=lines, status="FAIL", fields={"staged": len(files), "found": 1})
    except OSError as exc:
        lines.append(f"the reviewer could not be started: {exc}")
        return Found(lines=lines, status="FAIL", fields={"staged": len(files), "found": 1})
    report_path = out_dir / "report.md"
    if proc.returncode != 0 or not report_path.is_file():
        lines.append(f"the reviewer exited {proc.returncode} and left no report.md; "
                     "its output is kept in the staged folder.")
        if proc.stderr:
            lines.append(f"reviewer said: {_clip(proc.stderr.strip().splitlines()[-1], 200)}")
        return Found(lines=lines, status="FAIL", fields={"staged": len(files), "found": 1})
    report = report_path.read_text(encoding="utf-8", errors="replace")
    verdict = ""
    for ln in reversed(report.strip().splitlines()):
        if ln.strip().upper().startswith("VERDICT:"):
            verdict = ln.strip().split(":", 1)[1].strip().upper()
            break
    status = {"PASS": "PASS", "FAIL": "FAIL"}.get(verdict, "INFO")
    lines.append(f"verdict: {verdict or 'none stated'}")
    lines.append("--- report.md ---")
    lines += [_clip(ln, 300) for ln in report[:REVIEW_MAX_REPORT].splitlines()]
    if len(report) > REVIEW_MAX_REPORT:
        lines.append(f"(report capped at {REVIEW_MAX_REPORT} of {len(report)} chars; "
                     f"the full text is {report_path})")
    return Found(lines=lines, status=status,
                 fields={"staged": len(files), "verdict": verdict or "none", "found": 1})


def review(ctx) -> tuple[str, dict]:
    args = ctx.args
    root = _root(ctx)
    out_arg = getattr(args, "out", None)
    if out_arg:
        out_dir = Path(str(out_arg)).expanduser()
    else:
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        out_dir = root / "_logs" / "shot-review" / stamp
    found = run_review(
        [Path(str(p)).expanduser() for p in (getattr(args, "pngs", None) or [])],
        out_dir,
        reviewer=str(getattr(args, "reviewer", "") or ""),
        zoom_specs=[str(v) for v in (getattr(args, "zoom", None) or [])],
        question=str(getattr(args, "question", "") or ""),
        rubric=str(getattr(args, "rubric", "") or ""),
        timeout=int(getattr(args, "timeout", 900) or 900),
    )
    ctx.out.extend(found.lines)
    return found.status, found.fields


# --------------------------------------------------------------------------
# show — stage picture sheets in one folder and open the first
# --------------------------------------------------------------------------


def show_split_item(text: str) -> tuple[str, str]:
    """PATH or PATH=description (the demo's rule: the '=' counts only
    when the tail has no path separator and the head names a file)."""
    head, sep, tail = str(text).rpartition("=")
    if sep and "/" not in tail and "\\" not in tail and "." in Path(head).name:
        return head, tail
    return str(text), ""


def show_sanitize(name: str) -> str:
    out = re.sub(r"[^A-Za-z0-9._-]+", "-", str(name)).strip(".-")[:40]
    return out or "sheet"


def show_flow_key(path: Path) -> str:
    """The flow name for a shot-flow frame path, else ""."""
    parts = path.parts
    if "shot-flow" in parts:
        i = parts.index("shot-flow")
        if i + 1 < len(parts):
            return parts[i + 1]
    return ""


def show_parse_groups(items: list[str], group_specs: list[str]) -> list[tuple[str, list[tuple[Path, str]]]]:
    """(group name, [(path, desc)]) in first-seen order. Bare items
    under a shot-flow/<flow>/ folder group by flow; other bare items
    are one-picture groups named for their folder; --groups specs are
    "NAME:PATH=desc;PATH=desc" (the registry has no nargs+ option, so
    one spec carries its members)."""
    groups: dict[str, list[tuple[Path, str]]] = {}

    def add(name: str, path: Path, desc: str) -> None:
        groups.setdefault(name, []).append((path, desc))

    for spec in group_specs:
        name, _, members = str(spec).partition(":")
        for member in [m for m in members.split(";") if m]:
            p, d = show_split_item(member)
            add(name.strip() or "group", Path(p).expanduser(), d)
    for item in items:
        p, d = show_split_item(item)
        path = Path(p).expanduser()
        key = show_flow_key(path)
        add(key or path.parent.name or path.stem, path, d)
    return list(groups.items())


def _open_first_sheet(path: Path) -> bool:
    """Best-effort open in the platform viewer; False when there is no
    viewer here (a headless box) — the staged folder is the result."""
    try:
        if os.name == "nt":
            os.startfile(str(path))  # type: ignore[attr-defined]
            return True
        for name in ("xdg-open", "open"):
            exe = shutil.which(name)
            if exe:
                subprocess.Popen([exe, str(path)],
                                 stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                return True
    except OSError:
        return False
    return False


def build_show(root: Path, groups: list[tuple[str, list[tuple[Path, str]]]],
               ask: str, open_first: bool) -> Found:
    missing = [str(p) for _n, members in groups for p, _d in members if not p.is_file()]
    if missing:
        return Found(
            lines=["Not staged — these files do not exist:"] + [f"  {m}" for m in missing],
            status="FAIL", fields={"found": 0},
        )
    if not groups:
        return Found(
            lines=["Nothing to show: give PNG paths, or --groups NAME:PATH=desc;PATH=desc."],
            fields={"found": 0},
        )
    folder = root / "_logs" / "prove-view" / show_sanitize(ask)
    folder.mkdir(parents=True, exist_ok=True)
    for old in folder.glob("*.png"):
        old.unlink()
    lines = [f"# shot show: {len(groups)} sheet(s) in {folder}"]
    used: set[str] = set()
    first: Path | None = None
    try:
        for name, members in groups:
            images = [pngimg.read(p) for p, _d in members]
            labels = [d or p.name for p, d in members]
            sheet = compose_group(images, labels)
            stem = show_sanitize(name)
            base, k = stem, 2
            while stem in used:
                stem, k = f"{base}-{k}", k + 1
            used.add(stem)
            target = folder / stem
            target = target.with_name(f"{len(used):02d}-{stem}.png")
            pngimg.write(target, sheet)
            if first is None:
                first = target
            lines.append(
                f"sheet {name}: {len(members)} picture(s) -> {target.name} "
                f"({sheet.width}x{sheet.height})")
    except pngimg.PngError as exc:
        return Found(lines=[f"A picture is not readable: {exc}."], status="FAIL",
                     fields={"found": 0})
    opened = bool(open_first and first is not None and _open_first_sheet(first))
    lines.append(
        f"opened: {first.name if opened else 'nothing (no viewer here; the folder above is the result)'}")
    return Found(lines=lines, status="PASS",
                 fields={"sheets": len(used), "opened": 1 if opened else 0, "found": 1})


def show(ctx) -> tuple[str, dict]:
    args = ctx.args
    root = _root(ctx)
    groups = show_parse_groups(
        [str(v) for v in (getattr(args, "items", None) or [])],
        [str(v) for v in (getattr(args, "groups", None) or [])],
    )
    found = build_show(
        root, groups,
        ask=str(getattr(args, "ask", "ask") or "ask"),
        open_first=not bool(getattr(args, "no_open", False)),
    )
    ctx.out.extend(found.lines)
    return found.status, found.fields


# --------------------------------------------------------------------------
# tutorial — How-to-Play screenshots from the tutorial manifest
# --------------------------------------------------------------------------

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
    try:
        data = json.loads(data_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        ctx.out.line(f"{_rel(root, data_path)} is not readable JSON.")
        return "INFO", {"found": 0}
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
        cfg = _cfg_from_flow(load_flow(flow_path) or {})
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
