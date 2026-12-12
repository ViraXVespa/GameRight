"""Post-capture PNG work: diff, crop, inspect, zoom, OCR, the
external-review staging, and the show sheets. Nothing here
launches Godot; these commands read pictures the capture side (or
the game itself) already produced."""
from __future__ import annotations

import hashlib
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

from gameright.core.found import Found, _clip, _root

from . import pngimg
from .imgops import compose_group, crop_region, montage, scale_exact
from .parse import _box, _float, _floats, _masks

def _read_png_or_fail(png: Path):
    """(image, fail): read a named PNG, or the refusal.

    Round-15 audit F1: an unreadable named input is a refusal
    (FAIL), never a quiet pass — the shape every shot command
    that reads one named PNG returns."""
    try:
        return pngimg.read(png), None
    except pngimg.PngError as exc:
        return None, Found(
            lines=[f"{png.name} is not readable: {exc}."], status="FAIL",
            fields={"found": 0})


def _bad_png_out(target: Path) -> Found | None:
    """A FAIL Found when a PNG output path cannot be written, else None.

    Commands taking an explicit --out file path (crop, zoom,
    fullmap, capture) write PNG bytes and only PNG bytes, so the
    path must name a .png file. A folder there died inside the PNG
    writer as a raw IsADirectoryError traceback with no RESULT line
    when the path was a folder — an easy mistake, passing the
    folder instead of a file in it — so it refuses up front, the
    way a bad --box already refuses. Any other suffix, or none,
    was silently filled with PNG data under a PASS (round-16 audit
    F2), contradicting the name the user pointed at; it refuses
    the same way, the img group's output-extension refusal being
    the model. And the verdict is FAIL (round-16 audit F1): these
    refusals answered INFO + exit 0 through rounds 11-15 by
    deliberate leave, now overruled — an operation that produces
    no output because the request cannot be satisfied is a
    refusal, and refusals in this tool are FAIL + exit 1.
    """
    if target.is_dir():
        return Found(
            lines=[f"Output is a folder, not a PNG file: {target}. "
                   "Give a file path ending in .png. Nothing was written."],
            status="FAIL",
            fields={"found": 0, "error": "output-is-folder"},
        )
    if target.suffix.lower() != ".png":
        return Found(
            lines=[f"Output path ends in {target.suffix or '(no extension)'}, "
                   f"not .png: {target}. These commands write PNG data "
                   "whatever the file is called. Give a file path ending "
                   "in .png. Nothing was written."],
            status="FAIL",
            fields={"found": 0, "error": "output-extension"},
        )
    return None


def _write_or_fail(target: Path, image: pngimg.Image) -> Found | None:
    """None when the PNG landed at ``target``, else a refusal Found.

    The write half of ``_bad_png_out``: a destination that passes
    the folder check can still be unwritable — its parent path runs
    through an existing file, or the folder cannot be created —
    and that failure used to escape the PNG writer as a raw
    traceback with no RESULT line. pngimg.write now names it in
    plain words (PngError); this turns it into the group's shape.
    The verdict is FAIL (round-16 audit F1): like ``_bad_png_out``,
    this refusal answered INFO + exit 0 by deliberate leave
    through round 15, now overruled — nothing was produced, so
    the run did not succeed."""
    try:
        pngimg.write(target, image)
    except pngimg.PngError as exc:
        return Found(lines=[f"Not written: {exc}."], status="FAIL", fields={"found": 0})
    return None


def _masked(x: int, y: int, masks: list[tuple[int, int, int, int]], scale: float) -> bool:
    for mx, my, mw, mh in masks:
        if mx * scale <= x < (mx + mw) * scale and my * scale <= y < (my + mh) * scale:
            return True
    return False


def compare_pair(
    a_path: Path,
    b_path: Path,
    tol: int = 0,
    masks: list[tuple[int, int, int, int]] | None = None,
    out_png: Path | None = None,
) -> dict:
    """Compare two PNGs. status: same | changed | size | missing | unreadable."""
    row: dict = {"name": b_path.name, "changed_px": 0, "ratio": 0.0}
    if not a_path.is_file() or not b_path.is_file():
        row["status"] = "missing"
        return row
    if hashlib.sha256(a_path.read_bytes()).digest() == hashlib.sha256(b_path.read_bytes()).digest():
        # Byte-identical files are "same" only if the bytes are actually
        # a PNG: diff's contract is a PNG comparison, and the shortcut
        # must not let an unreadable pair pass unread. The two sides are
        # the same bytes, so one read speaks for both.
        try:
            pngimg.read(a_path)
        except pngimg.PngError as exc:
            row["status"] = "unreadable"
            row["error"] = f"{a_path.name}: {exc}"
            return row
        row["status"] = "same"
        return row
    try:
        ia = pngimg.read(a_path)
    except pngimg.PngError as exc:
        row["status"] = "unreadable"
        row["error"] = f"{a_path.name}: {exc}"
        return row
    try:
        ib = pngimg.read(b_path)
    except pngimg.PngError as exc:
        row["status"] = "unreadable"
        row["error"] = f"{b_path.name}: {exc}"
        return row
    if ia.size != ib.size:
        row.update(status="size", before=list(ia.size), after=list(ib.size), ratio=1.0)
        return row
    scale = ia.width / 1920.0
    pa, pb = ia.pixels, ib.pixels
    changed = 0
    max_delta = 0
    min_x, min_y, max_x, max_y = ia.width, ia.height, -1, -1
    heat = bytearray(len(pa)) if out_png is not None else None
    if heat is not None:
        for i in range(0, len(pa), 4):
            heat[i] = pa[i] // 2
            heat[i + 1] = pa[i + 1] // 2
            heat[i + 2] = pa[i + 2] // 2
            heat[i + 3] = 255
    for idx in range(0, len(pa), 4):
        delta = max(
            abs(pa[idx] - pb[idx]),
            abs(pa[idx + 1] - pb[idx + 1]),
            abs(pa[idx + 2] - pb[idx + 2]),
            abs(pa[idx + 3] - pb[idx + 3]),
        )
        if delta <= tol:
            continue
        px = idx // 4
        x, y = px % ia.width, px // ia.width
        if masks and _masked(x, y, masks, scale):
            continue
        changed += 1
        if delta > max_delta:
            max_delta = delta
        if x < min_x:
            min_x = x
        if x > max_x:
            max_x = x
        if y < min_y:
            min_y = y
        if y > max_y:
            max_y = y
        if heat is not None:
            heat[idx] = 255
            heat[idx + 1] = 0
            heat[idx + 2] = 0
            heat[idx + 3] = 255
    total = ia.width * ia.height
    row.update(
        status="changed" if changed else "same",
        changed_px=changed,
        ratio=round(changed / total, 6) if total else 0.0,
        max_delta=max_delta,
    )
    if changed:
        row["bbox"] = [min_x, min_y, max_x - min_x + 1, max_y - min_y + 1]
    if changed and out_png is not None and heat is not None:
        pngimg.write(out_png, pngimg.Image(ia.width, ia.height, bytes(heat)))
        row["diff_png"] = str(out_png)
    return row


def compare_dirs(
    a_dir: Path,
    b_dir: Path,
    tol: int = 0,
    masks: list[tuple[int, int, int, int]] | None = None,
    out_dir: Path | None = None,
) -> list[dict]:
    names = sorted({p.name for p in a_dir.glob("*.png")} | {p.name for p in b_dir.glob("*.png")})
    rows = []
    for name in names:
        if not (a_dir / name).is_file():
            rows.append({"status": "added", "name": name, "changed_px": 0, "ratio": 0.0})
        elif not (b_dir / name).is_file():
            rows.append({"status": "removed", "name": name, "changed_px": 0, "ratio": 0.0})
        else:
            out_png = (out_dir / (name[:-4] + ".diff.png")) if out_dir else None
            rows.append(compare_pair(a_dir / name, b_dir / name, tol, masks, out_png))
    return rows


def build_diff(
    before: Path,
    after: Path,
    *,
    tol: int = 0,
    max_ratio: float | None = None,
    masks: list[tuple[int, int, int, int]] | None = None,
    out_dir: Path | None = None,
) -> Found:
    if tol < 0:
        return Found(
            lines=[f"--tol must be 0 or more, got {tol}: a negative "
                   "tolerance counts every pixel as changed."],
            status="FAIL",
            fields={"found": 0},
        )
    if max_ratio is not None and max_ratio < 0:
        return Found(
            lines=[f"--max-ratio must be 0 or more, got {max_ratio}: "
                   "a negative limit fails even identical frames."],
            status="FAIL",
            fields={"found": 0},
        )
    # Round-15 audit F1: a missing named input, a file/folder pair
    # that cannot be compared, and an unreadable named input are
    # refusals (FAIL), not INFO — the command's whole job is to
    # operate on those inputs, and `shot show` plus the img group
    # already refuse the identical conditions with FAIL + exit 1.
    if not before.exists() or not after.exists():
        missing = before if not before.exists() else after
        return Found(
            lines=[
                f"Not found: {missing}.",
                "Diff compares two PNGs, or two folders of PNGs paired by file name.",
            ],
            status="FAIL",
            fields={"found": 0},
        )
    if before.is_dir() != after.is_dir():
        return Found(
            lines=["Give two PNG files or two folders of PNGs — one of each does not pair up."],
            status="FAIL",
            fields={"found": 0},
        )
    try:
        if before.is_dir():
            rows = compare_dirs(before, after, tol, masks, out_dir)
        else:
            out_png = (out_dir / (after.stem + ".diff.png")) if out_dir else None
            rows = [compare_pair(before, after, tol, masks, out_png)]
    except pngimg.PngError as exc:
        return Found(
            lines=[f"The diff PNG was not written: {exc}."],
            status="FAIL",
            fields={"found": 0},
        )
    bad = [r for r in rows if r["status"] in ("size", "missing", "added", "removed", "unreadable")]
    over = [r for r in rows if max_ratio is not None and r["ratio"] > max_ratio]
    changed_rows = [r for r in rows if r["status"] == "changed"]
    if bad or over:
        status = "FAIL"
    elif changed_rows:
        status = "INFO"
    else:
        status = "PASS"
    lines = [f"# shot diff: {before} vs {after} tol={tol}"]
    for r in rows:
        line = f"  {r['status']:<10} {r['name']} changed_px={r['changed_px']} ratio={r['ratio']}"
        if r["status"] == "changed":
            line += f" max_delta={r.get('max_delta')} bbox={r.get('bbox')}"
        if r.get("diff_png"):
            line += f" diff={r['diff_png']}"
        if r.get("error"):
            line += f" ({r['error']})"
        lines.append(line)
    if max_ratio is not None:
        lines.append(f"limit: max-ratio={max_ratio}; over it: {len(over)}")
    return Found(
        lines=lines,
        status=status,
        fields={
            "frames": len(rows),
            "same": sum(1 for r in rows if r["status"] == "same"),
            "changed": len(changed_rows),
            "bad": len(bad),
            "found": 1,
        },
    )


def diff(ctx) -> tuple[str, dict]:
    args = ctx.args
    masks, mask_err = _masks(getattr(args, "mask", ""))
    raw_ratio = getattr(args, "max_ratio", "")
    max_ratio, ratio_err = _float(raw_ratio, -1.0)
    if mask_err or ratio_err:
        ctx.out.line(f"Bad argument: {mask_err or ratio_err}.")
        return "FAIL", {"found": 0}
    out_arg = getattr(args, "out", None)
    found = build_diff(
        Path(str(args.before)).expanduser(),
        Path(str(args.after)).expanduser(),
        tol=int(getattr(args, "tol", 0) or 0),
        max_ratio=None if raw_ratio in (None, "") else max_ratio,
        masks=masks,
        out_dir=Path(str(out_arg)).expanduser() if out_arg else None,
    )
    ctx.out.extend(found.lines)
    return found.status, found.fields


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


_SAMPLE_CAP = 100_000


def _luminance(r: int, g: int, b: int) -> float:
    return (0.2126 * r + 0.7152 * g + 0.0722 * b) / 255.0


def inspect_facts(image: pngimg.Image, nbytes: int) -> dict:
    """Sampled facts about one image: palette, coverage, luminance."""
    px = image.pixels
    total = image.width * image.height
    stride = max(1, total // _SAMPLE_CAP)
    counts: dict[tuple[int, int, int, int], int] = {}
    sampled = 0
    alpha_clear = 0
    lum_sum = 0.0
    lum_sq = 0.0
    lum_min, lum_max = 1.0, 0.0
    for i in range(0, total, stride):
        o = i * 4
        color = (px[o], px[o + 1], px[o + 2], px[o + 3])
        counts[color] = counts.get(color, 0) + 1
        sampled += 1
        if color[3] == 0:
            alpha_clear += 1
        lum = _luminance(color[0], color[1], color[2])
        lum_sum += lum
        lum_sq += lum * lum
        lum_min = min(lum_min, lum)
        lum_max = max(lum_max, lum)
    mean = lum_sum / sampled if sampled else 0.0
    var = max(0.0, lum_sq / sampled - mean * mean) if sampled else 0.0
    top = sorted(counts.items(), key=lambda kv: -kv[1])[:5]
    # Content box: pixels differing from the top-left (background) pixel.
    bg = (px[0], px[1], px[2], px[3])
    min_x, min_y, max_x, max_y = image.width, image.height, -1, -1
    for yy in range(image.height):
        row = yy * image.width * 4
        for xx in range(image.width):
            o = row + xx * 4
            if (px[o], px[o + 1], px[o + 2], px[o + 3]) != bg:
                if xx < min_x:
                    min_x = xx
                if xx > max_x:
                    max_x = xx
                if yy < min_y:
                    min_y = yy
                if yy > max_y:
                    max_y = yy
    bbox = None
    if max_x >= 0:
        bbox = [min_x, min_y, max_x - min_x + 1, max_y - min_y + 1]
    return {
        "bytes": nbytes,
        "sampled": sampled,
        "colors": len(counts),
        "top": top,
        "alpha_clear_pct": round(100.0 * alpha_clear / sampled, 1) if sampled else 0.0,
        "lum_mean": round(mean, 3),
        "lum_sd": round(var**0.5, 3),
        "lum_min": round(lum_min, 3),
        "lum_max": round(lum_max, 3),
        "contrast_ratio": round((lum_max + 0.05) / (lum_min + 0.05), 2),
        "content_box": bbox,
        "blank": len(counts) <= 2 and var**0.5 < 0.02,
    }


def build_inspect(png: Path, check: str = "all") -> Found:
    if not png.is_file():
        # Round-15 audit F1: a missing named input is a refusal
        # (FAIL), not INFO — see build_diff.
        return Found(lines=[f"Not found: {png}. Inspect reads one PNG file."],
                     status="FAIL", fields={"found": 0})
    image, fail = _read_png_or_fail(png)
    if fail is not None:
        return fail
    facts = inspect_facts(image, png.stat().st_size)
    lines = [f"# shot inspect: {png.name} size={image.width}x{image.height} bytes={facts['bytes']}"]
    if check in ("all", "describe"):
        lines.append(
            f"describe: colors~{facts['colors']} (sampled {facts['sampled']}) "
            f"alpha-clear={facts['alpha_clear_pct']}% content-box={facts['content_box']}"
        )
        palette = " ".join(
            f"#{r:02x}{g:02x}{b:02x}{a:02x}x{n}" for (r, g, b, a), n in facts["top"]
        )
        lines.append(f"  palette (top sampled): {palette}")
    if check in ("all", "contrast"):
        lines.append(
            f"contrast: luminance mean={facts['lum_mean']} sd={facts['lum_sd']} "
            f"range={facts['lum_min']}..{facts['lum_max']} ratio={facts['contrast_ratio']}:1"
        )
    blank = bool(facts["blank"])
    if check in ("all", "blank"):
        lines.append(f"blank: {'yes — the image is (near-)uniform' if blank else 'no — the image has content'}")
    status = "FAIL" if (blank and check in ("all", "blank")) else "PASS"
    return Found(
        lines=lines,
        status=status,
        fields={
            "width": image.width,
            "height": image.height,
            "bytes": facts["bytes"],
            "blank": 1 if blank else 0,
            "contrast_ratio": facts["contrast_ratio"],
            "found": 1,
        },
    )


def inspect(ctx) -> tuple[str, dict]:
    found = build_inspect(
        Path(str(ctx.args.png)).expanduser(),
        str(getattr(ctx.args, "check", "all") or "all"),
    )
    ctx.out.extend(found.lines)
    return found.status, found.fields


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


OCR_OK_CONF, OCR_OK_XH, OCR_OK_CONTRAST, OCR_OK_MATCH = 80.0, 9.0, 4.5, 0.8


def tesseract_exe() -> str:
    """The Tesseract binary: $GAMERIGHT_TESSERACT, then the deprecated
    $WDB_TESSERACT (issue #303: honoured for one release as a fallback,
    with the notice below), then PATH (deps.toml)."""
    env = os.environ.get("GAMERIGHT_TESSERACT", "")
    if env and Path(env).is_file():
        return env
    legacy = os.environ.get("WDB_TESSERACT", "")
    if legacy and Path(legacy).is_file():
        print(
            "Note: $WDB_TESSERACT is the old name for the Tesseract "
            "setting and is deprecated — set $GAMERIGHT_TESSERACT "
            "instead. The old name is honoured for this release only "
            "and will stop working in the next one.",
            file=sys.stderr,
        )
        return legacy
    return shutil.which("tesseract") or ""


def _wcag_lum(r: int, g: int, b: int) -> float:
    def lin(c: int) -> float:
        c = c / 255.0
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4

    return 0.2126 * lin(r) + 0.7152 * lin(g) + 0.0722 * lin(b)


def ocr_contrast(image: pngimg.Image, words: list[dict]) -> float:
    """WCAG ratio: the luminance tail inside the word boxes (whichever
    tail is further from the background) vs the median of a 4 px ring
    around them — the demo's ocr_core.contrast, on the stdlib codec."""
    if not words:
        return 1.0
    x0 = max(0, min(w["left"] for w in words) - 4)
    y0 = max(0, min(w["top"] for w in words) - 4)
    x1 = min(image.width, max(w["left"] + w["width"] for w in words) + 4)
    y1 = min(image.height, max(w["top"] + w["height"] for w in words) + 4)
    inner: list[float] = []
    ring: list[float] = []
    boxes = [(w["left"], w["top"], w["left"] + w["width"], w["top"] + w["height"]) for w in words]
    area = (x1 - x0) * (y1 - y0)
    stride = max(1, area // 400_000)
    px = image.pixels
    idx = 0
    for y in range(y0, y1):
        row = y * image.width * 4
        for x in range(x0, x1):
            idx += 1
            if idx % stride:
                continue
            inside = any(bx0 <= x < bx1 and by0 <= y < by1 for bx0, by0, bx1, by1 in boxes)
            o = row + x * 4
            lum = _wcag_lum(px[o], px[o + 1], px[o + 2])
            (inner if inside else ring).append(lum)
    if not inner or not ring:
        return 1.0
    ring.sort()
    bg = ring[len(ring) // 2]
    inner.sort()
    lo = inner[int(0.05 * (len(inner) - 1))]
    hi = inner[int(0.95 * (len(inner) - 1))]
    fg = lo if abs(lo - bg) > abs(hi - bg) else hi
    a, b = max(fg, bg), min(fg, bg)
    return round((a + 0.05) / (b + 0.05), 2)


def ocr_x_height(words: list[dict], img_h: int) -> float:
    """Median x-height in px scaled to a 1080-row frame: 0.55 x word
    box height (0.7 for caps/digits, whose cap height stands in)."""
    import statistics

    if not words or img_h <= 0:
        return 0.0
    hs = [
        w["height"] * (0.7 if w["text"].isupper() or not any(c.isalpha() for c in w["text"]) else 0.55)
        for w in words
    ]
    return round(statistics.median(hs) * 1080.0 / img_h, 1)


def ocr_read_region(exe: str, image: pngimg.Image, psm: int) -> list[dict]:
    """Tesseract TSV words (conf >= 0) for one image region; the region
    is upscaled 2x when small so thin UI fonts read (the demo's rule,
    nearest-neighbour here instead of Pillow's Lanczos)."""
    import csv
    import io
    import tempfile

    scale = 2 if image.height < 200 else 1
    src = scale_exact(image, scale) if scale > 1 else image
    with tempfile.TemporaryDirectory() as td:
        probe = Path(td) / "region.png"
        pngimg.write(probe, src)
        try:
            # OMP_THREAD_LIMIT=1: Tesseract's OpenMP threads busy-wait
            # under a shared/throttled CPU quota and a small region can
            # blow the 60 s timeout doing no work; one thread reads it
            # in well under a second.
            proc = subprocess.run(
                [exe, str(probe), "stdout", "--psm", str(psm), "tsv"],
                capture_output=True, timeout=60,
                env={**os.environ, "OMP_THREAD_LIMIT": "1"},
            )
        except subprocess.TimeoutExpired as exc:
            raise RuntimeError("Tesseract timed out after 60s") from exc
    if proc.returncode != 0:
        raise RuntimeError(
            f"Tesseract exited {proc.returncode}: {proc.stderr.decode('utf-8', 'replace')[:300]}"
        )
    words = []
    rows = csv.DictReader(
        io.StringIO(proc.stdout.decode("utf-8", "replace")), delimiter="\t", quoting=csv.QUOTE_NONE
    )
    for row in rows:
        try:
            conf = float(row.get("conf") or -1)
        except ValueError:
            continue
        text = (row.get("text") or "").strip()
        if conf < 0 or not text:
            continue
        try:
            words.append({
                "text": text, "conf": conf,
                **{k: int(int(row[k]) / scale) for k in ("left", "top", "width", "height")},
            })
        except (KeyError, ValueError):
            continue
    return words


def ocr_rate(conf: float, xh: float, con: float, n: int, match: float | None = None) -> str:
    if not n:
        return "fail"
    miss = (
        (conf < OCR_OK_CONF) + (xh < OCR_OK_XH) + (con < OCR_OK_CONTRAST)
        + (2 if match is not None and match < OCR_OK_MATCH else 0)
    )
    return "ok" if miss == 0 else "weak" if miss == 1 else "fail"


def ocr_analyse(exe: str, png: Path, box: tuple[int, int, int, int] | None,
                expect: str, psm: int) -> dict:
    """One PNG (or one box in it) measured: words, confidence, x-height,
    contrast, optional fuzzy match, and the READ rating."""
    import difflib

    image = pngimg.read(png)
    region = image
    if box:
        x, y, w, h = box
        if x < 0 or y < 0 or x + w > image.width or y + h > image.height:
            raise ValueError(f"box {x},{y},{w},{h} is outside the {image.width}x{image.height} image")
        region = crop_region(image, box)
    words = ocr_read_region(exe, region, psm)
    text = " ".join(w["text"] for w in words)
    conf = round(sum(w["conf"] for w in words) / len(words), 1) if words else 0.0
    xh = ocr_x_height(words, image.height)
    con = ocr_contrast(region, words)
    match = None
    if expect:
        if len(expect.split()) > 1:
            a, b = expect.lower().split(), text.lower().split()
        else:
            a, b = expect.lower(), text.lower()
        match = round(difflib.SequenceMatcher(None, a, b).ratio(), 2)
    return {
        "png": str(png), "box": box, "text": text, "words": len(words), "conf": conf,
        "xh": xh, "contrast": con, "match": match,
        "read": ocr_rate(conf, xh, con, len(words), match),
    }


def ocr_format(row: dict) -> str:
    box = ",".join(map(str, row["box"])) if row["box"] else "full"
    m = f" match={row['match']}" if row["match"] is not None else ""
    return (
        f"READ {row['read']} {Path(row['png']).name} box={box} conf={row['conf']} "
        f"xh1080={row['xh']} contrast={row['contrast']}{m} words={row['words']} text={row['text']!r}"
    )


def build_ocr(pngs: list[Path], box_text: str = "", expect: str = "",
              psm: int = 6, min_conf: float = 70.0) -> Found:
    for png in pngs:
        if not png.is_file():
            # Round-15 audit F1: a missing named input is a refusal
            # (FAIL), not INFO — see build_diff.
            return Found(lines=[f"Not a file: {png}. OCR reads PNG files."],
                         status="FAIL", fields={"found": 0})
    box = None
    if box_text:
        box, err = _box(box_text)
        if err:
            return Found(lines=[f"Bad --box: {err}."], status="FAIL", fields={"found": 0})
    exe = tesseract_exe()
    if not exe:
        return Found(
            lines=[
                "Tesseract is not installed (looked at $GAMERIGHT_TESSERACT, "
                "then the deprecated $WDB_TESSERACT, then PATH).",
                "It is a declared, required dependency of these tools (deps.toml): "
                "install it (apt: `sudo apt-get install tesseract-ocr`) and run "
                "`gameright prove deps` to prove the setup. OCR does not skip silently.",
            ],
            status="FAIL",
            fields={"found": 0, "regions": 0},
        )
    rows: list[dict] = []
    try:
        for png in pngs:
            rows.append(ocr_analyse(exe, png, box, expect, psm))
    except (ValueError, RuntimeError, pngimg.PngError) as exc:
        return Found(lines=[f"OCR failed: {exc}"], status="FAIL", fields={"found": 0, "regions": 0})
    bad = [r for r in rows if r["read"] == "fail" or r["conf"] < min_conf]
    lines = [f"# shot ocr: {len(rows)} region(s), min-conf={min_conf}"]
    lines += [ocr_format(r) for r in rows]
    return Found(
        lines=lines,
        status="FAIL" if bad else "PASS",
        fields={"regions": len(rows), "bad": len(bad), "found": 1},
    )


def ocr(ctx) -> tuple[str, dict]:
    args = ctx.args
    min_conf, err = _float(getattr(args, "min_conf", ""), 70.0)
    if err:
        # Round-15 audit F1 sweep: an argument refusal in a file
        # command is FAIL + exit 1 (the round-13 F3 rule); this one
        # still answered INFO.
        ctx.out.line(f"Bad --min-conf: {err}.")
        return "FAIL", {"found": 0}
    found = build_ocr(
        [Path(str(p)).expanduser() for p in (getattr(args, "pngs", None) or [])],
        box_text=str(getattr(args, "box", "") or ""),
        expect=str(getattr(args, "expect", "") or ""),
        psm=int(getattr(args, "psm", 6)) if getattr(args, "psm", None) is not None else 6,
        min_conf=min_conf,
    )
    ctx.out.extend(found.lines)
    return found.status, found.fields


REVIEW_MAX_REPORT = 6000


def review_turn_budget(n_images: int, n_zooms: int, requested: int = 0) -> int:
    """The demo's budget formula: enough turns to read every file
    once, capped; a requested budget raises the floor, never lowers."""
    need = 2 + 2 * (n_images + n_zooms)
    return min(24 if n_zooms else 16, max(8, need, requested))


def review_job_text(question: str, rubric: str, files: list[str],
                    out_dir_name: str, requested_turns: int = 0) -> str:
    """The reviewer's instructions: read each file once, one section
    per file, a bounded report ending in a VERDICT line."""
    n_zooms = sum(1 for f in files if " zoom" in f)
    budget = review_turn_budget(len(files) - n_zooms, n_zooms, requested_turns)
    listing = "\n".join("- " + f for f in files)
    rubric_block = f"\nRubric: {rubric}\n" if rubric else ""
    return (
        f"Visual review job. Working directory: {out_dir_name}\n\n"
        "Read each file listed below with your image-reading tool, exactly once "
        "each, in order. Do not re-read a file, do not read any other file, and "
        "do not list directories.\n\n"
        f"Question: {question}\n{rubric_block}\n"
        f"Files (relative to the working directory):\n{listing}\n\n"
        f"Turn budget: {budget}. Reading all {len(files)} files takes about "
        f"{len(files)} turns; spend the rest writing the report. If you are about "
        "to run out, write the report with what you have.\n\n"
        "Write your report to report.md in the working directory: one section per "
        "file, what you actually see (not what the file name suggests), at most "
        "400 words, ending with exactly one final line:\n"
        "VERDICT: PASS\nor\nVERDICT: FAIL\nor\nVERDICT: UNSURE\n"
        "PASS means the pictures answer the question well; FAIL means they "
        "clearly do not; UNSURE means the pictures do not settle it.\n"
    )


def stage_review(pngs: list[Path], out_dir: Path, zoom_specs: list[str],
                 question: str, rubric: str) -> tuple[list[str], str]:
    """Copy the PNGs into the scratch folder and write job.md;
    ([job file lines], error). Zoom specs are "N:X,Y,W,H" (1-based)."""
    out_dir.mkdir(parents=True, exist_ok=True)
    staged: list[str] = []
    for i, png in enumerate(pngs):
        name = f"{i + 1:02d}-{png.name}"
        shutil.copy2(png, out_dir / name)
        staged.append(name)
    files = list(staged)
    for spec in zoom_specs:
        head, _, box_text = str(spec).partition(":")
        try:
            idx = int(head)
        except ValueError:
            return [], f"zoom spec {spec!r}: the number before ':' is not a number"
        if not 1 <= idx <= len(pngs):
            return [], f"zoom spec {spec!r}: there is no image {idx}"
        box, err = _box(box_text)
        if err:
            return [], f"zoom spec {spec!r}: {err}"
        src = pngs[idx - 1]
        orig, _note = zoom_resolve(src)
        image = pngimg.read(orig or src)
        regs, err = zoom_regions([box_text], [], "64,64", [], "down",
                                 pngimg.png_size(src), image.size)
        if err or not regs:
            return [], f"zoom spec {spec!r}: {err or 'empty region'}"
        tile = zoom_tile(image, regs[0][1], 4, True)
        name = f"zoom{idx}-{box_text.replace(',', 'x')}.png"
        pngimg.write(out_dir / name, tile)
        files.append(f"{name} (zoom of image {idx}, box {box_text} in the downsized shot)")
    (out_dir / "job.md").write_text(
        review_job_text(question, rubric, files, out_dir.name), encoding="utf-8")
    return files, ""


def run_review(pngs: list[Path], out_dir: Path, reviewer: str, zoom_specs: list[str],
               question: str, rubric: str, timeout: int) -> Found:
    # Resolved: the reviewer subprocess runs WITH cwd=out_dir and is
    # handed out_dir as its {dir} argument — a relative out_dir would
    # be applied twice (out/out), and a correct reviewer would fail
    # looking for its own staged folder. Staging writes land in the
    # same place either way.
    out_dir = out_dir.resolve()
    for png in pngs:
        if not png.is_file():
            return Found(lines=[f"Not a file: {png}. Review reads PNG files."],
                         status="FAIL", fields={"found": 0})
    try:
        files, err = stage_review(pngs, out_dir, zoom_specs, question, rubric)
    except (OSError, pngimg.PngError) as exc:
        return Found(lines=[f"Could not stage the review: {exc}."], status="FAIL",
                     fields={"found": 0})
    if err:
        return Found(lines=[f"Could not stage the review: {err}."], status="FAIL",
                     fields={"found": 0})
    lines = [f"# shot review: staged {len(files)} file(s) in {out_dir}"]
    if not reviewer.strip():
        lines.append("No reviewer program was given, so nothing was reviewed.")
        lines.append("Review runs an external reviewer: pass --reviewer with a command "
                     "that reads job.md in the staged folder and writes report.md there "
                     "(use {dir} for the folder). No verdict is invented without one.")
        return Found(lines=lines, status="FAIL", fields={"staged": len(files), "found": 1})
    cmd = [part.replace("{dir}", str(out_dir)) for part in shlex.split(reviewer)]
    if "{dir}" not in reviewer:
        cmd.append(str(out_dir))
    try:
        proc = subprocess.run(cmd, cwd=out_dir, capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        lines.append(f"the reviewer did not finish within {timeout}s.")
        return Found(lines=lines, status="FAIL", fields={"staged": len(files), "found": 1})
    except OSError as exc:
        lines.append(f"the reviewer could not be started: {exc}")
        return Found(lines=lines, status="FAIL", fields={"staged": len(files), "found": 1})
    report_path = out_dir / "report.md"
    if proc.returncode != 0 or not report_path.is_file():
        lines.append(f"the reviewer exited {proc.returncode} and left no report.md; "
                     "its output is kept in the staged folder.")
        if proc.stderr:
            lines.append(f"reviewer said: {_clip(proc.stderr.strip().splitlines()[-1], 200)}")
        return Found(lines=lines, status="FAIL", fields={"staged": len(files), "found": 1})
    report = report_path.read_text(encoding="utf-8", errors="replace")
    verdict = ""
    for ln in reversed(report.strip().splitlines()):
        if ln.strip().upper().startswith("VERDICT:"):
            verdict = ln.strip().split(":", 1)[1].strip().upper()
            break
    status = {"PASS": "PASS", "FAIL": "FAIL"}.get(verdict, "INFO")
    lines.append(f"verdict: {verdict or 'none stated'}")
    lines.append("--- report.md ---")
    lines += [_clip(ln, 300) for ln in report[:REVIEW_MAX_REPORT].splitlines()]
    if len(report) > REVIEW_MAX_REPORT:
        lines.append(f"(report capped at {REVIEW_MAX_REPORT} of {len(report)} chars; "
                     f"the full text is {report_path})")
    return Found(lines=lines, status=status,
                 fields={"staged": len(files), "verdict": verdict or "none", "found": 1})


def review(ctx) -> tuple[str, dict]:
    args = ctx.args
    root = _root(ctx)
    out_arg = getattr(args, "out", None)
    if out_arg:
        out_dir = Path(str(out_arg)).expanduser()
    else:
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        out_dir = root / "_logs" / "shot-review" / stamp
    found = run_review(
        [Path(str(p)).expanduser() for p in (getattr(args, "pngs", None) or [])],
        out_dir,
        reviewer=str(getattr(args, "reviewer", "") or ""),
        zoom_specs=[str(v) for v in (getattr(args, "zoom", None) or [])],
        question=str(getattr(args, "question", "") or ""),
        rubric=str(getattr(args, "rubric", "") or ""),
        timeout=int(getattr(args, "timeout", 900) or 900),
    )
    ctx.out.extend(found.lines)
    return found.status, found.fields


def show_split_item(text: str) -> tuple[str, str]:
    """PATH or PATH=description (the demo's rule: the '=' counts only
    when the tail has no path separator and the head names a file)."""
    head, sep, tail = str(text).rpartition("=")
    if sep and "/" not in tail and "\\" not in tail and "." in Path(head).name:
        return head, tail
    return str(text), ""


def show_sanitize(name: str) -> str:
    out = re.sub(r"[^A-Za-z0-9._-]+", "-", str(name)).strip(".-")[:40]
    return out or "sheet"


def show_flow_key(path: Path) -> str:
    """The flow name for a shot-flow frame path, else ""."""
    parts = path.parts
    if "shot-flow" in parts:
        i = parts.index("shot-flow")
        if i + 1 < len(parts):
            return parts[i + 1]
    return ""


def show_parse_groups(items: list[str], group_specs: list[str]) -> list[tuple[str, list[tuple[Path, str]]]]:
    """(group name, [(path, desc)]) in first-seen order. Bare items
    under a shot-flow/<flow>/ folder group by flow; other bare items
    are one-picture groups named for their folder; --groups specs are
    "NAME:PATH=desc;PATH=desc" (the registry has no nargs+ option, so
    one spec carries its members)."""
    groups: dict[str, list[tuple[Path, str]]] = {}

    def add(name: str, path: Path, desc: str) -> None:
        groups.setdefault(name, []).append((path, desc))

    for spec in group_specs:
        name, _, members = str(spec).partition(":")
        for member in [m for m in members.split(";") if m]:
            p, d = show_split_item(member)
            add(name.strip() or "group", Path(p).expanduser(), d)
    for item in items:
        p, d = show_split_item(item)
        path = Path(p).expanduser()
        key = show_flow_key(path)
        add(key or path.parent.name or path.stem, path, d)
    return list(groups.items())


def _open_first_sheet(path: Path) -> bool:
    """Best-effort open in the platform viewer; False when there is no
    viewer here (a headless box) — the staged folder is the result."""
    try:
        if os.name == "nt":
            os.startfile(str(path))  # type: ignore[attr-defined]
            return True
        for name in ("xdg-open", "open"):
            exe = shutil.which(name)
            if exe:
                subprocess.Popen([exe, str(path)],
                                 stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                return True
    except OSError:
        return False
    return False


def build_show(root: Path, groups: list[tuple[str, list[tuple[Path, str]]]],
               ask: str, open_first: bool) -> Found:
    missing = [str(p) for _n, members in groups for p, _d in members if not p.is_file()]
    if missing:
        return Found(
            lines=["Not staged — these files do not exist:"] + [f"  {m}" for m in missing],
            status="FAIL", fields={"found": 0},
        )
    if not groups:
        return Found(
            lines=["Nothing to show: give PNG paths, or --groups NAME:PATH=desc;PATH=desc."],
            fields={"found": 0},
        )
    folder = root / "_logs" / "prove-view" / show_sanitize(ask)
    try:
        folder.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        return Found(
            lines=[f"Could not create the staging folder {folder}: {exc.strerror or exc}."],
            status="FAIL", fields={"found": 0},
        )
    for old in folder.glob("*.png"):
        old.unlink()
    lines = [f"# shot show: {len(groups)} sheet(s) in {folder}"]
    used: set[str] = set()
    first: Path | None = None
    try:
        for name, members in groups:
            images = [pngimg.read(p) for p, _d in members]
            labels = [d or p.name for p, d in members]
            sheet = compose_group(images, labels)
            stem = show_sanitize(name)
            base, k = stem, 2
            while stem in used:
                stem, k = f"{base}-{k}", k + 1
            used.add(stem)
            target = folder / stem
            target = target.with_name(f"{len(used):02d}-{stem}.png")
            pngimg.write(target, sheet)
            if first is None:
                first = target
            lines.append(
                f"sheet {name}: {len(members)} picture(s) -> {target.name} "
                f"({sheet.width}x{sheet.height})")
    except pngimg.PngError as exc:
        return Found(lines=[f"A picture is not readable: {exc}."], status="FAIL",
                     fields={"found": 0})
    opened = bool(open_first and first is not None and _open_first_sheet(first))
    lines.append(
        f"opened: {first.name if opened else 'nothing (no viewer here; the folder above is the result)'}")
    return Found(lines=lines, status="PASS",
                 fields={"sheets": len(used), "opened": 1 if opened else 0, "found": 1})


def show(ctx) -> tuple[str, dict]:
    args = ctx.args
    root = _root(ctx)
    groups = show_parse_groups(
        [str(v) for v in (getattr(args, "items", None) or [])],
        [str(v) for v in (getattr(args, "groups", None) or [])],
    )
    found = build_show(
        root, groups,
        ask=str(getattr(args, "ask", "ask") or "ask"),
        open_first=not bool(getattr(args, "no_open", False)),
    )
    ctx.out.extend(found.lines)
    return found.status, found.fields
