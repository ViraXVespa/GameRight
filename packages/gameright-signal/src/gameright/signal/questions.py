"""The question manager (plan §3.10): decision packets and their
deadlines.

A decision packet (§4.4) parks nothing silently. At its deadline:

- **Default-authorized:** the declared default applies — the
  application is itself a recorded act (a derived journal event,
  and in notify-only operation a prepared packet for the comment
  that records it on the issue) — and work proceeds.
- **Reserved:** the deadline emits an escalation signal with the
  packet complete in the message. Silence never silently decides a
  reserved question, and never stalls an unreserved one.

The manager never manufactures a reserved question out of a
work-state condition (§8): a condition is discharged by a board
read, not by an answer, and never becomes a packet. It tracks only
packets that were actually filed.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .conventions import DecisionPacket, parse_decision_packet
from .envelope import format_ts


@dataclass
class TrackedQuestion:
    repo: str
    issue: int
    packet: DecisionPacket
    applied: bool = False
    escalated: bool = False


@dataclass
class QuestionOutcome:
    """What a deadline produced: a default applied (with the record
    text prepared) or a reserved escalation (packet complete)."""

    kind: str  # default_applied | reserved_escalation
    question: TrackedQuestion
    record_text: str = ""


class QuestionManager:
    def __init__(self):
        self._questions: dict[tuple[str, int, str], TrackedQuestion] = {}

    def observe(self, repo: str, issue: int, text: str) -> TrackedQuestion | None:
        packet = parse_decision_packet(text)
        if packet is None or not packet.question:
            return None
        key = (repo, issue, packet.question)
        if key not in self._questions:
            self._questions[key] = TrackedQuestion(repo=repo, issue=issue, packet=packet)
        return self._questions[key]

    def pending(self) -> list[TrackedQuestion]:
        return [q for q in self._questions.values() if not q.applied and not q.escalated]

    def all(self) -> list[TrackedQuestion]:
        return list(self._questions.values())

    def tick(self, now: float) -> list[QuestionOutcome]:
        outcomes: list[QuestionOutcome] = []
        for question in self._questions.values():
            if question.applied or question.escalated:
                continue
            deadline = question.packet.deadline_ts
            if deadline is None or now < deadline:
                continue
            if question.packet.reserved:
                question.escalated = True
                outcomes.append(QuestionOutcome(kind="reserved_escalation", question=question))
            else:
                question.applied = True
                record = (
                    f"Decision packet default applied at {format_ts(now)}: "
                    f"\"{question.packet.question}\" — default: {question.packet.default} "
                    f"(recommendation was: {question.packet.recommendation}; "
                    f"deadline {question.packet.deadline} reached without a ruling)."
                )
                outcomes.append(QuestionOutcome(kind="default_applied", question=question, record_text=record))
        return outcomes
