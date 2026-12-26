"""The standing worker-set check (issue #1285): the state
computation's open worker set, reconciled against the
runtime's live seat list on the board reconciler's cycle.

The occasion is the Author's capture of 2026-12-18 20:54 CST:
the page's header read WORKERS 15 against four live seats, and
the desk's name-by-name reconciliation (recorded on issue
#1282) sorted the standing cards by hand — live seats standing
twice under two id forms, finished seats that never dissolved,
queue actors holding job items, one live seat the graph never
drew. GR #1282 cured the fold's derivations; nothing stood
watching for the next divergence. This module is that watch,
in the triage flags' own form (``flagemit.py``): on its cycle
the reconciler compares the two sets and flags any divergence
as a journal event routed to the owning desk. The check reads
both sets as they stand at the cycle; it does not cure —
cures remain the owning desk's act, as with the grouping
flags.

The two reads:

- **The standing set** is the state computation's open worker
  set — the same derivation the page serves (under #1260, the
  journal's SQL view; the fold of ``statefold/`` is the same
  derivation in its other standing form, and the parity
  fixture holds them to one output). A worker record enters
  the comparison only in its **seat form**: standing open,
  carrying lifecycles (a started its finished has not
  matched), and named by an agent id. A worker the fold holds
  open on job items alone is a queue actor, not a seat — the
  reconciliation named that class apart, and it stands apart
  here: no lifecycles, no comparison.
- **The live set** is the runtime's own record of its seats:
  the session files under the agents root, read through the
  shipped session-files source — a
  worker with no completion handoff in its parent's record
  reads running. Running alone is not live: a seat whose
  parent died with it (a replaced machine, a killed session)
  leaves a running record and no handoff, forever. Liveness
  is the runtime adapter's own derivation
  (``runtimeadapter.py``): a running worker whose last
  heartbeat stands older than its declared heartbeat interval
  is dead — its heartbeat missed — and no seat. The read is
  the files', not the journal's and not any reader's state:
  a derivation blind in the same place as the pipeline it
  checks would agree with the state computation exactly
  where both are wrong.

Identity is GR #1282's canonical join, applied to the union
of both sets: ids related by prefix (a seat's short form is
its full UUID's first segment) are one seat, and the seat's
canonical name is the shortest id standing in its family.
The check canonicalizes both sides itself, so the duplicated
class is real whatever serving form produced the record —
the view joins the forms, the fold does not, and the watch
stands over both.

The divergence classes, in the flag vocabulary:

- ``worker-standing-no-seat`` — a standing record with no
  live seat: a finished seat that failed to dissolve.
- ``worker-seat-no-record`` — a live seat with no standing
  record: a seat the state never formed.
- ``worker-seat-duplicated`` — a seat standing twice: two
  standing records under one canonical id.
- ``desk-no-journal-presence`` — the desk-scale absence
  (the Author's witness finding of 2026-12-19, settled on
  this issue's face): a desk holding live runtime seats and
  no journal presence at all — the desk was never
  provisioned into the signaling system, so nothing it does
  reaches the journal. It flags **by desk, not by worker**.
  A comparison keyed on the journal's own desks can never
  see it: the worker classes above all start from records
  the journal holds, and an unprovisioned desk holds none.
  This class starts from the runtime's side — the live
  seats grouped by their desk, read against the state
  record's desk set (every desk the computation has seen in
  its window, workers open or not). A desk whose seats emit
  stands in that set by its own emissions; a desk absent
  from it while its seats run is absent from the journal
  altogether.
- ``out-of-order-fill`` — a seat fill that deviates from
  the desk's declared standing order without its reason on
  the record (the staging-repair commission, GR #1325,
  extending GR #1187: each desk's standing order stands as
  board data, refills read from the queue head, and a fill
  that deviates carries its reason on the record). The
  class's form stands here whole — the declared order and
  the fills as the comparison's staged inputs, the flag in
  the family's form — but the queue data itself is
  #1325/#1187's build, which lands after this one: the
  live form engages when that data stands, and until then
  nothing in the reconciler's cycle feeds this comparison.
  The class is proved in its staged shape, and the landing
  record names that boundary in so many words.
- ``worker-reported-stall`` — a reported-path-only
  ingress's worker standing open past its stall timer
  with no finish reported (issue #1389). An ingress with
  no readable runtime record declares the mode in its
  per-agent setup (``ingressmodes.py``): its workers are
  judged on their reported path alone — excluded from the
  seat comparison above, whose verdicts presume a
  substrate — and a missing finish reads as this stall,
  marked **observed**. No died signal is expected from
  such an ingress, and none is inferred: the class is a
  stall, not a death. The comparison takes the declared
  desks and their timers as staged inputs, in the fill
  comparison's form.

A **grace** stands between a divergence and its flag, on
both sides: a finish (or a start) in flight to the journal
at the cycle's moment is not a divergence. A standing record
flags only when its last movement is older than the grace;
a live seat flags only when it has run longer than the
grace. The grace is minutes; the stuck seats the
reconciliation named stood for hours.

The firing's form is the triage flags' standing form, shared
with ``flagemit`` so the staffing consumer (issue #1309)
subscribes to one vocabulary: one journal event per flag
episode, type ``triage.flagged``, provenance ``derived``,
ingress ``reconciler``; its refs carry the seat's canonical
id (``worker``), the flag's form (``flag``), the owning desk
(``desk``) and a fingerprint of the state the flag was
computed from — a desk-scale firing carries the desk in
place of the worker, in its refs, its source key
(``triage-flag:desk:…``) and its latch key alike; its source record carries the evidence whole
— the class, the seat's standing forms or live record, the
desk, the moments as read. The latch is the sustained
primitive with a hold of zero, as in ``flagemit``: a
divergence standing in a cycle whose episode is not in the
latch record fires; while it stands it is latched and
silent; a cycle that finds it cleared closes the episode,
and a recurrence is a new episode and fires again. The
caller persists the latch beside the runner's other records;
losing it re-opens episodes, as the primitive states.
"""
from __future__ import annotations
from .compare import (
    compare,  # noqa: F401
    compare_desks,  # noqa: F401
)
from .emission import (
    WorkerEmission,  # noqa: F401
    emit_worker_flags,  # noqa: F401
)
from .fills import (
    DeclaredOrder,  # noqa: F401
    Fill,  # noqa: F401
    compare_fills,  # noqa: F401
    flag_key,  # noqa: F401
)
from .reported import (
    ReportedWorker,  # noqa: F401
    compare_reported,  # noqa: F401
    reported_from_record,  # noqa: F401
)
from .vocabulary import (
    DESK_NO_JOURNAL,  # noqa: F401
    Divergence,  # noqa: F401
    GRACE_SECONDS,  # noqa: F401
    LiveSeat,  # noqa: F401
    OUT_OF_ORDER_FILL,  # noqa: F401
    REPORTED_STALL,  # noqa: F401
    SEAT_DUPLICATED,  # noqa: F401
    SEAT_NO_RECORD,  # noqa: F401
    STALL_AFTER,  # noqa: F401
    STANDING_NO_SEAT,  # noqa: F401
    StandingWorker,  # noqa: F401
    canonical_ids,  # noqa: F401
    desks_from_record,  # noqa: F401
    is_agent_id,  # noqa: F401
    live_from_workers,  # noqa: F401
    standing_from_record,  # noqa: F401
)
