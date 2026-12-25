"""``gameright look`` find commands, generic half: the demo's find.py,
rebuilt on the registry.

The tools audit assigns find.py to the look group nearly whole — it is
"the read-only lookup set every Godot project wants". This module is
the generic half of that rebuild, the engine-free lookups any tree
wants whatever its engine:

    xref     text search (index first; --expand lists one file's hits)
    func     one GDScript or Python declaration, nothing around it
    route    one routes.yaml door or job card (or the door list)
    stat     bytes / lines / BOM / EOL / indent for a path, no body dump
    changed  git-changed paths with sizes, or per-path change history

The Godot third of the original module — scenes, facade, scripts, the
.tscn/.gd-shaped lookups — lives in the Godot toolset's
``gameright.godot.look`` since step 5; the two halves share nothing
but the helpers in ``gameright.core.found`` (step 4.0), and the tiny
``_emit`` adapter is duplicated in both on purpose, so neither half
imports the other. ``look context`` lives in the sibling ``context``
module; ``look summary``'s handler is core's session module.

Rebuilt, not copied: the demo's modules lean on its boot/agent_log/
gd_lib stack and on PyYAML-shaped route loading; here everything is
stdlib-only (routes.yaml is read by the small subset parser in core's
``found`` module), every command takes ``--root`` the way
``look context`` does, and every missing or unknown target degrades to
a plain-words INFO result with exit 0 instead of the demo's hard
failures. One demo mode is deliberately dropped: ``changed
--prior-week`` belongs to the game repos' Grok Build week system,
which this repo does not inherit (CONVENTIONS.md).

The builders are pure (tree in, lines out) so they are testable without
the CLI; the handlers at the bottom are thin registry adapters.
"""
from __future__ import annotations
from .changed import (
    changed,  # noqa: F401
    changed_list,  # noqa: F401
)
from .func import (
    FUNC_PREVIEW_LINES,  # noqa: F401
    decl_span,  # noqa: F401
    func,  # noqa: F401
    func_lookup,  # noqa: F401
)
from .route import (
    route,  # noqa: F401
    route_card,  # noqa: F401
)
from .stat import (
    stat,  # noqa: F401
    stat_paths,  # noqa: F401
)
from .xref import (
    XREF_COLLECT_FILES,  # noqa: F401
    XREF_CONTENT_PATHS,  # noqa: F401
    XREF_DEFAULT_PATHS,  # noqa: F401
    XREF_FLAT_HITS,  # noqa: F401
    XREF_MAX_FILES,  # noqa: F401
    XREF_SCAN_HITS,  # noqa: F401
    xref,  # noqa: F401
    xref_search,  # noqa: F401
)
