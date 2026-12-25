"""The figures check: a filing's claimed counts,
verified against the record files they claim about
(issue #1046).

Verification work across the house repeatedly turns on
figures an agent extracted by reading files by eye —
and the errors live exactly there. Two live specimens
from the Isekai desk's Session 8 witnessings (December
2026): a filing claiming 20 mechanism-fired pairs where
its own registry held 19 entries with receipts (50
receipts in all; one entry armed never and fired
never), and a headline count whose parenthesized
components summed to 2 less than the headline. Both
were caught by hand-counting, at agent-attention
prices, in work whose whole point was checking counts.
The extraction is fully deterministic; only the pricing
of a disagreement is judgment, and that stays with the
agent reading the output. This check is the extraction,
mechanized: it reports counts, it does not price them.

**What it extracts.** Given source record files, the
check extracts the counts they actually contain and
prints each figure with the file and the line or key
path it came from:

- **JSON registries** (a ``.json`` source): every list
  in the tree yields a count figure named by its key
  path (``entries``, ``passes[2].receipts``); every
  numeric leaf (booleans are not numbers here) yields a
  figure named by its key path; and over a list of
  record objects, each field the records carry yields a
  total figure named ``<path>[].<field>`` — the sum of
  the field's list lengths, or of its numeric values,
  over the entries carrying it. A field that is a list
  in one entry and a number in another yields no total:
  no blended figure is invented over the per-entry
  figures. A root-level list is
  named ``entries``; a root-level number, ``value``. A
  list of scalars yields its count alone — its elements
  are not figures. A ``.json`` source that does not
  parse is a source that could not be read.
- **Markdown tables** (any other source): a pipe table
  (a header row, a ``---`` separator row, data rows)
  yields a ``table <n> rows`` figure (its data-row
  count) and, for each column whose data cells all
  parse as numbers (commas stand as thousand
  separators; an empty cell is not a zero, so one empty
  cell takes the column out), a ``table <n> sum of
  <header>`` figure. Tables are numbered in file order;
  a figure's provenance is the header row's line.
- **Stated verdict lines** (markdown, outside
  tables): a line whose whole content is a label and a
  count — ``Label: 19``, bulleted or with the label in
  bold, the label opening with a letter and carrying no
  colon of its own. A headline may carry its components
  in parentheses — ``Label: 20 (12 + 8)`` — and then the
  components are extracted too, and the source is
  checked against itself: components that do not sum to
  the headline are a **self-disagreement**, flagged on
  the line they stand on. A parenthesized tail that is
  not a sum of numbers is not a stated form, and
  the line yields no figure.

**The claimed figures.** ``--claims PATH`` names the
filing's claims, one per line: ``<name> = <figure>``,
or ``<file> :: <name> = <figure>`` to name the figure
in one source file (matched by the file's base name).
Blank lines and ``#`` comments are skipped; a line in
neither form is a **malformed claim**, named with its
line — never guessed into a claim. Each claim is
printed beside the extracted figure it names: a claim
whose figure differs is a **claim-mismatch**; a claim
naming no extracted figure is an **unmatched claim**;
a claim whose name stands more than once across the
sources is an **ambiguous claim**, since no single
extracted figure answers it. Disagreements are flagged
and nothing else is asserted — the check reports
counts, it does not price them.

**The verdict.** The section's state is ``agree``
when claims were supplied and every one matches,
``extracted`` when no claims were supplied and the
figures stand printed, ``disagreed`` when any
disagreement stands, and ``unverified`` when a source
could not be read — or when a source yields no figures
at all in the shapes this check reads: a named record
that reads as nothing is a format that may have
drifted, and a vacuous agreement over it would be the
family's founding failure in a new coat. The run
passes on ``agree`` and ``extracted`` and fails
otherwise. A claims file that cannot be read leaves
the run unverified with the problem named — no filing
is ever compared against an unread claims file.

The check is standalone, like receipts-check and
gates-check: its inputs are the files it is handed —
no config is loaded, no board is read, no watermark
moves — and it is read-only over the records it
checks: every run re-reads the live sources and
writes nothing.

MCP classification (see ``gameright.core.mcp.ACCESS``):
``status figures-check`` is a **read** — it writes
nothing and moves no watermark.
"""
from __future__ import annotations
from .check import (
    figures_check,  # noqa: F401
    run_figures_check,  # noqa: F401
)
from .claims import parse_claims  # noqa: F401
from .jsonread import extract_json  # noqa: F401
from .markdown import extract_markdown  # noqa: F401
from .section import (
    PROVENANCE,  # noqa: F401
    compute_section,  # noqa: F401
    section_lines,  # noqa: F401
)
