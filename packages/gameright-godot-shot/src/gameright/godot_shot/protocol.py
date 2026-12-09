"""The shot protocol: the contract between this tool and a Godot
project's own shot driver.

``capture_argv`` launches Godot with ``--gameright-shot-*`` user
args; the game's shot driver poses the camera, runs flow steps, and
writes the PNGs, printing ``SHOT:`` mark lines on stdout. The
verdict side of the contract lives here too: ``scan_output`` reads
the marks and the error needles out of a run's output, and
``assess_run`` turns output + PNG into a PASS/FAIL verdict.

The flags were spelled with the project's old ``wdb`` prefix
until step 5 of the GameRight reorganization renamed them (Vira's
ruling: gameright-shot only, no compatibility spelling). See the
package README for the old spellings, what the rename cost, and
what must be retested because of it."""
from __future__ import annotations

import os
import re
import shutil
from dataclasses import dataclass, field
from pathlib import Path

from gameright.core.deps import find_program
from gameright.core.found import _clip, _rel

from . import pngimg

ERROR_NEEDLES = (
    "SCRIPT ERROR:",
    "Parse Error",
    "Compile Error",
    "ERROR: Failed to",
    "SHADER ERROR:",
    "Shader compilation failed",
)


WARN_BYTES = 2048


FLOW_KEYS = ("scene", "hud", "zoom", "settle_ms", "seed", "floor", "px", "pz", "width", "height", "fixed_fps")


FLOW_DIR = "tools/data/shot-flows"


@dataclass
class ShotConfig:
    scene: str = "dungeon"
    scene_flag: str = ""  # protocol flag override from the tree's scenes.json; "" = _scene_flag's mapping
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
    dpr: float = 0.0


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
    """The standing scene-name -> protocol-flag mapping, for runs
    that carry no declaration override: flow headers and captures
    on trees with no tools/data/scenes.json. It is the demo's
    driver vocabulary (hub is shot under its camp flag; an
    unrecognized name is shot as the dungeon). A tree whose driver
    knows its scenes by other names declares them in scenes.json,
    where an entry's "flag" overrides this mapping per scene."""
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
        "--gameright-shot",
        f"--gameright-shot-seed={max(1, cfg.seed)}",
        "--gameright-shot-show=0",
        f"--gameright-shot-floor={max(1, cfg.floor)}",
        f"--gameright-shot-out={out_png}",
        f"--gameright-shot-scale={cfg.scale}",
        f"--gameright-shot-settle-ms={max(0, cfg.settle_ms)}",
        f"--gameright-shot-scene={cfg.scene_flag or _scene_flag(cfg.scene)}",
        f"--gameright-shot-zoom={cfg.zoom}",
    ]
    if cfg.hud >= 0:
        args.append(f"--gameright-shot-hud={1 if cfg.hud else 0}")
    if cfg.width > 0:
        args.append(f"--gameright-shot-width={cfg.width}")
    if cfg.height > 0:
        args.append(f"--gameright-shot-height={cfg.height}")
    if cfg.px != "":
        args.append(f"--gameright-shot-px={cfg.px}")
    if cfg.pz != "":
        args.append(f"--gameright-shot-pz={cfg.pz}")
    if cfg.steps:
        args.append(f"--gameright-shot-steps={Path(cfg.steps).resolve()}")
    if cfg.frames_dir:
        args.append(f"--gameright-shot-frames={Path(cfg.frames_dir).resolve()}")
    if cfg.no_pixels:
        args.append("--gameright-shot-nopix=1")
    if cfg.texts:
        args.append("--gameright-shot-texts=1")
    if cfg.dpr > 0:
        args.append("--gameright-shot-dpr=%g" % cfg.dpr)
    if not cfg.aim_line:
        args.append("--gameright-shot-aim=0")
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
    output: str = ""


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
