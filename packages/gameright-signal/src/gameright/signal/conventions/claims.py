from __future__ import annotations
import re
from dataclasses import dataclass, field
from .fields import TRIGGERS, find_block, parse_fields, parse_time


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
