"""The sustained-condition primitive (issue #1045): fire
once per episode when a condition read from records has held
continuously for a denominated duration, carrying the deciding
read's evidence.

The shape this generalizes stood twice in the house before it
was named: a lane busy only with verification while productive
work waited, held for five minutes, fires once; a full clear
sustained across two polls at least ten minutes apart fires
once. The pool-staffing signal (issue #1056) denominated the
terms in its own module and stated them for this primitive to
adopt; this module is that adoption — the terms now stand
here, and the staffing evaluation delegates its episode
arithmetic to this module rather than carrying a second copy.

The denomination — the primitive denominates no condition,
duration, or receiver of its own:

- A **condition** is a consumer's declaration: a name, a
  **kind** (the firing's event type, in the family's dotted
  form), and a **hold** — the seconds the condition must stand
  continuously before it may fire. Conditions are read from a
  record in the family's form (``parse_conditions``); a record
  that cannot be read, or a declaration missing a field the
  arithmetic needs, is a named defect that refuses — the
  primitive does not guess about its declarations.
- A **sample** is one read, handed in by the consumer's own
  cadence: whether the condition stands at that read, the
  read's **evidence**, and the read's time. The primitive
  reads nothing itself — it owns the timing and latching
  arithmetic, deterministically, over the samples and times
  it is given. The watching is the consumer's; the agent act
  is the response to a firing, never the watching.
- An **episode** is a maximal run of samples in which the
  condition stands continuously; its clock starts at the
  first standing sample. A clear sample closes the episode —
  so a condition standing only in fragments, clearing before
  the hold in every run, never fires: each clear restarts
  the clock.
- The primitive **fires once per episode**, at the first
  sample where the standing run has lasted the hold. The
  **firing** carries the payload whole: the condition's name
  and kind, the episode's start, the firing time, the hold,
  and the deciding sample's evidence — the read that crossed
  the hold, not an earlier one.
- After firing, the episode is **latched** — silent while
  the condition stands — until a sample finds the condition
  clear, which closes the episode and resets the latch; a
  later standing run is a new episode and can fire again.
- The four actions, in the family's words: ``fired``,
  ``holding`` (episode open, hold not yet met), ``latched``
  (fired this episode, condition still standing), ``silent``
  (condition clear).
- The **latch record** is the per-condition state
  ``{"since": float | None, "fired": bool}``; the caller
  persists it wherever its own records stand (the staffing
  command persists it beside its journal). Losing the record
  re-opens episodes, and that is stated rather than hidden.

The primitive actuates nothing: a firing is a payload
returned to the caller. What the caller does with it —
append a journal event, emit a signal — is the caller's act,
in the family's notify discipline.
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class Condition:
    """One condition's declaration, as read from the record."""

    name: str
    kind: str
    hold_seconds: float

    def record_dict(self) -> dict:
        return {
            "name": self.name, "kind": self.kind,
            "hold_seconds": self.hold_seconds,
        }


def parse_conditions(record) -> list[Condition]:
    """Read the conditions record. A malformed record raises,
    naming the defect — the evaluation refuses rather than
    guesses."""
    if not isinstance(record, list) or not record:
        raise ValueError("the conditions record is not a non-empty list of condition declarations")
    conditions: list[Condition] = []
    seen: set[str] = set()
    for idx, entry in enumerate(record):
        if not isinstance(entry, dict):
            raise ValueError(f"condition declaration {idx} is not an object")
        name = str(entry.get("name") or "").strip()
        kind = str(entry.get("kind") or "").strip()
        if not name:
            raise ValueError(f"condition declaration {idx} names no condition")
        if name in seen:
            raise ValueError(f"condition {name!r} is declared twice")
        if not kind or "." not in kind:
            raise ValueError(f"condition {name!r} names no kind (the firing's event type, in dotted form)")
        if "hold_seconds" not in entry:
            raise ValueError(f"condition {name!r} denominates no hold (hold_seconds)")
        hold = entry["hold_seconds"]
        if not isinstance(hold, (int, float)) or isinstance(hold, bool) or hold < 0:
            raise ValueError(f"condition {name!r} carries a hold that is not a non-negative number of seconds")
        seen.add(name)
        conditions.append(Condition(name=name, kind=kind, hold_seconds=float(hold)))
    return conditions


@dataclass
class Sample:
    """One read of a condition, handed in by the consumer's
    cadence: whether it stands, the read's evidence, and the
    read's time (epoch seconds)."""

    standing: bool
    at: float
    evidence: dict = field(default_factory=dict)


@dataclass
class Firing:
    """A firing's payload, whole: the condition's
    denomination, the episode's start, the firing time, the
    hold, and the deciding sample's evidence."""

    condition: str
    kind: str
    since: float
    fired_at: float
    hold_seconds: float
    evidence: dict = field(default_factory=dict)

    def record_dict(self) -> dict:
        return {
            "condition": self.condition, "kind": self.kind,
            "since": self.since, "fired_at": self.fired_at,
            "hold_seconds": self.hold_seconds, "evidence": self.evidence,
        }


@dataclass
class Observation:
    """One sample's outcome: the action in the family's
    words, the episode's start (while one stands), the firing
    where this sample fired, and the next latch record."""

    action: str  # fired | holding | latched | silent
    since: float | None
    firing: Firing | None
    state: dict


def observe(condition: Condition, state: dict | None, sample: Sample) -> Observation:
    """Fold one sample into the condition's episode. Pure:
    the same declarations, latch record, and sample always
    read the same — samples and times are the only inputs."""
    prior = state or {}
    since = prior.get("since")
    fired = bool(prior.get("fired"))
    if not sample.standing:
        return Observation(action="silent", since=None, firing=None,
                           state={"since": None, "fired": False})
    if since is None:
        since, fired = sample.at, False
    if fired:
        return Observation(action="latched", since=since, firing=None,
                           state={"since": since, "fired": True})
    if sample.at - since >= condition.hold_seconds:
        firing = Firing(
            condition=condition.name, kind=condition.kind, since=since,
            fired_at=sample.at, hold_seconds=condition.hold_seconds,
            evidence=dict(sample.evidence),
        )
        return Observation(action="fired", since=since, firing=firing,
                           state={"since": since, "fired": True})
    return Observation(action="holding", since=since, firing=None,
                       state={"since": since, "fired": False})
