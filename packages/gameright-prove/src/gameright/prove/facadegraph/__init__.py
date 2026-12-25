"""facade-graph — the facade-aware dependency graph (issue #1406).

Split surfaces analyzed as one functional whole. This tree splits
its modules by a facade discipline: a facade module is the thin
composition over its sibling pieces — it re-exports the pieces'
names so the import paths it has always offered keep working, and
consumers name the facade, never the pieces. A dependency read
that judges modules one by one misreads that shape in both
directions: a piece can look dead though its facade is live, and
— the Cutter trim-sweep incident the size audit recorded — every
fragment reads as wired whether it earns its place or not, so the
read reports "zero dead modules" while the bloat sits inside the
wired whole (over-split files, facade layers, a protocol written
three times in parallel inside one unit). The Author's correction
on that audit stands at the head of this module's design: module
relations alone tell nothing useful here.

So this check first forms the units the tree actually ships —
a facade and the pieces it fronts are one unit — states its
reachability and liveness verdicts for the unit, and then reads
the whole's shape: facade layering inside the unit, hollow
re-export pieces, code blocks repeated inside the unit, and
function families implemented in parallel under one role suffix.
Those shape reads are the honing's input (the size sweep, issue
#1405, audits and names a split surface until this graph stands);
the only verdict this check fails on is a unit nothing reaches.

The unit rule. For every Python module under the tree's declared
code roots (``gameright.core.found.code_roots`` — the same
universe file-cap judges):

- a module P is a *piece* of front door F when every non-test
  importer of P is F or another member of F's unit (a fixpoint
  from F). A module imported by two unrelated modules is nobody's
  piece: a shared library stands as its own unit. A package's
  ``__init__`` is its package module (``affectedmap``'s naming)
  and fronts its submodules by the same rule;
- a *unit* is the maximal set closed under the piece rule from
  one front door; every module stands in exactly one unit,
  singletons included. Doors seat largest-unit-first, name order
  breaking ties, so the partition is deterministic;
- edges are import edges between units plus *string edges*: a
  string literal naming a tree module, or a ``module:attr``
  handler string of the registry's form, is an edge of the string
  kind, and pyproject script / entry-point declarations name
  roots the same way — commands in this tree wire through handler
  strings, so a module can be fully live with no import edge
  pointing at it. A bare single-name import resolves to the one
  same-directory module of that name (the script-directory
  convention);
- *roots* are the modules named by pyproject scripts and entry
  points, ``__main__`` modules and modules carrying a
  ``__main__`` guard, and test modules (``test_*.py``,
  ``*_test.py``, ``conftest.py``) as test roots.

Verdicts, per unit: **live** (a non-test root reaches it by
import edges, or it is one), **string-reached** (reached only
when string edges count — reported, never dead: the godot-qa
reference graph's discipline for dynamically reached code),
**test-only** (reached only from test roots), **dead** (no root
of any kind and no string edge reaches it).

Reuse, and its limits (the design record on issue #1406 carries
the full statement): the module naming and walk are
``affectedmap``'s; the universe is ``found.code_roots``; the
result form is ``Found``; the repeated-block defaults (8 lines,
gate score 12) are the dupes gate's, kept as named literal
mirrors like the godot-qa threshold mirrors in
``gameright.godot.prove``. The godot-qa dupes/unused instruments
are GDScript instruments and cannot be imported from this
package without inverting the dependency the bridges there
exist to respect; the name-level read the unit rule is made of
(top-level defs, from-import names, ``__all__``, string literals)
does not exist in ``affectedmap``'s module-level read, so it is
this module's own.
"""
from __future__ import annotations
from .facade import facade_graph  # noqa: F401
from .module import (
    GATE_SCORE,  # noqa: F401
    MIN_BLOCK,  # noqa: F401
)
