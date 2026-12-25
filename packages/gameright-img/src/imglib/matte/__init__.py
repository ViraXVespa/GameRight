"""Chroma-plate keyer: clean plate, trimap, one alpha solve, decontaminate. OpenCV is required.

Order (each stage can dump a debug PNG through `debug=dir`):
  1 plate    border pixels on the plate hue are clustered (YCrCb chroma, median + MAD); the sure plate is the border
             flood within noise of the LOCAL plate; B(x) = that plate inpainted under the subject and smoothed
             (a per-pixel clean plate, so drift and gradients such as B 153..243 are followed)
  2 trimap   background = sure plate (border flood plus enclosed plate pockets); unknown = the edge band (`band`
             px) plus plate-tinted regions (magenta excess >= TINT of the plate's) reaching the plate or holding a
             near-plate seed, except deep inside (DEEP x band); foreground = the rest
  3 alpha    one solve over the unknown band: projection of I - B onto F - B (F = the paint behind the edge,
             carried outward), raised to the least alpha that keeps F in gamut (colour-to-alpha). Only alpha within
             the plate's own noise goes to 0. No snapping, no thresholds near opaque.
  4 colour   decontaminate F = (I - (1 - a) B) / a; faint pixels lean to the carried paint colour; magenta excess
             on mixed pixels and the edge band limited to the paint's own (spill)
Full resolution only. Shrinking (premultiplied box) and the alpha policy are geom's job, after this.
"""
from __future__ import annotations
from .alpha import (
    colour_field,  # noqa: F401
    despill,  # noqa: F401
    edge_frame,  # noqa: F401
    solve_alpha,  # noqa: F401
)
from .key import key  # noqa: F401
from .plate import (
    DEEP,  # noqa: F401
    MIN_T,  # noqa: F401
    NOISE_K,  # noqa: F401
    PLATE_HUE,  # noqa: F401
    POCKET,  # noqa: F401
    RING_K,  # noqa: F401
    TINT,  # noqa: F401
    background,  # noqa: F401
    clean_plate,  # noqa: F401
    excess,  # noqa: F401
    plate_colour,  # noqa: F401
)
