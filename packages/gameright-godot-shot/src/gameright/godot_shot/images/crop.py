from __future__ import annotations
from pathlib import Path
from gameright.core.found import Found, _clip, _root
from ..imgops import compose_group, crop_region, montage, scale_exact
from ..parse import _box, _float, _floats, _masks
from .pngio import _bad_png_out, _read_png_or_fail, _write_or_fail
from .zoom import zoom


def build_crop(png: Path, box_text: str, zoom: int = 2, out: Path | None = None) -> Found:
    if not png.is_file():
        # Round-15 audit F1: a missing named input is a refusal
        # (FAIL), not INFO — see build_diff.
        return Found(
            lines=[f"Not found: {png}. Crop reads one PNG file."],
            status="FAIL",
            fields={"found": 0},
        )
    if out is not None:
        bad = _bad_png_out(out)
        if bad is not None:
            return bad
    box, err = _box(box_text)
    if err:
        return Found(lines=[f"Bad --box: {err}."], status="FAIL", fields={"found": 0})
    if not 1 <= zoom <= 16:
        return Found(
            lines=[f"--zoom {zoom} is outside 1-16. Zoom is a whole-number enlargement."],
            status="FAIL",
            fields={"found": 0},
        )
    image, fail = _read_png_or_fail(png)
    if fail is not None:
        return fail
    x, y, w, h = box  # type: ignore[misc]
    cx0, cy0 = max(0, x), max(0, y)
    cx1, cy1 = min(image.width, x + w), min(image.height, y + h)
    if cx1 <= cx0 or cy1 <= cy0:
        # Round-16 audit F1: a box that parses but does not overlap
        # produces nothing, so it is a refusal (FAIL + exit 1) like
        # every other refusal in the group. It answered INFO
        # through round 15 by deliberate leave (round 13: "the
        # input file is fine, there is just nothing to crop"), now
        # overruled — a driver chaining on the exit code proceeded
        # as if an image had been produced.
        return Found(
            lines=[f"Box {box_text} does not overlap the {image.width}x{image.height} image."],
            status="FAIL",
            fields={"found": 0},
        )
    clamped = (cx0, cy0, cx1 - cx0, cy1 - cy0) != (x, y, w, h)
    cw, ch = cx1 - cx0, cy1 - cy0
    # The clamped region, enlarged by the whole-number zoom: exactly
    # imgops' crop + exact scale (the per-pixel loop that stood here
    # duplicated those two operations).
    scaled = scale_exact(crop_region(image, (cx0, cy0, cw, ch)), zoom)
    out_w, out_h = scaled.width, scaled.height
    target = out if out is not None else png.with_name(png.stem + ".crop.png")
    bad = _bad_png_out(target)
    if bad is not None:
        return bad
    bad = _write_or_fail(target, scaled)
    if bad is not None:
        return bad
    lines = [
        f"# shot crop: {png.name} box={cx0},{cy0},{cw},{ch}" + (" (clamped to the image)" if clamped else ""),
        f"out: {target} size={out_w}x{out_h} zoom={zoom} bytes={target.stat().st_size}",
    ]
    return Found(
        lines=lines,
        status="PASS",
        fields={"out": str(target), "width": out_w, "height": out_h, "found": 1},
    )


def crop(ctx) -> tuple[str, dict]:
    args = ctx.args
    out_arg = getattr(args, "out", None)
    zoom_arg = getattr(args, "zoom", None)
    found = build_crop(
        Path(str(args.png)).expanduser(),
        str(getattr(args, "box", "") or ""),
        # No "or 2": an explicit --zoom 0 is a value the builder
        # must refuse (outside 1-16), not a missing option to
        # default — defaulting it silently ran a different command.
        zoom=int(zoom_arg) if zoom_arg is not None else 2,
        out=Path(str(out_arg)).expanduser() if out_arg else None,
    )
    ctx.out.extend(found.lines)
    return found.status, found.fields
