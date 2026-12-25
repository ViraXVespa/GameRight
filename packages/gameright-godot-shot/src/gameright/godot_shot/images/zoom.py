from __future__ import annotations
from pathlib import Path
from gameright.core.found import Found, _clip, _root
from .. import pngimg
from ..imgops import compose_group, crop_region, montage, scale_exact
from ..parse import _box, _float, _floats, _masks
from .pngio import _bad_png_out, _write_or_fail


def zoom_resolve(src: Path) -> tuple[Path | None, str]:
    """(kept original, note) for a downsized shot (the demo's rule).

    The original is ``full/<name>`` beside the shot (or ``<stem>_full``);
    it is refused when missing, stale (written > 120 s apart from the
    shot), a different aspect, or smaller than the shot — the caller
    then zooms the shot itself and must say so.
    """
    cands = [p for p in (src.parent / "full" / src.name, src.with_name(src.stem + "_full.png")) if p.is_file()]
    if not cands:
        return None, "NO original: none in full/"
    p = cands[0]
    apart = abs(p.stat().st_mtime - src.stat().st_mtime)
    if apart > 120:
        return None, f"NO original: {p.name} is stale (written {apart:.0f}s apart)"
    try:
        (a, b) = pngimg.png_size(p)
        (c, d) = pngimg.png_size(src)
    except pngimg.PngError as exc:
        return None, f"NO original: {exc}"
    if abs(a / b - c / d) > 0.01 or a < c:
        return None, f"NO original: {a}x{b} does not match {c}x{d} (aspect/size)"
    return p, f"original {a}x{b} for {c}x{d}, scale {a / c:.4g}x{b / d:.4g}"


def zoom_to_full(box: tuple[float, float, float, float], down_size: tuple[int, int],
                 full_size: tuple[int, int]) -> tuple[tuple[int, int, int, int], bool]:
    """(l, t, r, b) in one space -> full px: floored left/top, ceiled
    right/bottom (never cut short), clamped to the frame."""
    import math

    sx, sy = full_size[0] / down_size[0], full_size[1] / down_size[1]
    l, t, r, b = box
    raw = (math.floor(l * sx + 1e-9), math.floor(t * sy + 1e-9),
           math.ceil(r * sx - 1e-9), math.ceil(b * sy - 1e-9))
    out = (max(0, raw[0]), max(0, raw[1]), min(full_size[0], raw[2]), min(full_size[1], raw[3]))
    return out, out != raw


def zoom_regions(boxes: list[str], centers: list[str], size_text: str, norms: list[str],
                 space: str, down_size: tuple[int, int], full_size: tuple[int, int]
                 ) -> tuple[list[tuple[str, tuple[int, int, int, int]]], str]:
    """Each requested region as (label, full-pixel box l,t,r,b)."""
    ref = full_size if space == "full" else down_size
    wanted: list[tuple[str, tuple[float, float, float, float]]] = []
    for b in boxes:
        v, err = _floats(b, 4, "--box")
        if err:
            return [], err
        wanted.append((f"box {b}", (v[0], v[1], v[0] + v[2], v[1] + v[3])))
    size, err = _floats(size_text or "64,64", 2, "--size")
    if err:
        return [], err
    for c in centers:
        v, err = _floats(c, 2, "--center")
        if err:
            return [], err
        wanted.append((f"at {c}", (v[0] - size[0] / 2, v[1] - size[1] / 2,
                                   v[0] + size[0] / 2, v[1] + size[1] / 2)))
    for r in norms:
        v, err = _floats(r, 4, "--rect-norm")
        if err:
            return [], err
        wanted.append((f"norm {r}", (v[0] * ref[0], v[1] * ref[1], v[2] * ref[0], v[3] * ref[1])))
    out: list[tuple[str, tuple[int, int, int, int]]] = []
    for label, bx in wanted:
        box, clamped = zoom_to_full(bx, ref, full_size)
        if box[2] <= box[0] or box[3] <= box[1]:
            return [], f"{label} is outside the image"
        out.append((
            f"{label} ({space}) -> full {box[0]},{box[1]},{box[2] - box[0]}x{box[3] - box[1]}"
            + (" clamped" if clamped else ""),
            box,
        ))
    return out, ""


def zoom_tile(image: pngimg.Image, box: tuple[int, int, int, int], scale: int, grid: bool) -> pngimg.Image:
    """Crop a full-pixel box and enlarge it; grid lines at scale >= 4."""
    l, t, r, b = box
    tile = scale_exact(crop_region(image, (l, t, r - l, b - t)), max(1, scale))
    if grid and scale >= 4:
        px = bytearray(tile.pixels)
        for x in range(0, tile.width, scale):
            for y in range(tile.height):
                d = (y * tile.width + x) * 4
                px[d : d + 4] = bytes((0, 0, 0, 255))
        for y in range(0, tile.height, scale):
            for x in range(tile.width):
                d = (y * tile.width + x) * 4
                px[d : d + 4] = bytes((0, 0, 0, 255))
        tile = pngimg.Image(tile.width, tile.height, bytes(px))
    return tile


def build_zoom(src: Path, *, boxes: list[str], centers: list[str], size_text: str,
               norms: list[str], space: str, scale: int, grid: bool,
               out: Path | None) -> Found:
    if not src.is_file():
        # Round-15 audit F1: a missing named input is a refusal
        # (FAIL), not INFO — see build_diff.
        return Found(lines=[f"Not found: {src}. Zoom reads one PNG file."],
                     status="FAIL", fields={"found": 0})
    if scale < 1:
        return Found(
            lines=[f"--scale {scale} is not a positive whole number. "
                   "Scale is an enlargement factor (default 4)."],
            status="FAIL",
            fields={"found": 0},
        )
    if out is not None:
        bad = _bad_png_out(out)
        if bad is not None:
            return bad
    try:
        down = pngimg.read(src)
    except pngimg.PngError as exc:
        # Round-15 audit F1: an unreadable named input is a refusal.
        return Found(lines=[f"{src.name} is not readable: {exc}."], status="FAIL",
                     fields={"found": 0})
    orig, note = zoom_resolve(src)
    image = down
    if orig is not None:
        try:
            image = pngimg.read(orig)
        except pngimg.PngError:
            orig, note = None, "NO original: the original in full/ is not readable"
    regs, err = zoom_regions(boxes, centers, size_text, norms, space, down.size, image.size)
    if err:
        return Found(lines=[f"Bad region: {err}."], status="FAIL", fields={"found": 0})
    if not regs:
        return Found(
            lines=["Give at least one region: --box X,Y,W,H, --center X,Y (with --size), or --rect-norm X0,Y0,X1,Y1."],
            status="FAIL",
            fields={"found": 0},
        )
    tiles = [zoom_tile(image, box, scale, grid) for _label, box in regs]
    labels = [label for label, _box in regs]
    sheet = tiles[0] if len(tiles) == 1 else montage(tiles, labels)
    target = out if out is not None else src.with_name(src.stem + "-zoom.png")
    bad = _bad_png_out(target)
    if bad is not None:
        return bad
    bad = _write_or_fail(target, sheet)
    if bad is not None:
        return bad
    lines = [
        f"# shot zoom: source={orig or src} ({note}{'' if orig else '; zoomed the downsized PNG'}) "
        f"{image.width}x{image.height}, viewed {down.width}x{down.height}, space={space}",
    ]
    lines += [f"  {label}" for label in labels]
    lines.append(f"out: {target} size={sheet.width}x{sheet.height} bytes={target.stat().st_size}")
    return Found(
        lines=lines, status="PASS",
        fields={"out": str(target), "regions": len(regs), "original": 1 if orig else 0, "found": 1},
    )


def zoom(ctx) -> tuple[str, dict]:
    args = ctx.args
    out_arg = getattr(args, "out", None)
    scale_arg = getattr(args, "scale", None)
    found = build_zoom(
        Path(str(args.src)).expanduser(),
        boxes=[str(v) for v in (getattr(args, "box", None) or [])],
        centers=[str(v) for v in (getattr(args, "center", None) or [])],
        size_text=str(getattr(args, "size", "64,64") or "64,64"),
        norms=[str(v) for v in (getattr(args, "rect_norm", None) or [])],
        space=str(getattr(args, "space", "down") or "down"),
        # No "or 4": an explicit --scale 0 is a value the builder
        # must refuse (not positive), not a missing option to
        # default — defaulting it silently ran a different command.
        scale=int(scale_arg) if scale_arg is not None else 4,
        grid=bool(getattr(args, "grid", False)),
        out=Path(str(out_arg)).expanduser() if out_arg else None,
    )
    ctx.out.extend(found.lines)
    return found.status, found.fields
