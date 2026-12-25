from __future__ import annotations
import json
import subprocess
from pathlib import Path
from .formats import ClipError, SIZES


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
