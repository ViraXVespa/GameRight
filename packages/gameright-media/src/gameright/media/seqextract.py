"""``gameright media seqextract``: still frames out of a clip by
the sequential count — the extraction that stays honest on
joined files.

``media frames`` samples by exact frame number through ffmpeg's
``select`` filter, and on an ordinary file that count is true.
On a joined file whose stream parameters change mid-stream the
filter's count restarts at the change (the seqframes engine's
docstring carries the measurements), so a ``select``-sampled
"frame 25" can be a different frame — or no frame at all —
while the command reports success. The Video B production's
answer was a hand-rolled sequential extractor; issue #385 gives
it a home. Positions here are frame indices only (``--at f40``
or ``--at 40``, 0-based): head/mid/tail are positions in a count
this command refuses to take on trust, so it does not offer
them.

The count cannot be validated before the decode — on the files
this command exists for, the probed count is the thing that
lies — so existence is proven by the decode itself: the stream
is decoded once, counting every frame, and a named frame the
stream does not hold fails the run in plain words with nothing
written. Frames that are found stage as ``.part`` files and
move into place only when every named frame is out (clip's F3
lesson). Each lands as ``<clip stem>-f<index>.png`` with one
manifest line per frame — source, frame index, timestamp, path.
"""
from __future__ import annotations

import os
import re
import shutil
from pathlib import Path

from gameright.core.found import Found, _rel, _root

from . import seqframes
from .clip import ClipError
from .frames import probe_frames

_FRAME = re.compile(r"^f?(\d+)$")
_GRAMMAR = ("use a frame index like f40 or 40 (0-based, by the "
            "sequential count)")


def parse_positions(specs: list[str]) -> list[int]:
    """``--at`` specs -> frame indices, deduplicated, in the
    order named; anything else is a ClipError in plain words."""
    out: list[int] = []
    for spec in specs:
        m = _FRAME.match(str(spec).strip().lower())
        if not m:
            raise ClipError(f"--at {spec!r} names no frame: {_GRAMMAR}")
        index = int(m.group(1))
        if index not in out:
            out.append(index)
    return out


def build_seqextract(root: Path, source: Path, specs: list[str],
                     out: Path | None) -> Found:
    """Extract the ``specs`` frames of ``source`` into ``out``
    (default ``<root>/_logs/seqextract``) by sequential decode.
    Grammar and file checks happen before the decode; a frame
    the stream does not hold fails the run with nothing
    written."""
    fail = {"problems": 1, "found": 0}
    if shutil.which("ffmpeg") is None or shutil.which("ffprobe") is None:
        return Found(
            lines=["ffmpeg and ffprobe are not on PATH; sequential "
                   "extraction cannot run without them."],
            status="FAIL", fields=fail)
    if not source.is_file():
        return Found(
            lines=[f"Clip not found: {source}. Nothing was written."],
            status="FAIL", fields=fail)
    if not specs:
        return Found(
            lines=["seqextract names no frames: pass at least one "
                   "--at (a frame index like f40). Nothing was "
                   "written."],
            status="FAIL", fields=fail)
    try:
        wanted = parse_positions(specs)
        Image, _Chops = seqframes._pil()
        meta = probe_frames(source)
    except ClipError as exc:
        return Found(lines=[f"{exc}. Nothing was written."],
                     status="FAIL", fields=fail)
    if meta["w"] <= 0 or meta["h"] <= 0:
        # Clip's invented-stream guard, as in frames.
        return Found(
            lines=[f"seqextract: {source} has no real video stream: "
                   f"ffprobe reports {meta['w']}x{meta['h']}."],
            status="FAIL", fields=fail)
    try:
        count, got = seqframes.collect(
            source, meta["w"], meta["h"], frozenset(wanted))
    except ClipError as exc:
        return Found(lines=[str(exc)], status="FAIL", fields=fail)
    missing = [n for n in wanted if n not in got]
    if missing:
        names = ", ".join(f"f{n}" for n in missing)
        return Found(
            lines=[f"seqextract decoded {count} frames of {source} "
                   f"by sequential count; {names} "
                   f"{'is' if len(missing) == 1 else 'are'} not "
                   f"among them. Nothing was written."],
            status="FAIL", fields=fail)
    dest_dir = out if out is not None else root / "_logs" / "seqextract"
    try:
        dest_dir.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        return Found(
            lines=[f"seqextract: the output folder {dest_dir} cannot "
                   f"be created ({exc.strerror or exc}). Nothing was "
                   f"written."],
            status="FAIL", fields=fail)
    staged: list[tuple[Path, Path]] = []
    try:
        for index in wanted:
            dest = dest_dir / f"{source.stem}-f{index}.png"
            part = dest.with_name(f"{dest.stem}.part{dest.suffix}")
            Image.frombytes(
                "RGB", (meta["w"], meta["h"]), got[index]).save(part)
            staged.append((part, dest))
    except (ClipError, OSError) as exc:
        for part, _dest in staged:
            if part.is_file():
                part.unlink()
        return Found(lines=[f"{exc}. No frames were written."],
                     status="FAIL", fields=fail)
    rows: list[dict] = []
    lines = [
        f"seqextract {source} ({meta['w']}x{meta['h']}, "
        f"{meta['fps']} fps, {count} frames by sequential count)"
    ]
    for (part, dest), index in zip(staged, wanted):
        os.replace(part, dest)
        at = round(index / meta["fps"], 3) if meta["fps"] else 0.0
        rows.append({"label": f"f{index}", "frame": index, "sec": at,
                     "path": _rel(root, dest)})
        lines.append(
            f"f{index}: {source} frame {index} at {at:.3f}s "
            f"-> {_rel(root, dest)}")
    return Found(
        lines=lines, status="PASS",
        fields={"clip": str(source), "out": _rel(root, dest_dir),
                "frames": rows, "count": len(rows), "decoded": count,
                "problems": 0, "found": len(rows)})


def seqextract(ctx) -> tuple[str, dict]:
    given = str(getattr(ctx.args, "out", "") or "")
    found = build_seqextract(
        _root(ctx),
        Path(str(getattr(ctx.args, "clip", "") or "")),
        [str(s) for s in (getattr(ctx.args, "at", None) or [])],
        Path(given) if given else None)
    ctx.out.extend(found.lines)
    return found.status, found.fields
