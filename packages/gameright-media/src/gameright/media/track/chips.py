from __future__ import annotations
import json
from pathlib import Path
from ..clip import H264, ClipError, _font, _run, aspect_box, info, join as _xfade_join, load_movies, trim, zoom


# Label and title corners: ba/wipe labels and montage chip titles sit top-left and top-right.
CORNERS = ((0.0, 0.0, 0.36, 0.2), (0.64, 0.0, 0.36, 0.2))


def corners(w: int, h: int) -> list[tuple[float, float, float, float]]:
    return [(0, 0, w, h * 0.2)] if h > w else [(x * w, y * h, cw * w, ch * h) for x, y, cw, ch in CORNERS]


def _hit(a, b) -> bool:
    return a[0] < b[0] + b[2] and b[0] < a[0] + a[2] and a[1] < b[1] + b[3] and b[1] < a[1] + a[3]


def place_chip(cw: int, ch: int, box, w: int, h: int, avoid=(), gap: int = 4) -> tuple[int, int]:
    """Find an in-frame spot clear of the subject box and avoid rectangles.

    Prefer below/above/right/left, then rectangle edges. If packing is
    impossible, reserve avoid rectangles first, then minimize subject
    overlap; never return negatives. Identity/title reservations are
    hard constraints whenever any reserved-free spot exists.
    """
    x, y, bw, bh = box
    clamp = lambda cx, cy: (int(min(max(0, cx), max(0, w - cw))), int(min(max(0, cy), max(0, h - ch))))  # noqa: E731
    blocked = [box, *avoid]
    cands = [(x, y + bh + gap), (x, y - ch - gap), (x + bw + gap, y), (x - cw - gap, y)]
    xs, ys = [0, w - cw, x], [0, h - ch, y]
    for rx, ry, rw, rh in blocked:
        xs.extend((rx - cw - gap, rx + rw + gap))
        ys.extend((ry - ch - gap, ry + rh + gap))
    cands.extend((cx, cy) for cy in ys for cx in xs)
    candidates = list(dict.fromkeys(clamp(cx, cy) for cx, cy in cands))
    for cx, cy in candidates:
        if not any(_hit((cx, cy, cw, ch), r) for r in blocked):
            return cx, cy

    def overlap(p):
        cx, cy = p
        areas = [max(0, min(cx + cw, r[0] + r[2]) - max(cx, r[0])) *
                 max(0, min(cy + ch, r[1] + r[3]) - max(cy, r[1])) for r in blocked]
        return sum(areas[1:]), areas[0]

    return min(candidates, key=overlap)


def _is_number(v) -> bool:
    """A JSON number, as clip.region validates them: bools are not
    numbers, and a numeric string is a wrong type, not a coercion."""
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def _checked_rows(rows, source: str) -> list[list[float]]:
    """Track rows as floats, or a ClipError naming the source: every
    row must be [t, x, y, w, h] numbers — the conversion in keys()
    used to meet a wrong-typed value or a short box as a bare
    ValueError / IndexError traceback."""
    out = []
    for i, r in enumerate(rows):
        if not isinstance(r, (list, tuple)) or len(r) != 5:
            raise ClipError(f"{source} is not usable: row {i + 1} is not a [t, x, y, w, h] row")
        for v in r:
            if not _is_number(v):
                raise ClipError(f"{source} is not usable: row {i + 1} value {v!r} is not a number")
        out.append([float(v) for v in r])
    return out


def keys(spec, w: int, h: int, root: Path | None = None, movie: str = "", base: Path | None = None) -> list[list[float]]:
    """Track rows [t, x, y, w, h] in px, sorted by t. The row sources
    are user-maintained data: a row whose t or box entries are not
    numbers, or whose box does not carry 4 entries, refuses with a
    ClipError naming the file instead of a traceback."""
    if isinstance(spec, str):
        p = Path(spec) if Path(spec).is_absolute() else (base or Path.cwd()) / spec
        if spec.endswith(".json") and p.is_file():
            try:
                frames = json.loads(p.read_text(encoding="utf-8"))
            except (OSError, UnicodeDecodeError, json.JSONDecodeError) as e:
                raise ClipError(f"track file {p} is not usable: not readable JSON ({e})") from None
            if not isinstance(frames, list) or not all(
                isinstance(r, dict) and "t" in r and isinstance(r.get("box"), (list, tuple))
                for r in frames
            ):
                raise ClipError(f"track file {p} is not usable: rows must be objects with \"t\" and \"box\"")
            spec = _checked_rows([[r["t"], *r["box"]] for r in frames], f"track file {p}")
        else:
            mpath = (root or Path.cwd()) / "tools" / "data" / "movies.json"
            if not mpath.is_file():
                raise ClipError(f"no tools/data/movies.json under {root or Path.cwd()} for track {spec!r}")
            m = load_movies(mpath).get(movie, {})
            if not isinstance(m, dict):
                raise ClipError(f"movies.json {mpath} is not usable: movie {movie!r} is not an object")
            if spec not in m.get("tracks", {}):
                raise ClipError("no track %r in movie %r" % (spec, movie))
            track_rows = m["tracks"][spec]
            if not isinstance(track_rows, list):
                raise ClipError(f"movies.json {mpath} is not usable: track {spec!r} is not a list of rows")
            spec = _checked_rows(track_rows, f"movies.json {mpath} (track {spec!r})")
    elif isinstance(spec, list):
        spec = _checked_rows(spec, "track")
    rows = []
    for r in spec:
        v = r[1:5]
        if all(a <= 1.0 for a in v):
            v = [v[0] * w, v[1] * h, v[2] * w, v[3] * h]
        rows.append([r[0], *v])
    if not rows:
        raise ClipError("empty track")
    return sorted(rows)


def at(rows: list[list[float]], t: float) -> list[float]:
    """The box at time t (same interpolation as expr)."""
    if t <= rows[0][0]:
        return rows[0][1:]
    for a, b in zip(rows, rows[1:]):
        if t < b[0]:
            f = (t - a[0]) / max(1e-3, b[0] - a[0])
            return [a[k] + (b[k] - a[k]) * f for k in range(1, 5)]
    return rows[-1][1:]


def chip_records(placed):
    """Read owned (rect,start,end,owner) records and legacy 3-tuples."""
    for row in placed or ():
        yield (*row[:3], row[3] if len(row) > 3 else None)


def live_chips(placed, t: float, owner=None):
    """Half-open windows; a callout never avoids its own previous-frame
    records."""
    return [rect for rect, start, end, other in chip_records(placed)
            if start <= t < end and (owner is None or other is not owner)]
