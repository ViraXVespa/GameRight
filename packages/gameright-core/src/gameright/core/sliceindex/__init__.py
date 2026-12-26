"""The session-plan index: the gathered half of ``session-plan.md``
below ``<!-- gathered -->`` (library; import only).

This is the demo's ``plan_index.py`` carried into GameRight
(issue #1334) — adopted and pillaged, not re-authored: the data
form is the demo's, because the form is what the carry exists
for. The md is the single source of truth (no JSON copy). Shape:

    ### Identity            - key: value lines (door, job, task, area, mode, systems, seed, gather, decides, run, unresolved)
    ### Core                - C1 func `path:name` (L12-58) - why        (always expanded into the packet)
    ### Candidates          - K1 doc `path#Heading` - when: condition     (listed with the condition, opened on demand)
    ### Card                route card text (verbatim)

Kinds: func (``path:name``), file (``path``, optional ``(La-b)``),
doc (``path``, ``path#Heading`` or ``path`` ``(La-b)``), names
(``path``: the file's declared names). One path may appear with
several ranges. Ids are stable for delta replay: a promoted K or
demoted C keeps its id; the section says which it is now.
``parse(render(x)) == x``; ``render(parse(t)) == t`` for any text
this module wrote. ``gameright slice adjust`` mutates it (with
``_logs/gather/delta.jsonl``); ``gameright slice expand`` turns
it into the packet.

The generalization from the demo's form is in ``resolve``: the
demo resolved declarations through its Godot library for
``.gd`` files and a Python reader for ``.py``; here the readers
are the two the carried trees use — Python declarations read
with ``ast``, GDScript declarations by their ``func`` lines —
and any other file kind answers with a named refusal instead
of a guess, so an index item never silently expands to the
wrong body.
"""
from __future__ import annotations
from .marker import (
    ITEM_RE,  # noqa: F401
    Index,  # noqa: F401
    Item,  # noqa: F401
    KINDS,  # noqa: F401
    MARKER,  # noqa: F401
    decl_span,  # noqa: F401
    declared_names,  # noqa: F401
    doc_span,  # noqa: F401
    gd_names,  # noqa: F401
    gd_span,  # noqa: F401
    join_plan,  # noqa: F401
    parse,  # noqa: F401
    py_names,  # noqa: F401
    py_span,  # noqa: F401
    render,  # noqa: F401
    split_plan,  # noqa: F401
)
from .resolve import resolve  # noqa: F401
