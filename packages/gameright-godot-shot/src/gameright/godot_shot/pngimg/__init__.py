"""A small stdlib-only PNG codec: the image core the shot group needs.

The demo's shot tools lean on Pillow + numpy through its imglib; this
repo is stdlib-only, so the shot group carries its own codec instead.
It is deliberately narrow:

- Decode: 8- and 16-bit (16-bit keeps the high byte, matching what a
  Pillow ``convert("RGBA")`` shows), color types 0 (gray), 2 (RGB),
  3 (palette, with optional tRNS), 4 (gray+alpha), 6 (RGBA), all five
  row filters. Interlaced PNGs are refused with a plain error — Godot
  and Pillow write non-interlaced by default, and Adam7 support is a
  lot of machinery for files nothing here produces.
- Encode: 8-bit RGBA, filter-0 rows, zlib — enough for the diff and
  crop outputs the shot group writes.

Pixels are always returned as RGBA bytes, row-major, top row first —
the same layout ``PIL.Image.convert("RGBA").tobytes()`` produces,
which is what the demo's bake stamp hashes.

This module knows nothing about any game; it is an extraction
candidate alongside the contract kit.
"""
from __future__ import annotations
from .decode import (
    Image,  # noqa: F401
    PngError,  # noqa: F401
    SIGNATURE,  # noqa: F401
    decode,  # noqa: F401
    header,  # noqa: F401
    png_size,  # noqa: F401
    read,  # noqa: F401
)
from .encode import (
    encode,  # noqa: F401
    write,  # noqa: F401
)
