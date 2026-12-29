"""The derived signal's shape and the routing vocabulary's
role receiver.

Re-homed whole from the retired router's vocabulary
(GR #2699): the router that consumed the journal is gone,
but the signal shape its emitters share stands — the flag
emission (flagemit) and the landing, roadmap and workerset
checks' emissions build signals in this one form and fold
them into their latch records, and the domain runner
carries the shape across the deployment. What stands here
is exactly the live part: the signal, its catalogue, its
critical kinds, and the orchestrator's role name. The
router's own machinery (its sink, its dispatch verdicts,
its timers and its typed-store query) retired with it.
"""
from __future__ import annotations
from dataclasses import dataclass, field


#: Catalogue numbers for the signals the emitters emit.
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


#: The routing vocabulary's role receiver (the house-ism
#: sweep's cure, #951): the type names the role; the
#: deployment names its holder. ORCHESTRATOR — the
#: deployment's coordinating seat.
ORCHESTRATOR = "orchestrator"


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
