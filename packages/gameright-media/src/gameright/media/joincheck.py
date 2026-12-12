"""``gameright media joincheck``: proof that a joined file is
the join its assembly claims — every boundary what it should
be, and the exit frame the last segment's own.

Both toolsets can join; until issue #385 neither could verify
a join, and assembly without verification is how the Video B
production's defective first v3-swap file shipped a corrupted
body segment — caught by this method, run by hand, not by the
joiner. The method, as practised there:

- **Counts by sequential decode** (the seqframes engine),
  never by a frame-counting filter or a probed header count:
  the joined file must hold exactly the segments' frames in
  sum.
- **Boundary classification:** the two frames either side of
  each boundary are diffed against the source frames they
  claim to be. Each must match its own side at encode-noise
  level (``--tol``, a mean per-channel difference); a frame
  matching neither side is a blend or a foreign frame, and a
  frame matching the *other* side sits on the wrong side of
  the boundary. Where the two sides are too alike to tell
  apart (their own difference at or under twice the
  tolerance), the boundary is unverifiable and fails — a
  check that cannot tell is not a pass.
- **The exit contract:** the joined file's last frame against
  the last segment's last frame, held to ``--exit-tol`` (a
  max channel difference; default 0, the production's byte
  contract).

The command writes nothing; it decodes and measures.
"""
from __future__ import annotations

import shutil
from pathlib import Path

from gameright.core.found import Found

from . import seqframes
from .clip import ClipError
from .frames import probe_frames


class _Seg:
    def __init__(self, path: Path, meta: dict, count: int,
                 edges: dict[int, bytes]):
        self.path, self.meta = path, meta
        self.count, self.edges = count, edges

    @property
    def name(self) -> str:
        return self.path.name


def build_joincheck(joined: Path, segments: list[Path],
                    tol: float, exit_tol: int) -> Found:
    """Verify ``joined`` against its claimed ``segments`` (in
    assembly order); refusals land before any decode."""
    fail = {"problems": 1, "found": 0}

    def bad(msg: str) -> Found:
        return Found(lines=[msg], status="FAIL", fields=fail)

    if shutil.which("ffmpeg") is None or shutil.which("ffprobe") is None:
        return bad("ffmpeg and ffprobe are not on PATH; join "
                   "verification cannot run without them")
    if not joined.is_file():
        return bad(f"Joined file not found: {joined}. "
                   f"Nothing was checked.")
    if len(segments) < 2:
        return bad("joincheck needs at least two segments — a "
                   "join has a boundary or it is not a join. "
                   "Nothing was checked.")
    for seg in segments:
        if not seg.is_file():
            return bad(f"Segment not found: {seg}. "
                       f"Nothing was checked.")
    try:
        seqframes._pil()
        jmeta = probe_frames(joined)
        if jmeta["w"] <= 0 or jmeta["h"] <= 0:
            raise ClipError(
                f"{joined} has no real video stream: ffprobe "
                f"reports {jmeta['w']}x{jmeta['h']}")
        segs: list[_Seg] = []
        for seg in segments:
            meta = probe_frames(seg)
            count, edges = seqframes.collect_edges(
                seg, meta["w"], meta["h"], 2, 2)
            segs.append(_Seg(seg, meta, count, edges))
    except ClipError as exc:
        return bad(str(exc))
    width, height = jmeta["w"], jmeta["h"]
    bounds: list[tuple[int, int]] = []
    acc = 0
    for k in range(1, len(segs)):
        acc += segs[k - 1].count
        bounds.append((acc, k))
    want: set[int] = set()
    for at, _k in bounds:
        want.update(i for i in (at - 2, at - 1, at, at + 1) if i >= 0)
    try:
        jcount, jframes = seqframes.collect(
            joined, width, height, frozenset(want), tail=1)
    except ClipError as exc:
        return bad(str(exc))
    lines = [f"joincheck {joined} against {len(segs)} segments "
             f"(all counts by sequential decode)"]
    fields: dict = {"problems": 0, "found": 0}
    problems = 0

    def verdict(ok: bool) -> str:
        nonlocal problems
        fields["found"] += 1
        if not ok:
            problems += 1
        return "PASS" if ok else "FAIL"

    total = sum(s.count for s in segs)
    counts = " + ".join(str(s.count) for s in segs)
    lines.append(
        f"frames: {verdict(jcount == total)} — the joined file "
        f"holds {jcount} frames; the segments hold {total} "
        f"({counts})")
    bfields: list[dict] = []
    for at, k in bounds:
        left, right = segs[k - 1], segs[k]
        brow: dict = {"at": at, "left": left.name,
                      "right": right.name, "frames": []}
        bfields.append(brow)
        if (left.meta["w"], left.meta["h"]) != (width, height) or \
                (right.meta["w"], right.meta["h"]) != (width, height):
            lines.append(
                f"boundary {at}: {verdict(False)} — a segment's "
                f"frame size differs from the joined file's "
                f"{width}x{height} ({left.name} is "
                f"{left.meta['w']}x{left.meta['h']}, {right.name} "
                f"is {right.meta['w']}x{right.meta['h']}); frames "
                f"of different sizes cannot be the same")
            brow["ok"] = False
            continue
        sep = seqframes.mean_abs_diff(
            left.edges[left.count - 1], right.edges[0], width, height)
        if sep <= 2 * tol:
            lines.append(
                f"boundary {at}: {verdict(False)} — the two sides "
                f"are too alike to classify: the last frame of "
                f"{left.name} and the first of {right.name} differ "
                f"by {sep:.2f} on average, at or under twice the "
                f"{tol:g} tolerance, so no frame can be proved "
                f"to sit on its own side")
            brow["ok"] = False
            continue
        ok_all = True
        checks = [(at - 2, left, left.count - 2, right, 0),
                  (at - 1, left, left.count - 1, right, 0),
                  (at, right, 0, left, left.count - 1),
                  (at + 1, right, 1, left, left.count - 1)]
        for jidx, own, local, other, olocal in checks:
            if jidx < 0 or local < 0 or local >= own.count:
                continue
            if jidx not in jframes:
                lines.append(
                    f"frame {jidx}: {verdict(False)} — the joined "
                    f"file ends before this frame; the boundary "
                    f"the segments imply is past its end")
                ok_all = False
                brow["frames"].append({"index": jidx, "ok": False})
                continue
            d_own = seqframes.mean_abs_diff(
                jframes[jidx], own.edges[local], width, height)
            d_other = seqframes.mean_abs_diff(
                jframes[jidx], other.edges[olocal], width, height)
            ok = d_own <= tol
            ok_all = ok_all and ok
            brow["frames"].append(
                {"index": jidx, "side": own.name, "frame": local,
                 "mean_diff": round(d_own, 3), "ok": ok})
            if ok:
                lines.append(
                    f"frame {jidx}: PASS — it is {own.name} "
                    f"frame {local} (mean diff {d_own:.2f}, "
                    f"tolerance {tol:g}); the other side is "
                    f"{d_other:.2f} away")
                verdict(True)
            elif d_other <= tol:
                lines.append(
                    f"frame {jidx}: {verdict(False)} — it is the "
                    f"other side's frame: it matches {other.name} "
                    f"frame {olocal} (mean diff {d_other:.2f}) "
                    f"and sits {d_own:.2f} from {own.name} "
                    f"frame {local}, where the assembly puts it")
            else:
                lines.append(
                    f"frame {jidx}: {verdict(False)} — it matches "
                    f"neither side: {d_own:.2f} from {own.name} "
                    f"frame {local}, {d_other:.2f} from "
                    f"{other.name} frame {olocal}, both over the "
                    f"{tol:g} tolerance — a blend or a foreign "
                    f"frame")
        brow["ok"] = ok_all
    last = segs[-1]
    if (last.meta["w"], last.meta["h"]) != (width, height) or \
            jcount == 0:
        lines.append(
            f"exit frame: {verdict(False)} — the last segment's "
            f"frame size differs from the joined file's")
        fields["exit_max_diff"] = None
    else:
        exit_max = seqframes.max_abs_diff(
            jframes[jcount - 1], last.edges[last.count - 1],
            width, height)
        fields["exit_max_diff"] = exit_max
        lines.append(
            f"exit frame: {verdict(exit_max <= exit_tol)} — the "
            f"joined file's last frame against {last.name} "
            f"frame {last.count - 1}: max channel diff {exit_max} "
            f"(the contract allows at most {exit_tol})")
    fields.update({"joined_frames": jcount,
                   "segment_frames": [s.count for s in segs],
                   "boundaries": bfields, "problems": problems})
    return Found(lines=lines,
                 status="FAIL" if problems else "PASS",
                 fields=fields)


def joincheck(ctx) -> tuple[str, dict]:
    a = ctx.args
    tol = getattr(a, "tol", None)
    exit_tol = getattr(a, "exit_tol", None)
    found = build_joincheck(
        Path(str(getattr(a, "joined", "") or "")),
        [Path(str(s)) for s in (getattr(a, "segments", None) or [])],
        3.0 if tol is None else float(tol),
        0 if exit_tol is None else int(exit_tol))
    ctx.out.extend(found.lines)
    return found.status, found.fields
