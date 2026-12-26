"""The relay (GR #1821): a parked worker asks, a desk
answers, the answer wakes it.

The Author's commission, verbatim (2026-12-22): "And,
now that that's done, we can do something fun. Instead
of having your workers despawn when they're confused,
we can create a simple relay table so your workers and
you can talk to one another when needed." The defect
it cures is the despawn-and-successor pattern: a seat
that stops mid-act is terminal, and its successor
re-pays its reads. A confused worker instead parks —
reachable, in its own context — and is answered where
it stands.

The exchange, on the settled layer's native machinery:

- **The ask is one call and one transaction.** A
  worker that hits something it cannot understand to
  continue fires the call (``gameright signal
  relay-ask``, over :meth:`RelayWriter.ask`): the
  entry written to ``relay_entries``, the worker's own
  row flagged with the entry's id
  (``workers.direction_relay_id`` — null at rest; the
  parked state derives from it standing non-null, in
  the claims idiom, and the read layer names the state
  ``direction_requested``, the Author's provisional
  name settled there), and the NOTIFY fired at commit
  on the relay's own channel (:data:`RELAY_CHANNEL`)
  with the entry as its key — never the record.
- **The wait is the call's second half.** The call
  then LISTENs on the channel and hangs — no polling
  anywhere in the path. On the wake it re-reads its
  entry, prints the answer to its own output as its
  return (the Author's refinement, 2026-12-22: "You
  can even have the response output directly to the
  console output so, in the workers perspective, it's
  a direct response from its call" — from the worker's
  side the call simply answers, like any call that
  took a while), and clears its flag in the act of
  resuming.
- **The answer is a write to the same row.** The desk
  side (``gameright signal relay-answer``, over
  :meth:`RelayWriter.answer`) writes the answer, its
  answerer, and its moment onto the entry; that write
  fires the NOTIFY that wakes the waiter, which reads
  the answer from the table. The desks' own notice of
  a standing ask rides the consumers' standing form:
  :class:`RelayDesk`, a wake-and-reread consumer on
  the relay channel, reading the open entries standing
  for its desk through the read layer's views.

**The answer's authority** (the desk's proposal,
standing uncorrected by the Author): an entry is
answerable by the worker its target names, by that
worker 's desk root, and by main — the house's main
seat, standing in the workers table under
:data:`MAIN_WORKER_NAME`. The set is enforced here, by
the answering worker's row; anyone else's answer is
refused in plain words. A desk closing an entry by
hand is the same write with the desk's closing words
as the answer — an answer-shaped write the waiter
reads, never a silent end.

**No outer bound stands in the machinery** (the
desk's proposal, standing uncorrected): a timeout
that despawns is the defect this build cures. A wait
ends by an answer, or by a desk's close. The two
platform limits the Author named stand as the wait's
re-enterable form, not as exceptions to it:

- **A cut call costs a re-attach, never the worker**
  (her MCP-timeout concern). The state lives in the
  row, not in the call: the ask is idempotent by relay
  id — and by the flag itself, so a re-fired ask that
  names no id attaches to the entry already standing
  under the worker's flag rather than writing a
  second. An answer that landed meanwhile returns
  immediately on the re-attach.
- **A restart costs a re-attach, never the exchange**
  (her VM-restart concern). The parked state survives
  the process: the worker's row still carries its
  flag, the read layer's prepared document still
  shows the parked worker, and the entry — the
  question, and the answer if one was written while
  the worker was down — stands in the table for its
  re-attach.

What stands here is the relay and its proofs only: no
live database is touched — the schema's application
to the standing database rides the deployment update
(the schema's and read layer's own ensure forms,
GR #1821's statements among them), and the first live
read after it must show a parked worker's flag and
entry in the prepared document, as the proof here
shows them on scratch. The draft's four open
questions stand open; this build settles none of
them.
"""
from __future__ import annotations
from .vocabulary import (
    MAIN_WORKER_NAME,  # noqa: F401
    RELAY_CHANNEL,  # noqa: F401
    RelayEntry,  # noqa: F401
    RelayRefusal,  # noqa: F401
    RelayTimeout,  # noqa: F401
    relay_payload,  # noqa: F401
)
from .waiting import (
    RelayDesk,  # noqa: F401
    RelayDeskResult,  # noqa: F401
    settle_answered,  # noqa: F401
    wait_for_answer,  # noqa: F401
)
from .writer import RelayWriter  # noqa: F401
