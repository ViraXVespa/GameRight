from __future__ import annotations
import tempfile
from pathlib import Path
from ..clip import H264, ClipError, _font, _run, ffmpeg_version, info
from .wipe import _chips, _identity_filter


def identity_space(w: int, h: int) -> int:
    """Bottom occupancy of a native comparison chip, including its
    subline/margin."""
    return int(min(w, h) * 182 / 720) + 6


def identities(src: Path, out: Path, comparison: dict) -> Path:
    """Draw native identity LAST, above callout fallback positions, with
    original trim timing."""
    i = info(src)
    d = comparison
    offset = d.get("trim", [0])[0]
    hold, sweep = d.get("hold", 1.2), d.get("sweep", 1.6)
    clip = hold + sweep + d.get("hold_b", 2.2)
    fps = round(i["fps"]) or 30
    with tempfile.TemporaryDirectory() as td:
        T = Path(td)
        _chips(T, i["w"], i["h"], d.get("labels", ("BEFORE", "AFTER")), d.get("subs", ("", "")), _font(d.get("font", "")))
        fc = "[0:v]null[w1];" + _identity_filter(fps, clip, hold, sweep, d.get("end"), int(30 * min(i["w"], i["h"]) / 720), (1, 2), span=i["sec"] + offset + 0.1, offset=offset)
        fc += ",setpts=PTS-STARTPTS,format=yuv420p[o]"
        loops = [x for p in (T / "a.png", T / "b.png") for x in ("-loop", "1", "-framerate", str(fps), "-t", str(i["sec"] + offset + 0.1), "-i", str(p))]
        _run(["-i", str(src), *loops, "-filter_complex", fc, "-map", "[o]", "-an", "-t", str(i["sec"]), "-r", str(fps), *H264, str(out)])
    return out
