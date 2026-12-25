from __future__ import annotations
import re
from .. import statusgates, statuspacket


REGISTRY_REL = statusgates.REGISTRY_REL


STANDING = ("WAITING", "PARKED")


_WS_RE = re.compile(r"\s+")


def normalize_term(raw: str) -> str:
    """One scope term in its matched form: case-folded,
    whitespace squeezed and trimmed. Both sides of the
    match pass through here, so the comparison is over
    stated terms, not over typing."""
    return _WS_RE.sub(" ", str(raw)).strip().casefold()


def scope_terms(entry: dict) -> list[str] | None:
    """The gate's stated scope terms, or None when
    the entry states none — no Scope field, or a
    field naming no terms. None is the residue signal:
    the gate's coverage is its prose."""
    raw = entry.get("scope")
    if raw is None:
        return None
    terms = [
        term
        for term in (normalize_term(part) for part in raw.split(","))
        if term
    ]
    return terms or None


def act_terms(raw_terms) -> list[str]:
    """The act's stated terms, normalized, deduplicated,
    in the caller's order."""
    terms: list[str] = []
    for raw in raw_terms or []:
        term = normalize_term(raw)
        if term and term not in terms:
            terms.append(term)
    return terms


def _field_line(text: str) -> str:
    """A registry field's text as a line fragment: the
    field's own closing period comes off, so the line
    that quotes it punctuates once."""
    text = str(text).strip()
    return text[:-1] if text.endswith(".") else text


def _release_condition(entry: dict) -> str:
    """What a covering gate releases on, in the entry's
    own words: its Releases on field where it carries
    one, else its Gate text."""
    return _field_line(
        entry.get("releases_on")
        or entry.get("gate")
        or "the entry names no release condition"
    )


def classify(entry: dict, terms: list[str]) -> dict:
    """One gate against the act's terms. The outcome is
    ``covers`` (it blocks), ``residue`` (a candidate for
    a person's call, with its reason), ``released``
    (a released gate over the act's ground — a fact,
    not a block), or ``out`` (the stated terms
    settle it: not this act's gate)."""
    gate_scope = scope_terms(entry)
    covering = bool(
        gate_scope and terms and set(gate_scope) & set(terms)
    )
    unscoped = gate_scope is None
    if not covering and not unscoped:
        return {"outcome": "out"}
    name = f"{entry['id']} · {entry['title']}"
    state_word = entry["state_word"]
    if state_word not in statusgates.STATES:
        return {
            "outcome": "residue",
            "reason": (
                "its state cannot be consulted — the entry "
                f"names state {state_word!r}, outside the "
                "registry's vocabulary (WAITING, RELEASED, "
                "PARKED), so no read can say whether it stands"
            ),
            "name": name,
            "state": state_word,
        }
    if state_word in STANDING:
        if entry["defects"]:
            return {
                "outcome": "residue",
                "reason": (
                    "its entry is not in the registry's shape "
                    f"({entry['defects'][0]}), so the gate "
                    "cannot be consulted as written — "
                    "gates-check names the same defect"
                ),
                "name": name,
                "state": state_word,
            }
        if covering:
            if entry["override"] and entry["override_cited"]:
                return {
                    "outcome": "residue",
                    "reason": (
                        "its scope covers the act and a cited "
                        "Override stands on the entry — the "
                        "Author's word releasing this gate for "
                        "one signal; whether this act is that "
                        "signal is a person's call against the "
                        "override's text"
                    ),
                    "name": name,
                    "state": state_word,
                }
            return {
                "outcome": "covers",
                "name": name,
                "state": state_word,
                "scope": gate_scope,
                "matched": sorted(set(gate_scope) & set(terms)),
                "releases_on": _release_condition(entry),
                "uncited_override": bool(entry["override"]),
            }
        return {
            "outcome": "residue",
            "reason": (
                "it states no scope — no Scope field "
                "naming terms — so its coverage is its prose "
                "(held work: "
                f"{_field_line(entry.get('held_work') or 'unnamed')}), "
                "and prose coverage is a person's read"
            ),
            "name": name,
            "state": state_word,
        }
    # RELEASED.
    if not entry["cited"]:
        return {
            "outcome": "residue",
            "reason": (
                "it reads RELEASED over ground this act "
                "touches, but its State line cites no "
                "releasing event — a release standing on no "
                "record does not clear an act"
            ),
            "name": name,
            "state": state_word,
        }
    if covering:
        return {
            "outcome": "released",
            "name": name,
            "state": state_word,
            "matched": sorted(set(gate_scope) & set(terms)),
        }
    return {"outcome": "out"}
