from __future__ import annotations
import re
import subprocess
from pathlib import Path
from gameright.core.found import Found, _rel, _root


X_MAX = {"w": 1280, "h": 720, "sec": 140.0, "mb": 512.0, "gif_mb": 15.0}


H264 = ["-c:v", "libx264", "-preset", "slow", "-crf", "20", "-pix_fmt", "yuv420p", "-movflags", "+faststart"]


TRANSITIONS = (
    "fade", "dissolve", "fadeblack", "fadewhite", "wipeleft", "wiperight",
    "wipeup", "wipedown", "slideleft", "slideright", "slideup", "slidedown",
    "smoothleft", "smoothright", "circleopen", "circleclose", "radial", "pixelize",
)


SIZES = {"x": (1280, 720), "x-square": (720, 720), "x-portrait": (720, 1280)}


OPS = ("info", "trim", "join", "caption", "sbs", "export", "crop", "zoom", "fit", "wipe", "pip", "mark",
       "ba", "punch", "callout", "montage", "spec")


_TWO_INPUT = ("sbs", "wipe", "pip", "ba")


class ClipError(Exception):
    """A plain-words failure the handler turns into a FAIL result."""


# File extensions whose format ffmpeg muxes under a different name
# than the extension itself (verified against ffmpeg's muxer list:
# each alias's target must appear there for the alias to count).
_EXT_ALIASES = {
    "mkv": "matroska",
    "mka": "matroska",
    "ts": "mpegts",
    "m2ts": "mpegts",
    "mpg": "mpeg",
    "wmv": "asf",
    "m4v": "mp4",
}


_muxer_extensions: set[str] | None = None


def _ffmpeg_extensions() -> set[str] | None:
    """Extensions ffmpeg can infer an output format from, asked of
    ffmpeg itself (its muxer list, plus the aliases above); None
    when ffmpeg will not answer, in which case only a missing
    extension is refused — no refusal is invented on a guess."""
    global _muxer_extensions
    if _muxer_extensions is not None:
        return _muxer_extensions
    try:
        p = subprocess.run(
            ["ffmpeg", "-hide_banner", "-muxers"],
            capture_output=True, text=True, timeout=30,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    if p.returncode != 0:
        return None
    muxers: set[str] = set()
    for line in p.stdout.splitlines():
        parts = line.split()
        if len(parts) >= 2 and "E" in parts[0]:
            muxers.add(parts[1].lower())
    if not muxers:
        return None
    exts = set(muxers)
    for ext, muxer in _EXT_ALIASES.items():
        if muxer in muxers:
            exts.add(ext)
    _muxer_extensions = exts
    return exts


_ffmpeg_version: tuple[int, ...] | None = None


_ffmpeg_version_probed = False


def ffmpeg_version() -> tuple[int, ...] | None:
    """The host ffmpeg's version as a tuple of ints — (6, 1, 1) for
    a banner reading "ffmpeg version 6.1.1-3ubuntu5" — asked of
    ffmpeg itself (``ffmpeg -version``, the probe the deps manifest
    declares for it); None when ffmpeg will not answer or its banner
    carries no dotted version (a git-snapshot banner, say), in which
    case callers treat the version as unknown and say so, never as
    a guess. Probed once per process, like _ffmpeg_extensions."""
    global _ffmpeg_version, _ffmpeg_version_probed
    if _ffmpeg_version_probed:
        return _ffmpeg_version
    _ffmpeg_version_probed = True
    try:
        p = subprocess.run(
            ["ffmpeg", "-hide_banner", "-version"],
            capture_output=True, text=True, timeout=30,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    if p.returncode != 0:
        return None
    match = re.search(r"ffmpeg version (\d+(?:\.\d+)+)", p.stdout)
    if not match:
        return None
    _ffmpeg_version = tuple(int(part) for part in match.group(1).split("."))
    return _ffmpeg_version


def _bad_clip_out(dest: Path, op: str) -> Found | None:
    """A FAIL Found when a clip destination names no writable
    format, else None.

    ffmpeg infers the output format from the destination's
    extension; with no extension (or one it cannot mux) the render
    died inside ffmpeg as raw error text with the verdict buried
    (round-19 audit F5), where the folder and uncreatable-parent
    destinations already refuse in plain words up front. This is
    that same up-front refusal for the extension, asked of ffmpeg
    the way img's validator asks PIL for its save formats."""
    suffix = dest.suffix.lower()
    if not suffix:
        return Found(
            lines=[f"clip {op}: output {dest} has no extension, so ffmpeg "
                   "cannot tell what format to write. Give a file path "
                   "ending in a video extension (e.g. .mp4). "
                   "Nothing was written."],
            status="FAIL",
            fields={"op": op, "problems": 1, "found": 0, "error": "output-extension"},
        )
    exts = _ffmpeg_extensions()
    if exts is not None and suffix[1:] not in exts:
        return Found(
            lines=[f"clip {op}: output {dest} ends in {suffix}, not a "
                   "format ffmpeg can write. Give a file path ending "
                   "in a video extension (e.g. .mp4). "
                   "Nothing was written."],
            status="FAIL",
            fields={"op": op, "problems": 1, "found": 0, "error": "output-extension"},
        )
    return None


def _run(cmd: list[str]) -> None:
    p = subprocess.run(
        ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", *cmd],
        capture_output=True, text=True,
    )
    if p.returncode != 0:
        last = (p.stderr.strip().splitlines() or ["?"])[-1]
        raise ClipError(f"ffmpeg failed: {last}")
