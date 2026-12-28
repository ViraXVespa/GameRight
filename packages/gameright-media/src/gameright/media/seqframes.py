"""Sequential-decode frame access: the engine under ``media
seqextract`` and ``media joincheck``.

ffmpeg's frame-counting filters keep their count inside the
filter graph, and the graph restarts that count where a joined
file changes stream parameters mid-stream — a resolution change
is enough. Measured on a constructed join (issue #385, the
production's final-v3 lesson in miniature: there,
``trim=end_frame=111`` passed 220 frames): on a 20 + 20 frame
join whose second segment changes size, ``select='eq(n,5)'``
fires twice — once per segment — ``select='eq(n,25)'`` never
fires, and ``trim=end_frame=25`` passes all 40 frames. The
frames are all there; the filters' count is what lies.

This engine never asks a filter to count. It decodes the stream
to raw frames through a pipe and counts the frames itself as
they pass, so frame N is the Nth frame the decoder produced.
A pinned ``scale`` keeps the frame size constant across a
parameter change; scaling converts format — it selects nothing,
drops nothing, duplicates nothing (``-fps_mode passthrough`` hands
each decoded frame through exactly once) — so the count stays
the decoder's own.
"""
from __future__ import annotations

import subprocess
from collections import deque
from pathlib import Path

from .clip import ClipError


def _pil():
    try:
        from PIL import Image, ImageChops
    except ImportError:
        raise ClipError(
            "the sequential frame engine needs Pillow (the PIL "
            "package) to hold and compare frames"
        ) from None
    return Image, ImageChops


def decode_frames(path: Path, width: int, height: int):
    """Yield ``(index, rgb bytes)`` for every frame of the first
    video stream, in decode order, at ``width`` x ``height``."""
    fsz = width * height * 3
    proc = subprocess.Popen(
        ["ffmpeg", "-v", "error", "-i", str(path), "-map", "0:v:0",
         "-vf", f"scale={width}:{height}", "-fps_mode", "passthrough",
         "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
        stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    index = 0
    err = b""
    try:
        while True:
            buf = proc.stdout.read(fsz)
            if len(buf) < fsz:
                break
            yield index, buf
            index += 1
    finally:
        if proc.stdout is not None:
            proc.stdout.close()
        proc.wait()
        if proc.stderr is not None:
            # stderr is drained and closed here, at the source, on
            # every path — success, failure, and a consumer
            # abandoning the generator alike. Left open it surfaced
            # downstream as an unclosed-file ResourceWarning naming
            # the consumer's line, not this one (issue #698).
            err = proc.stderr.read() or b""
            proc.stderr.close()
    if proc.returncode != 0:
        last = (err.decode(errors="replace").strip().splitlines()
                or ["?"])[-1]
        raise ClipError(f"ffmpeg could not decode {path}: {last}")


def collect(path: Path, width: int, height: int,
            want: frozenset[int] = frozenset(),
            tail: int = 0) -> tuple[int, dict[int, bytes]]:
    """Decode the whole stream, counting every frame; keep the
    frames whose index is in ``want`` plus the last ``tail``
    frames. Returns ``(count, {index: rgb bytes})``."""
    got: dict[int, bytes] = {}
    ring: deque = deque(maxlen=max(1, tail)) if tail else None
    count = 0
    for index, buf in decode_frames(path, width, height):
        count = index + 1
        if index in want:
            got[index] = buf
        if ring is not None:
            ring.append((index, buf))
    if ring:
        for index, buf in ring:
            got[index] = buf
    return count, got


def collect_edges(path: Path, width: int, height: int,
                  head: int, tail: int) -> tuple[int, dict[int, bytes]]:
    """``collect`` keeping the first ``head`` frames and the
    last ``tail`` frames — a segment's boundary evidence."""
    return collect(path, width, height,
                   frozenset(range(max(0, head))), tail)


def mean_abs_diff(a: bytes, b: bytes, width: int, height: int) -> float:
    """Mean per-channel absolute difference of two raw frames,
    0 (identical) to 255."""
    Image, ImageChops = _pil()
    diff = ImageChops.difference(
        Image.frombytes("RGB", (width, height), a),
        Image.frombytes("RGB", (width, height), b))
    hist = diff.histogram()
    total = 0
    for band in range(3):
        for value, n in enumerate(hist[band * 256:(band + 1) * 256]):
            total += value * n
    return total / (width * height * 3)


def max_abs_diff(a: bytes, b: bytes, width: int, height: int) -> int:
    """Largest per-channel absolute difference of two raw frames."""
    Image, ImageChops = _pil()
    diff = ImageChops.difference(
        Image.frombytes("RGB", (width, height), a),
        Image.frombytes("RGB", (width, height), b))
    return max(hi for _lo, hi in diff.getextrema())
