"""imglib — shared image library (Pillow, numpy and OpenCV).

Standalone package, extracted from the WhatDwellsBelow demo's tools
(see the package README for provenance). Import-only:

    from imglib import imgio, geom, color, key, compare, look

Modules: imgio (load/save, MAGENTA), geom (bbox, crop, fit, scale, flip, grid), color (distance, background
refs, palette, contrast), key (plate mask, plate remap, key entry points), matte (the staged keyer), compare
(pixel diff, heatmap, score, montage), look (describe / layout / contrast / anchors / halo / motion for a
model that cannot see well), overlay (post-key pixel-text overlays; the 5x7 glyph table is bundled in
imglib.glyphs), grid, band. Dependencies: Pillow, numpy, OpenCV — declared in the package's pyproject.toml.

OpenCV is required. Importing imglib without it stops with the install command,
so no tool silently takes a slower or different path.
"""
from __future__ import annotations

try:
    import cv2  # noqa: F401
except ImportError as exc:  # pragma: no cover
    raise SystemExit(
        "error: imglib needs OpenCV (cv2). Install: python -m pip install opencv-python-headless "
        "(or install the package with its dependencies: python -m pip install gameright-img)"
    ) from exc
HAVE_CV2 = True

def require_cv2(what: str) -> None:
    """Raise SystemExit with an install hint when OpenCV is missing."""
    if not HAVE_CV2:
        raise SystemExit(
            f"error: {what} needs OpenCV (cv2). Install: python -m pip install opencv-python-headless "
            "(or install the package with its dependencies: python -m pip install gameright-img)"
        )
