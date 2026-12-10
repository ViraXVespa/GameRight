"""Timeline stages: the declaration side.

A timeline stage is a deterministic, frame-driven Godot stage —
no game logic, no shot-protocol handler: a director whose whole
state is a function of the frame number (the Attempt-3 stage is
the reference case). Vira's ruling (2026-12-10, issue #354):
timeline stages are a supported shot subject. The tree declares
each stage in ``tools/data/timelines.json`` — its user args, its
fps, the size it renders at, and the exact frame count it
writes, which is the contract the capture in
``gameright.godot_shot.timeline`` checks the recording against.
Here: catalog validation, entry resolution, the run's command
line and the run itself, frame facts, the manifest, and the
verdict reasons — everything but the ctx handler."""
from __future__ import annotations

import hashlib
import subprocess
from pathlib import Path

from gameright.core.found import _clip

from . import pngimg
from .parse import _int
from .protocol import _display_wrap, scan_output
from .record import _raw_frame_numbers

TIMELINE_DATA = "tools/data/timelines.json"


def timeline_catalog_error(data: dict) -> str:
    """'' when the catalog carries the shape its readers walk —
    a "timelines" object of entry objects; each entry's numbers
    whole, with "frames" present and positive (the count is the
    contract: without it there is no declared end to check a run
    against), "args" a list of strings and "scene" a string when
    present — else the plain-words problem with the first gap,
    checked at the load like the movie catalog's, so a bad entry
    refuses instead of crashing the capture."""
    entries = data.get("timelines")
    if entries is None:
        return ('no "timelines": the catalog declares its stages '
                'under that key, one entry per stage')
    if not isinstance(entries, dict):
        return ('"timelines" is not an object: it maps each stage '
                'name to its entry object')
    for name, entry in entries.items():
        if not isinstance(entry, dict):
            return f'"timelines" entry {name!r} is not an object'
        if entry.get("frames") is None:
            return (f'"timelines" entry {name!r}: no "frames": an entry '
                    "declares the exact frame count its stage writes — "
                    "that count is the contract the run is checked against")
        for key in ("frames", "fps", "width", "height"):
            if key not in entry:
                continue
            num, err = _int(entry[key], 0)
            if entry[key] is None or err or num < (1 if key in ("frames", "fps") else 0):
                return (f'"timelines" entry {name!r}: "{key}" is '
                        f'{entry[key]!r}, not a positive whole number')
        args = entry.get("args", [])
        if not isinstance(args, list) or any(not isinstance(a, str) for a in args):
            return (f'"timelines" entry {name!r}: "args" is not a list of '
                    "strings: the stage's user args, passed after -- verbatim")
        if "scene" in entry and not isinstance(entry["scene"], str):
            return (f'"timelines" entry {name!r}: "scene" is not a string: '
                    "the stage's scene, as a res:// path")
    return ""


def timeline_entry(data: dict, name: str) -> tuple[dict, str]:
    """One entry with its defaults stood up; ({}, error) on an
    unknown name, listing the declared ones."""
    entries = data.get("timelines", {})
    entry = entries.get(name)
    if entry is None:
        have = ", ".join(sorted(entries))
        return {}, f"no timeline {name!r} (have: {have})"
    return {
        "about": str(entry.get("about", "")),
        "args": [str(a) for a in entry.get("args", [])],
        "scene": str(entry.get("scene", "")),
        "fps": int(entry.get("fps", 30)),
        "width": int(entry.get("width", 0)),
        "height": int(entry.get("height", 0)),
        "frames": int(entry["frames"]),
    }, ""


def build_timeline_list(data: dict) -> list[str]:
    lines = []
    for n, e in data.get("timelines", {}).items():
        lines.append(
            f"timeline {n} | {e.get('frames')} frames @ {e.get('fps', 30)} fps"
            f" | args: {' '.join(e.get('args', [])) or '(none)'}"
            f" | {e.get('about', '')}")
    return lines


def timeline_argv(binary: str, root: Path, stem: Path, entry: dict) -> list[str]:
    """The Godot command line for one timeline run (pure).

    No ``--gameright-shot-*`` args: the stage implements no shot
    protocol, so there is nothing to pose — the engine's movie
    maker at a fixed fps is the whole drive, and the entry's args
    go after ``--`` verbatim, where the stage reads them with
    ``OS.get_cmdline_user_args()``. The declared size is NOT
    passed: ``--resolution`` does not reach the movie maker (the
    project's own display settings set the recorded size), so
    width/height stay a declaration the frames are checked
    against, never a knob that does nothing."""
    argv = [
        binary,
        "--audio-driver", "Dummy",
        "--rendering-method", "gl_compatibility",
        "--rendering-driver", "opengl3",
        "--fixed-fps", str(entry["fps"]),
        "--write-movie", str(stem.resolve()),
        "--path", str(root),
    ]
    if entry["scene"]:
        argv.append(entry["scene"])
    argv.append("--")
    argv += entry["args"]
    return argv


def frame_facts(frames_dir: Path) -> tuple[list[int], dict[int, str], tuple[int, int]]:
    """(frame numbers, {number: sha256}, (width, height)) of the
    frames movie maker wrote; the size is the first frame's, or
    (0, 0) when there are no frames or it will not read."""
    numbers = _raw_frame_numbers(frames_dir)
    hashes: dict[int, str] = {}
    size = (0, 0)
    for n in numbers:
        path = frames_dir / f"f{n:08d}.png"
        hashes[n] = hashlib.sha256(path.read_bytes()).hexdigest()
        if size == (0, 0):
            try:
                size = pngimg.png_size(path)
            except pngimg.PngError:
                size = (0, 0)
    return numbers, hashes, size


def timeline_manifest(name: str, entry: dict, numbers: list[int],
                      hashes: dict[int, str], size: tuple[int, int]) -> dict:
    """The manifest a run leaves beside its frames: the
    declaration it ran under and the sha256 of every frame it
    wrote, in frame order — the artefact a later run (or a
    ``--verify`` second run) is compared against."""
    return {
        "timeline": name,
        "about": entry["about"],
        "args": entry["args"],
        "scene": entry["scene"],
        "fps": entry["fps"],
        "declared": {"frames": entry["frames"],
                     "width": entry["width"], "height": entry["height"]},
        "frames": len(numbers),
        "size": list(size),
        "sha256": [hashes[n] for n in numbers],
    }


def run_stage(root: Path, binary: str, stem: Path, entry: dict,
              timeout: int) -> tuple[str, int | None, bool]:
    """(combined output, exit code, timed out) for one stage run."""
    argv = _display_wrap(timeline_argv(binary, root, stem, entry), False)
    try:
        proc = subprocess.run(argv, capture_output=True, text=True,
                              errors="replace", timeout=max(10, timeout))
        return (proc.stdout or "") + (proc.stderr or ""), proc.returncode, False
    except subprocess.TimeoutExpired as exc:
        output = ""
        for part in (exc.output, exc.stderr):
            if part:
                output += part.decode("utf-8", "replace") if isinstance(part, bytes) else part
        return output, None, True
    except OSError as exc:
        return f"Godot could not be started: {exc}", None, False


def stage_reasons(output: str, rc: int | None, timed_out: bool, entry: dict,
                  numbers: list[int], size: tuple[int, int]) -> list[str]:
    """Why a timeline run is not the recording its declaration
    promised, in plain words (pure). Empty when the run stands:
    no timeout, exit 0, no error lines, exactly the declared
    frames numbered without gaps, at the declared size."""
    reasons: list[str] = []
    if timed_out:
        reasons.append(
            "godot did not finish inside the timeout; the run was stopped — "
            f"a timeline stage quits at its declared end (frame {entry['frames']}), "
            "so a stage that runs on has no end to check against")
    elif rc not in (0, None):
        reasons.append(f"godot exited with code {rc}")
    _shots, errors = scan_output(output)
    if errors:
        reasons.append(f"{len(errors)} error line(s) in the run output; "
                       f"first: {_clip(errors[0])}")
    want = entry["frames"]
    if len(numbers) != want:
        reasons.append(
            f"the stage wrote {len(numbers)} frame(s); the timeline declares "
            f"{want} — a deterministic stage writes exactly its declared "
            "frames (fewer means it quit early or never started; more "
            "means it overran its end)")
    elif numbers != list(range(numbers[0], numbers[0] + want)):
        missing = [n for n in range(numbers[0], numbers[0] + want)
                   if n not in set(numbers)]
        reasons.append(
            "the frame numbering has gaps (missing: "
            + ", ".join(str(n) for n in missing[:3])
            + ") — the recording is not the continuous timeline declared")
    if entry["width"] > 0 and entry["height"] > 0 and numbers:
        if size != (entry["width"], entry["height"]):
            reasons.append(
                f"frames are {size[0]}x{size[1]}; the timeline declares "
                f"{entry['width']}x{entry['height']} — the recorded size is "
                "the project's own display setting, so the stage rendered "
                "at another size than its declaration")
    return reasons
