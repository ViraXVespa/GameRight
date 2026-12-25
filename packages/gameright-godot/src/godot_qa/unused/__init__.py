"""Report side of the godot-qa unused checker: the name-count sweep, dead
preload aliases, facade forwarders, and the verified/refused split.

Extracted from the demo's tools/lib/lint/list_unused_funcs.py; the
semantics are the demo's. The reference graph (graph.py) does the
reachability analysis; this module carries the demo's second, older
sweep (a plain name count over every file that can name a func), whose
rows the demo reports as the legacy decl/maybe/dynamic categories, plus
plan_of: the demo's verified-removal classification. The kit is
read-only — plan_of's split is reported, never applied: `verified`
rows are the ones the demo's --apply would have removed, `refused`
rows carry the reason each other row is held back.
"""
from __future__ import annotations
# VIRTUAL is graph's definition, imported not copied (issue #316): the
# name-count sweep and the reference graph must agree on which funcs are
# engine-called entry points, or the sweep flags live hooks as dead.
from ..graph import GraphConfig, VIRTUAL
from .aliases import (
    ALIAS_RE,  # noqa: F401
    code_of,  # noqa: F401
    dead_aliases,  # noqa: F401
)
from .config import (
    DEFAULT_CONFIG,  # noqa: F401
    UnusedConfig,  # noqa: F401
)
from .facade import (
    DECL_END,  # noqa: F401
    collapse_blanks,  # noqa: F401
    facade_auto,  # noqa: F401
    span_end,  # noqa: F401
)
from .report import (
    LEGACY,  # noqa: F401
    PURE_INIT,  # noqa: F401
    REPORT,  # noqa: F401
    VAR_LINE,  # noqa: F401
    analyse,  # noqa: F401
    multiline_decl,  # noqa: F401
    plan_of,  # noqa: F401
    run,  # noqa: F401
    sweep,  # noqa: F401
    text_words,  # noqa: F401
)
from .scan import (
    DECL_RE,  # noqa: F401
    DYN,  # noqa: F401
    FUNC_RE,  # noqa: F401
    IDENT,  # noqa: F401
    KEY_AFTER,  # noqa: F401
    KEY_BEFORE,  # noqa: F401
    SCAN_SUFFIX,  # noqa: F401
    collect,  # noqa: F401
    files_of,  # noqa: F401
    scan,  # noqa: F401
)
