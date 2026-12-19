"""The board reconciler's flags as journal events (issue
#1183): the signal form of the triage decay the board-state
reconciler (#1140) flags on faces.

The reconciler's flags arrived nowhere as signals: a stale
label or a bare family rotted silently until the Author's
eyeball found it — the missing triage vocabulary (2026-12-16),
the label/link decay (2026-12-18 01:05, her catch), the signal
family standing bare on the grouping axis (2026-12-18 08:11,
her catch, two hours after the label/link cure). This module
is where flags go: every flag an apply run of the reconciler
raises is written into the signal journal as an event at the
moment it is raised, and routed to its owner.

The stated form:

- **The event.** One journal event per flag episode: type
  ``triage.flagged``, provenance ``derived``, ingress
  ``reconciler``. Its refs carry the board (repo), the issue,
  the flag's form (the board reconciler's standing kinds),
  the flag's fingerprint, and the owning desk where one is
  denominated; its source record carries the evidence whole —
  the flag's detail, the issue's title, labels, and blockers
  as read, and (issue #1181, whose grouping kinds fire
  through this same form) the issue's milestone and parent
  as read, so a grouping flag's source record carries its
  grouping evidence whole. The narrowed axis (issue #1230)
  adds the issue's door read to that evidence, where a door
  read stands: the record as read, the door it resolved to,
  the exception it named, and the miss it named, so a door
  flag's source record carries its map evidence whole. The source key is the episode's
  identity (board, issue, form, episode start), so a
  duplicate delivery dedupes in the journal and an episode
  never double-fires.
- **The latch.** The staffing discipline, through the
  sustained-condition primitive (``sustained.py``) with a
  hold of zero — a flag is already a judged state, not a raw
  sample, so no hold stands between the judgment and the
  firing: a flag standing in a run's plan whose episode is
  not in the latch record fires; while it stands in later
  plans it is latched and silent; a run whose plan no longer
  carries it closes the episode, and a recurrence is a new
  episode and fires again. The latch record is the primitive's
  own shape, keyed by flag; the caller persists it beside the
  journal (the staffing command's state-path rule), and
  losing it re-opens episodes, as the primitive states. The
  reconciler's fingerprint discipline is untouched: it
  governs re-posting on faces; the latch governs emission,
  and the two read the same plan.
- **Emission is an act of the apply run.** Compute and apply
  stand separate, as ``boardstate.py`` states them: a report
  run raises nothing anywhere — not on faces, not in the
  journal. The command appends and routes only under
  ``--apply`` with a journal named.
- **Routing, the interim form.** Each firing routes two
  signals in the router's form — to the board's owning desk
  and to the orchestrator — which the command appends to the
  deployment's inbox of record (the staffing router's proven
  pattern), until the board-event router's delivery form
  (issue #1172) succeeds it. The owning desk is denominated
  per board by a record the run reads; a board no record
  denominates still journals its flags and routes them to
  the orchestrator alone, and the run names the board as
  desk-unnamed — a desk is never guessed.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .boardstate import BoardPlan, Flag
from .envelope import Event, make_event
from .router import ORCHESTRATOR, Signal
from .sustained import Condition, Sample, observe

#: The firing's journal event type and signal kind — one name
#: for both, in the family's dotted form.
KIND = "triage.flagged"

#: The emission's ingress on the envelope: the reconciler is
#: the act that raises the flag.
INGRESS = "reconciler"


def parse_board_desks(record) -> dict[str, str]:
    """Read the board-desks record: a mapping of repo
    (owner/name) to the name of the desk that owns the board.
    A malformed record raises, naming the defect — a run does
    not guess about its denominations."""
    if not isinstance(record, dict) or not record:
        raise ValueError("the board-desks record is not a non-empty mapping of repo to desk")
    desks: dict[str, str] = {}
    for repo, desk in record.items():
        if not isinstance(repo, str) or "/" not in repo:
            raise ValueError(f"board-desks record names a board that is not a repo: {repo!r}")
        if not isinstance(desk, str) or not desk.strip():
            raise ValueError(f"board {repo!r} names no owning desk")
        desks[repo] = desk.strip()
    return desks


def flag_key(flag: Flag) -> str:
    """One flag episode's identity in the latch record: the
    board, the issue, and the flag's form. The fingerprint is
    not part of the identity — a flag whose state fingerprint
    moves while its form stands on the same issue is the same
    episode, still standing."""
    return f"{flag.issue.repo}#{flag.issue.number}:{flag.form}"


@dataclass
class FlagEmission:
    """One apply run's emission: the events to append, the
    signals to route, and the episode movements the run's
    report names."""

    events: list[Event] = field(default_factory=list)
    signals: list[Signal] = field(default_factory=list)
    fired: list[str] = field(default_factory=list)
    latched: list[str] = field(default_factory=list)
    cleared: list[str] = field(default_factory=list)


def _fire(flag: Flag, desk: str, since: float, fired_at: float) -> tuple[Event, list[Signal]]:
    """One firing's form: the journal event and the router's
    signals, carrying the flag's evidence whole."""
    issue = flag.issue
    summary = f"Triage flag on {issue.ref} [{flag.form}] — {flag.detail}"
    reading = issue.door_read
    evidence = {
        "board": issue.repo, "issue": issue.number, "title": issue.title,
        "flag": flag.form, "detail": flag.detail, "fingerprint": flag.fingerprint,
        "labels": list(issue.labels),
        "blockers": [
            {"number": b.number, "state": b.state} for b in (issue.blocked_by or ())
        ],
        "milestone": issue.milestone,
        "parent": (issue.parent[0] if issue.parent else None),
        "door_record": (list(reading.record) if reading and reading.record else None),
        "door": (reading.door if reading else None),
        "door_exception": (reading.exception if reading else None),
        "door_miss": (list(reading.miss) if reading and reading.miss else None),
        "desk": desk, "since": since,
    }
    refs = {
        "board": issue.repo, "issue": issue.number, "flag": flag.form,
        "fingerprint": flag.fingerprint, "desk": desk,
    }
    event = make_event(
        KIND, occurred_at=fired_at, observed_at=fired_at, provenance="derived",
        source_key=f"triage-flag:{issue.repo}#{issue.number}:{flag.form}:{since:.3f}",
        source_record=evidence, ingress=INGRESS, sub_contact=desk,
        repo=issue.repo, refs=refs, summary=summary,
    )
    receivers = ([desk] if desk else []) + [ORCHESTRATOR]
    signals = [
        Signal(kind=KIND, receiver=receiver, summary=summary, refs=dict(refs),
               event_type=KIND, occurred_at=fired_at, signaled_at=fired_at)
        for receiver in receivers
    ]
    return event, signals


def emit_flags(plan: BoardPlan, state: dict, now: float,
               desks: dict[str, str]) -> tuple[FlagEmission, dict]:
    """Fold one applied plan into the latch record. Pure:
    returns the emission (any firings' events and signals, and
    the episode movements) and the next latch record; the
    caller appends, routes, and persists. ``state`` is the
    latch record ``{flag key: {"since": float|None, "fired":
    bool}}``; ``desks`` denominates each board's owning desk
    (a board absent from it routes to the orchestrator alone).
    """
    emission = FlagEmission()
    next_state: dict = {}
    standing: set[str] = set()
    for flag in plan.flags:
        key = flag_key(flag)
        standing.add(key)
        desk = desks.get(flag.issue.repo, "")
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
