from __future__ import annotations
from dataclasses import dataclass, field
from ..envelope import Event, make_event
from ..signals import ORCHESTRATOR, Signal
from ..sustained import Condition, Sample, observe
from .flags import INGRESS, KIND, RoadmapFlag


@dataclass
class RoadmapEmission:
    """One cycle's emission: the events to append, the signals
    to route, and the episode movements the cycle's report
    names (flagemit's FlagEmission, in this check's terms)."""

    events: list[Event] = field(default_factory=list)
    signals: list[Signal] = field(default_factory=list)
    fired: list[str] = field(default_factory=list)
    latched: list[str] = field(default_factory=list)
    cleared: list[str] = field(default_factory=list)


def _fire(
    flag: RoadmapFlag, desk: str, since: float, fired_at: float
) -> tuple[Event, list[Signal]]:
    """One firing's form: the journal event and the router's
    signals, carrying the flag's evidence whole."""
    summary = f"Triage flag on {flag.subject} [{flag.form}] — {flag.detail}"
    evidence: dict = {
        "board": flag.repo, "flag": flag.form, "detail": flag.detail,
        "fingerprint": flag.fingerprint, "title": flag.title,
        "desk": desk, "since": since,
    }
    refs: dict = {
        "board": flag.repo, "flag": flag.form,
        "fingerprint": flag.fingerprint, "desk": desk,
    }
    if flag.issue is not None:
        evidence["issue"] = flag.issue
        refs["issue"] = flag.issue
        source_subject = f"#{flag.issue}"
    else:
        evidence["item"] = flag.item
        evidence["stored"] = flag.stored
        evidence["derived"] = flag.derived
        evidence["citations"] = list(flag.citations)
        refs["item"] = flag.item
        source_subject = f"#item:{flag.item}"
    event = make_event(
        KIND, occurred_at=fired_at, observed_at=fired_at, provenance="derived",
        source_key=f"triage-flag:{flag.repo}{source_subject}:{flag.form}:{since:.3f}",
        source_record=evidence, ingress=INGRESS, sub_contact=desk,
        repo=flag.repo, refs=refs, summary=summary,
    )
    receivers = ([desk] if desk else []) + [ORCHESTRATOR]
    signals = [
        Signal(kind=KIND, receiver=receiver, summary=summary, refs=dict(refs),
               event_type=KIND, occurred_at=fired_at, signaled_at=fired_at)
        for receiver in receivers
    ]
    return event, signals


def emit_roadmap_flags(
    flags: list[RoadmapFlag],
    state: dict,
    now: float,
    desks: dict[str, str],
) -> tuple[RoadmapEmission, dict]:
    """Fold one cycle's roadmap flags into the latch record —
    flagemit's ``emit_flags`` discipline, for this check's
    flags: a flag standing whose episode is not in the record
    fires; while it stands in later cycles it is latched and
    silent; a cycle whose flags no longer carry it closes the
    episode, and a recurrence is a new episode and fires again.
    Pure: returns the emission and the next latch record; the
    caller appends, routes, and persists. ``state`` is the
    check's own latch record (the deployment runner persists
    it beside its runner, apart from the board-state latch —
    the two records' keys share no namespace); ``desks``
    names each board's owning desk (a board absent from
    it routes to the orchestrator alone)."""
    emission = RoadmapEmission()
    next_state: dict = {}
    standing: set[str] = set()
    for flag in flags:
        key = flag.key
        standing.add(key)
        desk = desks.get(flag.repo, "")
        obs = observe(
            Condition(name=key, kind=KIND, hold_seconds=0.0),
            state.get(key),
            Sample(standing=True, at=now, evidence={}),
        )
        if obs.firing is not None:
            event, signals = _fire(flag, desk, obs.firing.since, obs.firing.fired_at)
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
