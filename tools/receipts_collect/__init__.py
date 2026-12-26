#!/usr/bin/env python3
"""The receipts collector-composer (issue #1038).

The desk's receipts reach main by a channel that runs on
trust alone, and the shipped gate — ``gameright status
receipts-check`` — judges a finished batch's coverage
against the board. What the gate never did is the
collecting: an agent enumerated the window's merges by
hand, appended the ones no seat had receipted, ran the
gate, and composed the batch text. Every step of that is
determined by the record, so it stands here as a script
(the Author's standing rule: everything deterministic
should be deterministic). The agent keeps only the send
itself, and the handling when the gate fails.

The act, in order:

  collect   read the stored watermark (the last
            successful send's instant) and enumerate the
            repo's merges in the gate's own window —
            merged PRs with ``mergedAt`` at or after the
            watermark, read through the same `gh` seam
            the status family uses. A board that cannot
            be read stops the run here: nothing is
            appended, nothing is composed, and the
            failure is printed as the finding it is.
  append    for each enumerated merge the pending file
            does not name in the checkable form
            (``PR #NNN``), append a mechanical receipt in
            the standing form — enumeration first, then
            one entry per merge, ``PR #NNN (merge <sha>)``
            with the board's title, marked as the
            collector's entry with the gloss owed by the
            landing's seat. Existing text is never edited;
            the gloss stays hand-written by design, and a
            stub is a true statement, never a gloss.
  gate      run the shipped gate over the pending file
            with ``--since`` at the watermark and hold
            the composition on its verdict, exactly as
            the desk's cron holds the send.
  compose   on a PASS, the batch text — the pending
            file's whole content, the receipts the window
            accumulated — is written to ``--batch-out``
            (or stdout), ready to send. On any other
            verdict the gate's lines are printed whole,
            no batch is written, and the run exits with
            the gate's code: a coverage failure is a
            finding to state, not a text to compose.

``--verify-only`` skips the append step: the pending
file is gated exactly as it stands, which is the form in
which a missing merge fails in this script's hands
exactly as it fails by hand.

The watermark is never moved here. It records the last
successful send, the send is the agent's act, and the
file moves when the send lands — outside this script.
One race is named rather than hidden: a merge landing
between the enumeration and the gate's own read stands
in the gate's window unreceipted, the gate reports it
missing, and the run signals — the desk re-runs, which
is the correct shape for a channel whose whole point is
that the board, not the batch, is the record.
"""
from __future__ import annotations
from .cli import main  # noqa: F401
from .merges import (
    enumerate_merges,  # noqa: F401
    named_numbers,  # noqa: F401
    stub_block,  # noqa: F401
)
