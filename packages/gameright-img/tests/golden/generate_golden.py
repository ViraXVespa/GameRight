#!/usr/bin/env python3
"""Regenerate the golden set: source plates + truth mattes.

    PYTHONPATH=packages/gameright-img/src python3 packages/gameright-img/tests/golden/generate_golden.py

The demo's keytest made its truth mattes by keying the real plates once
(`media.py keytest --make-truth`) and pinning the results; this is the
standalone equivalent. Each golden is a synthetic RGB painting of a
subject on a clean magenta plate (the source plate, committed under
sources/). The truth matte is the keyer's output on that source plate,
committed under truth/. The paintings are synthetic because the demo's
real plates are game art; the subjects keep the demo goldens' hard
cases: a thin metal piece (nail), foliage with a trunk (tree), thin
dark branching lines (crack), and a glow with a soft rim (wisp).

Truths pin behaviour; they are not hand-painted ground truth. Only
regenerate when a keyer change is intentional, and review the diff —
regenerating to make a failing test pass defeats the set.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from imglib import matte

HERE = Path(__file__).resolve().parent
PLATE = (255, 0, 255)


def _down(im: Image.Image, f: int = 4) -> Image.Image:
    return im.resize((im.width // f, im.height // f), Image.Resampling.LANCZOS)


def nail() -> Image.Image:
    im = Image.new("RGB", (800, 800), PLATE)
    d = ImageDraw.Draw(im)
    d.line([(240, 120), (440, 600)], fill=(90, 95, 105), width=36)
    d.polygon([(192, 88), (336, 72), (320, 152), (208, 160)], fill=(120, 125, 135))
    d.line([(440, 600), (472, 688)], fill=(70, 75, 85), width=12)
    return _down(im)


def tree() -> Image.Image:
    rng = np.random.default_rng(11)
    im = Image.new("RGB", (880, 880), PLATE)
    d = ImageDraw.Draw(im)
    d.polygon([(416, 480), (464, 480), (452, 820), (428, 820)], fill=(96, 66, 36))
    for _ in range(46):
        cx, cy = rng.normal(440, 120), rng.normal(312, 96)
        r = rng.uniform(40, 96)
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(40, int(rng.uniform(70, 120)), 42))
    return _down(im)


def crack() -> Image.Image:
    rng = np.random.default_rng(4)
    im = Image.new("RGB", (800, 800), PLATE)
    d = ImageDraw.Draw(im)
    pts = [(80, 400)]
    x, y = 80, 400
    while x < 720:
        x += int(rng.uniform(32, 72))
        y += int(rng.uniform(-56, 60))
        pts.append((x, y))
    d.line(pts, fill=(25, 20, 18), width=24)
    for bx, by in pts[2:-1:2]:
        d.line([(bx, by), (bx + int(rng.uniform(-32, 32)), by + int(rng.uniform(56, 120)))],
               fill=(25, 20, 18), width=8)
    return _down(im)


def wisp() -> Image.Image:
    """Bright solid core, thin glow rim blending to the plate, short tail."""
    h = w = 200
    yy, xx = np.mgrid[:h, :w].astype(np.float32)
    r = np.sqrt((xx - 100) ** 2 + (yy - 92) ** 2)
    core = np.clip((46 - r) / 10, 0, 1)  # solid inside ~36, rim 36..46
    tail = (np.clip(1 - np.abs(xx - 100) / 9, 0, 1) * np.clip((yy - 118) / 46, 0, 1)
            * np.clip((168 - yy) / 14, 0, 1) * (yy > 118))
    glow = np.maximum(core, tail * 0.85)
    body = np.dstack([np.full((h, w), 168.0), np.full((h, w), 226.0), np.full((h, w), 255.0)])
    plate = np.dstack([np.full((h, w), 255.0), np.zeros((h, w)), np.full((h, w), 255.0)])
    out = body * glow[..., None] + plate * (1 - glow[..., None])
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))


PAINTERS = {"nail": nail, "tree": tree, "crack": crack, "wisp": wisp}


def main() -> int:
    (HERE / "sources").mkdir(exist_ok=True)
    (HERE / "truth").mkdir(exist_ok=True)
    for name, paint in PAINTERS.items():
        src = paint()
        src.save(HERE / "sources" / f"{name}.png")
        truth, _ = matte.key(src)
        truth.save(HERE / "truth" / f"{name}.png")
        print(f"{name}: source {src.size}, truth {truth.size}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
