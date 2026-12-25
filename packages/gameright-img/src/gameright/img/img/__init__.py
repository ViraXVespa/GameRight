"""``gameright img``: the thin command surface over the imglib package.

PR #8 extracted the demo's image library as the standalone package
``packages/imglib`` and deliberately built no commands over it —
"extraction first; a thin ``gameright`` command surface is a separate
decision". This module is that decision, taken when Vira directed
completing the remaining tools work (2026-12-07). The GameRight
reorganization (steps 4+6) then folded the library into this
toolset's own distribution, ``gameright-img``: the surface
(``gameright.img``) and the library (the top-level ``imglib``
import package, unchanged name) ship in one dist, and this module
still reaches the library lazily, per command. It is a front door,
not a reimplementation: the library does every pixel of the work and
these commands only parse, call, and report, in the house contract
(one RESULT line, stdout budget, plain-words failures).

    key     key one chroma plate to alpha (imglib.matte, the staged
            keyer the demo's sprite pipeline keyed with)
    remap   repaint a generated plate to exact #FF00FF
            (imglib.key.remap_plate — the demo's media.py plate-remap)
    matte   inspect a keyed picture: alpha facts plus the plate-bleed
            halo check (imglib.look)
    compare pixel diff with the library's metrics (imglib.compare —
            score, changed share, regions; NOT the shot group's
            stdlib diff, which is game-shot evidence tooling)
    info    describe an image: size, alpha, content box, palette
            (imglib.look.describe)

The demo's usage is the spec: plate-remap took explicit paths
("No --root: explicit-path tool, exempt by design"), and so do these —
paths are arguments, like ``gameright shot diff``/``crop``/``inspect``.

DEPENDENCY HONESTY. This module imports nothing outside the standard
library at module level. imglib and its deps (Pillow, numpy, OpenCV —
declared in this distribution's own pyproject, beside the surface)
are imported lazily, per command, through ``_load_imglib``: an
installed imglib wins; otherwise this checkout's
``packages/gameright-img/src`` — the src root this very module lives
under, which carries the library beside the surface — is put on the
path (the bridge-test convention in tests/test_gameright_img_package.py).
When the package or a dep is absent the command FAILs in plain words
naming what is missing and the install command — never a traceback,
never a silent skip.
"""
from __future__ import annotations
import importlib
import importlib.util
from .compare import (
    build_compare,  # noqa: F401
    compare_cmd,  # noqa: F401
)
from .info import (
    build_info,  # noqa: F401
    info_cmd,  # noqa: F401
)
from .key import (
    build_key,  # noqa: F401
    key_cmd,  # noqa: F401
)
from .loader import (
    INSTALL,  # noqa: F401
    ImgError,  # noqa: F401
    _missing_names,  # noqa: F401
    _package_src,  # noqa: F401
    _src_root_from,  # noqa: F401
)
from .matte import (
    build_matte,  # noqa: F401
    matte_cmd,  # noqa: F401
)
from .remap import (
    build_remap,  # noqa: F401
    remap_cmd,  # noqa: F401
)
