"""The ``row:`` label cache, drift-checked against
its source (incorporation, issue #522).

The door/row triage adoption (2026-12-13) made the
derivation record an issue's source of truth for where
its work lives: a record whose first line is ``Row
(predicted): <system-slug>`` (with a ``Satellites:``
line where the work is cross-row), or an exception
line — ``Row: none — door:<name>``, ``Row: none —
programme``, ``Row: none — <the miss reason>``. The
``row:`` label the filing/migration pass also applies
is a filter CACHE of that record: desks filter by the
labels, the derivation reads the records, and the org
doc's law is that the two must agree, the label "fixed
on sight" when they do not. Until this check, nobody —
and no gate — compared them: in HQ's migration pass a
wrong slug (``core-store``) stood on 8 DepthDriver
issues until corrected by hand.

This check is the comparison. Over every OPEN issue
on each watched board it derives the row from the
issue's derivation record and compares it against the
issue's ``row:`` labels, naming every mismatch:

- **disagreement** — the record names a row and the
  one standing label names another; or the record
  says ``Row: none`` and a label stands.
- **record-without-label** — the record names a row
  and no ``row:`` label stands: the cache is missing,
  and a desk filtering by the label never sees the
  issue in its row.
- **label-without-record** — a ``row:`` label stands
  and no derivation record stands on the issue: a
  cache entry with no source.
- **multi-label** — more than one ``row:`` label
  stands. The derivation family's evidence read takes
  a single label and has no rule for two, so the
  ambiguity is named as its own class rather than
  resolved by inventing a precedence.
- **undeclared** — the record's slug, or a label's
  slug, is not declared by the board's own
  ``design/code-map.md``: the ``core-store`` species —
  cache and source in perfect agreement on a row the
  map does not carry. Judged only when the board's
  vocabulary was read in the same run; a board whose
  code-map cannot be read keeps its agreement verdicts
  and names its vocabulary unread instead.

The record is read under the derivation family's own
precedence, the one ``roadmap_rows.find_prediction``
(the derivation grammar's home, in gameright-doc)
applies: the BODY's record wins — the birth form —
and otherwise the first record-carrying comment, in
the order the board returns them. §3 claim comments
carry ``Row: <slug> — batch: …`` lines, but those are
the claims ledger's grammar (statusclaims reads them),
not derivation records, and they never enter this
derivation — a claim's row is a claim about a batch,
not the issue's recorded row. The record's satellites
live only in the record; the cache holds the primary
slug alone, so the comparison is primary against
label, exactly as the family's own miss report judges
it. Open issues carry no closing PR, so the family's
measured half never speaks here: prediction and label
are the two witnesses.

Issues with neither a record nor a label stand
outside the triage adoption and are counted, not
named — the system governs issues inside it. A board
that cannot be read is ``unverified``, never clean.
The check reads only: it never writes a label.
Fixing on sight stays the desks' act; the gate makes
the sighting mechanical and complete.

This check is standalone, where steps 1, 2, 3 and 5
wired their sections into the status packet: its
consumers are the desks at intake and claim time and
the hygiene sweep, its verdict is a per-issue named
list rather than a report figure, and the packet's
claims read already covers the same boards for
live-work purposes — a second full read of every open
issue's comments on three boards in every packet run
would buy a count nobody acts on at report time.
Like receipts-check (step 6) and gates-check, the
registration is the command.

MCP classification (see ``gameright.core.mcp.ACCESS``):
``status rows-check`` is a **read** — it writes
nothing and moves no watermark.
"""
from __future__ import annotations
from .check import (
    PROVENANCE,  # noqa: F401
    compute_section,  # noqa: F401
    rows_check,  # noqa: F401
    run_rows_check,  # noqa: F401
    section_lines,  # noqa: F401
)
from .record import (
    CODEMAP_REL,  # noqa: F401
    find_record,  # noqa: F401
    issue_entry,  # noqa: F401
    parse_record,  # noqa: F401
    parse_vocabulary,  # noqa: F401
    slugify,  # noqa: F401
)
