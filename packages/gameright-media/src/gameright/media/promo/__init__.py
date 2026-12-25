"""Promo styling for ``gameright media clip`` — ported from the demo's
clip_promo.py.

The promo before/after wipe (used by ``clip wipe|ba --style promo``):
one dominant label chip (big word + small subline) bottom-left that
crossfades BEFORE -> AFTER while the divider crosses the middle, a
smootherstep sweep with a glowing divider and round grip, then an
optional end card (last frame blurred and darkened, title + subline
fading up). Overlays are drawn once with Pillow and slid or faded by
ffmpeg. Also here: the chip/card drawing the compose layer shares,
the comparison recipe sidecar a baked promo wipe leaves behind, and
the deferred native identity chips (``identities``) the portrait
comparison rebuild draws last.

Like the demo, the drawing needs Pillow; without it these functions
raise ClipError in plain words (the same shape as ``clip mark``).
"""
from __future__ import annotations
from .draw import (
    _f,  # noqa: F401
    COL,  # noqa: F401
    GOLD,  # noqa: F401
    INK,  # noqa: F401
    _pil,  # noqa: F401
    card,  # noqa: F401
    chip,  # noqa: F401
    grip,  # noqa: F401
    resize_rgba,  # noqa: F401
)
from .identity import (
    identities,  # noqa: F401
    identity_space,  # noqa: F401
)
from .wipe import (
    _digest,  # noqa: F401
    _ease,  # noqa: F401
    _end_backdrop,  # noqa: F401
    _t_at,  # noqa: F401
    recipe,  # noqa: F401
    wipe,  # noqa: F401
)
from ..clip import ffmpeg_version, info, _font, _run  # noqa: F401
