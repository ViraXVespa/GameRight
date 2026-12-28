from __future__ import annotations
import subprocess
from functools import lru_cache
import tempfile
from pathlib import Path
from gameright.core import platformfact
from gameright.core.platformfact import is_windows
from .formats import ClipError, H264, _run
from .probe import info


def _font(font: str) -> str:
    if font:
        return font
    if is_windows() or platformfact.detect_platform() == "macos":
        # fontconfig does not ship with these platforms (issue
        # #946, class W4-M1; #2364): the default font is a font file
        # from the platform's own font directories, found the
        # panel-book way — fonts are files. Arial stands
        # first in that search: the platform's sans, covering
        # the arrow the fc-match query below names (charset
        # 2192). No file found reads as no fontfile, the same
        # empty-handed form a failed fc-match returns.
        from ..panelbook_draw import find_font

        found = find_font("regular")
        return str(found) if found is not None else ""
    try:
        p = subprocess.run(["fc-match", "-f", "%{file}", "sans:charset=2192"],
                           capture_output=True, text=True)
    except OSError:
        from ..panelbook_draw import find_font

        found = find_font("regular")
        return str(found) if found is not None else ""
    return p.stdout.strip() if p.returncode == 0 else ""


def _filter_path(path) -> str:
    """A path embedded in an ffmpeg filter string, in the
    filter grammar's escaping (issue #946, class W4-M3):
    backslash, colon and quote escaped, so the embedded
    value parses as one value. A Windows path — a drive
    colon, backslash separators — refuses the parse in its
    raw form (the host probe: both embedded paths raw,
    ffmpeg refuses; both escaped, the encode runs; either
    one raw breaks it on its own). An ordinary POSIX path
    carries none of the three characters and escapes to
    itself, so the form is one form on every platform."""
    return (str(path).replace("\\", "\\\\")
            .replace(":", "\\:").replace("'", "\\'"))


@lru_cache(maxsize=1)
def _has_drawtext() -> bool:
    """Whether this ffmpeg build carries the drawtext filter.
    Homebrew's default build does not (issue #2365)."""
    try:
        p = subprocess.run(["ffmpeg", "-hide_banner", "-filters"],
                           capture_output=True, text=True, errors="replace", timeout=30)
    except (OSError, subprocess.SubprocessError):
        return True
    if p.returncode != 0:
        return True
    return any(line.split()[1:2] == ["drawtext"] for line in p.stdout.splitlines())


def _overlay_text(text: str, size: int, pos: str, font: str, x: str, enable: str,
                  tmp: Path, idx: int) -> str:
    """The caption drawn with Pillow and laid over the frame by
    ffmpeg's overlay filter, for builds without drawtext."""
    try:
        from PIL import Image, ImageDraw, ImageFont
    except ImportError:
        raise ClipError(
            "this ffmpeg has no drawtext filter, and drawing the text "
            "instead needs Pillow (the PIL package)") from None
    ff = _font(font)
    try:
        face = ImageFont.truetype(ff, size) if ff else ImageFont.load_default(size)
    except OSError:
        raise ClipError(f"the font {ff} cannot be read") from None
    pad = size // 3
    left, top, right, bottom = ImageDraw.Draw(Image.new("RGBA", (1, 1))).multiline_textbbox(
        (0, 0), text or " ", font=face)
    img = Image.new("RGBA", (int(right - left) + 2 * pad, int(bottom - top) + 2 * pad),
                    (0, 0, 0, 140))
    ImageDraw.Draw(img).multiline_text((pad - left, pad - top), text, font=face, fill="white")
    png = tmp / ("cap%d.png" % idx)
    img.save(png)
    ox = x.replace("text_w", "w").replace("w*", "W*") if x != "(w-text_w)/2" else "(W-w)/2"
    oy = "H*0.05" if pos == "top" else "H-h-H*0.06"
    return ("null[t%d];movie='%s'[c%d];[t%d][c%d]overlay=x='%s':y='%s'%s"
            % (idx, _filter_path(png), idx, idx, idx, ox, oy,
               (":enable='%s'" % enable) if enable else ""))


def _text(text: str, h: int, pos: str, font: str, x: str = "(w-text_w)/2",
          enable: str = "", tmp: Path | None = None, idx: int = 0) -> str:
    """drawtext over a dark box; the text goes through a file so quotes and
    colons need no escaping. (The demo named the file with hash(); an index
    keeps the name deterministic.)"""
    tmp = tmp or Path(tempfile.mkdtemp())
    size = max(14, h // 18)
    if not _has_drawtext():
        return _overlay_text(text, size, pos, font, x, enable, tmp, idx)
    tf = tmp / ("cap%d.txt" % idx)
    tf.write_text(text, encoding="utf-8")
    y = "h*0.05" if pos == "top" else "h-text_h-h*0.06"
    ff = _font(font)
    return (
        "drawtext=textfile='%s':%sfontsize=%d:fontcolor=white:box=1:"
        "boxcolor=black@0.55:boxborderw=%d:x=%s:y=%s%s"
        % (_filter_path(tf),
           ("fontfile='%s':" % _filter_path(ff)) if ff else "",
           size, size // 3, x, y,
           (":enable='%s'" % enable) if enable else "")
    )


def caption(src: Path, text: str, out: Path, start: float = 0.0, end: float = 0.0,
            pos: str = "bottom", font: str = "", cues: list | None = None, src_info: dict | None = None) -> Path:
    """One caption (text, start, end) or timed cues [(start, end, text), ...]
    (end 0 = to the end of the clip). src_info: a caller that already
    probed src (the compose pipeline, issue #346) threads its result in
    instead of paying a second ffprobe for the same file."""
    i = src_info if src_info is not None else info(src)
    cues = cues or [(start, end, text)]
    with tempfile.TemporaryDirectory() as td:
        vf = ",".join(
            _text(c[2], i["h"], pos, font,
                  enable=("between(t,%.3f,%.3f)" % (c[0], c[1])) if c[1] > 0 else "",
                  tmp=Path(td), idx=k)
            for k, c in enumerate(cues)
        )
        _run(["-i", str(src), "-vf", vf, "-an", *H264, str(out)])
    return out
