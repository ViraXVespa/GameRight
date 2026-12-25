from __future__ import annotations
import json
import os
import shutil
from pathlib import Path
from gameright.core.found import Found, _rel, _root
from .formats import ClipError, SIZES, _TWO_INPUT, _bad_clip_out
from .cues import _clip_failed, _end_card, _labels, _parse_cues
from .ops import box_px, crop, fit, join, trim, zoom
from .text import caption
from .output import export, sbs
from .probe import info, size_of
from .effects import mark, pip, wipe
from .regions import _region_ops


def _clip_setup(root: Path, op: str, inputs: list[Path], opts):
    """Check ffmpeg, the inputs and the output path; returns the refusal, or (get, opt, dest, out, _drop_stage)."""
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

    return get, opt, dest, out, _drop_stage
