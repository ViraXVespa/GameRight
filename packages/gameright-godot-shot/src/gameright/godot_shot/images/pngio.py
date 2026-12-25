from __future__ import annotations
from pathlib import Path
from gameright.core.found import Found, _clip, _root
from .. import pngimg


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
