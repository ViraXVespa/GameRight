"""Geometry helpers: bbox, crop, fit, scale, flip, grid split.

Nearest-neighbour is only for sizing up. Sizing down is one premultiplied box (area) average; fit_like shrinks with shrink_art (interior kept exact).
The hard-edge rule is alpha_policy, applied once at output scale.
"""
from __future__ import annotations
from .alpha import (
    CRISP_HI,  # noqa: F401
    CRISP_LO,  # noqa: F401
    POLICIES,  # noqa: F401
    alpha_policy,  # noqa: F401
)
from .crop import (
    bbox,  # noqa: F401
    core_box,  # noqa: F401
    crop,  # noqa: F401
    flip,  # noqa: F401
)
from .fit import (
    GRID_TOL,  # noqa: F401
    fit_box,  # noqa: F401
    fit_like,  # noqa: F401
)
from .grid import (
    GRID_AGREE,  # noqa: F401
    detect_grid,  # noqa: F401
    grid_split,  # noqa: F401
)
from .resize import (
    DETAIL_L,  # noqa: F401
    resize_rgba,  # noqa: F401
    scale_nearest,  # noqa: F401
    shrink,  # noqa: F401
    shrink_art,  # noqa: F401
    shrink_detail,  # noqa: F401
)
