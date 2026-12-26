"""``gameright lint``: the GDScript hygiene *writers* — split, move, requal, blanks.

The demo's ``lint.py`` mixed read-only reports (dupes, unused, hostify)
with four commands that rewrite code. The reports live in the godot-qa
kit (folded into this distribution as the ``godot_qa`` import
package); the writers are the last unported piece of the demo's lint
surface, and they live here, in a group of their own. This module
moved from the root distribution's ``wdbtools`` into the Godot
toolset in step 5 of the reorganization — inside this package,
because its post-write verification runs the gates' gd-load, which
is here too.

Placement: a new ``lint`` group, following the media precedent (a group
of their own when none of the phase groups fit). ``prove`` is a
read-only verification surface — its commands return verdicts and never
mutate the tree — and ``doc`` writes documents, not code. These four
commands restructure GDScript, so they get their own group rather than
blurring either contract; moving them later is a registry edit.

Safety (the bar is `gameright doc patch`'s, raised where the demo was lax):

- Every refusal happens *before* a byte is written: plan errors, a
  destination that already exists, a move whose references would not
  resolve afterwards, a split whose result fails the in-memory requal
  check or loses lines. A refused op leaves every file byte-identical.
- Writes are staged and rolled back: if a write fails midway, or if a
  split's result fails the post-write Godot compile check (``gameright prove
  gd-load`` on the written files), the originals are restored and new
  files removed — a failed op leaves the tree as it was. The demo
  reported those failures *after* writing; this port rolls back.
- ``--dry-run`` validates and reports without writing (move and split
  run their full check pipelines in dry-run too).
- Idempotent no-ops are reported as such (``changed=0``), never
  rewritten.
- Targets resolve under ``--root``; a path escaping the tree is
  refused. BOM and line endings are preserved on every file written.

Demo semantics are ported faithfully — the split planner's rewrites,
requal's code/comment/string classification, move's single-pass
reference rewrite and residual scan, blanks' protected regions — with
the demo's own safeguards kept and the write-order ones strengthened
as described above. Two deliberate respellings, both following the
codemap precedent: move's ``--files`` is a repeatable flag (one file
per use) instead of the demo's nargs list, and blanks' paths are a
repeatable ``--path`` instead of positionals (the registry has no
optional-positional shape; no ``--path`` still means the whole tree).
"""
from __future__ import annotations
from .blanks import (
    BLANK_SKIP,  # noqa: F401
    BLANK_SKIP_REL,  # noqa: F401
    TRIPLE,  # noqa: F401
    blanks,  # noqa: F401
    build_blanks,  # noqa: F401
    collapse_blanks,  # noqa: F401
)
from .common import (
    LIVE_GD_DIRS,  # noqa: F401
    Refused,  # noqa: F401
    SKIP_PARTS,  # noqa: F401
    iter_gd,  # noqa: F401
    live_gd,  # noqa: F401
    project_root,  # noqa: F401
)
from .handlers import (
    move,  # noqa: F401
    split,  # noqa: F401
)
from .move import (
    MOVE_SKIP_FILES,  # noqa: F401
    MOVE_SKIP_PREFIXES,  # noqa: F401
    RELPATH,  # noqa: F401
    SCAN_FILES,  # noqa: F401
    SCAN_ROOTS,  # noqa: F401
    SCAN_SUFFIXES,  # noqa: F401
)
from .move_build import build_move  # noqa: F401
from .requal import (
    bad_callers,  # noqa: F401
    build_requal,  # noqa: F401
    requal,  # noqa: F401
)
from .requal_scan import (
    DEF,  # noqa: F401
    GENERIC,  # noqa: F401
    auto_syms,  # noqa: F401
    defs,  # noqa: F401
    find,  # noqa: F401
    helper_basenames,  # noqa: F401
    kinds,  # noqa: F401
    line_of,  # noqa: F401
    modules,  # noqa: F401
)
from .split import (
    HOSTCALLS,  # noqa: F401
    HOSTPROPS,  # noqa: F401
    HOSTVALS,  # noqa: F401
    START,  # noqa: F401
    STRCALL,  # noqa: F401
    parse_items,  # noqa: F401
)
from .split_build import build_split  # noqa: F401
from .hostify import hostify  # noqa: E402,F401
from .pysplit import pysplit  # noqa: F401
