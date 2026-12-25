"""The four conventions (plan §4): the protocol the signals run on.

Each convention is a record carried on an issue or PR's own text —
a comment or a body — in neutral, public-safe form. This module is
the reader: tolerant parsers over the house's prose forms (``key:
value`` lines, with or without bullets and bold), because the
records are written by people and desks, not by a form. A record
that is present but incomplete is a finding, not a parse failure:
each parser returns what it found plus the names of what is
missing, and the router says so on the issue (§4.1: a claim without
an expectation is incomplete, and the router says so at claim time).

- **Claim record (§4.1):** claimant, claimed-at, the expected next
  movement, its by-when, and the GUIP step the expectation attaches
  to. The stall timer is armed from this declaration.
- **Successor declaration (§4.2):** what happens when the work
  lands — the next issue or action, its owner, its trigger
  (``on-merge`` / ``on-finish`` / ``on-gate-release``) — or an
  explicit ``successor: none (terminal)``.
- **Proof packet (§4.3):** the Prove step's recorded output — the
  merged PR (or an explicit no-PR reason), CI state on the merged
  head, the local verification run, and the domain proof where one
  applies.
- **Decision packet (§4.4):** the question, the options, a
  recommendation, a default, and a deadline. Reserved packets
  (gates, verdicts, anything behind the Author's approval) carry no
  default: their deadline escalates, it does not decide.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import datetime
from zoneinfo import ZoneInfo

HOUSE_TZ = ZoneInfo("America/Chicago")
TRIGGERS = ("on-merge", "on-finish", "on-gate-release")
WAIT_LABELS = ("blocked", "needs-design-decision", "awaiting-verdict", "waiting-external")

#: The posture labels (issues #1603, #1607): the second
#: label family, naming not a wait but the worker's
#: epistemic posture toward the work. ``audit`` is
#: read-only investigation — its workers are Audit
#: workers, drawing no seat against any pool; ``blind``
#: is the input-quarantined run — the worker's only
#: input is the minimal brief, and the issue's face is
#: output until the run ends. Both are commissioned-form
#: work: neither stands in any pool's draw, and neither
#: derives as build work awaiting a seat. The spec is
#: the canonical definition — name, colour, and the
#: one-line meaning — exactly as the labels stand on
#: the boards; a board reconciling its labels reads
#: them from here.
POSTURE_LABELS = {
    "audit": (
        "0e8a16",
        "Worked read-only under the investigation protocol by Audit workers "
        "(no slot drawn); ends at a filing",
    ),
    "blind": (
        "5319e7",
        "Blind protocol: worker input is the minimal brief only; "
        "the face is output until the run ends",
    ),
}

_FIELD_RE = re.compile(
    r"^\s*(?:[-*]\s*)?(?:"
    r"\*\*([A-Za-z][\w /-]*?):\*\*\s*"  # **Key:** value — colon inside the bold
    r"|\*\*([A-Za-z][\w /-]*?)\*\*\s*:\s*"  # **Key**: value — colon outside
    r"|([A-Za-z][\w /-]*?)\s*:\s*"  # Key: value — plain
    r")(.+?)\s*$"
)


def parse_fields(text: str) -> dict[str, str]:
    """Every ``key: value`` line in a text, keys lower-cased."""
    fields: dict[str, str] = {}
    for line in text.splitlines():
        match = _FIELD_RE.match(line)
        if match:
            key = next(group for group in match.groups()[:3] if group is not None)
            fields.setdefault(key.strip().lower(), match.group(4).strip())
    return fields


def find_block(text: str, *needles: str) -> str:
    """The segment from the first line containing any needle to the
    next heading (or end of text). Convention records live in their
    own headed section or comment; the block is that section."""
    lines = text.splitlines()
    start = None
    for idx, line in enumerate(lines):
        if any(needle.lower() in line.lower() for needle in needles):
            start = idx
            break
    if start is None:
        return ""
    end = len(lines)
    for idx in range(start + 1, len(lines)):
        if lines[idx].lstrip().startswith("#"):
            end = idx
            break
    return "\n".join(lines[start:end])


_ZONE_ABBREV = {
    "CST": "America/Chicago",
    "CDT": "America/Chicago",
    "UTC": "UTC",
    "Z": "UTC",
}


def parse_time(text: str) -> float | None:
    """Parse the house's time forms to an epoch: ISO 8601, or
    ``YYYY-MM-DD HH:MM`` with a zone abbreviation (CST/CDT read as
    America/Chicago wall time). Unparseable → None, never a guess."""
    text = text.strip().strip(".,;")
    if not text:
        return None
    try:
        parsed = datetime.fromisoformat(text.replace("Z", "+00:00"))
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=HOUSE_TZ)
        return parsed.timestamp()
    except ValueError:
        pass
    match = re.match(r"^(\d{4}-\d{2}-\d{2})[ T](\d{2}:\d{2})(?::(\d{2}))?\s*([A-Za-z]{1,4})?$", text)
    if match:
        zone = ZoneInfo(_ZONE_ABBREV.get((match.group(4) or "CST").upper(), "America/Chicago"))
        stamp = f"{match.group(1)} {match.group(2)}:{match.group(3) or '00'}"
        try:
            return datetime.strptime(stamp, "%Y-%m-%d %H:%M:%S").replace(tzinfo=zone).timestamp()
        except ValueError:
            return None
    return None


@dataclass
class ClaimRecord:
    claimant: str = ""
    claimed_at: str = ""
    expected: str = ""
    by_when: str = ""
    guip_step: str = ""
    missing: list[str] = field(default_factory=list)

    @property
    def complete(self) -> bool:
        return not self.missing

    @property
    def deadline(self) -> float | None:
        return parse_time(self.by_when)


def parse_claim(text: str) -> ClaimRecord | None:
    fields = parse_fields(text)
    if "claimant" not in fields and "claimed by" not in fields:
        return None
    record = ClaimRecord(
        claimant=fields.get("claimant", fields.get("claimed by", "")),
        claimed_at=fields.get("claimed at", fields.get("claimed-at", "")),
        expected=fields.get("expected next movement", fields.get("expected", "")),
        by_when=fields.get("by when", fields.get("by-when", fields.get("by", ""))),
        guip_step=fields.get("guip step", fields.get("guip", "")),
    )
    if not record.claimant:
        record.missing.append("claimant")
    if not record.expected:
        record.missing.append("expected next movement")
    if not record.by_when:
        record.missing.append("by-when")
    return record


@dataclass
class Successor:
    target: str = ""  # the next issue or action; "" with terminal=True is the explicit none
    owner: str = ""
    trigger: str = ""
    terminal: bool = False
    missing: list[str] = field(default_factory=list)

    @property
    def complete(self) -> bool:
        return self.terminal or not self.missing


def _keyed_declaration(text: str) -> str:
    """The declaration carried as its own keyed line —
    "**Successor declaration (§4.2):** <the declaration>" — the
    house's written form on real faces. The parenthetical suffix
    keeps the line outside the field grammar, so it is read here:
    the value after the key's colon is the declaration text."""
    for line in text.splitlines():
        stripped = line.strip().lstrip("-* ").replace("**", "")
        if stripped.lower().startswith("successor declaration") and ":" in stripped:
            return stripped.split(":", 1)[1].strip()
    return ""


def parse_successor(text: str) -> Successor | None:
    block = find_block(text, "successor declaration", "successor:")
    fields = parse_fields(block or text)
    raw = fields.get("successor", "")
    if not raw:
        raw = _keyed_declaration(block or text)
    if not raw and not block:
        # No Successor field and no declaration block: the word in
        # prose is not a declaration, and no record stands (the
        # handover drill's find, #971 — a prose mention once
        # manufactured an empty record here, the brief rendered it
        # as a dangling "successor: ()" line, and the finish gate
        # reported a declaration that was never made).
        return None
    if raw.lower().startswith("none"):
        return Successor(terminal=True)
    successor = Successor(target=raw)
    owner_match = re.search(r"owner:\s*([^,)]+)", raw)
    if owner_match:
        successor.owner = owner_match.group(1).strip()
    for trigger in TRIGGERS:
        if trigger in raw:
            successor.trigger = trigger
            break
    if "successor" in fields and fields.get("owner"):
        successor.owner = fields["owner"]
    if fields.get("trigger"):
        successor.trigger = fields["trigger"]
    if not successor.trigger:
        successor.missing.append("trigger (on-merge / on-finish / on-gate-release)")
    if not successor.owner:
        successor.missing.append("owner")
    return successor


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
