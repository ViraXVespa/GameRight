"""Programmatic eyes: compact text facts about an image (plus optional annotated PNGs).

Every function returns plain data; `fmt_*` turn it into short text. Text formatters (fmt_*) keep the output short.
  describe  size, alpha coverage, content box, margins, palette
  regions   element boxes (components) with layout checks: off-screen, clipped, overlap, alignment, spacing
  contrast  WCAG ratio of a box (text vs its background) and the safe-area check
  grid / zoom   labeled coordinate overlay, crop + zoom
  find      locate a template or sprite (OpenCV matchTemplate)
  halo      colour bleed on the rim of a keyed image; edge density
  motion    changed-pixel % per frame across a sequence
"""
from __future__ import annotations
from .contrast import (
    contrast,  # noqa: F401
    fmt_contrast,  # noqa: F401
    grid_overlay,  # noqa: F401
    zoom,  # noqa: F401
)
from .describe import (
    content_mask,  # noqa: F401
    describe,  # noqa: F401
    fmt_describe,  # noqa: F401
    regions,  # noqa: F401
)
from .find import (
    find,  # noqa: F401
    fmt_halo,  # noqa: F401
    fmt_motion,  # noqa: F401
    halo,  # noqa: F401
    motion,  # noqa: F401
    rim,  # noqa: F401
)
from .layout import (
    annotate,  # noqa: F401
    fmt_layout,  # noqa: F401
    layout,  # noqa: F401
)
