"""``gameright media frames``: still frames sampled from a clip by
position — the head/mid/tail verification stills, in one command.

The Video B and Isekai productions kept re-deriving this as ad-hoc
ffmpeg/PIL one-liners in a scratch dir: pull the first, middle and
last frames of a rendered clip as stills so a reviewer (human or
``shot review``) can check the ends and the middle without scrubbing
the film. Issue #380 gave that one-liner a home. The sampling
*discipline* — which positions a check needs, what to look for in
them — is protocol, not code, and stays out of this tool.

Positions (``--at``, repeatable; the default is the named trio):
``head`` / ``mid`` / ``tail`` (first, middle, last frame), ``NN%``
(a percent through the clip), ``NNs`` (a time in seconds), ``fNN``
(a frame index, 0-based). Every position is resolved against the
probed frame count *before* anything is written: a spec outside
the grammar, a percent past 100, a time past the end, or a frame
index the clip does not have refuses in plain words with nothing
written. Frames are extracted by exact frame number (ffmpeg's
``select`` filter), so the manifest's frame index is the frame in
the file, not a keyframe a seek landed near. Each frame lands as
``<clip stem>-<label>.png`` and earns one manifest line in the
result — source, frame index, timestamp, path. Renders stage as
``.part`` files and move into place only once every frame is out,
so a failed run leaves no half-set behind (clip's F3 lesson).
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
from pathlib import Path

from gameright.core.found import Found, _rel, _root

from .clip import ClipError, _run

DEFAULT_AT = ("head", "mid", "tail")

_PERCENT = re.compile(r"^(\d+(?:\.\d+)?)%$")
_SECONDS = re.compile(r"^(\d+(?:\.\d+)?)s$")
_FRAME = re.compile(r"^f(\d+)$")
_GRAMMAR = (
    "use head, mid or tail, a percent like 25%, a time like 12.5s, "
    "or a frame index like f40"
)


def _rate(raw: object) -> float:
    """An ffprobe frame-rate string (``30000/1001``) as a float;
    0.0 when it names no usable rate."""
    parts = str(raw or "").split("/")
    try:
        if len(parts) == 2:
            return int(parts[0]) / max(1, int(parts[1]))
        return float(parts[0])
    except ValueError:
        return 0.0


def probe_frames(path: Path) -> dict:
    """{w, h, fps, sec, frames} of the first video stream — clip's
    ``info`` plus the frame count positions resolve against: the
    stream's ``nb_frames`` when ffprobe counted them, else
    duration x fps."""
    p = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
         "stream=width,height,avg_frame_rate,r_frame_rate,nb_frames:format=duration",
         "-of", "json", str(path)],
        capture_output=True, text=True,
    )
    if p.returncode != 0:
        raise ClipError(f"ffprobe failed on {path}")
    try:
        d = json.loads(p.stdout)
        st, fm = d["streams"][0], d.get("format") or {}
    except (ValueError, KeyError, IndexError):
        raise ClipError(f"ffprobe found no video stream in {path}") from None
    fps = _rate(st.get("avg_frame_rate")) or _rate(st.get("r_frame_rate"))
    if fps <= 0:
        raise ClipError(
            f"ffprobe reported an unusable frame rate "
            f"{st.get('avg_frame_rate')!r} in {path}"
        )
    try:
        sec = float(fm.get("duration") or 0)
    except (TypeError, ValueError):
        sec = 0.0
    raw_frames = str(st.get("nb_frames") or "")
    frames = int(raw_frames) if raw_frames.isdigit() else round(sec * fps)
    if frames <= 0:
        raise ClipError(
            f"ffprobe could not count the frames in {path} "
            f"(duration {sec}s at {fps} fps); there is nothing to sample"
        )
    return {
        "w": int(st["width"]), "h": int(st["height"]),
        "fps": round(fps, 3), "sec": round(sec, 3), "frames": frames,
    }


def resolve_position(spec: str, meta: dict) -> tuple[str, int]:
    """One ``--at`` spec -> (label, frame index), or a ClipError in
    plain words. Labels name the output file, so they keep the
    spec's own shape: ``25%`` files as ``25pct``, the rest as given."""
    frames, fps, sec = meta["frames"], meta["fps"], meta["sec"]
    text = str(spec).strip().lower()
    if text in ("head", "mid", "tail"):
        return text, {"head": 0, "mid": frames // 2, "tail": frames - 1}[text]
    m = _PERCENT.match(text)
    if m:
        pct = float(m.group(1))
        if pct > 100:
            raise ClipError(
                f"--at {spec}: {m.group(1)}% is past the end of the clip; "
                f"a percent runs from 0% (the head) to 100% (the tail)"
            )
        return f"{m.group(1)}pct", round(pct / 100 * (frames - 1))
    m = _SECONDS.match(text)
    if m:
        at = float(m.group(1))
        if at > sec:
            raise ClipError(
                f"--at {spec}: {m.group(1)}s is past the end of the clip "
                f"({sec:.3f}s); the last frame is the tail"
            )
        return f"{m.group(1)}s", min(round(at * fps), frames - 1)
    m = _FRAME.match(text)
    if m:
        index = int(m.group(1))
        if index >= frames:
            raise ClipError(
                f"--at {spec}: the clip has {frames} frames "
                f"(f0 to f{frames - 1}); there is no frame f{index}"
            )
        return f"f{index}", index
    raise ClipError(f"--at {spec!r} names no position: {_GRAMMAR}")


def _grab(source: Path, index: int, dest: Path) -> None:
    """Extract exactly frame ``index`` of ``source`` as a PNG."""
    _run(["-i", str(source), "-vf", f"select='eq(n\\,{index})'",
          "-fps_mode", "vfr", "-frames:v", "1", str(dest)])


def build_frames(root: Path, source: Path, specs: list[str],
                 out: Path | None) -> Found:
    """Sample the ``specs`` positions of ``source`` into ``out``
    (default ``<root>/_logs/frames``). All validation happens before
    the first write; a failure at any point writes no frames."""
    fail = {"problems": 1, "found": 0}
    if shutil.which("ffmpeg") is None or shutil.which("ffprobe") is None:
        return Found(
            lines=["ffmpeg and ffprobe are not on PATH; frame sampling "
                   "cannot run without them."],
            status="FAIL", fields=fail,
        )
    if not source.is_file():
        return Found(
            lines=[f"Clip not found: {source}. Nothing was written."],
            status="FAIL", fields=fail,
        )
    try:
        meta = probe_frames(source)
    except ClipError as exc:
        return Found(lines=[str(exc)], status="FAIL", fields=fail)
    if meta["w"] <= 0 or meta["h"] <= 0:
        # Clip's invented-stream guard: a text file named .png
        # probes as a 0x0 "video" stream, which has no frames.
        return Found(
            lines=[f"frames: {source} has no real video stream: "
                   f"ffprobe reports {meta['w']}x{meta['h']}."],
            status="FAIL", fields=fail,
        )
    wanted: list[tuple[str, int]] = []
    seen: set[str] = set()
    try:
        for spec in specs or list(DEFAULT_AT):
            label, index = resolve_position(spec, meta)
            if label not in seen:
                seen.add(label)
                wanted.append((label, index))
    except ClipError as exc:
        return Found(
            lines=[f"{exc}. Nothing was written."],
            status="FAIL", fields=fail,
        )
    dest_dir = out if out is not None else root / "_logs" / "frames"
    try:
        dest_dir.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        return Found(
            lines=[f"frames: the output folder {dest_dir} cannot be "
                   f"created ({exc.strerror or exc}). Nothing was written."],
            status="FAIL", fields=fail,
        )
    staged: list[tuple[Path, Path]] = []
    try:
        for label, index in wanted:
            dest = dest_dir / f"{source.stem}-{label}.png"
            part = dest.with_name(f"{dest.stem}.part{dest.suffix}")
            _grab(source, index, part)
            if not part.is_file():
                raise ClipError(
                    f"ffmpeg wrote no frame for {label} (frame {index})"
                )
            staged.append((part, dest))
    except ClipError as exc:
        for part, _dest in staged:
            if part.is_file():
                part.unlink()
        return Found(
            lines=[f"{exc}. No frames were written."],
            status="FAIL", fields=fail,
        )
    rows: list[dict] = []
    lines = [
        f"frames {source} ({meta['w']}x{meta['h']}, {meta['fps']} fps, "
        f"{meta['frames']} frames, {meta['sec']:.3f}s)"
    ]
    for (part, dest), (label, index) in zip(staged, wanted):
        os.replace(part, dest)
        at = round(index / meta["fps"], 3)
        rows.append({"label": label, "frame": index, "sec": at,
                     "path": _rel(root, dest)})
        lines.append(
            f"{label}: {source} frame {index} at {at:.3f}s "
            f"-> {_rel(root, dest)}"
        )
    return Found(
        lines=lines,
        status="PASS",
        fields={"clip": str(source), "out": _rel(root, dest_dir),
                "frames": rows, "count": len(rows),
                "problems": 0, "found": len(rows)},
    )


# ---------------------------------------------------------------------------
# handler — thin registry adapter
# ---------------------------------------------------------------------------


def frames(ctx) -> tuple[str, dict]:
    given = str(getattr(ctx.args, "out", "") or "")
    found = build_frames(
        _root(ctx),
        Path(str(getattr(ctx.args, "clip", "") or "")),
        [str(s) for s in (getattr(ctx.args, "at", None) or [])],
        Path(given) if given else None,
    )
    ctx.out.extend(found.lines)
    return found.status, found.fields
