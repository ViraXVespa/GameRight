"""``gameright media clip``: ffmpeg clip edits for gameplay videos.

The video half of the demo's media.py that stays in the tools repo
(audit decision 13): ``media.py clip`` was a thin ffmpeg wrapper —
trim, crossfade join, captions, side-by-side before/after, X/GIF
export — plus the framing/overlay ops in its clip_fx layer (crop,
zoom, fit, wipe, pip, mark). Those ops are ported here, rebuilt on
the registry contract (one RESULT line, stdout budget, plain-words
failures). ffmpeg/ffprobe do the work; this module builds the filter
graphs, exactly as the demo's clip_base/clip_fx did.

The compose layer (``spec``, ``montage``, ``ba``, ``punch``,
``callout``, the promo styling of wipe/ba, and the portrait
subject-tracking fills ``--fill track|focus|box``) lives in the
sibling modules promo / track / compose, which
build on the primitives here; the ops are dispatched from
``build_clip`` below. ``encode_seq`` (PNG sequence -> MP4) is left
out: it was clip_base surface for the shots movie code, and belongs
to the shot group's port, not this one.

Inputs are paths as given (never resolved under --root); --root only
places the default output folder (``<root>/_logs/clip/``) and the
``tools/data/movies.json`` that named --box regions read. Outputs are
never committed anywhere by this command — it writes the one file it
is asked for. Captions use --font, else the platform's default
sans: fontconfig's match where fontconfig stands, and on
Windows a font file from the platform's font directories
(fontconfig does not exist there).
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

from gameright.core.found import Found, _rel, _root
from gameright.core.platformfact import is_windows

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


# ---------------------------------------------------------------------------
# ffmpeg primitives — ported from the demo's clip_base.py
# ---------------------------------------------------------------------------


def _run(cmd: list[str]) -> None:
    p = subprocess.run(
        ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", *cmd],
        capture_output=True, text=True,
    )
    if p.returncode != 0:
        last = (p.stderr.strip().splitlines() or ["?"])[-1]
        raise ClipError(f"ffmpeg failed: {last}")


def info(path: Path) -> dict:
    """{w, h, fps, sec, mb, codec} of the first video stream."""
    p = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
         "stream=width,height,r_frame_rate,codec_name:format=duration,size",
         "-of", "json", str(path)],
        capture_output=True, text=True,
    )
    if p.returncode != 0:
        raise ClipError(f"ffprobe failed on {path}")
    try:
        d = json.loads(p.stdout)
        st, fm = d["streams"][0], d["format"]
    except (ValueError, KeyError, IndexError):
        raise ClipError(f"ffprobe found no video stream in {path}") from None
    rate = str(st.get("r_frame_rate") or "0/1")
    parts = rate.split("/")
    if len(parts) != 2:
        raise ClipError(f"ffprobe reported an unusable frame rate {rate!r} in {path}")
    try:
        num, den = int(parts[0]), int(parts[1])
    except ValueError:
        raise ClipError(f"ffprobe reported an unusable frame rate {rate!r} in {path}") from None
    return {
        "w": int(st["width"]), "h": int(st["height"]),
        "fps": round(int(num) / max(1, int(den)), 2),
        "sec": round(float(fm.get("duration", 0)), 2),
        "mb": round(int(fm.get("size", 0)) / 1048576, 2),
        "codec": st.get("codec_name", ""),
    }


def encode_seq(pattern: Path, fps: int, start: int, count: int, out: Path,
               size: tuple[int, int] = (0, 0)) -> Path:
    """PNG sequence (printf ``pattern``, first index ``start``, ``count``
    frames) -> H.264 MP4, fitted into ``size`` when given.

    Ported from the demo's clip_base.encode_seq for the shot group's
    movie command (the media port left it to that port).
    """
    fit = ""
    if size[0] > 0 and size[1] > 0:
        fit = "scale=%d:%d:force_original_aspect_ratio=decrease:flags=lanczos," % size
    _run(["-framerate", str(fps), "-start_number", str(start), "-i", str(pattern),
          "-frames:v", str(count), "-vf", fit + "pad=ceil(iw/2)*2:ceil(ih/2)*2",
          *H264, str(out)])
    return out


def trim(src: Path, start: float, end: float, out: Path) -> Path:
    _run(["-i", str(src), "-ss", "%.3f" % start,
          *(["-to", "%.3f" % end] if end > 0 else []), "-an", *H264, str(out)])
    return out


def join(srcs: list[Path], fade: float, out: Path, transition: str = "fade", first_info: dict | None = None) -> Path:
    """Cross each cut by `fade` s with an xfade transition; clips take the
    first one's size and fps. first_info: a caller that already probed
    srcs[0] (the compose pipeline, issue #346) threads its result in
    instead of paying a second ffprobe for the same file."""
    if fade <= 0:
        # An xfade that lasts no time ends the output at the first
        # cut's offset: every clip after the first is silently
        # dropped under a PASS (round-18 audit F1). A hard cut is a
        # different join (the montage "cut"), not a zero crossfade,
        # and a negative fade died as raw ffmpeg text.
        raise ClipError(
            f"join fade is {fade}, not a positive number of seconds: "
            "a crossfade of 0 or less drops every clip after the first"
        )
    first = first_info if first_info is not None else info(srcs[0])
    # Each seam's offset spends the previous clip's duration; probe
    # every clip a seam depends on once, up front. The seam loop used
    # to re-probe srcs[i - 1] per seam, probing the first clip twice
    # (measured: 6 ffprobe calls for a 6-clip join, one of them a
    # duplicate — issue #291); the last clip's duration is never
    # needed and is not probed.
    secs = [first["sec"], *(info(s)["sec"] for s in srcs[1:-1])]
    norm = (
        "scale=%d:%d:force_original_aspect_ratio=decrease,pad=%d:%d:(ow-iw)/2:(oh-ih)/2,"
        "fps=%s,format=yuv420p,settb=AVTB"
        % (first["w"], first["h"], first["w"], first["h"], first["fps"])
    )
    parts = ["[%d:v]%s[v%d]" % (i, norm, i) for i in range(len(srcs))]
    last, at = "v0", 0.0
    for i in range(1, len(srcs)):
        at += secs[i - 1] - fade
        parts.append("[%s][v%d]xfade=transition=%s:duration=%.3f:offset=%.3f[x%d]"
                     % (last, i, transition, fade, at, i))
        last = "x%d" % i
    cmd = [a for s in srcs for a in ("-i", str(s))]
    _run([*cmd, "-filter_complex", ";".join(parts), "-map", "[%s]" % last,
          "-an", *H264, str(out)])
    return out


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
        from .panelbook_draw import find_font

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


def aspect_box(b, aspect: float, w: int, h: int, pad: float = 0.0, min_w: float = 0.0):
    """Grow box b by `pad` (share of its size) to `aspect` (w/h) around its
    centre, at least min_w wide, inside the frame."""
    cx, cy = b[0] + b[2] / 2, b[1] + b[3] / 2
    bw, bh = b[2] * (1 + 2 * pad), b[3] * (1 + 2 * pad)
    bw = max(bw, bh * aspect, min_w)
    bw = min(bw, w, h * aspect)
    bh = bw / aspect
    x = min(max(0.0, cx - bw / 2), w - bw)
    y = min(max(0.0, cy - bh / 2), h - bh)
    return round(x, 1), round(y, 1), round(bw, 1), round(bh, 1)


# ---------------------------------------------------------------------------
# framing and overlays — ported from the demo's clip_fx.py
# ---------------------------------------------------------------------------


def size_of(spec: str) -> tuple[int, int]:
    if spec in SIZES:
        return SIZES[spec]
    try:
        w, h = spec.lower().split("x")
        w, h = int(w) // 2 * 2, int(h) // 2 * 2
    except ValueError:
        raise ClipError(f"size {spec!r} is not x, x-square, x-portrait, or WxH") from None
    if w <= 0 or h <= 0:
        raise ClipError(
            f"size {spec!r} is not usable: width and height must be positive"
        )
    return w, h


def load_movies(path: Path) -> dict:
    """The "movies" table of a movies.json file, as a dict.

    The file is user-maintained: unreadable JSON, or a top level with
    no "movies" object, refuses with a ClipError naming the file
    instead of escaping the clip handler as a traceback.
    """
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as e:
        raise ClipError(f"movies.json {path} is not usable: not readable JSON ({e})") from None
    if not isinstance(data, dict) or not isinstance(data.get("movies"), dict):
        raise ClipError(f"movies.json {path} is not usable: no \"movies\" object")
    return data["movies"]


def region(root: Path, name: str, movie: str = "") -> list[float]:
    """Named region [x, y, w, h] (fractions of the frame) from a movie in
    <root>/tools/data/movies.json. The file is user-maintained: a
    "regions" value that is not an object, or a region that is not a
    list of numbers, refuses with a ClipError naming the file."""
    path = root / "tools/data/movies.json"
    if not path.is_file():
        raise ClipError(f"no tools/data/movies.json under {root} for region {name!r}")
    movies = load_movies(path)
    for mn, mv in movies.items():
        if not isinstance(mv, dict):
            raise ClipError(f"movies.json {path} is not usable: movie {mn!r} is not an object")
        if movie and mn != movie:
            continue
        regions = mv.get("regions", {})
        if not isinstance(regions, dict):
            raise ClipError(f"movies.json {path} is not usable: movie {mn!r} \"regions\" is not an object")
        if name not in regions:
            continue
        value = regions[name]
        if (not isinstance(value, list)
                or any(not isinstance(v, (int, float)) or isinstance(v, bool) for v in value)):
            raise ClipError(f"movies.json {path} is not usable: region {name!r} in movie {mn!r} "
                            "is not a list of numbers")
        return [float(v) for v in value]
    raise ClipError("no region %r%s in tools/data/movies.json"
                    % (name, " in movie " + movie if movie else ""))


def box_px(spec, w: int, h: int, root: Path | None = None, movie: str = ""):
    """X,Y,W,H in pixels, or fractions when every value is <= 1, or a region name."""
    if isinstance(spec, str) and not spec.replace(",", "").replace(".", "").replace("-", "").isdigit():
        spec = region(root or Path.cwd(), spec, movie)
    try:
        v = [float(x) for x in (spec.split(",") if isinstance(spec, str) else spec)]
    except ValueError:
        raise ClipError(f"box {spec!r} is not X,Y,W,H") from None
    if len(v) != 4:
        raise ClipError("box needs X,Y,W,H")
    if all(x <= 1.0 for x in v):
        v = [v[0] * w, v[1] * h, v[2] * w, v[3] * h]
    return v[0], v[1], v[2], v[3]


def crop(src: Path, box, out: Path, size: tuple[int, int] = (0, 0)) -> Path:
    i = info(src)
    ow, oh = size if size[0] else (i["w"], i["h"])
    x, y, bw, bh = aspect_box(box, ow / oh, i["w"], i["h"])
    _run(["-i", str(src), "-vf",
          "crop=%d:%d:%d:%d,scale=%d:%d:flags=lanczos,setsar=1" % (bw, bh, x, y, ow, oh),
          "-an", *H264, str(out)])
    return out


def _ease(start: float, dur: float) -> str:
    p = "clip((t-%.3f)/%.3f,0,1)" % (start, max(dur, 0.001))
    return "(%s*%s*(3-2*%s))" % (p, p, p)


def zoom(src: Path, box_a, box_b, out: Path, size: tuple[int, int] = (0, 0),
         start: float = 0.0, dur: float = 0.0, back: float = -1.0, src_info: dict | None = None) -> Path:
    """Ken Burns: the view moves from box_a to box_b over [start, start+dur]
    (dur 0 = the whole clip), eased in and out; back >= 0 (punch-in) holds
    that many seconds on box_b, then eases back to box_a over dur.
    Works at twice the output size, then scales down, so the pan does not
    step a pixel at a time. src_info: a caller that already probed src
    (the compose pipeline, issue #346) threads its result in."""
    i = src_info if src_info is not None else info(src)
    ow, oh = size if size[0] else (i["w"], i["h"])
    a = aspect_box(box_a, ow / oh, i["w"], i["h"])
    b = aspect_box(box_b, ow / oh, i["w"], i["h"])
    e = _ease(start, dur or i["sec"])
    if back >= 0:
        e = "(%s-%s)" % (e, _ease(start + dur + back, dur))
    lerp = lambda k: "(%.2f+(%.2f)*%s)" % (a[k], b[k] - a[k], e)  # noqa: E731
    s = "(%d/%s)" % (2 * ow, lerp(2))
    vf = ("scale=w='trunc(%d*%s/2)*2':h='trunc(%d*%s/2)*2':eval=frame:flags=bicubic,"
          "crop=%d:%d:'%s*%s':'%s*%s',scale=%d:%d:flags=lanczos,setsar=1"
          % (i["w"], s, i["h"], s, 2 * ow, 2 * oh, lerp(0), s, lerp(1), s, ow, oh))
    _run(["-i", str(src), "-vf", vf, "-an", *H264, str(out)])
    return out


def fit(src: Path, size: tuple[int, int], out: Path, fill: str = "pad") -> Path:
    """Scale into an exact size: pad (black bars), crop (fill and cut the
    edges) or blur (blurred copy behind)."""
    w, h = size
    if fill == "crop":
        fc = "[0:v]scale=%d:%d:force_original_aspect_ratio=increase:flags=lanczos,crop=%d:%d,setsar=1[o]" % (w, h, w, h)
    elif fill == "blur":
        fc = ("[0:v]split[a][b];[a]scale=%d:%d:force_original_aspect_ratio=increase,crop=%d:%d,boxblur=20:2,eq=brightness=-0.08[bg];"
              "[b]scale=%d:%d:force_original_aspect_ratio=decrease:flags=lanczos[fg];[bg][fg]overlay=(W-w)/2:(H-h)/2,setsar=1[o]" % (w, h, w, h, w, h))
    else:
        fc = "[0:v]scale=%d:%d:force_original_aspect_ratio=decrease:flags=lanczos,pad=%d:%d:(ow-iw)/2:(oh-ih)/2,setsar=1[o]" % (w, h, w, h)
    _run(["-i", str(src), "-filter_complex", fc, "-map", "[o]", "-an", *H264, str(out)])
    return out


def _legs(a: dict, b: dict, total: float) -> tuple[str, str]:
    """Both clips at the before clip's size and fps, held on their last frame
    to `total` seconds."""
    norm = "scale=%d:%d,setsar=1,fps=%s,format=gbrp,tpad=stop_mode=clone:stop_duration=%.3f"
    return (norm % (a["w"], a["h"], a["fps"], total - a["sec"] + 0.1),
            norm % (a["w"], a["h"], a["fps"], total - b["sec"] + 0.1))


def wipe(before: Path, after: Path, out: Path, labels: tuple[str, str] = ("Before", "After"),
         hold: float = 0.6, sweep: float = 1.6, back: bool = True, line: int = 3,
         font: str = "") -> Path:
    """Slider wipe: a white line sweeps left to right; left of it is the after
    clip, right of it the before clip. Holds, sweeps, holds, and (back) sweeps
    back. Labels sit top-left (after) and top-right (before)."""
    a, b = info(before), info(after)
    t1 = hold + sweep + max(hold, 1.0)
    total = max(a["sec"], b["sec"], t1 + (sweep + hold if back else hold))
    la, lb = _legs(a, b, total)
    e1, e2 = _ease(hold, sweep), _ease(t1, sweep)
    f = "(%s-%s)" % (e1, e2) if back else e1
    w, h = a["w"] - a["w"] % 2, a["h"] - a["h"] % 2
    mask = ("color=c=black:s=%dx%d:r=%s:d=%.3f[k];color=c=white:s=%dx%d:r=%s:d=%.3f[wt];"
            "[k][wt]overlay=x='W*%s-W':eval=frame,format=gray[m]"
            % (w, h, a["fps"], total, w, h, a["fps"], total, f))
    with tempfile.TemporaryDirectory() as td:
        caps = ",".join([
            _text(labels[1], a["h"], "top", font, x="w*0.03", tmp=Path(td), idx=0),
            _text(labels[0], a["h"], "top", font, x="w*0.97-text_w", tmp=Path(td), idx=1),
        ])
        fc = ("[0:v]%s,scale=%d:%d[a];[1:v]%s,scale=%d:%d,format=yuva420p[b];%s;"
              "[b][m]alphamerge[bm];[a][bm]overlay=0:0,"
              "drawbox=x='iw*%s-%d':y=0:w=%d:h=ih:color=white:t=fill,trim=duration=%.3f,format=yuv420p,%s[o]"
              % (la, w, h, lb, w, h, mask, f, max(1, line) // 2, max(1, line), total, caps))
        _run(["-i", str(before), "-i", str(after), "-filter_complex", fc,
              "-map", "[o]", "-an", *H264, str(out)])
    return out


def pip(main: Path, inset: Path, out: Path, corner: str = "tr", scale: float = 0.33,
        start: float = 0.0, end: float = 0.0, border: int = 4) -> Path:
    if scale <= 0:
        raise ClipError(
            f"pip scale is {scale}, not a positive share of the main clip's width"
        )
    m = info(main)
    w = int(m["w"] * scale) // 2 * 2
    mg = max(8, m["h"] // 40)
    x = "%d" % mg if "l" in corner else "W-w-%d" % mg
    y = "%d" % mg if "t" in corner else "H-h-%d" % mg
    en = ":enable='between(t,%.3f,%.3f)'" % (start, end) if end > 0 else ""
    fc = ("[1:v]scale=%d:-2,pad=iw+%d:ih+%d:%d:%d:white[p];[0:v][p]overlay=%s:%s:eof_action=pass%s,format=yuv420p[o]"
          % (w, 2 * border, 2 * border, border, border, x, y, en))
    _run(["-i", str(main), "-i", str(inset), "-filter_complex", fc,
          "-map", "[o]", "-an", *H264, str(out)])
    return out


def _arrow(d, box, w: int, h: int, color, th: int) -> None:
    """Arrow from the open side of the frame to the box edge."""
    cx, cy = box[0] + box[2] / 2, box[1] + box[3] / 2
    dx, dy = (w / 2 - cx) or 1.0, (h / 2 - cy) + h * 0.25
    n = (dx * dx + dy * dy) ** 0.5
    dx, dy = dx / n, dy / n
    tip = (cx + dx * (box[2] / 2 + th * 2) * min(1.0, abs(dx) * 3), cy + dy * (box[3] / 2 + th * 2))
    tail = (tip[0] + dx * h * 0.18, tip[1] + dy * h * 0.18)
    d.line([tail, tip], fill=color, width=th)
    hx, hy = -dx * h * 0.035, -dy * h * 0.035
    d.polygon([tip, (tip[0] - hx + hy * 0.6, tip[1] - hy - hx * 0.6),
               (tip[0] - hx - hy * 0.6, tip[1] - hy + hx * 0.6)], fill=color)


def mark(src: Path, boxes: list, out: Path, arrows: bool = True, start: float = 0.0,
         end: float = 0.0, color: str = "#ffd23f") -> Path:
    try:
        from PIL import Image, ImageColor, ImageDraw
    except ImportError:
        raise ClipError("mark needs Pillow (the PIL package) to draw its overlay") from None
    i = info(src)
    th = max(2, i["h"] // 180)
    img = Image.new("RGBA", (i["w"], i["h"]), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    try:
        rgb = ImageColor.getrgb(color)
    except ValueError:
        raise ClipError(f"mark color {color!r} is not a color ffmpeg/PIL know") from None
    for bx in boxes:
        d.rectangle([bx[0], bx[1], bx[0] + bx[2], bx[1] + bx[3]], outline=rgb, width=th)
        if arrows:
            _arrow(d, bx, i["w"], i["h"], rgb, th)
    en = ":enable='between(t,%.3f,%.3f)'" % (start, end) if end > 0 else ""
    with tempfile.TemporaryDirectory() as td:
        png = Path(td) / "mark.png"
        img.save(png)
        _run(["-i", str(src), "-i", str(png), "-filter_complex",
              "[0:v][1:v]overlay=0:0%s,format=yuv420p[o]" % en,
              "-map", "[o]", "-an", *H264, str(out)])
    return out


def _frame(src: Path, t: float, dst: Path):
    """One frame of src at t seconds, as a greyscale PIL image."""
    try:
        from PIL import Image
    except ImportError:
        raise ClipError("change detection needs Pillow (the PIL package)") from None
    _run(["-ss", "%.3f" % t, "-i", str(src), "-frames:v", "1", str(dst)])
    return Image.open(dst).convert("L")


def change_box(before: Path, after: Path, samples: int = 6, floor: float = 3.0):
    """Where after differs from before: the 32x18 grid cells whose mean
    difference beats the noise (3x the median cell, between `floor` and
    2.5x that) in at least half the sampled frames, so a subtle shade
    change counts; the box spans the biggest connected patch and any
    patch at least a quarter its size (stray noise cells drop out). Also
    returns the mean difference over the changed cells (0-255). Returns
    (box in before-clip pixels or None, share of the frame changed,
    strength). Ported from the demo's clip_fx.change_box."""
    try:
        from PIL import Image, ImageChops
    except ImportError:
        raise ClipError("change detection needs Pillow (the PIL package)") from None
    a, b = info(before), info(after)
    dur = min(a["sec"], b["sec"])
    gw, gh = 32, 18
    hits = [0] * (gw * gh)
    level = [0.0] * (gw * gh)
    with tempfile.TemporaryDirectory() as td:
        for k in range(samples):
            t = dur * (k + 0.5) / samples
            x = _frame(before, t, Path(td) / ("a%d.png" % k))
            y = _frame(after, t, Path(td) / ("b%d.png" % k)).resize(x.size)
            g = list(ImageChops.difference(x, y).convert("L").resize((gw, gh), Image.BOX).get_flattened_data())
            cut = max(floor, 3.0 * min(sorted(g)[len(g) // 2], 2.5 * floor / 3.0))
            for n, v in enumerate(g):
                hits[n] += 1 if v > cut else 0
                level[n] += v / samples
    on = {(n % gw, n // gw) for n, c in enumerate(hits) if c * 2 >= samples}
    if not on:
        return None, 0.0, 0.0
    strength = round(sum(level[x + y * gw] for x, y in on) / len(on), 1)
    share = len(on) / float(gw * gh)
    patches: list[list] = []
    while on:
        todo, patch = [on.pop()], []
        while todo:
            c = todo.pop()
            patch.append(c)
            for d in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, -1), (1, -1), (-1, 1)):
                q = (c[0] + d[0], c[1] + d[1])
                if q in on:
                    on.discard(q)
                    todo.append(q)
        patches.append(patch)
    big = max(len(p) for p in patches)
    cells = [c for p in patches if len(p) * 4 >= big for c in p]
    cw, ch = a["w"] / gw, a["h"] / gh
    x0, y0 = min(c[0] for c in cells), min(c[1] for c in cells)
    x1, y1 = max(c[0] for c in cells) + 1, max(c[1] for c in cells) + 1
    return (x0 * cw, y0 * ch, (x1 - x0) * cw, (y1 - y0) * ch), share, strength


# ---------------------------------------------------------------------------
# the command
# ---------------------------------------------------------------------------


def _parse_cues(raw: list[str] | None) -> list[tuple[float, float, str]]:
    cues = []
    for item in raw or []:
        parts = item.split(",", 2)
        if len(parts) != 3:
            raise ClipError(f"cue {item!r} is not START,END,TEXT")
        try:
            start, end = float(parts[0]), float(parts[1])
        except ValueError:
            raise ClipError(f"cue {item!r} has non-numeric START/END") from None
        if not parts[2].strip():
            raise ClipError(f"cue {item!r} has no text: a caption cue captions nothing")
        if end > 0 and end <= start:
            # End 0 is the sanctioned to-the-end sentinel (caption()
            # draws such a cue with no end bound); a positive end at
            # or before the start can never display.
            raise ClipError(
                f"cue {item!r} ends at {end} but starts at {start}: "
                "a cue whose end is not after its start can never display "
                "(end 0 means to the end of the clip)"
            )
        cues.append((start, end, parts[2]))
    return cues


def _labels(text: str) -> tuple[str, str]:
    parts = text.split(",") + ["", ""]
    return parts[0], parts[1]


def _end_card(text: str) -> tuple[str, str] | None:
    if not text:
        return None
    parts = text.split("|") + [""]
    return parts[0], parts[1]


def _clip_failed(op: str, exc: ClipError) -> Found:
    """The clip command's failure shape: the operation named with
    the error's own words, one problem, nothing found — the
    return both failure points in build_clip (the compose
    dispatch and the probe of its output) share."""
    return Found(
        lines=[f"clip {op}: {exc}"],
        status="FAIL",
        fields={"op": op, "problems": 1, "found": 0},
    )


def build_clip(root: Path, op: str, inputs: list[Path], opts) -> Found:
    """Run one clip op. ``opts`` is the parsed-args namespace (duck-typed)."""
    if shutil.which("ffmpeg") is None or shutil.which("ffprobe") is None:
        return Found(
            lines=["ffmpeg and ffprobe are not on PATH; clip edits cannot run without them."],
            status="FAIL",
            fields={"op": op, "problems": 1, "found": 0},
        )
    # join/montage join two or more: with a single input there is
    # nothing to join, and the run was a plain re-encode wearing a
    # PASS (round-14 audit F2) — the count below counted them as
    # one-input ops, so only zero inputs ever refused.
    many = op in ("join", "montage")
    need = 2 if op in _TWO_INPUT or many else 1
    if len(inputs) < need or (not many and len(inputs) != need):
        return Found(
            lines=[f"clip {op} takes {need} input(s); got {len(inputs)}."],
            status="FAIL",
            fields={"op": op, "problems": 1, "found": 0},
        )
    for path in inputs:
        if not path.is_file():
            return Found(
                lines=[f"Input not found: {path}. Nothing was written."],
                status="FAIL",
                fields={"op": op, "problems": 1, "found": 0},
            )

    def get(name, default=None):
        return getattr(opts, name, default)

    def opt(name, fallback):
        # start/hold/sweep/labels carry a None registry default as
        # the "not passed" sentinel: an explicitly passed value —
        # even one equal to the documented default — is honoured
        # exactly, and the fallback (the op's own default) applies
        # only when the flag never appeared. Guessing "not passed"
        # by comparing a passed value against the default silently
        # overrides an explicit argument (issue #292).
        value = get(name)
        return fallback if value is None else value

    dest: Path | None = None
    out: Path | None = None
    if op != "info":
        given = str(get("out", "") or "")
        if given:
            dest = Path(given)
        else:
            ext = ".gif" if op == "export" and get("kind") == "gif" else ".mp4"
            dest = root / "_logs" / "clip" / (op + ext)
        if dest.is_dir():
            return Found(
                lines=[f"clip {op}: output is a folder: {dest}. "
                       "Give a file path. Nothing was written."],
                status="FAIL",
                fields={"op": op, "problems": 1, "found": 0},
            )
        bad = _bad_clip_out(dest, op)
        if bad is not None:
            return bad
        try:
            dest.parent.mkdir(parents=True, exist_ok=True)
        except OSError as exc:
            return Found(
                lines=[f"clip {op}: the output folder {dest.parent} cannot "
                       f"be created ({exc.strerror or exc}). "
                       "Nothing was written."],
                status="FAIL",
                fields={"op": op, "problems": 1, "found": 0},
            )
        # Render beside the destination and rename into place only
        # once the result probes as a real clip: ffmpeg writes its
        # output as it goes, so a render that fails midway used to
        # leave its partial file ON the destination — destroying the
        # previous good output and leaving a plausible-looking husk
        # behind (round-11 audit F3). The staging name keeps the
        # destination's suffix, so ffmpeg still infers its format.
        out = dest.with_name(f"{dest.stem}.part{dest.suffix}")

    def _drop_stage() -> None:
        """Remove the staging file (and the intermediates derived
        from its name: export's fit file, promo's recipe sidecar)
        after a failed run; the destination itself is never touched
        by a failure."""
        if out is None:
            return
        for path in (out, out.with_suffix(".fit.mp4"),
                     out.with_suffix(".comparison.json")):
            if path.is_file():
                path.unlink()

    problems: list[str] = []
    extra_lines: list[str] = []
    extra_fields: dict = {}
    try:
        if op == "info":
            pass
        elif op == "spec":
            from . import compose
            rows = compose.spec(inputs[0], out, root)
            extra_lines.append("spec: %s" % json.dumps(rows))
        elif op == "trim":
            start = float(opt("start", 0.0))
            end = float(get("end", 0.0))
            if start < 0 or end < 0:
                # ffmpeg clamps a negative -ss to 0, so --start -1
                # silently trimmed from the beginning instead of
                # refusing; negative times are refused like the other
                # negative numeric options.
                raise ClipError(
                    f"trim times must be 0 or more (start={start}, end={end}); "
                    "a negative time names no point in the clip"
                )
            if end > 0 and end <= start:
                # A reversed range reached ffmpeg, whose refusal is
                # its own raw wording; caption/zoom refuse the same
                # shape here in plain words (round-18 audit F2).
                raise ClipError(
                    f"trim ends at {end} but starts at {start}: "
                    "the trim's end must be after its start "
                    "(end 0 means to the end of the clip)"
                )
            trim(inputs[0], start, end, out)
        elif op == "join":
            join(inputs, float(get("fade", 0.5)), out, str(get("transition", "fade")))
        elif op == "caption":
            cues = _parse_cues(get("cue"))
            if cues:
                caption(inputs[0], "", out, font=str(get("font", "")), cues=cues)
            else:
                text = str(get("text", ""))
                start = float(opt("start", 0.0))
                end = float(get("end", 0.0))
                if not text.strip():
                    raise ClipError(
                        "caption has nothing to caption: pass --text or "
                        "--cue START,END,TEXT (an uncaptioned re-encode "
                        "is not a caption)"
                    )
                if end > 0 and end <= start:
                    raise ClipError(
                        f"caption ends at {end} but starts at {start}: "
                        "a caption whose end is not after its start can "
                        "never display (end 0 means to the end of the clip)"
                    )
                caption(inputs[0], text, out, start, end,
                        str(get("pos", "bottom")), str(get("font", "")))
        elif op == "sbs":
            sbs(inputs[0], inputs[1], out, _labels(str(opt("labels", "Before,After"))),
                str(get("font", "")), str(get("stack", "h")))
        elif op == "export":
            src = inputs[0]
            kind = str(get("kind", "x"))
            size_spec = str(get("size", "") or "")
            fill = str(get("fill", "pad"))
            tmp_fit: Path | None = None
            if fill in ("track", "focus", "box"):
                from . import compose, track
                first = info(src)
                bx = [box_px(b, first["w"], first["h"], root, str(get("movie", "")))
                      for b in (get("box") or [])]
                if fill == "box" and not bx:
                    raise ClipError("export --fill box needs --box")
                reg = compose.focus_region([], first, root,
                                                 box=bx[0] if bx else None,
                                                 movie=str(get("movie", "")))
                size = size_of(size_spec) if size_spec else SIZES["x-portrait"]
                tmp_fit = out.with_suffix(".fit.mp4")
                track.portrait(src, reg, tmp_fit, size=size)
                src = tmp_fit
            elif kind == "portrait" or size_spec:
                size = size_of(size_spec) if size_spec else SIZES["x-portrait"]
                if kind == "portrait" and fill == "pad":
                    fill = "blur"  # the demo's portrait default
                tmp_fit = out.with_suffix(".fit.mp4")
                fit(src, size, tmp_fit, fill)
                src = tmp_fit
            _, problems = export(src, kind, out, int(get("width", 0)))
            if tmp_fit is not None and tmp_fit.is_file():
                tmp_fit.unlink()
        elif op in ("crop", "zoom", "fit", "wipe", "pip", "mark",
                    "ba", "punch", "callout", "montage"):
            first = info(inputs[0])
            boxes = [box_px(b, first["w"], first["h"], root, str(get("movie", "")))
                     for b in (get("box") or [])]
            size = size_of(str(get("size"))) if get("size") else (0, 0)
            if op in ("crop", "zoom", "mark", "punch", "callout") and not boxes:
                raise ClipError(f"clip {op} needs --box")
            if op == "crop":
                crop(inputs[0], boxes[0], out, size)
            elif op == "zoom":
                to_spec = str(get("to", "") or "")
                box_b = (box_px(to_spec, first["w"], first["h"], root, str(get("movie", "")))
                         if to_spec else boxes[0])
                start = float(opt("start", 0.0))
                end = float(get("end", 0.0))
                if end > 0 and end <= start:
                    # max(0.0, end - start) clamped a reversed range
                    # to a zero duration, which zoom() reads as "the
                    # whole clip" — a different command than asked.
                    raise ClipError(
                        f"zoom ends at {end} but starts at {start}: "
                        "the zoom's end must be after its start "
                        "(end 0 means to the end of the clip)"
                    )
                zoom(inputs[0], boxes[0], box_b, out, size, start,
                     max(0.0, end - start))
            elif op == "fit":
                fill = str(get("fill", "pad"))
                if fill in ("track", "focus", "box"):
                    from . import compose, track
                    if fill == "box" and not boxes:
                        raise ClipError("fit --fill box needs --box")
                    reg = compose.focus_region([], first, root,
                                                     box=boxes[0] if boxes else None)
                    track.portrait(inputs[0], reg, out,
                                         size=size if size[0] else SIZES["x-portrait"])
                else:
                    fit(inputs[0], size if size[0] else SIZES["x"], out, fill)
            elif op == "wipe":
                if str(get("style", "plain")) == "promo":
                    from . import promo
                    timings = promo.wipe(
                        inputs[0], inputs[1], out,
                        _labels(str(opt("labels", "Before,After"))),
                        _labels(str(get("subs", ""))),
                        max(float(opt("hold", 0.6)), 1.2), float(opt("sweep", 1.6)),
                        end=_end_card(str(get("end_card", ""))),
                        font=str(get("font", "")))
                    notice = timings.pop("notice", None)
                    if notice:
                        extra_lines.append(notice)
                    extra_lines.append("promo: %s" % json.dumps(timings))
                else:
                    wipe(inputs[0], inputs[1], out, _labels(str(opt("labels", "Before,After"))),
                         float(opt("hold", 0.6)), float(opt("sweep", 1.6)),
                         not bool(get("once", False)), font=str(get("font", "")))
            elif op == "pip":
                pip(inputs[0], inputs[1], out, str(get("corner", "tr")),
                    float(get("scale", 0.33)), float(opt("start", 0.0)),
                    float(get("end", 0.0)))
            elif op == "mark":
                mark(inputs[0], boxes, out, not bool(get("no_arrows", False)),
                     float(opt("start", 0.0)), float(get("end", 0.0)),
                     str(get("color", "#ffd23f")))
            elif op == "ba":
                from . import compose
                pick = compose.ba(
                    inputs[0], inputs[1], out, boxes[0] if boxes else None,
                    str(get("layout", "auto")),
                    _labels(str(opt("labels", "Before,After"))),
                    font=str(get("font", "")),
                    style=str(get("style", "plain")),
                    subs=_labels(str(get("subs", ""))),
                    end=_end_card(str(get("end_card", ""))))
                extra_lines.append("ba pick: %s" % json.dumps(pick))
                extra_fields.update({"layout": pick["layout"], "share": pick["share"],
                                     "strength": pick["strength"]})
            elif op == "punch":
                from . import compose
                # punch's own defaults (compose.punch: start 0.5,
                # dur 0.4, hold 1.2 — the same defaults the spec
                # path uses) differ from the shared flags' wipe
                # defaults, and the sentinel keeps the two apart:
                # "not passed" resolves to punch's defaults, while
                # an explicitly passed value — even the wipe
                # default itself — is honoured exactly. The old
                # code compared against the wipe defaults and
                # substituted punch's, silently overriding an
                # explicit --sweep 1.6 / --hold 0.6 / --start 0
                # (issue #292).
                compose.punch(
                    inputs[0], boxes[0], out,
                    float(opt("start", 0.5)),
                    float(opt("sweep", 0.4)),
                    float(opt("hold", 1.2)))
            elif op == "callout":
                from . import compose
                compose.callout(
                    inputs[0], boxes[0], str(get("text", "")), out,
                    float(opt("start", 0.0)), float(get("end", 0.0)),
                    str(get("color", "#ffd23f")), str(get("font", "")),
                    str(get("shape", "box")), bool(get("leader", False)))
            elif op == "montage":
                from . import compose
                labels = opt("labels", None)
                compose.montage(
                    inputs, out,
                    labels.split(",") if labels is not None else None,
                    float(get("fade", 0.5)),
                    _end_card(str(get("end_card", ""))),
                    str(get("font", "")),
                    root=root, size=size, fill=str(get("fill", "pad")),
                    box=boxes[0] if boxes else None, movie=str(get("movie", "")))
    except ClipError as exc:
        _drop_stage()
        return _clip_failed(op, exc)

    target = out if out is not None else inputs[0]
    try:
        got = info(target)
    except ClipError as exc:
        _drop_stage()
        return _clip_failed(op, exc)
    if got["w"] <= 0 or got["h"] <= 0:
        # ffprobe invents a 0x0 "video" stream for some non-clips (a
        # text file named .png probes as one), and the probe is the
        # only proof a render is a real clip — a zero-dimension
        # stream is not one, for info or for any rendered output.
        _drop_stage()
        return Found(
            lines=[
                f"clip {op}: {target} has no real video stream: "
                f"ffprobe reports {got['w']}x{got['h']}.",
            ],
            status="FAIL",
            fields={"op": op, "problems": 1, "found": 0},
        )
    if dest is not None:
        # The render probed as a real clip: move it into place,
        # replacing any previous output in one rename.
        os.replace(out, dest)
        target = dest
        # Promo comparisons keep a recipe sidecar named after the
        # output (promo.recipe): it was written beside the staging
        # file, so move it beside the destination too.
        staged_sidecar = out.with_suffix(".comparison.json")
        if staged_sidecar.is_file():
            os.replace(staged_sidecar, dest.with_suffix(".comparison.json"))
    lines = [f"clip {op}", f"{_rel(root, target)} {json.dumps(got)}"]
    lines.extend(extra_lines)
    lines.extend(problems)
    return Found(
        lines=lines,
        status="FAIL" if problems else "PASS",
        fields={
            "op": op, "out": _rel(root, target), "w": got["w"], "h": got["h"],
            "sec": got["sec"], "mb": got["mb"], "problems": len(problems), "found": 1,
            **extra_fields,
        },
    )


# ---------------------------------------------------------------------------
# handler — thin registry adapter
# ---------------------------------------------------------------------------


def clip(ctx) -> tuple[str, dict]:
    found = build_clip(
        _root(ctx),
        str(getattr(ctx.args, "op", "") or ""),
        [Path(p) for p in (getattr(ctx.args, "inputs", None) or [])],
        ctx.args,
    )
    ctx.out.extend(found.lines)
    return found.status, found.fields
