from __future__ import annotations
import subprocess
import tempfile
from pathlib import Path
from gameright.core.platformfact import is_windows
from .formats import H264, _run
from .probe import info


def _font(font: str) -> str:
    if font:
        return font
    if is_windows():
        # fontconfig does not exist on the platform (issue
        # #946, class W4-M1): the default font is a font file
        # from the platform's own font directories, found the
        # panel-book way — fonts are files. Arial stands
        # first in that search: the platform's sans, covering
        # the arrow the fc-match query below names (charset
        # 2192). No file found reads as no fontfile, the same
        # empty-handed form a failed fc-match returns.
        from ..panelbook_draw import find_font

        found = find_font("regular")
        return str(found) if found is not None else ""
    p = subprocess.run(["fc-match", "-f", "%{file}", "sans:charset=2192"],
                       capture_output=True, text=True)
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


def _text(text: str, h: int, pos: str, font: str, x: str = "(w-text_w)/2",
          enable: str = "", tmp: Path | None = None, idx: int = 0) -> str:
    """drawtext over a dark box; the text goes through a file so quotes and
    colons need no escaping. (The demo named the file with hash(); an index
    keeps the name deterministic.)"""
    tf = (tmp or Path(tempfile.mkdtemp())) / ("cap%d.txt" % idx)
    tf.write_text(text, encoding="utf-8")
    size = max(14, h // 18)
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
