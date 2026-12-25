"""floor-check — the tree's declared language-version
floors, honored (issue #843).

Split out of ``prove.py`` along the check boundaries
(issue #307); the generic answer to DepthDriver's local
``tools/floor_check.py``, which this check replaces.

A floor is a promise a tree makes in its own
declarations: ``requires-python`` in a pyproject, the
feature version in a project.godot. The promise is
only as good as the surfaces that honor it — the code
itself, and the CI that runs the code. PR CI habitually
runs the newest interpreter only, so a call the floor
does not have (the instance the placeholder was born
from: ``Path.read_text(newline=)``, a 3.13 parameter,
landing in a 3.11-floor tree) passes every PR gate and
fails a day later on the floor leg or the nightly —
and on any machine between the floor and the newest,
the same break presents as a local quirk and gets
routed around instead of reported. This check is the
PR-time gate that names it, per surface:

- **python** — every .py file under a declared floor
  is parsed with the floor's grammar
  (``ast.parse(feature_version=...)``: grammar-level
  syntax newer than the floor — PEP 695 type
  statements and type parameters — fails here) and
  scanned for the catalogued stdlib names and kwargs
  added after the floor. The tables below are the
  replaced tool's, carried over whole: stdlib calls
  added in 3.12 / 3.13, verified against
  docs.python.org (What's New and the library pages)
  on 2026-12-13. A use resolves through the file's
  imports, so a local name that merely spells the
  same is not flagged; kwarg entries match on the
  method name, the receivers being conventional, and
  the message names the owner. A file's floor is its
  nearest declaring pyproject (the root's, a
  package's); a file under no declaration is counted
  and named in the summary, never silently judged
  against a floor nobody declared for it. (PEP 701's
  f-string relaxations are lexical — a newer host
  parser cannot re-impose the old tokenising — so
  those ride on the floor leg and the nightly, like
  a method call on a value the imports cannot
  resolve.)
- **ci** — the tree's workflow files
  (.github/workflows/*.yml, *.yaml): a pinned
  ``python-version`` below the tree's *lowest*
  declared Python floor verifies nothing the tree
  declares — no package in it can run there — and is
  named per workflow. Versions between the lowest
  and highest declared floors are the tree's own
  matrix business (a floor leg is deliberate; this
  check does not second-guess it). A Godot version
  pin (a ``GODOT_VERSION`` setting, a ``godot-X.Y`` /
  ``Godot_vX.Y`` download name) below the lowest
  declared Godot floor is named the same way.
- **godot** — a project.godot's ``config/features``
  first entry declares the Godot floor for its
  subtree. GDScript carries no grammar a stdlib
  parser can hold against a floor, so the godot
  surface's judged content is its pins (the ci
  surface above) — the floor itself is reported, and
  a tree with a floor and no pins stands judged with
  none found, never unjudged.

A pyproject whose ``requires-python`` stands but
names no ``>=`` floor is a declaration problem,
named as one: the declaration exists and cannot be
honored as read. A tree declaring no floor anywhere
stands INFO — nothing to judge, never a vacuous
pass. The check reads only.
"""
from __future__ import annotations
from .walk import (
    GATED_KWARGS,  # noqa: F401
    GATED_NAMES,  # noqa: F401
    SKIP_DIRS,  # noqa: F401
    godot_floor,  # noqa: F401
    python_floor,  # noqa: F401
)
from .check import check_source  # noqa: F401
from .checkfloor import floor_check  # noqa: F401
