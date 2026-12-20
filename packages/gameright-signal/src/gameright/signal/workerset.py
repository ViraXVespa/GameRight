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
  journal's SQL view; the fold of ``statefold.py`` is the same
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

import hashlib
import json
import re
from dataclasses import dataclass, field

from .envelope import Event, make_event
from .flagemit import INGRESS, KIND
from .router import ORCHESTRATOR, Signal
from .sustained import Condition, Sample, observe

#: The divergence classes, in the flag vocabulary. These are
#: the ``flag`` values a worker-set firing carries, beside the
#: board flags' forms in the one ``triage.flagged`` family.
STANDING_NO_SEAT = "worker-standing-no-seat"
SEAT_NO_RECORD = "worker-seat-no-record"
SEAT_DUPLICATED = "worker-seat-duplicated"
DESK_NO_JOURNAL = "desk-no-journal-presence"
OUT_OF_ORDER_FILL = "out-of-order-fill"
REPORTED_STALL = "worker-reported-stall"

#: The stall timer's default for a reported-path-only
#: ingress (issue #1389), in seconds: a reported worker
#: whose last movement stands older than this with no
#: finish reported reads as stalled. A declaration may
#: state its own timer (``ingressmodes`` carries it); the
#: default stands at the reconciler cycle's own grain.
STALL_AFTER = 1800.0

#: The grace, in seconds, between a divergence and its flag,
#: on both sides of the comparison: a lifecycle movement in
#: flight to the journal at the cycle's moment is not a
#: divergence. Minutes, against stuck seats that stood for
#: hours.
GRACE_SECONDS = 600.0

_UUID = re.compile(
    r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$")
_SHORT = re.compile(r"^[0-9a-f]{8}$")


def is_agent_id(name: str) -> bool:
    """An id in either standing form: a seat's full UUID, or
    the short form its desk's emissions carry (the UUID's
    first segment)."""
    return bool(_UUID.match(name) or _SHORT.match(name))


def canonical_ids(ids) -> dict[str, str]:
    """GR #1282's canonical join over a set of ids: each id's
    canonical name is the shortest id standing in its prefix
    family (an id is its own prefix), or itself where no
    shorter relative stands. Non-agent names are their own
    canonical — they carry no second form."""
    unique = sorted(set(ids))
    out: dict[str, str] = {}
    for ident in unique:
        best = ident
        for other in unique:
            if len(other) < len(best) and ident.startswith(other):
                best = other
        out[ident] = best
    return out


@dataclass
class StandingWorker:
    """One seat-form record of the state computation: standing
    open, carrying lifecycles, named by an agent id — the
    record as the state computation serves it."""

    name: str  # the id as served (either standing form)
    desk: str = ""
    open_item: str | None = None
    last: float | None = None  # the last movement's moment, epoch seconds
    lifecycles: int = 0

    def record_dict(self) -> dict:
        return {
            "name": self.name, "desk": self.desk,
            "open_item": self.open_item, "last": self.last,
            "lifecycles": self.lifecycles,
        }


@dataclass
class LiveSeat:
    """One live seat in the runtime's own record."""

    worker_id: str  # the full UUID, as the session files name it
    desk: str = ""
    started_at: float = 0.0
    last_heartbeat: float = 0.0

    def record_dict(self) -> dict:
        return {
            "worker_id": self.worker_id, "desk": self.desk,
            "started_at": self.started_at,
            "last_heartbeat": self.last_heartbeat,
        }


@dataclass
class Divergence:
    """One judged divergence: its class, the seat it names,
    the desk that owns the cure, and the evidence as read.
    A desk-scale divergence (``by_desk``) names a desk in
    ``canonical`` instead of a seat — it flags by desk, not
    by worker. A fill divergence (``by_fill``) names the
    filled item in ``canonical`` — it flags the fill, at its
    desk."""

    form: str
    canonical: str
    desk: str
    detail: str
    evidence: dict = field(default_factory=dict)
    fingerprint: str = ""
    by_desk: bool = False
    by_fill: bool = False
    by_reported: bool = False


def standing_from_record(record: dict) -> list[StandingWorker]:
    """The seat-form standing set in a state record (the
    view's served record, or the fold's — one shape): workers
    standing open, carrying lifecycles, named by an agent id.
    Queue actors — open on job items alone, no lifecycles —
    stand apart and never enter the comparison."""
    out: list[StandingWorker] = []
    for worker in (record.get("workers") or {}).values():
        if not worker.get("open"):
            continue
        lifecycles = worker.get("lifecycles") or {}
        if not lifecycles:
            continue
        name = str(worker.get("name") or "")
        if not is_agent_id(name):
            continue
        last = worker.get("last")
        out.append(StandingWorker(
            name=name,
            desk=str(worker.get("desk") or ""),
            open_item=worker.get("openItem"),
            last=float(last) if isinstance(last, (int, float)) else None,
            lifecycles=len(lifecycles),
        ))
    return out


def desks_from_record(record: dict) -> set[str]:
    """The journal's desk set in a state record: every desk
    the state computation has seen in its window — the
    record's own ``desks`` map carries the house's declared
    population whole (GR #1436) — standing alone is the
    population's, not presence — so presence is read as the
    record evidences it: an entry carrying a last moment or
    any worker, open or finished alike. This is
    the presence the desk-scale class reads against: a desk
    in this set has a journal presence; a desk absent from
    it has none in the computation's window."""
    out: set[str] = set()
    for name, desk in (record.get("desks") or {}).items():
        if not str(name):
            continue
        desk = desk or {}
        if desk.get("last") is not None or desk.get("workers"):
            out.add(str(name))
    return out


def live_from_workers(records, now: float | None = None) -> list[LiveSeat]:
    """The live set in a session-files source read: the
    workers the runtime's record states running, in
    ``sources.WorkerRecord`` shape — minus the dead, by the
    runtime adapter's heartbeat-missed derivation: a running
    worker whose last heartbeat stands older than its
    declared interval at ``now`` is no seat. ``now`` None
    states no moment and takes the records as stated (the
    pure form, for specimens that stage their own liveness
    in the records' states)."""
    out: list[LiveSeat] = []
    for record in records:
        if record.state != "running":
            continue
        if not is_agent_id(str(record.worker_id)):
            continue
        last_heartbeat = float(record.last_heartbeat or 0.0)
        if now is not None and last_heartbeat:
            interval = float(record.heartbeat_interval or 900.0)
            if now - last_heartbeat > interval:
                continue  # heartbeat missed: dead, not live
        out.append(LiveSeat(
            worker_id=str(record.worker_id),
            desk=str(record.sub_contact or ""),
            started_at=float(record.started_at or 0.0),
            last_heartbeat=last_heartbeat,
        ))
    return out


def _fingerprint(form: str, basis: dict) -> str:
    """A fingerprint of the state the flag was computed
    from, in the board flags' discipline: a changed state
    yields a new fingerprint."""
    text = "|".join([form, json.dumps(basis, sort_keys=True)])
    return hashlib.sha1(text.encode("utf-8")).hexdigest()[:12]


@dataclass
class ReportedWorker:
    """One standing worker of a reported-path-only ingress
    (issue #1389): standing open, carrying lifecycles, under
    a desk a declaration covers — the record as the state
    computation serves it, in any name form (an outside
    ingress names its workers by its own task and slice
    ids, not by this runtime's agent ids, so the seat
    form's name test does not apply)."""

    name: str
    desk: str = ""
    open_item: str | None = None
    last: float | None = None  # the last movement's moment, epoch seconds
    lifecycles: int = 0

    def record_dict(self) -> dict:
        return {
            "name": self.name, "desk": self.desk,
            "open_item": self.open_item, "last": self.last,
            "lifecycles": self.lifecycles,
        }


def reported_from_record(record: dict,
                         desks: set[str]) -> list[ReportedWorker]:
    """The reported standing set in a state record: workers
    standing open, carrying lifecycles, under a desk a
    reported-path-only declaration covers (``ingressmodes``
    reads the declarations; this takes the desks they
    cover, as the comparison's staged input)."""
    out: list[ReportedWorker] = []
    if not desks:
        return out
    for worker in (record.get("workers") or {}).values():
        if not worker.get("open"):
            continue
        lifecycles = worker.get("lifecycles") or {}
        if not lifecycles:
            continue
        desk = str(worker.get("desk") or "")
        if desk not in desks:
            continue
        last = worker.get("last")
        out.append(ReportedWorker(
            name=str(worker.get("name") or ""),
            desk=desk,
            open_item=worker.get("openItem"),
            last=float(last) if isinstance(last, (int, float)) else None,
            lifecycles=len(lifecycles),
        ))
    return out


def compare_reported(workers: list[ReportedWorker], now: float,
                     stall_after: float = STALL_AFTER,
                     timers: dict[str, float] | None = None
                     ) -> list[Divergence]:
    """The reported comparison, pure (issue #1389): a
    reported-path-only ingress's standing workers, judged
    on their reported path alone. A worker whose last
    movement stands older than its desk's stall timer with
    its finish unreported reads as a **stall, marked
    observed** — the reading the declaration promises. No
    death is inferred: the class is a stall, its evidence
    carries the observed reading, and nothing in this
    family derives a died signal from a reported path.
    ``timers`` carries each desk's declared timer where a
    declaration states one; the default stands for the
    rest."""
    divergences: list[Divergence] = []
    for worker in sorted(workers, key=lambda w: (w.desk, w.name)):
        timer = (timers or {}).get(worker.desk, stall_after)
        last = worker.last or 0.0
        if last and now - last <= timer:
            continue  # inside its timer: a finish may still be coming
        evidence = {
            "standing": worker.record_dict(),
            "last": last or None,
            "stall_after": timer,
            "reading": "observed",
        }
        divergences.append(Divergence(
            form=REPORTED_STALL, canonical=worker.name,
            desk=worker.desk,
            detail=(f"reported worker {worker.name} at desk "
                    f"{worker.desk} stands open past its stall "
                    f"timer ({timer:.0f}s) with no finish "
                    f"reported — read as an observed stall; no "
                    f"death is inferred from a reported-path-only "
                    f"ingress"),
            evidence=evidence,
            fingerprint=_fingerprint(REPORTED_STALL, evidence),
            by_reported=True,
        ))
    return divergences


def compare(standing: list[StandingWorker], live: list[LiveSeat],
            now: float, grace: float = GRACE_SECONDS,
            reported_desks: set[str] | None = None
            ) -> list[Divergence]:
    """The comparison, pure: the divergences standing between
    the two sets at ``now``, each judged against the grace.
    Both sides canonicalize over their union, so a seat's two
    id forms meet under one name whichever side carries
    which. Standing workers under a desk declared
    reported-path-only (``reported_desks``, issue #1389) are
    not judged here at all: their ingress declared no
    readable substrate, so the seat comparison's verdicts
    (a seat that failed to dissolve, above all) do not
    apply to them — :func:`compare_reported` is their only
    judge. With no declarations passed, the comparison is
    exactly what it was before the mode existed."""
    reported = reported_desks or set()
    canon = canonical_ids(
        [w.name for w in standing] + [s.worker_id for s in live])
    standing_by: dict[str, list[StandingWorker]] = {}
    for worker in standing:
        if worker.desk in reported:
            continue
        standing_by.setdefault(canon[worker.name], []).append(worker)
    live_by: dict[str, LiveSeat] = {}
    for seat in live:
        live_by.setdefault(canon[seat.worker_id], seat)

    divergences: list[Divergence] = []
    for canonical, records in sorted(standing_by.items()):
        forms = sorted({r.name for r in records})
        desks = sorted({r.desk for r in records if r.desk})
        desk = desks[0] if len(desks) == 1 else ""
        if len(records) > 1:
            evidence = {
                "standing": [r.record_dict() for r in records],
                "forms": forms,
            }
            divergences.append(Divergence(
                form=SEAT_DUPLICATED, canonical=canonical, desk=desk,
                detail=(f"seat {canonical} stands {len(records)} times in "
                        f"the state record, under the forms "
                        f"{', '.join(forms)}"),
                evidence=evidence,
                fingerprint=_fingerprint(SEAT_DUPLICATED, evidence),
            ))
        if canonical not in live_by:
            last = max((r.last or 0.0) for r in records)
            if last and now - last < grace:
                continue  # a finish may be in flight; not yet a divergence
            evidence = {
                "standing": [r.record_dict() for r in records],
                "last": last or None,
            }
            divergences.append(Divergence(
                form=STANDING_NO_SEAT, canonical=canonical, desk=desk,
                detail=(f"seat {canonical} stands open in the state "
                        f"record with no live seat in the runtime's "
                        f"record — a finished seat that failed to "
                        f"dissolve"),
                evidence=evidence,
                fingerprint=_fingerprint(STANDING_NO_SEAT, evidence),
            ))
    for canonical, seat in sorted(live_by.items()):
        if canonical in standing_by:
            continue
        if seat.started_at and now - seat.started_at < grace:
            continue  # a start may be in flight; not yet a divergence
        evidence = {"live": seat.record_dict()}
        divergences.append(Divergence(
            form=SEAT_NO_RECORD, canonical=canonical, desk=seat.desk,
            detail=(f"seat {canonical} stands live in the runtime's "
                    f"record with no standing record in the state "
                    f"computation — a seat the state never formed"),
            evidence=evidence,
            fingerprint=_fingerprint(SEAT_NO_RECORD, evidence),
        ))
    return divergences


def compare_desks(live: list[LiveSeat], journal_desks: set[str],
                  now: float, grace: float = GRACE_SECONDS
                  ) -> list[Divergence]:
    """The desk-scale comparison, pure: the live seats
    grouped by their desk, read against the journal's desk
    set. A desk holding live seats and standing absent from
    the journal's set flags — by desk, not by worker. The
    grace is the seat classes' own, applied at the desk's
    oldest seat: a desk whose every live seat started inside
    the grace may simply not have been heard from yet; a
    desk with a seat standing past it has had its chance to
    arrive. A seat the runtime's record attributes to no
    desk groups under no desk — an unattributed seat is the
    worker classes' matter, and a desk is never guessed."""
    by_desk: dict[str, list[LiveSeat]] = {}
    for seat in live:
        if seat.desk:
            by_desk.setdefault(seat.desk, []).append(seat)
    divergences: list[Divergence] = []
    for desk, seats in sorted(by_desk.items()):
        if desk in journal_desks:
            continue
        oldest = min(s.started_at or now for s in seats)
        if now - oldest < grace:
            continue  # the desk's first word may be in flight
        evidence = {
            "live": [s.record_dict() for s in seats],
            "journal_desks": sorted(journal_desks),
        }
        divergences.append(Divergence(
            form=DESK_NO_JOURNAL, canonical=desk, desk=desk,
            detail=(f"desk {desk} holds {len(seats)} live seat(s) in "
                    f"the runtime's record and no presence at all in "
                    f"the journal's desk set — a desk the signaling "
                    f"system never provisioned"),
            evidence=evidence,
            fingerprint=_fingerprint(DESK_NO_JOURNAL, evidence),
            by_desk=True,
        ))
    return divergences


@dataclass
class DeclaredOrder:
    """One desk's declared standing order, in GR #1325's
    queue-data shape as staged for this comparison: the
    desk, and its next items in declared order, head first.
    (The queue data's own standing form is #1325/#1187's
    build; this is the shape the comparison reads, staged
    until that data stands.)"""

    desk: str
    items: list[str] = field(default_factory=list)


@dataclass
class Fill:
    """One seat fill: the desk whose seat was filled, the
    item the fill took, the reason standing on the record
    for it (empty where none stands), and its moment."""

    desk: str
    item: str
    reason: str = ""
    at: float = 0.0

    def record_dict(self) -> dict:
        return {
            "desk": self.desk, "item": self.item,
            "reason": self.reason, "at": self.at,
        }


def compare_fills(orders: list[DeclaredOrder], fills: list[Fill],
                  now: float, grace: float = GRACE_SECONDS
                  ) -> list[Divergence]:
    """The fill comparison, pure, over staged inputs: each
    desk's fills in their moment's order, read against its
    declared order as the fills consume it. A fill of the
    standing head is in order and consumes it. A fill of
    anything else deviates: with its reason on the record it
    stands explained and consumes its item without flagging;
    without one it flags, and consumes its item all the same
    — the seat did take it, and the order's remainder is
    what it is. A fill of an item the order never declared
    deviates by construction. The grace is the family's own:
    a fill younger than it may still be acquiring its reason
    on the record, and does not flag yet."""
    remaining: dict[str, list[str]] = {
        order.desk: list(order.items) for order in orders}
    divergences: list[Divergence] = []
    for fill in sorted(fills, key=lambda f: f.at):
        queue = remaining.setdefault(fill.desk, [])
        expected = queue[0] if queue else ""
        if fill.item == expected and expected:
            queue.pop(0)
            continue
        if fill.item in queue:
            queue.remove(fill.item)
        if fill.reason:
            continue  # the deviation stands explained on the record
        if fill.at and now - fill.at < grace:
            continue  # its reason may still be landing
        evidence = {
            "fill": fill.record_dict(),
            "expected": expected or None,
            "declared_remaining": list(queue),
        }
        divergences.append(Divergence(
            form=OUT_OF_ORDER_FILL, canonical=fill.item, desk=fill.desk,
            detail=(f"seat fill at desk {fill.desk} took {fill.item} "
                    f"out of order — the declared head stood "
                    f"{expected or 'nothing (the declared order is spent)'}"
                    f" — with no reason on the record"),
            evidence=evidence,
            fingerprint=_fingerprint(OUT_OF_ORDER_FILL, evidence),
            by_fill=True,
        ))
    return divergences


def flag_key(divergence: Divergence) -> str:
    """One flag episode's identity in the latch record: the
    seat's canonical id and the divergence's class — or, for
    a desk-scale divergence, the desk's name; for a fill,
    the desk and the filled item."""
    if divergence.by_fill:
        return f"fill:{divergence.desk}:{divergence.canonical}:" \
               f"{divergence.form}"
    if divergence.by_desk:
        return f"desk:{divergence.canonical}:{divergence.form}"
    if divergence.by_reported:
        return f"reported:{divergence.desk}:{divergence.canonical}:" \
               f"{divergence.form}"
    return f"worker:{divergence.canonical}:{divergence.form}"


@dataclass
class WorkerEmission:
    """One cycle's emission: the events to append, the
    signals to route, and the episode movements the cycle's
    report names — ``flagemit.FlagEmission``'s shape."""

    events: list[Event] = field(default_factory=list)
    signals: list[Signal] = field(default_factory=list)
    fired: list[str] = field(default_factory=list)
    latched: list[str] = field(default_factory=list)
    cleared: list[str] = field(default_factory=list)


def _fire(divergence: Divergence, since: float,
          fired_at: float) -> tuple[Event, list[Signal]]:
    """One firing's form: the journal event and the router's
    signals, in the triage flags' standing form — the kind is
    ``flagemit``'s, shared, so one subscription reads both
    families."""
    if divergence.by_reported:
        summary = (f"Triage flag on reported worker "
                   f"{divergence.canonical} at desk "
                   f"{divergence.desk} [{divergence.form}] — "
                   f"{divergence.detail}")
        evidence = {
            "desk": divergence.desk, "worker": divergence.canonical,
            "flag": divergence.form, "class": divergence.form,
            "detail": divergence.detail, "since": since,
            "reading": "observed",
            **divergence.evidence,
        }
        refs = {
            "desk": divergence.desk, "worker": divergence.canonical,
            "flag": divergence.form, "class": divergence.form,
            "fingerprint": divergence.fingerprint,
            "observed": "reported-path",
        }
        source_key = (f"triage-flag:reported:{divergence.desk}:"
                      f"{divergence.canonical}:{divergence.form}:"
                      f"{since:.3f}")
    elif divergence.by_fill:
        summary = (f"Triage flag on fill {divergence.canonical} "
                   f"at desk {divergence.desk} "
                   f"[{divergence.form}] — {divergence.detail}")
        evidence = {
            "desk": divergence.desk, "item": divergence.canonical,
            "flag": divergence.form, "class": divergence.form,
            "detail": divergence.detail, "since": since,
            **divergence.evidence,
        }
        refs = {
            "desk": divergence.desk, "item": divergence.canonical,
            "expected": divergence.evidence.get("expected") or "",
            "flag": divergence.form, "class": divergence.form,
            "fingerprint": divergence.fingerprint,
        }
        source_key = (f"triage-flag:fill:{divergence.desk}:"
                      f"{divergence.canonical}:{divergence.form}:"
                      f"{since:.3f}")
    elif divergence.by_desk:
        summary = (f"Triage flag on desk {divergence.canonical} "
                   f"[{divergence.form}] — {divergence.detail}")
        evidence = {
            "desk": divergence.desk, "flag": divergence.form,
            "class": divergence.form, "detail": divergence.detail,
            "since": since,
            **divergence.evidence,
        }
        refs = {
            "desk": divergence.desk, "flag": divergence.form,
            "class": divergence.form,
            "fingerprint": divergence.fingerprint,
        }
        source_key = (f"triage-flag:desk:{divergence.canonical}:"
                      f"{divergence.form}:{since:.3f}")
    else:
        summary = (f"Triage flag on worker {divergence.canonical} "
                   f"[{divergence.form}] — {divergence.detail}")
        evidence = {
            "worker": divergence.canonical, "flag": divergence.form,
            "class": divergence.form, "detail": divergence.detail,
            "desk": divergence.desk, "since": since,
            **divergence.evidence,
        }
        refs = {
            "worker": divergence.canonical, "flag": divergence.form,
            "class": divergence.form,
            "fingerprint": divergence.fingerprint,
            "desk": divergence.desk,
        }
        source_key = (f"triage-flag:worker:{divergence.canonical}:"
                      f"{divergence.form}:{since:.3f}")
    event = make_event(
        KIND, occurred_at=fired_at, observed_at=fired_at,
        provenance="derived",
        source_key=source_key,
        source_record=evidence, ingress=INGRESS,
        sub_contact=divergence.desk, refs=refs, summary=summary,
    )
    receivers = ([divergence.desk] if divergence.desk else []) + [ORCHESTRATOR]
    signals = [
        Signal(kind=KIND, receiver=receiver, summary=summary,
               refs=dict(refs), event_type=KIND,
               occurred_at=fired_at, signaled_at=fired_at)
        for receiver in receivers
    ]
    return event, signals


def emit_worker_flags(divergences: list[Divergence], state: dict,
                      now: float) -> tuple[WorkerEmission, dict]:
    """Fold one cycle's divergences into the latch record.
    Pure: returns the emission and the next latch record; the
    caller appends, routes, and persists. ``state`` is the
    latch record ``{flag key: {"since": float|None, "fired":
    bool}}``, keyed by :func:`flag_key` — the caller keeps it
    apart from the board flags' record, whose keys share no
    namespace with these."""
    emission = WorkerEmission()
    next_state: dict = {}
    standing: set[str] = set()
    for divergence in divergences:
        key = flag_key(divergence)
        standing.add(key)
        obs = observe(
            Condition(name=key, kind=KIND, hold_seconds=0.0),
            state.get(key),
            Sample(standing=True, at=now, evidence={}),
        )
        if obs.firing is not None:
            event, signals = _fire(
                divergence, obs.firing.since, obs.firing.fired_at)
            emission.events.append(event)
            emission.signals.extend(signals)
            emission.fired.append(key)
        else:
            emission.latched.append(key)
        next_state[key] = obs.state
    for key in state:
        if key not in standing:
            emission.cleared.append(key)
    return emission, next_state
