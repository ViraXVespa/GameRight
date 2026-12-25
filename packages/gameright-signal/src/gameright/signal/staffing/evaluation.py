from __future__ import annotations
from dataclasses import dataclass, field
from ..envelope import Event, make_event
from ..router import ORCHESTRATOR, Signal
from ..sources import IssueRecord
from ..sustained import Condition, Firing, Sample, observe
from .pools import KIND, Pool, _norm_ref, buildable_heads, open_members


@dataclass
class PoolReading:
    pool: Pool
    open_count: int
    heads: list[IssueRecord] = field(default_factory=list)
    condition: bool = False
    since: float | None = None
    action: str = "silent"  # fired | holding | latched | silent
    #: Read-only members standing in the pool's open set
    #: (#1453): present, and named — never inside open_count.
    readonly_count: int = 0

    @property
    def head_refs(self) -> list[str]:
        return [f"{issue.repo}#{issue.number}" for issue in self.heads]


@dataclass
class StaffingReport:
    readings: list[PoolReading] = field(default_factory=list)
    events: list[Event] = field(default_factory=list)
    signals: list[Signal] = field(default_factory=list)


def _fire(pool: Pool, firing: Firing) -> tuple[Event, list[Signal]]:
    """This signal's firing form, built from the primitive's
    firing payload: the journal event and the router's signals
    carry the deciding evaluation's evidence, with the
    episode's start the primitive states."""
    heads = firing.evidence["heads"]
    named = ", ".join(heads[:3]) + (f", +{len(heads) - 3} more" if len(heads) > 3 else "")
    summary = (
        f"{pool.name}: {firing.evidence['open']} of {pool.order} standing, "
        f"{len(heads)} buildable head{'s' if len(heads) != 1 else ''} unstaffed — {named}"
    )
    readonly = int(firing.evidence.get("readonly") or 0)
    if readonly:
        summary += (f" ({readonly} read-only present, not counted)")
    evidence = {**firing.evidence, "since": firing.since}
    refs = {
        "pool": pool.name, "desk": pool.desk, "open": firing.evidence["open"],
        "order": pool.order, "heads": heads, "readonly": readonly,
    }
    event = make_event(
        KIND, occurred_at=firing.fired_at, observed_at=firing.fired_at,
        provenance="derived",
        source_key=f"staffing:{pool.name}:{firing.since:.3f}",
        source_record=evidence, ingress="staffing", sub_contact=pool.desk,
        summary=summary, refs=refs,
    )
    signals = [
        Signal(kind=KIND, receiver=receiver, summary=summary, refs=dict(refs),
               event_type=KIND, occurred_at=firing.fired_at,
               signaled_at=firing.fired_at)
        for receiver in (pool.desk, ORCHESTRATOR)
    ]
    return event, signals


def evaluate(pools: list[Pool], events: list[Event], github,
             state: dict, now: float,
             claim_boards: dict | None = None) -> tuple[StaffingReport, dict]:
    """One evaluation of every pool against the journal fold and
    the boards. Pure: returns the report (with any firing's
    event and signals) and the next episode state; the caller
    appends, emits, and persists. ``state`` is the latch record
    ``{pool name: {"since": float|None, "fired": bool}}``."""
    report = StaffingReport()
    next_state: dict = {}
    for pool in pools:
        members = open_members(events, pool)
        # The counted set (#1453): read-only members stand in
        # the fold — present, and named on the reading — and
        # are excluded from the count the order judges. The
        # staffed set is the presence question, not the count:
        # a head any open member states, read-only or counted,
        # is in hand, not standing unstaffed.
        counted = {mid: m for mid, m in members.items() if not m["readonly"]}
        readonly_count = len(members) - len(counted)
        staffed = {
            key for key in (_norm_ref(m["issue_ref"]) for m in members.values())
            if key is not None
        }
        heads = buildable_heads(github, pool, staffed, claim_boards)
        reading = PoolReading(pool=pool, open_count=len(counted), heads=heads,
                              readonly_count=readonly_count)
        reading.condition = reading.open_count < pool.order and bool(heads)
        # The episode arithmetic is the sustained-condition
        # primitive's (sustained.py): this evaluation states
        # the pool's condition and hands it one sample per
        # evaluation, the sample's evidence being this reading's
        # own facts.
        evidence = {
            "pool": pool.record_dict(), "open": reading.open_count,
            "order": pool.order, "heads": reading.head_refs,
            "readonly": readonly_count,
        }
        obs = observe(
            Condition(name=pool.name, kind=KIND, hold_seconds=pool.hold_seconds),
            state.get(pool.name),
            Sample(standing=reading.condition, at=now, evidence=evidence),
        )
        reading.action = obs.action
        reading.since = obs.since
        if obs.firing is not None:
            event, signals = _fire(pool, obs.firing)
            report.events.append(event)
            report.signals.extend(signals)
        next_state[pool.name] = obs.state
        report.readings.append(reading)
    return report, next_state
