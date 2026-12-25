"""``gameright media clip``: ffmpeg clip edits for gameplay videos.

The video half of the demo's media.py that stays in the tools repo
(audit decision 13): ``media.py clip`` was a thin ffmpeg wrapper —
trim, crossfade join, captions, side-by-side before/after, X/GIF
export — plus the framing/overlay ops in its clip_fx layer (crop,
zoom, fit, wipe, pip, mark). Those ops are ported here, rebuilt on
the registry contract (one RESULT line, stdout budget, plain-words
failures). ffmpeg/ffprobe do the work; this module builds the filter
graphs, exactly as the demo's clip_base/clip_fx did.

The compose layer (``spec``, ``montage``, ``ba``, ``punch``,
``callout``, the promo styling of wipe/ba, and the portrait
subject-tracking fills ``--fill track|focus|box``) lives in the
sibling modules promo / track / compose, which
build on the primitives here; the ops are dispatched from
``build_clip`` below. ``encode_seq`` (PNG sequence -> MP4) is left
out: it was clip_base surface for the shots movie code, and belongs
to the shot group's port, not this one.

Inputs are paths as given (never resolved under --root); --root only
places the default output folder (``<root>/_logs/clip/``) and the
``tools/data/movies.json`` that named --box regions read. Outputs are
never committed anywhere by this command — it writes the one file it
is asked for. Captions use --font, else the platform's default
sans: fontconfig's match where fontconfig stands, and on
Windows a font file from the platform's font directories
(fontconfig does not exist there).
"""
from __future__ import annotations
import subprocess
from .build import (
    build_clip,  # noqa: F401
    clip,  # noqa: F401
)
from .effects import (
    change_box,  # noqa: F401
    mark,  # noqa: F401
    pip,  # noqa: F401
    wipe,  # noqa: F401
)
from .formats import (
    ClipError,  # noqa: F401
    H264,  # noqa: F401
    OPS,  # noqa: F401
    SIZES,  # noqa: F401
    TRANSITIONS,  # noqa: F401
    X_MAX,  # noqa: F401
    _ffmpeg_extensions,  # noqa: F401
    _ffmpeg_version,  # noqa: F401
    _ffmpeg_version_probed,  # noqa: F401
    _run,  # noqa: F401
    ffmpeg_version,  # noqa: F401
)
from .ops import (
    box_px,  # noqa: F401
    crop,  # noqa: F401
    encode_seq,  # noqa: F401
    fit,  # noqa: F401
    join,  # noqa: F401
    region,  # noqa: F401
    trim,  # noqa: F401
    zoom,  # noqa: F401
)
from .output import (
    export,  # noqa: F401
    sbs,  # noqa: F401
)
from .probe import (
    aspect_box,  # noqa: F401
    info,  # noqa: F401
    load_movies,  # noqa: F401
    size_of,  # noqa: F401
)
from .text import (
    _font,  # noqa: F401
    caption,  # noqa: F401
)
