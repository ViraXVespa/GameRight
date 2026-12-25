from __future__ import annotations
import tempfile
from pathlib import Path
from .formats import ClipError, H264, X_MAX, _run
from .text import _text
from .probe import info


def sbs(before: Path, after: Path, out: Path, labels: tuple[str, str] = ("Before", "After"),
        font: str = "", stack: str = "h") -> Path:
    """Before | after at the before clip's height (stack v: before over after
    at its width); the shorter clip holds its last frame; labels top-left."""
    a, b = info(before), info(after)
    h = a["h"] - a["h"] % 2
    fitk = "scale=-2:%d" % h if stack != "v" else "scale=%d:-2" % (a["w"] - a["w"] % 2)
    hold = [max(0.0, b["sec"] - a["sec"]), max(0.0, a["sec"] - b["sec"])]
    with tempfile.TemporaryDirectory() as td:
        legs = []
        for k, lab in enumerate(labels):
            legs.append("[%d:v]%s,fps=%s,tpad=stop_mode=clone:stop_duration=%.3f,%s[s%d]" % (
                k, fitk, a["fps"], hold[k],
                _text(lab, h, "top", font, x="w*0.03", tmp=Path(td), idx=k), k))
        _run(["-i", str(before), "-i", str(after),
              "-filter_complex",
              ";".join(legs) + ";[s0][s1]%s=inputs=2[o]" % ("vstack" if stack == "v" else "hstack"),
              "-map", "[o]", "-an", *H264, str(out)])
    return out


def export(src: Path, kind: str, out: Path, width: int = 0) -> tuple[Path, list[str]]:
    """X-ready copy: MP4 (H.264, fits 1280x720, <=60 fps) or GIF (palette,
    15 fps). Returns (out, limit problems)."""
    if width < 0:
        raise ClipError(
            f"export width is {width}, not 0 (the default) or a positive pixel count"
        )
    i = info(src)
    if kind == "gif":
        w = width or min(640, i["w"])
        _run(["-i", str(src), "-vf",
              "fps=15,scale=%d:-2:flags=lanczos,split[a][b];[a]palettegen=stats_mode=diff[p];"
              "[b][p]paletteuse=dither=bayer:bayer_scale=5" % w, str(out)])
    else:
        tall = kind == "portrait" or i["h"] > i["w"]
        w = width or (X_MAX["h"] if tall else X_MAX["w"])
        _run(["-i", str(src), "-vf",
              "scale='min(%d,iw)':'min(%d,ih)':force_original_aspect_ratio=decrease,"
              "pad=ceil(iw/2)*2:ceil(ih/2)*2,fps='min(60,source_fps)'"
              % (w, X_MAX["w"] if tall else X_MAX["h"]), "-an", *H264, str(out)])
    o = info(out) if kind != "gif" else {**info(out), "mb": round(out.stat().st_size / 1048576, 2)}
    bad = []
    if o["sec"] > X_MAX["sec"]:
        bad.append("longer than %d s" % X_MAX["sec"])
    if o["mb"] > (X_MAX["gif_mb"] if kind == "gif" else X_MAX["mb"]):
        bad.append("%.1f MB over the X limit" % o["mb"])
    return out, bad
