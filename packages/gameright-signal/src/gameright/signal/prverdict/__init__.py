"""The pr-verdict composition (GR #1698): one PR's
verdict, derived from the journal at the serve.

The Author's ruling (2026-12-21): "PR watchers shouldn't
be polling at all... That's not how a signal system
works." ``gameright status pr-verify`` judged reads a
caller polled from GitHub per PR per round; the verdict
it polls for already stands in the house's own record —
the pull_request payloads the webhooks journal as
source records, and the settlements the check-run
derivation judges (``ci.settled``, and the routing forms
``ci.red`` / ``ci.wake`` that carry the same run set).
This module is the serve's composition of that record:
it folds one PR's journal movements into the canonical
payloads and judges them through the one judge
(``gameright.core.statusprjudge``), so the serve's
verdict cannot differ from the file form's by door. It
is a read of the journal at request time, in the one
projection's family — no derivation stands beside it,
and nothing here writes.

The composition reads the journal as the journal
stands. The envelope persists refs, never the source
record — a record stands in the journal only as its
hash (``source_hash``), by the envelope's own design —
so the verdict's facts are the ones the derivations
stamp into the movements' refs: a PR movement carries
its head, state, merge instant and mergeability
reading; a settlement carries its judged run set. The
derivations stamp them since this build (GR #1698);
a movement derived before it carries neither, and the
composition reads it as it stands — no record — never
as a fabricated one.

The composition's evidence discipline:

- the PR payload is the journal's latest PR movement
  for the PR, its refs lifted into the judge's
  vocabulary below: the mergeability word and flag
  pass through exactly as the record carried them, so
  the judge's branches certify exactly what they
  certify over a handed read — no more (a flag true
  without a word stands unknown there) and no less (a
  flag false is the conflict on both doors). A record
  carrying neither stands unknown, and an unknown half
  certifies nothing;
- the checks payload is the latest settlement standing
  on the PR's current head. A head with no settlement in
  the record is not an empty read — it is a positive
  fact the journal states, and the verdict says so in
  its own form: unsettled, the wait is the verdict. A
  PR the journal carries no movement for at all is the
  named unknown: no verdict is derived, and it never
  reads as a silent green;
- the landing half rides the same judge: a merged
  record dispatches to the landing verdict, and a named
  closing issue's state reads from the journal's own
  issue movements.

The read is bounded by the head's own establishment:
gathering scans backward from the journal's head and
stops at the movement that established the head under
judgement (or at the PR's opening), since no settlement
for that head can stand earlier. The named-unknown
answer is the scan's one unbounded case — it must read
to the journal's start to say nothing stands — the
cost class the claims read already proved (GR #1680:
418,906 events scanned in 0.71s through the serve's own
pages; this read is in-process).
"""
from __future__ import annotations
from .compose import (
    compose,  # noqa: F401
    verdict_for,  # noqa: F401
)
from .gather import (
    ISSUE_STATE_TYPES,  # noqa: F401
    PR_RECORD_TYPES,  # noqa: F401
    SETTLEMENT_TYPES,  # noqa: F401
    gather,  # noqa: F401
    gather_issue_state,  # noqa: F401
    lift_checks_payload,  # noqa: F401
    lift_pr_payload,  # noqa: F401
)
