from __future__ import annotations
import json
from dataclasses import dataclass, field
from pathlib import Path


#: Catalogue numbers (§5) for the signals this router emits.
CATALOGUE = {
    "claim.taken": 1,
    "worker.started": 2,
    "worker.finished": 3,
    "worker.died": 4,
    "pr.opened": 5,
    "pr.red": 6,
    "pr.green": 7,
    "pr.merged": 8,
    "gpu.queued": 9,
    "gpu.started": 10,
    "gpu.finished": 11,
    "gate.changed": 12,
    "stall": 13,
    "proofless": 14,
    "question.deadline": 15,
    "flag": 16,
    "unhealthy": 17,
    "duplicate": 18,
    "author.comment": 19,
    "staffing.understaffed": 20,
    "triage.flagged": 21,
    "pr.wake": 22,
}


CRITICAL_KINDS = {"gpu.finished", "gate.changed", "flag", "worker.died", "proofless"}


#: The routing vocabulary's role receivers (the house-ism sweep's
#: cure, #951): the type names the role; the deployment names its
#: holder. ORCHESTRATOR — the deployment's coordinating seat.
#: PRINCIPAL — the person whose decision or attention an item
#: waits on (a gate's release, flag ageing's final escalation, a
#: reserved question's deadline). The flag receiver — the desk
#: that owns flag ingestion — is deployment-declared (the
#: Router's flag_receiver, from deployment.json), defaulting to
#: the role name.
ORCHESTRATOR = "orchestrator"


PRINCIPAL = "principal"


DEFAULT_FLAG_RECEIVER = "flag-desk"


FLAG_AGEING = (4 * 3600, 12 * 3600, 20 * 3600)


GREEN_PR_STALL = 15 * 60


GPU_UNSUBMITTED_STALL = 60


WATERMARK_STALE = 120


@dataclass
class Signal:
    kind: str
    receiver: str
    summary: str
    refs: dict = field(default_factory=dict)
    event_type: str = ""
    occurred_at: float = 0.0
    signaled_at: float = 0.0
    packet: dict | None = None

    @property
    def catalogue(self) -> int:
        return CATALOGUE.get(self.kind, 0)

    @property
    def critical(self) -> bool:
        return self.kind in CRITICAL_KINDS

    @property
    def latency(self) -> float:
        return self.signaled_at - self.occurred_at

    def to_dict(self) -> dict:
        return {
            "kind": self.kind, "catalogue": self.catalogue, "receiver": self.receiver,
            "summary": self.summary, "refs": self.refs, "event_type": self.event_type,
            "occurred_at": self.occurred_at, "signaled_at": self.signaled_at,
            "critical": self.critical, "packet": self.packet,
        }


class ListSink:
    """The prototype's signal inbox: an in-memory list, optionally
    mirrored to a JSONL file (the deployment's inbox of record)."""

    def __init__(self, path: str | Path | None = None):
        self.signals: list[Signal] = []
        self.path = Path(path) if path else None

    def emit(self, signal: Signal) -> None:
        self.signals.append(signal)
        if self.path is not None:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            with open(self.path, "a", encoding="utf-8") as fh:
                fh.write(json.dumps(signal.to_dict(), sort_keys=True) + "\n")


@dataclass
class DispatchVerdict:
    allowed: bool
    carrier: str = ""  # who/what already carries the work, when refused
    reason: str = ""
    kind: str = "duplicate"  # duplicate | gate — the refusal's catalogue family


def route_query(store, repo: str, number: int) -> dict:
    """Routing as a query (GR #1565): who holds this issue,
    and does a claim stand on it — answered from the
    journal's claim derivation in one read (GR #1729: the
    typed store's holders answer reads the derivation's
    rows in the journal's database). The board router's
    matching was a process standing between the store and
    delivery, re-deriving claim state from comment text as
    it went; in the re-derived form the match is this join
    over the derivation, and no router write stands beside
    it — the claim movements themselves are journal
    events, and the append that carries them effects the
    standing the query reads."""
    holders = store.holders(repo, number)
    return {"repo": repo, "number": number,
            "claimed": bool(holders), "holders": holders}
