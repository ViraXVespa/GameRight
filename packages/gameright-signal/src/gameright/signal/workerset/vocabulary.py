from __future__ import annotations
import re
from dataclasses import dataclass, field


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
