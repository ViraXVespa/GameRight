"""The board-event router's recipient derivation, in the
store form (GR #1598; the derivation the typed store's
component registry names for the board-router — "board
events matched to desks and holders, as a query over the
claims table", GR #1565 — the table's name in the
registry's seed; since GR #1729 the query stands over
the journal's claim derivation, and the seed's words are
history's).

The router as landed (GR #1172) carries this derivation in
the deployment's consumer: a fold over the journal's worker
lifecycle for its open set, a live board read for its claims
fallback, and signal lines appended to the inbox of record.
The derivation's rule — who a board event is delivered to —
is the chain's, not the deployment's, and in the re-derived
form it stands here, over the typed store: the holder join
is a query over the claim derivation (`TypedStore.holders`
— "the router's question, answered by the store"), and a
delivery is a row (`deliveries.deliver`), read back from
the store.

**The default (GR #1598).** A board event on an issue no
worker holds is delivered to the owning desk — the desk
holds its pool's unclaimed work, so a comment, a label
move, or a prerequisite landing on any open issue
reaches a chair that can act on it. A defaulted
delivery reads as defaulted in its own refs: `routed`
stands `no-holder` and the join stands `no-holder-fallback`
(the standing marks, carried from the inbox form into the
row), where a held delivery names its holder and its join
instead. The two are never indistinguishable.

**No empty recipient.** The filing's second clause: the
delivered record names its recipient in every case, and an
empty recipient reads as a defect in the pass, not a
delivery. The derivation enforces it at its own boundary —
every planned delivery's desk is checked as the plan
stands, and a derivation that yields an empty desk (a
desk map naming a repo to an empty string) refuses by
name, `BoardRouteRefused`, and writes no row. There is
no plan this module returns whose delivery resolves to
nobody.

**The classes carried** are the routing table's, as the
landed router states them: a comment on an issue
(`board.comment`), a state-changing label move
(`board.state`), a prerequisite landing reaching each
dependent the closing frees (`board.prerequisite`), and
the PR rows (`board.pr`) — a PR event to the owning desk,
a merge to the holders of its linked issues and to the
orchestrator, or to the owning desk by the same default
when no linked issue is held. A comment that is itself a
claim or release record is the holder join's own traffic
and plans nothing; `principal.commented` is its
`comment.created` twin and plans nothing. An event
matching no row plans nothing and is counted, not
delivered — journaled-only by design.

**Named, not carried.** Two clauses of the table as filed
await an ingress that journals them, and no derivation can
route what the journal does not carry: a priority raise
derives no journal event (priority labels stand outside
the label derivation's gate set), and a blocked-by link
added or removed derives none either. The day an ingress
journals them, this derivation's rows consume them — a
priority move is a `gate.changed` shape away. The landing
wake (GR #1503) likewise stands outside this derivation:
its address is the predecessor's own staging record, read
at the merge, and its addressed-to-no-one count is the
design's own accounting (GR #1612 carries its specimens);
this module's default governs the rows that address a
holder or a desk, and does not re-address the wake.

Dedupe is the store's read: a re-route of the same source
event finds its row already standing undelivered — keyed
on the refs the row carries (kind, desk, source key, and
the issue or PR it names) — and writes no second row.
"""
from __future__ import annotations
from .planning import (
    BoardRouteRefused,  # noqa: F401
    PR_EVENT_TYPES,  # noqa: F401
    PlannedDelivery,  # noqa: F401
    holder_deliveries,  # noqa: F401
    issue_ref_of,  # noqa: F401
    owning_desk,  # noqa: F401
    plan_deliveries,  # noqa: F401
)
from .routing import route_board_event  # noqa: F401
