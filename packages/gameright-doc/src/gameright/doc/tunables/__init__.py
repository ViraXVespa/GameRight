"""``gameright doc tunable``: the numbers layer in ``design/tunables*.md``.

A game tree's tunables docs are curated markdown tables — one row per
number, a Key cell and a Live cell — and the demo's rule was absolute:
*do not open the whole file to change one number.* Its
``docs.py tunable`` read and patched single rows; this is that doc
layer rebuilt on the registry:

    get    print the row(s) matching a key or alias
    set    patch one row's Live cell (exactly one match, or refuse)
    add    insert a row after an existing key's row, other cells `-`
    list   every row: file, line, key, Live value, section
    diff   drift check: one key, two different Live values = FAIL

The row grammar is the demo's (tunables_lib): tables under ``## ``
section headings, the Key column found by its header (``key`` or
``parameter``), the Live column by its header (``live`` or
``live default``, else the second column); a key cell's backticked
tokens and slash-separated parts are its aliases, and lookup tries
exact alias, then substring, then token-set match. Writes preserve
the file's BOM and line endings, and ``set`` with the value already
in place is a skip.

What is NOT ported, deliberately: the demo's code side — ``set KEY
VALUE`` also rewriting GDScript defaults in
``scripts/data/balance/vars_*.gd``, slider rows in schema files,
``range`` edits to the shared enemy stat row, and a ``diff`` against
code and sliders. Those formats are the game repo's own balance
system (the audit classifies tunables' code half as this-repo data
formats, married to files only the demo has), so they stay with the
game repos; this command owns the doc layer every game repo shares.
``diff`` here therefore checks the docs against *each other*: the
same key defined twice with different Live values is drift, in
exactly the spirit of the demo's prove-time diff.

Which files take part is the tree's own declaration, discovered by
filename alone: ``design/tunables.md`` is the ``main`` system, and
every ``design/tunables-<system>.md`` declares a system named by its
suffix — nothing else (routes, an index, a shipped list) is
consulted, so a tree's fifth tunables file is read like any other.
``--system`` names one of the systems the tree declares; naming one
it does not refuse in plain words rather than read nothing.
"""
from __future__ import annotations
from .dispatch import (
    build_tunable,  # noqa: F401
    tunable,  # noqa: F401
)
from .parse import (
    ACTIONS,  # noqa: F401
    Hit,  # noqa: F401
    KEY_RE,  # noqa: F401
    LIST_SHOWN,  # noqa: F401
    MAIN_FILE,  # noqa: F401
    PREFERRED_ORDER,  # noqa: F401
    SLASH_RE,  # noqa: F401
    _Refused,  # noqa: F401
    find_hits,  # noqa: F401
    insert_row,  # noqa: F401
    parse_hits,  # noqa: F401
    set_live_cell,  # noqa: F401
)
from .systems import (
    _files_for,  # noqa: F401
    _find,  # noqa: F401
    _no_tunables,  # noqa: F401
    _rel,  # noqa: F401
    _unreadable_found,  # noqa: F401
    discover_systems,  # noqa: F401
)
