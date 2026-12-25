from __future__ import annotations
from pathlib import Path
from .formats import ClipError, H264, _run
from .probe import aspect_box, info, load_movies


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
