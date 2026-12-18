"""The retirement actuator's core (issue #1048).

The actuation half of safe retirement, paired with the
verifier of issue #1047. The core's only input is a
``Verdict`` — one directory's evidence set with the
disposition the verifier's fixed table rendered from it,
carried whole. There is no act function that takes a
bare path: a removal can only be reached through a
verdict, and the act re-renders the disposition from the
evidence the verdict carries before it moves anything,
so a stale or hand-altered verdict cannot act either.
Where the verdict is anything but ``safe-to-remove``,
the directory stands, held with the verdict's reason.

A passed directory is removed RECOVERABLY into the
trash store in ``retirestore`` (the house convention's
shape, restorable whole by its recorded id until its
expiry), and every act and every hold appends an audit
record — what, which evidence, which id — through the
store, inside the act, so no caller can act without
recording. Nothing here deletes: the store has no
permanent removal, and expiry ends restorability only.

The core is the shared kernel the issue names: a
scheduled sweep and a one-off cleanup alike call
``verdict_for`` + ``act`` (and the store's ``restore``
for the undo); the CLI handlers in ``sweepretireact``
are thin doors over it. Deterministic end to end —
verdict in, act or hold out, record written — with no
judgement inside the act; the held set, with its
reasons, is the only judgement surface.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path

from . import retireverify
from .retireverify import Evidence
from .retirestore import (DEFAULT_EXPIRY_DAYS, TrashStore,
                          stamp)

__all__ = ["Verdict", "verdict_for", "Outcome", "act",
           "DEFAULT_EXPIRY_DAYS"]


@dataclass(frozen=True)
class Verdict:
    """The verifier's judgement of one directory, carried
    whole: the evidence set and the disposition the fixed
    table rendered from it. Built by ``verdict_for``; the
    actuator's only input type."""

    evidence: Evidence
    cls: str
    reason: str


def verdict_for(evidence: Evidence) -> Verdict:
    """Render a verdict from an evidence set through the
    verifier's fixed table (issue #1047) — the one
    construction the actuator acts on."""
    cls, reason = retireverify.disposition(evidence)
    return Verdict(evidence=evidence, cls=cls, reason=reason)


@dataclass
class Outcome:
    """One act's result: trashed or held, with the
    disposition and reason it rests on and, for a trash,
    the id and the date restorability ends."""

    action: str  # trashed | held
    path: str
    disposition: str
    reason: str
    trash_id: str | None = None
    expiry_date: str | None = None


def act(verdict: Verdict, store: TrashStore, *,
        now: datetime | None = None,
        expiry_days: int = DEFAULT_EXPIRY_DAYS) -> Outcome:
    """The act on one verdict. A ``safe-to-remove``
    verdict — re-rendered from the evidence it carries,
    and required to agree — is trashed recoverably;
    anything else stands, held with its reason. The
    audit record is appended inside the act, for the
    trash and the hold alike."""
    now = now or datetime.now(timezone.utc)
    ev = verdict.evidence
    cls, reason = retireverify.disposition(ev)
    if verdict.cls != retireverify.SAFE or cls != retireverify.SAFE:
        held_reason = (verdict.reason
                       if verdict.cls != retireverify.SAFE
                       else reason)
        outcome = Outcome("held", ev.path, verdict.cls,
                          held_reason)
        store.audit(_audit_record(outcome, verdict, now=now))
        return outcome
    try:
        record = store.put(Path(ev.path), now=now,
                           expiry_days=expiry_days)
    except OSError as exc:
        outcome = Outcome(
            "held", ev.path, verdict.cls,
            f"verified safe-to-remove but the trash act "
            f"failed ({exc}) — held, named, not forced")
        store.audit(_audit_record(outcome, verdict, now=now))
        return outcome
    outcome = Outcome("trashed", ev.path, verdict.cls,
                      verdict.reason, trash_id=record.trash_id,
                      expiry_date=record.expiry_date)
    store.audit(_audit_record(outcome, verdict, now=now))
    return outcome


def _audit_record(outcome: Outcome, verdict: Verdict, *,
                  now: datetime) -> dict:
    """What, which evidence, which id: the path, the
    verdict's disposition and reason with the evidence
    set whole, and the trash id the act recorded (none
    for a hold)."""
    return {
        "ts": stamp(now),
        "action": outcome.action,
        "path": outcome.path,
        "disposition": outcome.disposition,
        "reason": outcome.reason,
        "trash_id": outcome.trash_id,
        "expiry_date": outcome.expiry_date,
        "evidence": asdict(verdict.evidence),
    }
