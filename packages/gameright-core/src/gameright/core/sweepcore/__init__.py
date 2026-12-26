"""The public-surface sweep's pure core (issue #676).

The classification half of the sweep, with no I/O: given
a pattern corpus and a text, find the hits, classify
each by *shape*, and plan the excision of the one
mechanical shape (the cutting and its verification live
in ``sweepcut``, the committed-file read in
``sweepgrep``, the API door in ``sweep``/``sweepapi``).
It judges nothing about meaning — docs/sweep.md carries
the full account of the hand sweeps this mechanizes.

The corpus is data, one pattern per line, each line
carrying a class tag:

    grant<TAB>a verbatim invocation of the banned class
    record<TAB>a ruling record or provenance recital

The tags are the corpus author's classification of the
*pattern*; the shape classification below is the tool's,
of each *hit*:

- ``block`` — a ``grant`` hit standing alone: its whole
  paragraph (or heading section) is the banned material
  and nothing else, bar markdown dressing. The one
  mechanically excisable shape.
- ``woven`` — a ``grant`` hit woven into other text:
  a sentence-level judgement, so it queues, unedited.
- ``record`` — a ``record`` hit, whatever its shape:
  queued too, default keep — the record of a decision
  is not an invocation of one, and the calls on the
  queue are the sweep's value, not its toil.

Matching is literal and case-sensitive: the corpus
carries its variants explicitly, as the hand sweeps'
verbatim corpus did — a normalized matcher would widen
what the corpus author wrote, silently.

A corpus may also carry a *class line* —
``class<TAB>name`` — enabling one of the shipped
pattern classes (issue #999). The enabling is an
authored act recorded where the corpus is recorded,
exactly as a corpus entry is; a class is off unless a
corpus names it. Each class carries its own matcher in
its own module, fenced from this one: no corpus entry
enters a class's shapes, and no class shape enters the
corpus. This module knows the classes' names only.
"""
from __future__ import annotations
from .classify_item import classify_item  # noqa: F401
from .tags import (
    Block,  # noqa: F401
    CLASSES,  # noqa: F401
    CLASS_TAG,  # noqa: F401
    Hit,  # noqa: F401
    ItemPlan,  # noqa: F401
    Pattern,  # noqa: F401
    TAGS,  # noqa: F401
    find_hits,  # noqa: F401
    parse_corpus,  # noqa: F401
    parse_patterns,  # noqa: F401
)
