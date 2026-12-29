from __future__ import annotations
from dataclasses import dataclass, field
from ..envelope import Event, make_event
from ..flagemit import INGRESS, KIND
from ..signals import ORCHESTRATOR, Signal
from ..sustained import Condition, Sample, observe
from .vocabulary import Divergence
from .fills import flag_key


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
