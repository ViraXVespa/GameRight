"""``gameright doc code-map``: the design/code-map.md table — check, row, patch, sweep.

The demo's ``docs.py code-map`` family (``tools/lib/docs/code_map.py`` +
``code_map_lib.py``), rebuilt on the registry. The phase-0 audit filed
code-map as a game-repo data format; Vira's ruling (2026-12-07) puts it
— and its docs load-graph tooling — in the tools system, so it lives
here beside the rest of the doc group.

The format, exactly as the demo defines it (do not invent a new one):

- A target tree carries ``design/code-map.md``: one markdown table,
  ``| System | Live files |``, one row per system. The Live files cell
  holds backtick-ticked paths mixed with prose notes.
- A bare basename tick (`` `bar.gd` ``) inherits the folder of the last
  full-path tick before it — that is how a facade's cluster helpers are
  listed. A tick ending in ``/`` is a folder: every file under it is
  covered by the row. Coverage is by exact resolved path — the same
  resolution the MISSING and DUPLICATE halves use — never by the
  basename/stem tolerance ``matches()`` gives row/patch lookups: on a
  package tree basenames repeat by design, and loose coverage made a
  dropped ``__init__.py`` or ``cli.py`` listing invisible to check
  (issue #147).
- ``check`` diffs the tree's live code files — ``.gd`` and ``.py``
  (the tree's code roots: ``scripts/`` and ``tools/data/``, the demo's
  live set, unless the tree declares its own in design/routes.yaml —
  see ``gameright.core.found.code_roots``) against the rows: a script
  no row covers is UNMAPPED, a listed file that does not exist is
  MISSING, a script in two rows is a DUPLICATE. A file lives in
  exactly one row; naming another row's file in prose (no backticks)
  is how rows refer to each other without duplicating. When the code
  roots hold no live code at all, check reports that in plain words
  as an INFO — a PASS over a universe that contains none of the
  project's scripts is a vacuous pass, and this check does not issue
  one (issue #64).
- **A stale map is not a defect** (issue #734): the map's tick
  coverage is derived content — a pure function of the tree — and
  derived content carries no decisions, so its freshness is the
  landing regeneration's office (``sync``, below, run at landing
  by the auto-render and the watcher's reconcile act). ``check``
  therefore names UNMAPPED and MISSING findings as **regeneration
  notes**, never failures: they are the landing sync's input.
  What ``check`` still fails is what regeneration cannot take:
  a DUPLICATE (which row owns a file is an authored decision the
  sync leaves standing), and the inputs regeneration stands on
  (a missing or unreadable map, an unreadable code-roots
  declaration) — a landing whose sync would refuse is a valid
  issue in authored content, named here, before it lands. The demo's live set was .gd alone; the .py half
  is GameRight's own extension (issue #93) — the map's rows have
  always accepted .py ticks (see FILE_SUFFIXES), and a Python
  codebase's modules are the same kind of mappable unit.
- **The second declared form** (issue #1473): a game tree may
  carry its map as ``design/codemap.md`` in the CM- grammar —
  one table, ``| ID | Area | Design doc | Code | Status |``,
  rows keyed by a stable ``CM-<area>-<name>`` ID that design
  docs cite instead of naming code paths, the Code column
  prose (the only column that may name code locations), and
  Status one of planned / active / retired. ``check`` judges
  that file in its own grammar when it stands and the
  carried form does not: the table's form — row shape, the
  CM- ID form, the status vocabulary, duplicate IDs — with
  a malformed row a named refusal, never silence. The Code
  column is prose by that grammar's own rule, so the tick
  diff does not translate and is not faked: the CM check
  reports the rows it read and judges their form. The
  mutation half (``patch``, ``sync``, ``sweep``) stays the
  carried grammar's; a CM tree's map is authored in its own
  tree.
- ``row`` prints the one row for a script path or a system name,
  instead of reading the whole map (the demo's map runs ~21 KB).
- ``patch`` mutates one row: add / remove / rename listed paths, with
  the demo's tick-placement rules (a new file in a folder the row
  already lists joins that folder's run as a bare basename; a second
  same-folder file is joined with `` + ``, later ones with ``, ``).
- ``sync`` (in ``codemapsync``, which builds on this module's
  core) is the map's landing regeneration: it reconciles the
  rows' ticks with the live tree mechanically — a MISSING tick
  is removed, an UNMAPPED file joins the one row that lists its
  folder's files — and leaves standing, named, what only a
  decision can settle (a DUPLICATE's owner, a file no row's
  folder claims or two rows claim). It verifies its own
  reconciliation before it reports: a derivable finding left
  behind is the sync's defect, reported as one.
- ``sweep`` prints a per-system coverage checklist: every listed path
  with exists yes/NO, the cluster members beside each listed file,
  and the system's design doc when one exists. Each tick is tested
  as what it names — a folder tick (trailing ``/``) with ``is_dir()``,
  a file tick with ``is_file()``. The port originally kept the demo's
  wart (every tick ``is_file()``, so a folder tick reported exists:
  NO and failed the sweep — the demo's Combat sweep FAILs on its two
  folder ticks); issue #299 fixed it as the deliberate change this
  record always said a fix would be. Consequence, named: sweep no
  longer reproduces the demo's verdict on a map that ticks folders —
  it passes when the folders exist. The frozen demo runs its own
  library and is unaffected.
- Sweep's cluster detection is per-language, by design (issue #106):
  ``CLUSTER_SHAPES`` maps a file suffix to one shape function with
  the contract ``(root, listed rel path) -> [cluster-member rel
  paths]``, and ``build_sweep`` consults that registry — it holds no
  per-language conditionals of its own. Two shapes are registered:
  GDScript (the demo's facade shape: the sibling ``<stem>/`` folder's
  ``*.gd`` helpers) and Python (the package is the cluster unit: a
  listed ``__init__.py`` anchor clusters its package's direct ``*.py``
  modules and its direct subpackages' ``__init__.py`` anchors; a
  listed module with a same-stem package directory clusters that
  package's direct ``*.py`` modules). Cluster lines never affect the
  sweep's verdict. Adding a language is one shape function, one
  registry entry, and tests; a suffix with no registered shape
  simply gets no cluster lines.

Rebuilt, not copied: the demo's modules lean on its boot/agent_log/
gd_lib/md_format_lib stack; here everything is stdlib-only, the
row/tick core is ported function-for-function from ``code_map_lib``,
and the write path keeps the demo's discipline — parse on LF-normalized
text, rewrite only the one table-row line, write back through the doc
group's shared ``docio`` helpers so the file's own BOM and EOL survive.
CLI respelling, in the house style: the demo's repeatable ``--add`` /
``--remove`` / ``--rename`` flags become comma-separated options (live
paths never contain commas), and a missing ``--root`` degrades to a
plain-words INFO instead of the demo's hard failure — a missing map in
an existing tree still FAILs, as the demo's does.

Overlap, deliberately kept separate: ``gameright look context`` extracts
keyword-matching rows from a map to build its context packets (a read
for a different job), and ``gameright prove load-graph`` (prove batch 1)
checks that design docs are routed through routes.yaml doors — it
never opens the code map. This module is the code map's owner: the
only place rows are parsed for coverage or mutated.
"""
from __future__ import annotations
from .check import (
    ambiguous_scripts,  # noqa: F401
    build_check,  # noqa: F401
    build_check_sets,  # noqa: F401
    build_cm_check,  # noqa: F401
    unplaceable_scripts,  # noqa: F401
)
from .cm_rows import (
    CM_ID_RE,  # noqa: F401
    CM_STATUSES,  # noqa: F401
    CmRow,  # noqa: F401
    find_system,  # noqa: F401
    parse_cm_rows,  # noqa: F401
    system_choices,  # noqa: F401
)
from .format import (
    CM_MAP_REL,  # noqa: F401
    FILE_SUFFIXES,  # noqa: F401
    MAP_REL,  # noqa: F401
    Row,  # noqa: F401
    TICK_RE,  # noqa: F401
    matches,  # noqa: F401
    parse_rows,  # noqa: F401
    posix,  # noqa: F401
    row_paths,  # noqa: F401
    tick_wrap,  # noqa: F401
)
from .handler import code_map  # noqa: F401
from .live import (
    LIVE_GD_DIRS,  # noqa: F401
    LIVE_SUFFIXES,  # noqa: F401
    SKIP_PARTS,  # noqa: F401
    live_code,  # noqa: F401
)
from .loading import (
    _coverage,  # noqa: F401
    _missing_map,  # noqa: F401
    _unreadable_map,  # noqa: F401
    map_source_path,  # noqa: F401
    map_source_rel,  # noqa: F401
)
from .patch import build_patch  # noqa: F401
from .paths import (
    _parent,  # noqa: F401
    add_path,  # noqa: F401
    duplicate_rows,  # noqa: F401
    file_is_mapped,  # noqa: F401
    format_row,  # noqa: F401
    listed_file_paths,  # noqa: F401
    remove_path,  # noqa: F401
    rename_path,  # noqa: F401
    row_owners,  # noqa: F401
)
from .rewrite import _rewrite_row_line  # noqa: F401
from .row import build_row  # noqa: F401
from .sweep import (
    CLUSTER_SHAPES,  # noqa: F401
    build_sweep,  # noqa: F401
)
