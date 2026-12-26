"""Rulings: a decision recorded once, served to every
agent the files it governs (issue #743).

Prior art is Atlas ADE (MIT; thanked in docs/credits.md):
a ruling there is a record carrying path globs, text,
author, date, a review date and a supersession chain,
and the hook's briefing prints the governing rulings
before the first edit of a file, ranked most-specific
glob first, newest first within a tie. That ranking is
the one straight borrow here — specificity-then-recency
is the correct order for governing text, and ADE proved
it in service. The rest of the shape is this tree's
improvement on the form ADE's scars argue for:

- **Lifecycle, stated.** A record stands in
  ``design/rulings.jsonl``, one JSON object per line,
  carrying its text, its author, the date it was
  recorded and the source it was recorded at (an
  issue, a chat, a record — the house's citation
  practice), and a status: ``standing``, ``proposed``,
  ``retired`` or ``superseded``. A proposed ruling
  governs nothing until it is stood; a retired ruling
  must carry its ``why``; supersession is a chain —
  a record names the record it ``supersedes``, and
  the superseded record's successor is derived from
  the chain, never restated by hand.
- **Scope is paths AND surfaces.** A record scopes by
  path globs and by surface — ``issue:<n>``,
  ``command:<words>``, ``skill:<name>`` — so a ruling
  about a command or a skill reaches the agent working
  that surface, not only the agent editing a file.
- **Delivery is the orientation bundle.** ``status
  orient`` gains the rulings section (statusorient
  serves it): the standing rulings governing the
  briefing's point of work — the paths and surfaces
  the caller names with ``--path`` / ``--surface``,
  or the whole tree when it names none — ranked by
  the borrowed rule. There is no fixed count cap: a
  briefing budget in bytes, the ranking deciding what
  it holds, and the overflow **named by id**, never
  silently cut.
- **Review is triggered by movement.** A ruling is
  due for review when its governed files have moved
  since it was last reviewed (read from the tree's
  own git history at the run) or when a review date
  it carries has passed — not on a fixed calendar
  alone. Where git cannot be read the movement read
  is named unavailable; it is never dressed as "no
  movement".

A declared record that cannot be read is a defect on
the run's face, in the orientation family's
discipline: problems are named in plain words, and a
malformed record is never silently dropped from the
set it governs.

MCP classification: the bundle that serves rulings
(``status orient``) is a **read**; this module reads
the record and the tree's git history, and writes
nothing.
"""
from __future__ import annotations
from .governing import (
    brief,  # noqa: F401
    governing,  # noqa: F401
    review_due,  # noqa: F401
    ruling_line,  # noqa: F401
    rulings_section,  # noqa: F401
)
from .rulings_rel import (
    BRIEFING_BUDGET_BYTES,  # noqa: F401
    RULINGS_REL,  # noqa: F401
    STATUSES,  # noqa: F401
    SURFACE_KINDS,  # noqa: F401
    load_rulings,  # noqa: F401
    specificity,  # noqa: F401
)
