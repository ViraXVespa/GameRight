"""``gameright doc drift``: the restated-fact drift guard.

A fact stated in more than one place is a fact that can drift: one
document's truth becomes another's stale claim, and nothing notices
until a reader trips over the disagreement. DepthDriver guarded its
own copies with a local script (``tools/docs_check.py``) whose checks
were each hand-built for one fact — the starter-type counts in the
prose against the templates on disk, the catalog's model families
against the license rows, the telemetry kinds in the code against
the privacy doc's list, a shipped file against its fixture copy,
relative links against the tracked tree. Those fact classes are the
census evidence for this guard's shape (issue #842): the classes are
one mechanism, restated four ways, and the mechanism is what ships
here in coupled form.

The adopter declares the classes in ``design/drift.toml``; the guard
extracts every declared statement and raises when the statements of
one fact disagree, naming both statements and their homes. Four
kinds, one per census shape:

- ``value`` — a scalar (a version, a count, a name, a date) restated
  across documents. Each source is a file plus a regex whose first
  group is the statement, or a ``count`` glob whose statement is how
  many files it matches (the way a template folder owns a count the
  prose restates). Every statement must be identical.
- ``set`` — a membership restated across homes: each source extracts
  a set (a regex's first group over a file, or the files a glob
  matches, by path or by stem) and the sets must be equal; a member
  held by only some homes is named with the homes that hold it and
  the homes that do not.
- ``copy`` — two files that are one fact (a shipped file and the
  fixture tests judge against): their bytes must be identical.
- ``links`` — relative Markdown links in the named files must
  resolve to tracked files (or folders holding tracked files), the
  set a reader on GitHub can actually land on.

A source may name a ``section`` (a heading line): extraction then
reads only that heading's section, the shape of a list that lives
inside one section of a longer doc. One source in a value class may
be marked ``owner``: the home that owns the fact, named first when
the restatements disagree. A class may declare ``normalize =
"casefold"`` when its statements are names whose case is not part of
the fact.

Two anti-vacuity rules, both paid for by the census: a source that
extracts nothing is a problem, never a pass (a home that silently
stops stating the fact would otherwise unguard it), and a class with
fewer than two homes is refused at declaration time (one statement
cannot drift). A tree that declares no classes has nothing guarded
and reads as plain-words INFO, like a tree with no logs to prune.

The builder is pure (tree in, lines out); the handler is a thin
registry adapter. Nothing here writes.
"""
from __future__ import annotations
from .build import (
    build_drift,  # noqa: F401
    drift,  # noqa: F401
)
from .statements import (
    DECLARATIONS,  # noqa: F401
    MAX_NAMED,  # noqa: F401
)
