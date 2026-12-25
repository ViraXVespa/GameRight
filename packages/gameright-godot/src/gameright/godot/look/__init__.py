"""``gameright look`` find commands, Godot half.

The look group's generic half (xref, func, route, stat, changed) and
``look context`` were extracted to the ``gameright-look`` package in
reorganization step 4 (``gameright.look``); this module is the Godot
third of the original module — the .tscn/.gd-shaped lookups — moved
from the root distribution's ``wdbtools`` into the Godot toolset in
step 5, beside gates and lint:

    scenes   .tscn nodes and attached scripts, headers only
    facade   a facade script and its cluster-folder helpers, by size
    scripts  function inventory per .gd file, largest first

The shared lookup helpers live in ``gameright.core.found``
(step 4.0); this module and gameright-look share nothing else — the
tiny ``_emit`` adapter is duplicated in both on purpose, so neither
half imports the other. (The generic half's ``look func`` never
depended on this module's ``gd_funcs`` parser: it carries its own
declaration span logic, so the parser moves with this module whole
and there is no cross-half seam to re-point.)

The builders are pure (tree in, lines out) so they are testable without
the CLI; the handlers at the bottom are thin registry adapters.
"""
from __future__ import annotations
from .facade import (
    facade,  # noqa: F401
    facade_cluster,  # noqa: F401
)
from .scenes import (
    scenes,  # noqa: F401
    scenes_list,  # noqa: F401
)
from .scripts import (
    gd_funcs,  # noqa: F401
    scripts,  # noqa: F401
    scripts_inventory,  # noqa: F401
)
