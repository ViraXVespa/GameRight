"""The Active Work cross-check: the checkpoint's block against
the live boards (incorporation step 1, issue #493).

``gameright status report`` lifts the driver checkpoint's
machine-lifted Active Work block and renders it; until this
check, nothing compared the block with the boards it claims to
describe — a stream could be named with no work standing
behind it, and a stream with live work could go unnamed, and
neither showed anywhere. The check runs both directions:

- **named ⇒ live** — every stream the block names has live
  work on its board;
- **live ⇒ named** — every stream with live work is named in
  the block.

**Live work** is defined mechanically, so the check never
stands on a judgment: a stream's repo has at least one open
PR, or at least one open issue carrying a live claim. A claim
is a comment in the contributor protocol's §3 grammar — it
opens with ``/claim`` and carries ``Agent:`` / ``Row:`` /
``Date:`` lines — and it is live while the protocol's expiry
leaves it standing: a claim with no PR and no progress note
within 2 hours lapses (§3, claim expiry — the standing
term is the Author's 2-hour expiry, restored on issue
#1460; the protocol's written figure was 48 hours until
her word replaced it). This reader
measures the progress-note half from the board: the standing
(latest) claim's last activity is the later of the claim
itself and any comment standing after it on the issue, and
the claim is live while that activity is within 2 hours.
The PR half is the named simplification: a claim kept alive
only by a PR, with no comment activity inside 2 hours,
reads as lapsed here — PR linkage is the claims ledger's
computation (incorporation step 3), not this check's. A
holder's release is likewise not parsed here: the
release grammar stands in the claims ledger since issue
#681, and this check — which asks only whether a stream
has shown live work — still reads the released claim
live until it lapses. The exact reader is the ledger;
this reader stays loose, and says so.

On an assignment-form board (issue #1460) the loose read
is looser still, and stated: a live claim is an open
issue carrying an assignee whose board record moved
within the lapse window. The assignment field names no
holder and the journal is not read here — the ledger is
that form's exact reader; this check needs only the
live-work fact.

The check runs inside ``status report``'s code path — the
report passes the block's entries to the packet build, which
computes this section from the same repo read and one claims
read per repo, after the report's input validation, so a
broken checkpoint still refuses before any delta window is
consumed — and standalone as ``gameright status
active-check``, which reads the same inputs and boards,
writes nothing, moves no watermark, and exits non-zero on a
mismatch. The packet section is the structured record (per-
stream verdicts, the counts behind them, the read's
provenance); the rendered report prints any mismatch as
plain-words lines in its Active Work area. Neither form ever
passes silently or vacuously: a board that could not be read
is a named unknown, never a zero, and nothing named with
nothing live anywhere is the named **idle** state, stated as
such.

MCP classification (see ``gameright.core.mcp.ACCESS``):
``status active-check`` is a **read** — it writes nothing and
moves no watermark.
"""
from __future__ import annotations
from .check import (
    active_check,  # noqa: F401
    run_active_check,  # noqa: F401
)
from .claims import (
    LAPSE,  # noqa: F401
    SWEEP_MARK,  # noqa: F401
    _read_claims,  # noqa: F401
    live_claim,  # noqa: F401
    parse_claim,  # noqa: F401
    sweep_marker,  # noqa: F401
)
from .section import (
    PROVENANCE,  # noqa: F401
    compute_section,  # noqa: F401
    section_for_packet,  # noqa: F401
    section_lines,  # noqa: F401
)
