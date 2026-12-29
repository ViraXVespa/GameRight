"""The landscape a judge's census is derived against (issue #2639).

The dist-records census is a pure function of the installed tree
a process stands against — no act inside the process moves it —
so re-deriving it on every gated dispatch (the scaffold finish
checks, the starter's finish sequence, every in-process repeat
dispatch) re-bought an identical result at the metadata walk's
full price. This module carries the once-per-landscape form: the
derivation runs on a landscape's first gated read and stands for
every repeat read in the same landscape. The records it returns
are frozen dataclasses over frozensets: shared, never mutated.
"""

from __future__ import annotations

import os
import sys


#: The last derived census and the landscape it was derived
#: against: (facade function, sys.path, metadata fingerprint).
_CACHE: tuple[tuple, list] | None = None


def _landscape_key(derive) -> tuple:
    """The landscape a census is derived against, in one key.

    The derivation reads the installed distributions sighted on
    ``sys.path`` — every sighting stands as a ``.dist-info`` or
    ``.egg-info`` entry at the top level of a path directory (the
    venv's site-packages, the source trees' ``src`` dirs the
    suites put on the path, the tree root's own). The fingerprint
    names each such entry with its mtime, beside the path itself
    and the facade function the derivation is looked up through:
    a patched facade is a different function object, a moved
    path moves the tuple, and an install landing under a running
    process creates, removes, or rewrites a metadata entry — each
    moves the key, so the census derives fresh, exactly as an
    uncached read would. Listing the path directories costs a
    few dozen stats against the census's thousands.
    """
    marks: list[tuple[str, int]] = []
    for entry in sys.path:
        base = entry or os.getcwd()
        try:
            with os.scandir(base) as it:
                entries = list(it)
        except OSError:
            marks.append((base, -1))
            continue
        for item in entries:
            if item.name.endswith((".dist-info", ".egg-info")):
                try:
                    marks.append(
                        (item.path, item.stat(follow_symlinks=False).st_mtime_ns)
                    )
                except OSError:
                    marks.append((item.path, -1))
    return (derive, tuple(sys.path), tuple(sorted(marks)))


def cached_census(derive) -> list:
    """The census derived through ``derive``, once per landscape.

    The derivation is handed in, not imported: the records
    module's default read passes the facade's own
    ``dist_records``, where tests patch it — a patched facade is
    a different function object, so a fixtured landscape keys to
    the patch and is always read fresh through it.
    """
    global _CACHE
    key = _landscape_key(derive)
    cached = _CACHE
    if cached is not None and cached[0] == key:
        return cached[1]
    recs = derive()
    _CACHE = (key, recs)
    return recs
