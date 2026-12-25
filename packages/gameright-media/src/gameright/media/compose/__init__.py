"""Composed promo edits for ``gameright media clip`` — ported from the
demo's clip_compose.py (promo / track hold its layers):

  punch     punch-in: ease into a box, hold, ease back out (zoom with back)
  callout   a box or ring (style) plus a promo chip label, optional
            leader line, staggered fade over [start, end]
  montage   clips joined with crossfades, each opening with its own
            chip title (top-left, centred on portrait), optional end card
  ba        before/after recipe: finds what changed; a small change
            gets zoom + wipe, a big one side by side
  spec      a JSON edit list: {"in": CLIP | "montage": [CLIPS],
            "titles": [...], "steps": [{"op": punch|callout|caption|
            ba|export, ...}]} run in order, each step's output feeding
            the next (paths relative to the spec file)
"""
from __future__ import annotations
from .compare import (
    SMALL,  # noqa: F401
    SUBTLE,  # noqa: F401
    _step,  # noqa: F401
    ba,  # noqa: F401
)
from .effects import (
    Run,  # noqa: F401
    callout,  # noqa: F401
    focus_region,  # noqa: F401
    portrait_step,  # noqa: F401
    punch,  # noqa: F401
)
from .montage import montage  # noqa: F401
from .spec import spec  # noqa: F401
