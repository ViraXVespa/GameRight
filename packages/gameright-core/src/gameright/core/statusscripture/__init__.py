"""The ruling records, verified against the sources
they cite (issue #675).

The house's ruling records — the approval-gates
registry, the open-decisions register, and
``MEMORY.md``'s ruling sections — lead with the
Author's verbatim sentences, each carrying its
citation (a chat and date, a daily-note line, a
memory citation). The neighbouring checks guard the
records' form: gates-check verifies the registry's
shape, decisions-check verifies that a Decided
entry's citation resolves. Neither reads the quoted
sentence against the source it cites — and that is
the property whose absence the 2026-12-14 scripture
repair spent a programme restoring: of 104 records
audited by hand, 51 carried a defect, and the
verbatim-fidelity classes among them (a quote cut
short, a record carrying no verbatim at all) were
found by an agent recovering her sentences and
comparing by eye. New ruling records are written
constantly; the defect class re-enters with each
one. This check is that comparison, mechanized.

The corpus is the house's ruling records, per the
Author's scope split (2026-12-15): the gates
registry, the decisions register, and the memory
file. The theoviralogy corpus is explicitly out of
scope — the Holy Office keeps that corpus and its
checking, and this tool neither runs over it nor
cites it as an acceptance case.

``status scripture-check`` parses each surface's
records in that surface's grammar (a gate entry, a
Decided entry, a memory bullet), pairs every quoted
span with the citation its record carries, resolves
the citation to its source text, and tests the span
for exact presence:

- a **file citation** (``file:~/memory/….md``, a
  ``memory/<date>.md#L<line>`` path, a ``MEMORY.md``
  citation) resolves to that file — against the
  citing surface's tree first, then the
  ``--sources`` roots, then the home the memory
  files live in — and a line anchor names where in
  it the span should stand;
- a **date citation** (a chat and date, with no
  file named) resolves to that date's daily note,
  ``memory/<date>.md``, the file the house's own
  recoveries read.

The comparison is exact. The only normalization is
whitespace layout — hand-kept markdown wraps a
quote across lines, in the record and in the source
alike — and it is applied to both sides alike:
every wording character, every punctuation mark,
every transmission mark (``Superceded``, ``tkme``)
must match as written. No normalization touches a
word, so nothing can launder a cut quote into a
match.

The reports are mechanical, and they are
**candidates**, never verdicts:

- **not-found** — the span does not stand in the
  source it cites (or stands far from the line its
  citation names): a candidate misquote, or a
  candidate wrong citation.
- **truncated** — the span stands in the source as
  only part of the source's quoted sentence: the
  check prints what the source carries beyond the
  span — the continuation after it, the opening
  before it, or both. (A span standing unquoted in
  its source is verified on presence alone: with no
  quoted sentence to compare against, the check
  claims no truncation.)
- **gloss-only** — a ruling record carrying no
  cited quoted span at all: no verbatim of hers
  stands in it. A record that declares itself on
  its face (``house gloss only``, ``no verbatim
  preserved`` — the repair's own honest mark) is
  named as **declared**, not counted a candidate:
  the mark is the disposition, and the check
  honours it.
- **unresolved-source** — the cited source could
  not be read, so the span cannot be verified
  against it; named with the path, never passed
  over.

Whether a gloss's word is load-bearing, and
whether two rulings were fused into one record,
stay agentic judgements — the check emits the
verbatim-fidelity candidates those judgements
start from, and claims nothing about them. The
section's state is ``sound`` when no candidate
stands, ``defective`` when any does, and
``unverified`` when a surface could not be read —
never an empty pass over a surface the check did
not read — and the run fails on any state but
sound, in the RESULT discipline of gates-check
and decisions-check.

The surfaces resolve in order: ``--surface PATH``
(repeatable) names them directly and the config is
not loaded at all; otherwise the gates registry
(the ``gates:`` path, or ``gates.md`` at the root),
the decisions register (the ``decisions:`` path,
or ``open-decisions.md`` at the root), and
``MEMORY.md`` at the home directory.

MCP classification (see ``gameright.core.mcp.ACCESS``):
``status scripture-check`` is a **read** — it reads
the records and the sources they cite, and writes
nothing.
"""
from __future__ import annotations
from .check import (
    PROVENANCE,  # noqa: F401
    compute_section,  # noqa: F401
    run_scripture_check,  # noqa: F401
    scripture_check,  # noqa: F401
    section_lines,  # noqa: F401
)
from .patterns import (
    DECISIONS_REL,  # noqa: F401
    MEMORY_NAME,  # noqa: F401
    REGISTRY_REL,  # noqa: F401
    SURFACE_KINDS,  # noqa: F401
)
from .records import parse_records  # noqa: F401
