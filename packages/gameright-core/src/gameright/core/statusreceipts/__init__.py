"""Receipts completeness: the batch window's merges,
derived from the board, against the batch that claims
them (incorporation step 6, issue #513).

The house's desks report their merges to main in hourly
batched receipts — hand prose on a channel that runs on
trust alone. The gloss stays hand-written by design; what
was never checked is the coverage: whether every merge
that landed on a desk's board in the batch's window
actually appears in the batch, and whether every merge
the batch claims actually happened. A missing receipt is
a merge main never hears about; a claimed merge that did
not happen is worse, and until this check both were
indistinguishable from a complete batch until a human
re-read the board.

The gate (joint incorporation proposal, adoption item
10): **the merges on a desk's board in the batch window,
derived from the board, must each appear in the batch;
the gloss stays hand-written.** This check judges
coverage only, never wording. The board side is derived,
not remembered: the merged PRs on the named repo in the
window, read through the same `gh` seam the status family
uses, with their merge instants. The batch side is parsed
for the merges it names, and a merge **appears** only in
the channel's checkable form — its PR number named as a
PR (``PR #512``, or a list under one ``PRs`` heading:
``PRs #499/#507/#509``). That form is the contract the
gate holds the channel to: it is the form the house's
receipts already use, and it is the only form a reader —
human or mechanical — can tie to a board record without
guessing.

The window is explicit and named on the verdict:
``--since`` (inclusive) to ``--until`` (inclusive; the
run's instant by default). A completeness claim without
its window is the hand-wave this gate replaces. The
composition the check is built for: a desk's hourly
receipts cron runs it immediately before sending, with
``--since`` set to its last successful send, and holds
the send on a non-zero exit.

Per repo the verdict classes are ``complete``,
``incomplete`` and ``unverified``, from these findings:

- **missing** — a merge in the window the batch never
  names at all: a completeness defect.
- **ambiguous** — a merge in the window the batch
  gestures at without the checkable form: its number
  appears only bare, or only as its issue's number, so
  the naming cannot be checked as a merge naming. Named,
  and counted neither as covered nor as missing. A line
  that claims a merge in merge vocabulary and names no
  PR at all is the same class at batch level: an
  uncheckable claim, named with its line.
- **unconfirmed** — a merge the batch names in PR form
  that the board does not confirm as merged: no such
  number on the board, an issue wearing a PR's clothes,
  or a PR standing open or closed-unmerged. Named with
  its reason, distinctly from missing — a receipt
  claiming a merge that did not happen is the worse
  defect.
- **unverified** — the board could not be read: the
  check names the problem and never reports complete
  over a board it did not read.

A merge the batch names in PR form that the board
confirms merged **outside** the window is counted as
confirmed-outside and stated on the verdict: a late
receipt is a true statement, not a defect, and the gate
does not hide it either.

This check is standalone by design, where steps 1–5
wired their sections into the status packet: receipts
are per-desk channels — each desk's cron holds its own
batch file and its own last-send instant — and the hub
packet has neither a receipts input nor a window source.
Wiring this gate into the packet would invent both, so
the registration is the command and its documented
invocation (docs/status.md carries it).

MCP classification (see ``gameright.core.mcp.ACCESS``):
``status receipts-check`` is a **read** — it writes
nothing and moves no watermark.
"""
from __future__ import annotations
from .batch import parse_batch  # noqa: F401
from .board import (
    _in_window,  # noqa: F401
    repo_verdict,  # noqa: F401
)
from .check import (
    receipts_check,  # noqa: F401
    run_receipts_check,  # noqa: F401
)
from .section import (
    PROVENANCE,  # noqa: F401
    compute_section,  # noqa: F401
    section_lines,  # noqa: F401
)
