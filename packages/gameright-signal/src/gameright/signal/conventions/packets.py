from __future__ import annotations
from dataclasses import dataclass, field
from .fields import find_block, parse_fields, parse_time


@dataclass
class ProofPacket:
    pr: str = ""
    no_pr_reason: str = ""
    ci: str = ""
    verification: str = ""
    domain: str = ""
    missing: list[str] = field(default_factory=list)

    @property
    def complete(self) -> bool:
        return not self.missing


def parse_proof(text: str) -> ProofPacket | None:
    block = find_block(text, "proof packet", "proof:")
    if not block:
        return None
    fields = parse_fields(block)
    packet = ProofPacket(
        pr=fields.get("pr", fields.get("merged pr", "")),
        no_pr_reason=fields.get("no-pr reason", fields.get("no pr reason", "")),
        ci=fields.get("ci", fields.get("ci state", "")),
        verification=fields.get("verification", fields.get("local verification", "")),
        domain=fields.get("domain proof", fields.get("domain", "")),
    )
    if not packet.pr and not packet.no_pr_reason:
        packet.missing.append("merged PR (or an explicit no-PR reason)")
    if not packet.ci:
        packet.missing.append("CI state on the merged head")
    if not packet.verification:
        packet.missing.append("local verification")
    return packet


@dataclass
class DecisionPacket:
    question: str = ""
    options: str = ""
    recommendation: str = ""
    default: str = ""
    deadline: str = ""
    reserved: bool = False
    missing: list[str] = field(default_factory=list)

    @property
    def complete(self) -> bool:
        return not self.missing

    @property
    def deadline_ts(self) -> float | None:
        return parse_time(self.deadline)


def parse_decision_packet(text: str) -> DecisionPacket | None:
    block = find_block(text, "decision packet")
    if not block:
        return None
    fields = parse_fields(block)
    packet = DecisionPacket(
        question=fields.get("question", ""),
        options=fields.get("options", ""),
        recommendation=fields.get("recommendation", ""),
        default=fields.get("default", ""),
        deadline=fields.get("deadline", ""),
        reserved=fields.get("reserved", "").lower() in ("yes", "true", "reserved"),
    )
    if not packet.question:
        packet.missing.append("question")
    if not packet.recommendation:
        packet.missing.append("recommendation")
    if not packet.deadline:
        packet.missing.append("deadline")
    if not packet.reserved and not packet.default:
        packet.missing.append("default (or mark the packet reserved)")
    return packet
