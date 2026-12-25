"""The derived row axis of ``gameright doc roadmap`` (#465, as
re-keyed by Vira's adoption ruling, 2026-12-13).

The label families (`roadmap_labels`) say who owns work and
how ready it is; this axis says WHERE the work lives — the
adopting repo's system rows, read off its own code-map
(``design/code-map.md``, parsed by `codemap` under the same
subset discipline). An item's row is DERIVED from its cited
issues, never stored on the item and never hand-labelled as
the source of truth:

- **Measured** — a cited issue's closing PR exists: the PR
  diff's files map through the code-map to rows; the row
  holding the majority of files is the issue's primary row,
  the rest are its satellites.
- **Predicted** — no closing PR yet: the row recorded on the
  issue itself by the filing/migration pass, in the settled
  grammar (HQ, 2026-12-13): a record whose first line is
  ``Row (predicted): <system-slug>``, followed by
  ``Satellites: <slugs>`` where the work is cross-row — or an
  exception line instead of a row: ``Row: none —
  door:<name>`` (doc/design-shaped), ``Row: none —
  programme``, or ``Row: none — <the miss reason>``. The
  record stands in the issue BODY (issues born under the
  revised template) or in a single migration derivation
  COMMENT; the wording is identical in both places. The
  ``row:`` label the pass also applies is a filter CACHE
  only: it must agree with the record, and a disagreement is
  a derivation miss — the label never outranks the record.

A rendered triage line names which kind it carries
(measured / predicted), and the `issues` reconciliation
reports the misses: a prediction a later measurement
contradicts, a cache label disagreeing with (or standing
without) its record, a recorded row the code-map does not
declare. System slugs are the code-map's system names in
slug form. This module is the pure half — parsing, row math,
miss lines; the reads (board, views, merged PRs, the map
file) live in the roadmap module.
"""
from __future__ import annotations
from .item_rows import (
    IssueRow,  # noqa: F401
    ItemRow,  # noqa: F401
    item_row,  # noqa: F401
    miss_lines,  # noqa: F401
)
from .prediction import (
    MEASURED,  # noqa: F401
    PREDICTED,  # noqa: F401
    Prediction,  # noqa: F401
    find_prediction,  # noqa: F401
    measured_row,  # noqa: F401
    parse_prediction,  # noqa: F401
    row_slugs,  # noqa: F401
    slugify,  # noqa: F401
)
