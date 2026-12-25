"""``gameright media sfx``: placeholder SFX wavs from a cue spec.

The audio half of the demo's media.py that stays in the tools repo
(audit decision 13): ``media.py sfx`` rendered placeholder sound
effects from ``tools/data/sfx-cues.json`` — one JSON entry per cue,
each a small synth graph (sine / noise / mix / cat). The generative
half of media.py is DepthDriver's now; this synth is a game-agnostic
utility with no model or image involvement, so it lives here.

The rendering is a faithful port of the demo's audio_lib + make_sfx
and MUST stay byte-identical to the wavs the demo produced: mono
22.05 kHz 16-bit, the same sine/noise formulas (including the float
seed arithmetic in the noise LCG), the same clip-and-scale writer.
The test suite pins two graphs to sha256 goldens rendered by the
demo's own code. Change a formula here only with a
regenerate-and-diff proof against the game repo's committed wavs
(``--check`` is that proof, run against the game tree).

Modes: write (default), ``--check`` (render to a temp dir and compare
with the written wavs; write nothing), ``--list`` (cue names only),
``--dry-run`` (report what would be written). ``--only`` and
``--prefix`` filter the cue set. A missing or malformed spec, and
unknown ``--only`` names, fail in plain words — nothing is written.
"""
from __future__ import annotations
from ..track import _is_number
from .build import (
    build_sfx,  # noqa: F401
    sfx,  # noqa: F401
)
from .cues import (
    load_cues,  # noqa: F401
    select_cues,  # noqa: F401
    split_names,  # noqa: F401
)
from .synth import (
    DEFAULT_OUT_DIR,  # noqa: F401
    DEFAULT_SPEC,  # noqa: F401
    MAX_LISTED,  # noqa: F401
    SR,  # noqa: F401
    mix,  # noqa: F401
    noise,  # noqa: F401
    render,  # noqa: F401
    sine,  # noqa: F401
    wav_bytes,  # noqa: F401
    write_wav,  # noqa: F401
)
