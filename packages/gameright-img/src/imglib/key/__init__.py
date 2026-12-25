"""Chroma-plate helpers: plate mask, plate remap to #FF00FF, and the key entry points.

The keyer itself is imglib.matte (staged: denoise, plate, trimap, unmix, despill). key_to_alpha and punch
call it. remap_plate and plate_mask stay for media.py plate-remap and media.py keyed-region.
"""
from __future__ import annotations
from .components import (
    components,  # noqa: F401
    dilate,  # noqa: F401
    fill_pockets,  # noqa: F401
    flood_border,  # noqa: F401
)
from .plate import (
    KEY_RGB,  # noqa: F401
    LAB_TOL,  # noqa: F401
    PLATE_HUE,  # noqa: F401
    POCKET_FRAC,  # noqa: F401
    hue_band,  # noqa: F401
    plate_amount,  # noqa: F401
    plate_border_refs,  # noqa: F401
    plate_mask,  # noqa: F401
    rgb_dist,  # noqa: F401
)
from .remap import (
    key_to_alpha,  # noqa: F401
    pixelate,  # noqa: F401
    punch,  # noqa: F401
    remap_plate,  # noqa: F401
)
