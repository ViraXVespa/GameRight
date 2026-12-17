"""The finish gate and the handover generator (plan §3.9).

The finish gate is the discipline that "done" is a claim the record
either carries or visibly lacks: a finish is recordable only with
its proof packet (§4.3) on the issue's face and a successor
declaration (§4.2) beside it. A finish reported without them is
refused — routed as a proof-less finish (§5 #14), never recorded as
a finish. A closure that happens outside the gate cannot be
prevented (GitHub cannot be made to refuse it); the reconciler
flags it within one cycle instead.

The handover generator builds a seat brief from records alone —
open claims, in-flight PRs, gates, pending questions with
deadlines, last movements, next declared steps — so a fresh or
compacted seat starts from the brief, not from memory, and a dead
worker's seat can be re-manned from the brief (§5 #4).
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .conventions import (
    DecisionPacket,
    ProofPacket,
    Successor,
    parse_claim,
    parse_decision_packet,
    parse_proof,
    parse_successor,
)
from .envelope import format_ts


@dataclass
class FinishVerdict:
    ok: bool
    proof: ProofPacket | None = None
    successor: Successor | None = None
    missing: list[str] = field(default_factory=list)


def _face_texts(issue) -> list[str]:
    texts = [issue.body or ""]
    texts.extend(comment.body for comment in issue.comments)
    return texts


def find_proof(issue) -> ProofPacket | None:
    for text in _face_texts(issue):
        packet = parse_proof(text)
        if packet is not None:
            return packet
    return None


def find_successor(issue) -> Successor | None:
    for text in _face_texts(issue):
        successor = parse_successor(text)
        if successor is not None:
            return successor
    return None


def find_packets(issue) -> list[DecisionPacket]:
    packets = []
    for text in _face_texts(issue):
        packet = parse_decision_packet(text)
        if packet is not None and packet.question:
            packets.append(packet)
    return packets


def check_finish(issue) -> FinishVerdict:
    """Judge a claimed finish against the issue's own face."""
    verdict = FinishVerdict(ok=True)
    verdict.proof = find_proof(issue)
    if verdict.proof is None:
        verdict.ok = False
        verdict.missing.append("no proof packet on the issue's face")
    elif not verdict.proof.complete:
        verdict.ok = False
        verdict.missing.extend(f"proof packet: {item}" for item in verdict.proof.missing)
    verdict.successor = find_successor(issue)
    if verdict.successor is None:
        verdict.ok = False
        verdict.missing.append("no successor declaration on the issue's face")
    elif not verdict.successor.complete:
        verdict.ok = False
        verdict.missing.extend(f"successor declaration: {item}" for item in verdict.successor.missing)
    return verdict


def generate_handover(
    github,
    repos: list[str],
    *,
    journal_events: list | None = None,
    gates: list | None = None,
    sub_contact: str = "",
    worker: str = "",
    now: float = 0.0,
) -> str:
    """A seat brief from records alone. ``journal_events`` is a list
    of (seq, Event) pairs in journal order; the brief carries the
    scope's last movements from it, and everything else live from
    the sources — nothing from anyone's memory."""
    lines: list[str] = []
    scope = f" for {sub_contact}" if sub_contact else ""
    if worker:
        scope += f" / worker {worker}"
    lines.append(f"# Handover brief{scope} — generated {format_ts(now)} from the records")
    lines.append("")
    lines.append("## Open claims (with their declared expectations)")
    claimed_any = False
    for repo in repos:
        for issue in github.issues(repo):
            if issue.state != "open":
                continue
            claim = None
            for text in _face_texts(issue):
                claim = parse_claim(text) or claim
            if "claimed" in issue.labels or claim is not None:
                claimed_any = True
                expectation = ""
                if claim is not None:
                    if claim.claimant:
                        # The seat holding the work is the brief's
                        # first fact: a brief that drops the
                        # claimant cannot re-man a seat (the live
                        # compaction drill's find, #952).
                        expectation += f" — claimed by {claim.claimant}"
                    expectation += f" — expected: {claim.expected} (by {claim.by_when})"
                    if not claim.complete:
                        expectation += f" [claim incomplete: {', '.join(claim.missing)}]"
                lines.append(f"- {repo}#{issue.number} {issue.title}{expectation}")
                successor = find_successor(issue)
                if successor is not None and not successor.terminal:
                    lines.append(f"  - successor: {successor.target} ({successor.trigger})")
                elif successor is not None:
                    lines.append("  - successor: none (terminal)")
    if not claimed_any:
        lines.append("- none on record")
    lines.append("")
    lines.append("## In-flight PRs")
    prs_any = False
    for repo in repos:
        for pr in github.prs(repo):
            if pr.state == "open":
                prs_any = True
                lines.append(
                    f"- {repo}#{pr.number} {pr.title} — CI {pr.checks}, "
                    f"mergeable: {pr.mergeable if pr.mergeable is not None else 'unknown'}"
                )
    if not prs_any:
        lines.append("- none open")
    lines.append("")
    lines.append("## Gates in force")
    held = [g for g in (gates or []) if g.state in ("held", "parked")]
    if held:
        for gate in held:
            lines.append(f"- {gate.gate_id} ({gate.state}): {gate.title} — holds: {gate.held_work}")
    else:
        lines.append("- none held")
    lines.append("")
    lines.append("## Pending questions (decision packets, with deadlines)")
    questions_any = False
    for repo in repos:
        for issue in github.issues(repo):
            if issue.state != "open":
                continue
            for packet in find_packets(issue):
                questions_any = True
                kind = "reserved" if packet.reserved else f"default: {packet.default}"
                lines.append(
                    f"- {repo}#{issue.number}: \"{packet.question}\" — deadline {packet.deadline} ({kind})"
                )
    if not questions_any:
        lines.append("- none pending")
    lines.append("")
    lines.append("## Last movements (from the journal)")
    if journal_events:
        for _seq, event in journal_events[-10:]:
            lines.append(f"- {format_ts(event.occurred_at)} {event.type}: {event.summary} [{event.provenance} via {event.ingress}]")
    else:
        lines.append("- none recorded in scope")
    lines.append("")
    return "\n".join(lines)
