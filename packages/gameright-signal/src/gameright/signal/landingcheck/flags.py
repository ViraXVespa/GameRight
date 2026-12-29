from __future__ import annotations
import hashlib
from dataclasses import dataclass, field
from ..envelope import Event, make_event
from ..signals import ORCHESTRATOR, Signal
from ..sustained import Condition, Sample, observe
from .scraps import FORM_MERGED_STANDING, INGRESS, KIND, ScrapRecord


@dataclass
class LandingFlag:
    """One merged-standing divergence, judged: a merged PR's
    scrap the sweep could not take, with the refusal carried
    as its reason and the state it was judged from as its
    fingerprint."""

    repo: str
    form: str
    detail: str
    fingerprint: str
    pr: int | None = None
    branch: str = ""
    worktree: str = ""
    clone: str = ""
    reason: str = ""

    @property
    def subject(self) -> str:
        return f"{self.repo} branch {self.branch}"

    @property
    def key(self) -> str:
        """The flag episode's identity in the latch record:
        the board, the branch, and the form. The fingerprint
        is not part of the identity — a flag whose refusal
        reason moves while its form stands on the same branch
        is the same episode, still standing (the flagemit
        discipline)."""
        return f"{self.repo}#branch:{self.branch}:{self.form}"


def _fingerprint(*parts: str) -> str:
    return hashlib.sha256("\n".join(parts).encode("utf-8")).hexdigest()


def merged_standing_flag(
    record: ScrapRecord, reason: str
) -> LandingFlag:
    """The flag for one merged scrap the sweep refused: the
    record it stands on, and the refusal's own words as the
    reason the scrap still stands."""
    detail = (
        f"its PR #{record.pr} stands merged on the board, but "
        f"the scrap still stands: {reason}"
    )
    return LandingFlag(
        repo=record.repo, form=FORM_MERGED_STANDING,
        detail=detail,
        fingerprint=_fingerprint(
            record.repo, record.branch or "", FORM_MERGED_STANDING,
            str(record.pr), reason),
        pr=record.pr, branch=record.branch or "",
        worktree=record.worktree or "", clone=record.clone,
        reason=reason,
    )


@dataclass
class LandingEmission:
    """One cycle's emission: the events to append, the signals
    to route, and the episode movements the cycle's report
    names (flagemit's FlagEmission, in this check's terms)."""

    events: list[Event] = field(default_factory=list)
    signals: list[Signal] = field(default_factory=list)
    fired: list[str] = field(default_factory=list)
    latched: list[str] = field(default_factory=list)
    cleared: list[str] = field(default_factory=list)


def _fire(
    flag: LandingFlag, desk: str, since: float, fired_at: float
) -> tuple[Event, list[Signal]]:
    """One firing's form: the journal event and the router's
    signals, carrying the flag's evidence whole."""
    summary = f"Triage flag on {flag.subject} [{flag.form}] — {flag.detail}"
    evidence: dict = {
        "board": flag.repo, "flag": flag.form, "detail": flag.detail,
        "fingerprint": flag.fingerprint, "title": "",
        "desk": desk, "since": since,
        "pr": flag.pr, "branch": flag.branch,
        "worktree": flag.worktree, "clone": flag.clone,
        "reason": flag.reason,
    }
    refs: dict = {
        "board": flag.repo, "flag": flag.form,
        "fingerprint": flag.fingerprint, "desk": desk,
        "pr": flag.pr, "branch": flag.branch,
    }
    event = make_event(
        KIND, occurred_at=fired_at, observed_at=fired_at,
        provenance="derived",
        source_key=(f"triage-flag:{flag.repo}#branch:{flag.branch}:"
                    f"{flag.form}:{since:.3f}"),
        source_record=evidence, ingress=INGRESS, sub_contact=desk,
        repo=flag.repo, refs=refs, summary=summary,
    )
    receivers = ([desk] if desk else []) + [ORCHESTRATOR]
    signals = [
        Signal(kind=KIND, receiver=receiver, summary=summary,
               refs=dict(refs), event_type=KIND,
               occurred_at=fired_at, signaled_at=fired_at)
        for receiver in receivers
    ]
    return event, signals


def emit_landing_flags(
    flags: list[LandingFlag],
    state: dict,
    now: float,
    desks: dict[str, str],
) -> tuple[LandingEmission, dict]:
    """Fold one cycle's landing flags into the latch record —
    flagemit's ``emit_flags`` discipline, for this check's
    flags: a flag standing whose episode is not in the record
    fires; while it stands in later cycles it is latched and
    silent; a cycle whose flags no longer carry it closes the
    episode, and a recurrence is a new episode and fires again.
    Pure: returns the emission and the next latch record; the
    caller appends, routes, and persists. ``state`` is the
    check's own latch record (the deployment runner persists
    it beside its runner, apart from the board-state latch —
    the records' keys share no namespace); ``desks``
    names each board's owning desk (a board absent from
    it routes to the orchestrator alone)."""
    emission = LandingEmission()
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
            event, signals = _fire(
                flag, desk, obs.firing.since, obs.firing.fired_at)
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
